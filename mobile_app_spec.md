# 故事工坊 → 111 移动端 + APK 打包需求

## 目标
1. 应用改名 "111"
2. 脱离 Python 服务端，纯前端独立运行
3. 打包成 Android APK，在手机上安装使用

## 当前状态
- `server.py`：Python 后端，负责静态托管 + AI API 中转
- `index.html`：单文件 SPA，六大模块
- `fix_ai_context.md`：上一个 bug 修复文档

---

## 一、改名 "111"

所有用户可见文案中「故事工坊」「StoryForge」→ 「111」，包括：
- `<title>`、页面头部、底部栏标签（6个Tab名称可保留功能描述）
- `README.md` 项目名
- 浏览器 tab 标题
- manifest（PWA 用）

---

## 二、去 Python 后端，纯前端直连 AI

### 2.1 删除 server.py 依赖
- 前端不再请求 `/api/ai/chat` 和 `/api/ai/task`
- 不再需要本地 Python 服务

### 2.2 AI 调用方案
直接在前端 fetch DeepSeek API：
```
POST https://api.deepseek.com/v1/chat/completions
Authorization: Bearer <apiKey>
Content-Type: application/json

{
  "model": "deepseek-chat",
  "messages": [...],
  "stream": false
}
```

**API Key 存储**：保留设置页填入的 Key，存入 IndexedDB，每次请求从 IndexedDB 读取。

### 2.3 CORS 说明
- 在 PC 浏览器 `file://` 协议下，fetch 跨域请求会被 CORS 阻止
- 在 Android WebView 中，可以通过设置允许跨域
- 开发调试期间可以用 `npx serve -p 8080` 或直接用浏览器打开（看运气）
- **重要的是**：在 APK 的 WebView 里不存在 CORS 问题

### 2.4 聊天/任务模式改造
把原来 `server.py` 中 `_build_chat_messages` 和任务拼装逻辑移到前端 JS：
- `buildChatPayload()`：拼 system prompt + 上下文内容到 user message 末尾
- `buildTaskPayload()`：同上，要求 JSON 输出（`response_format: json_object`）
- 直接 fetch `https://api.deepseek.com/v1/chat/completions`

---

## 三、PWA 支持（过渡方案，手机立即可用）

添加两个文件：

### manifest.json
```json
{
  "name": "111",
  "short_name": "111",
  "start_url": "/",
  "display": "standalone",
  "background_color": "#1a1a2e",
  "theme_color": "#1a1a2e",
  "icons": [{ "src": "icon-192.png", "sizes": "192x192", "type": "image/png" }]
}
```

### service-worker.js
- 缓存 index.html 和 manifest.json
- 离线可用（IndexedDB 本身离线可用）

### 使用方式
PC 开 HTTP 服务（`npx serve .` 或 `python -m http.server`），手机连同一 WiFi，Chrome 打开 `http://<PC_IP>:端口` → 菜单 → 添加到主屏幕 → 像 App 一样使用。

---

## 四、APK 打包

### 方案：Capacitor + WebView

工具链：Node.js 上有 `@capacitor/cli`，可以生成 Android 项目。但**编译 APK 需要 Java 17+ 和 Android SDK**，本机没有。

**做法**：
1. 创建 Capacitor 项目，把 index.html 作为 web 资源
2. 配置 `capacitor.config.ts`：允许 HTTP 请求、WebView 跨域、app 名称 "111"
3. 生成 Android 项目（`npx cap add android`）
4. 提供两种编译方式二选一：
   - **本地编译**：安装 Android Studio → 打开 `android/` 目录 → Build APK
   - **云编译**：把 `android/` 目录推到 GitHub → 用 GitHub Actions 自动编译 → 下载 APK

### 关键配置（Android WebView）
```
<uses-permission android:name="android.permission.INTERNET" />
<application android:usesCleartextTraffic="true">
```

WebView 设置：
```java
webView.getSettings().setAllowUniversalAccessFromFileURLs(true);
webView.getSettings().setAllowFileAccess(true);
// 允许跨域 fetch（解决 API 调用问题）
```

### 输出
- 最终产物：`app-debug.apk`（约 2-5MB，不含数据）
- 安装到手机 → 打开 "111" → 和 PC 版完全一致

---

## 五、文件结构（改造后）

```
storyforge/
├── index.html           # 单文件 SPA（改名为111，去server依赖，直连DeepSeek）
├── manifest.json        # PWA 配置
├── service-worker.js    # 离线缓存
├── icon-192.png         # 应用图标（简单做一个 111 文字图标即可）
├── capacitor.config.ts  # Capacitor 配置
├── android/             # 生成的 Android 项目（npx cap add android）
├── package.json         # Node 项目配置
├── storyforge_spec.md   # 原始需求文档
├── README.md            # 更新
└── server.py            # 保留但标注已废弃
```

---

## 六、实现顺序

1. 改名 111（改 index.html 所有文案）
2. 把 AI 调用逻辑从 server.py 移到 index.html（删 `/api/ai/chat` 和 `/api/ai/task` 的 fetch，改为直接调 DeepSeek）
3. 构建消息的 system prompt + 上下文拼装逻辑前端化
4. 新建 manifest.json + service-worker.js
5. 创建 package.json + capacitor 配置
6. `npx cap add android` 生成 Android 项目
7. 写 GitHub Actions 云编译脚本（如果选云编译）
8. 更新 README

---

## 七、测试验证

### PC 端
- `npx serve .` 启动本地 HTTP 服务
- 浏览器打开 → 确认 6 个模块正常 → 设置页填 API Key → AI 讨论区发消息

### 手机端（PWA）
- 连同一 WiFi，打开 HTTP 服务 → 手机 Chrome 测试
- 添加到主屏幕 → 全屏模式测试

### APK
- 安装 APK → 打开 → 完整功能测试
