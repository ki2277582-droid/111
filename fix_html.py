fp = r'C:\Users\25387\Desktop\在建\storyforge\index.html'
with open(fp, 'r', encoding='utf-8') as f:
    content = f.read()

# Replace the direct DeepSeek API call with local proxy
old = """    const resp = await fetch('https://api.deepseek.com/v1/chat/completions', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer ' + apiKey
      },
      body: JSON.stringify({
        model: 'deepseek-chat',
        messages: [
          { role: 'system', content: systemPrompt },
          ...aiMessages.slice(-10).map(m => ({ role: m.role, content: m.content })),
          { role: 'user', content: text }
        ],
        max_tokens: 2048,
        temperature: 0.7
      })
    });"""

new = """    const resp = await fetch('/api/deepseek', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        apiKey: apiKey,
        body: {
          model: 'deepseek-chat',
          messages: [
            { role: 'system', content: systemPrompt },
            ...aiMessages.slice(-10).map(m => ({ role: m.role, content: m.content })),
            { role: 'user', content: text }
          ],
          max_tokens: 2048,
          temperature: 0.7
        }
      })
    });"""

if old in content:
    content = content.replace(old, new)
    with open(fp, 'w', encoding='utf-8') as f:
        f.write(content)
    print('Fixed HTML')
else:
    print('Pattern not found')
    # find the line
    for i, line in enumerate(content.split('\n')):
        if 'fetch' in line and 'deepseek' in line:
            print(f'Line {i+1}: {line.strip()[:80]}')
