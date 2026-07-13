import os
print([k for k in os.environ if any(x in k.upper() for x in ['KEY', 'API', 'TOKEN'])])
