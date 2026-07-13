import os
import sys

# Set environment variable to bypass duplicate OpenMP library issues on Windows
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"

import torch
import argparse
import json
from datasets import Dataset
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    BitsAndBytesConfig,
    TrainingArguments,
    Trainer,
    DataCollatorForSeq2Seq
)
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training

def parse_args():
    parser = argparse.ArgumentParser(description="Fine-tune Qwen model with QLoRA on medical entities.")
    parser.add_argument("--model_name", type=str, default="Qwen/Qwen2.5-1.5B-Instruct", help="Hugging Face model ID")
    parser.add_argument("--data_path", type=str, default="data/synthetic_train.json", help="Path to synthetic training json")
    parser.add_argument("--output_dir", type=str, default="lora_weights", help="Directory to save LoRA adapters")
    parser.add_argument("--epochs", type=int, default=3, help="Number of training epochs")
    parser.add_argument("--batch_size", type=int, default=1, help="Training batch size per device")
    parser.add_argument("--grad_accum", type=int, default=4, help="Gradient accumulation steps")
    parser.add_argument("--learning_rate", type=float, default=2e-4, help="Learning rate")
    parser.add_argument("--lora_r", type=int, default=8, help="LoRA rank")
    parser.add_argument("--lora_alpha", type=int, default=16, help="LoRA alpha")
    parser.add_argument("--lora_dropout", type=float, default=0.05, help="LoRA dropout")
    return parser.parse_args()

def prepare_dataset(data_path, tokenizer):
    """Loads synthetic data and formats it into Qwen's ChatML format."""
    with open(data_path, "r", encoding="utf-8") as f:
        raw_data = json.load(f)
        
    formatted_data = []
    
    system_prompt = (
        "Bạn là một trợ lý AI y khoa chuyên nghiệp. Hãy trích xuất tất cả các khái niệm y tế "
        "từ văn bản lâm sàng tiếng Việt và trả về dưới dạng JSON list các dictionary chứa: "
        "text, type, position, assertions (chỉ cho CHẨN_ĐOÁN, THUỐC, TRIỆU_CHỨNG), và candidates (chỉ cho CHẨN_ĐOÁN, THUỐC)."
    )
    
    for item in raw_data:
        text = item["text"]
        entities = item["entities"]
        
        # Target is the exact JSON format expected
        target_json = json.dumps(entities, ensure_ascii=False)
        
        # Structure as a multi-turn conversation
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Văn bản lâm sàng:\n{text}"},
            {"role": "assistant", "content": target_json}
        ]
        
        # Format conversation using tokenizer's template
        prompt_text = tokenizer.apply_chat_template(messages, tokenize=False)
        formatted_data.append({"text": prompt_text})
        
    return Dataset.from_list(formatted_data)

def main():
    args = parse_args()
    print(f"Starting QLoRA fine-tuning for model: {args.model_name}")
    print(f"Device: {'CUDA' if torch.cuda.is_available() else 'CPU'}")
    
    # 1. Load Tokenizer
    print("Loading tokenizer...")
    tokenizer = AutoTokenizer.from_pretrained(args.model_name, trust_remote_code=True)
    tokenizer.pad_token = tokenizer.eos_token
    
    # 2. Load Dataset
    print(f"Loading and formatting dataset from {args.data_path}...")
    dataset = prepare_dataset(args.data_path, tokenizer)
    
    # Split into train/validation
    dataset = dataset.train_test_split(test_size=0.1, seed=42)
    train_dataset = dataset["train"]
    eval_dataset = dataset["test"]
    print(f"Dataset split: {len(train_dataset)} training samples, {len(eval_dataset)} evaluation samples.")
    
    # Tokenization helper function
    def tokenize_function(examples):
        model_inputs = tokenizer(
            examples["text"],
            max_length=512,
            truncation=True,
            padding=False
        )
        # For causal language modeling, the labels are the same as input_ids
        model_inputs["labels"] = model_inputs["input_ids"].copy()
        return model_inputs
    
    print("Tokenizing datasets...")
    tokenized_train = train_dataset.map(tokenize_function, batched=True, remove_columns=["text"])
    tokenized_eval = eval_dataset.map(tokenize_function, batched=True, remove_columns=["text"])
    
    # 3. Load Model with 4-bit Quantization Config (QLoRA)
    print("Loading quantized base model...")
    bnb_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_use_double_quant=True,
        bnb_4bit_compute_dtype=torch.float16 if torch.cuda.is_available() else torch.float32
    )
    
    # Detect if we have a GPU
    device_map = "auto" if torch.cuda.is_available() else None
    
    model = AutoModelForCausalLM.from_pretrained(
        args.model_name,
        quantization_config=bnb_config if torch.cuda.is_available() else None,
        device_map=device_map,
        trust_remote_code=True
    )
    
    # Prepare model for k-bit training
    if torch.cuda.is_available():
        model = prepare_model_for_kbit_training(model)
        
    # Enable gradient checkpointing for VRAM savings
    model.gradient_checkpointing_enable()
    
    # 4. Setup PEFT/LoRA Config
    print("Configuring LoRA...")
    peft_config = LoraConfig(
        r=args.lora_r,
        lora_alpha=args.lora_alpha,
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
        lora_dropout=args.lora_dropout,
        bias="none",
        task_type="CAUSAL_LM"
    )
    
    model = get_peft_model(model, peft_config)
    model.print_trainable_parameters()
    
    # 5. Training Arguments
    training_args = TrainingArguments(
        output_dir=args.output_dir,
        num_train_epochs=args.epochs,
        per_device_train_batch_size=args.batch_size,
        gradient_accumulation_steps=args.grad_accum,
        eval_strategy="epoch",
        save_strategy="epoch",
        learning_rate=args.learning_rate,
        weight_decay=0.01,
        warmup_ratio=0.03,
        lr_scheduler_type="cosine",
        logging_steps=10,
        fp16=torch.cuda.is_available(),
        optim="paged_adamw_8bit" if torch.cuda.is_available() else "adamw_torch",
        gradient_checkpointing=True,
        report_to="none",
        load_best_model_at_end=True,
        metric_for_best_model="loss"
    )
    
    # 6. Initialize Trainer
    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=tokenized_train,
        eval_dataset=tokenized_eval,
        data_collator=DataCollatorForSeq2Seq(tokenizer, pad_to_multiple_of=8, return_tensors="pt", padding=True)
    )
    
    # 7. Start Training
    print("Starting training loop...")
    trainer.train()
    
    # 8. Save Final Model Adapter
    print(f"Saving fine-tuned LoRA adapters to {args.output_dir}...")
    trainer.model.save_pretrained(args.output_dir)
    tokenizer.save_pretrained(args.output_dir)
    print("Fine-tuning completed successfully!")

if __name__ == "__main__":
    main()
