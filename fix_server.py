fp = r'C:\Users\25387\Desktop\在建\storyforge\server.py'
with open(fp, 'r', encoding='utf-8') as f:
    content = f.read()

# Fix the Bearer line
import re
content = re.sub(r"'Authorization':\s*'[^']*'\s*\+\s*req_data\['apiKey'\]", 
                 "'Authorization': 'Bearer ' + req_data['apiKey']", content)

with open(fp, 'w', encoding='utf-8') as f:
    f.write(content)
print('Fixed')
