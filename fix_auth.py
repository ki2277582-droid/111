fp = r'C:\Users\25387\Desktop\在建\storyforge\index.html'
with open(fp, 'r', encoding='utf-8') as f:
    content = f.read()

old = "'Authorization': '***' + apiKey"
new = "'Authorization': 'Bearer ' + apiKey"

if old in content:
    content = content.replace(old, new)
    with open(fp, 'w', encoding='utf-8') as f:
        f.write(content)
    print('Fixed!')
else:
    # Try to find the line
    for i, line in enumerate(content.split('\n')):
        if 'Authorization' in line and 'apiKey' in line:
            print(f'Line {i+1}: {line.strip()!r}')
