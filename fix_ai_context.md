# AI 讨论模式"无法访问文件"修复需求

## 现象
在故事工坊 AI 讨论区发送消息（如"你能看到文字库里的东西吗"），AI 回复类似：
> "我无法看到、访问或读取你本地的任何文字库、素材库或储存内容..."

即使文字库里已有内容，AI 也不承认自己能"看到"。

## 根因
1. **OpenClaw 本地 API (127.0.0.1:19999) 不可达**，请求全部走 DeepSeek
2. **上下文放在 system prompt 里**：DeepSeek 的安全对齐机制触发，当它看到 system 消息中包含"用户文件内容"时，会固执地说"我无法访问你的文件"
3. 把上下文挪到 system prompt 开头、加"你已经看到了"等提示 → **都没用**，DeepSeek 会直接忽略

## 修复方向

### 核心思路：上下文从 system prompt 移到 user message

不要让上下文出现在 system 角色里。把它拼进用户的最后一条消息末尾，格式类似：

```
用户：看看第三章大纲

---
【文字库】
标题：第三章大纲
内容：主角在黑濑村发现了一个秘密通道...
```

这样 DeepSeek 会认为这是用户自己粘贴的内容，不再触发"隐私守护"。

### 具体改 server.py

**改 `_build_chat_messages` 函数**（约 L102～L134）：

当前逻辑：
```python
# 把上下文拼进 system prompt ⬅ 这是问题所在
system = "你是故事工坊的 AI 编剧搭档..." + context
messages = [{"role": "system", "content": system}]
# 再加用户消息
```

改成：
```python
# 1. system prompt 只留角色描述，不带上下文
system = "你是故事工坊的 AI 编剧搭档。用户在消息末尾附带了文字库/素材库内容，你直接基于它们讨论剧情。"

# 2. 找出历史消息中最后一条 user 角色消息
# 3. 把上下文拼到那条 user 消息的 content 末尾
# 4. 示例：{"role":"user","content":"你好\n\n---\n【文字库内容】\n标题：xxx\n内容：xxx"}
```

**注意**：已经改过一版（6/22 16:00），逻辑应该是对的，但实际运行效果没验证通过。可能是：
- 浏览器缓存了旧 `index.html`（Ctrl+F5 刷新）
- `is_last_user` 判断逻辑有 bug（多轮对话时没识别到最后一条用户消息）
- 或者 server 重启没成功

### 验证方法
1. 在文字库新建一条内容（标题+正文都填）
2. 去 AI 讨论区发"你能看到文字库里的东西吗"
3. AI 应该能说出你的文章标题和内容，而不是说"我看不到"

### 备选方案（如果上述方案仍不生效）
- 直接把上下文放到 user message 的**开头**而非末尾，用更醒目的分隔符
- 检查 DeepSeek API Key 是否真的配上了（看 server 控制台日志有无报错）
- 考虑用 `deepseek/deepseek-v4-pro` 替代默认的 `deepseek-chat`（更大模型，指令遵循更好）

## 其他已知问题（可选顺手修）
1. **图片库删除**：单图删除和批量删除函数逻辑已存在，测试确认
2. **文字库标题**：列表页标题 fallback "无标题" 已加，确认生效
3. **server.py 中 TASK_SYSTEM**：已改为不触发安全对齐的版本

## 文件路径
- 后端：`C:\Users\25387\Desktop\在建\storyforge\server.py`
- 前端：`C:\Users\25387\Desktop\在建\storyforge\index.html`
- 启动：`python server.py` → http://localhost:8080
