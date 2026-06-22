# 111

本地素材管理 + AI 剧情讨论工具（纯前端，离线可用）。面向写小说/漫画脚本时，快速查阅角色设定、场景参考图，并与 AI 讨论剧情走向。

> 由「故事工坊 StoryForge」改名而来。现已脱离 Python 后端，前端直连 DeepSeek，可打包成 Android APK。

## 启动（PC 调试）

无需 Python 后端，任意静态服务器即可：

```bash
npx serve .          # 推荐
# 或
python -m http.server 8080
```

浏览器打开显示的地址（如 http://localhost:8080）。**首次使用**：进入「设置」填入 DeepSeek API Key 并保存（存于本地 IndexedDB）。

> ⚠️ PC 浏览器 `file://` 直接打开会有 CORS 限制，AI 调用可能失败；用上面的 HTTP 服务即可。APK 内的 WebView 无此问题（已启用 CapacitorHttp 原生转发）。

## AI 配置

前端直接 `fetch https://api.deepseek.com/v1/chat/completions`：

- **API Key**：设置页填入，存 IndexedDB，每次请求读取
- **模型**：`deepseek-chat`（改 `index.html` 里 `AI_MODEL` 可换）
- 上下文（文字库/素材库）拼进**最后一条用户消息末尾**，不放 system prompt，避免 DeepSeek「我无法访问你的文件」安全对齐
- 任务模式用 `response_format: json_object`，返回操作计划由用户逐条确认才写入

## 六大模块

| 模块 | 说明 |
|---|---|
| 文字库 | 新建/编辑/删除、富文本工具条、标签、搜索、标题+标签+时间+摘要列表。AI 可读写 |
| 素材库 | 与文字库共用 `texts` 存储，`type="material"` 区分。AI 只读 |
| 图片库 | 上传压缩、缩略图网格、全屏预览、单图删除 + 批量打标签/删除 |
| 视频库 | 上传 mp4/webm、首帧缩略图+时长、内置播放、标签、删除 |
| AI 讨论区 | 聊天/任务双模式切换、上下文勾选、任务 diff 卡片逐条确认 |
| 设置 | API Key（含测试连接）、导出/导入、清空 |

## 数据存储

IndexedDB `StoryForgeDB`（DB_VER=3）：

- `texts`：`{ id, type:"work"|"material", title, content, tags[], createdAt, updatedAt }`
- `images`：`{ id, filename, data(Base64), tags[], note, createdAt }`
- `videos`：`{ id, filename, data(Base64), thumb(Base64), duration, tags[], note, createdAt }`
- `chatHistory`：`{ id, role, content, timestamp, contextEntryIds[], taskActions[] }`
- `settings`：`{ key, value }`（存 API Key 等）

## PWA（手机立即可用）

`manifest.json` + `service-worker.js` + `icon-192/512.png`。PC 起 HTTP 服务，手机连同一 WiFi 用 Chrome 打开 → 菜单 → 添加到主屏幕 → 像 App 一样全屏使用，离线可读写本地数据。

## APK 打包（Capacitor）

```bash
npm install            # 装 @capacitor/core、cli、android
node copy-web.js       # 同步前端资源到 www/
npx cap sync android   # 同步到 android 项目
```

**编译 APK 二选一：**

- **本地编译**：装 Android Studio + Java 17 → `npx cap open android` → Build APK。产物 `android/app/build/outputs/apk/debug/app-debug.apk`。
- **云编译**：推到 GitHub，`.github/workflows/build-apk.yml` 自动编译，在 Actions 页下载 `111-debug-apk` 产物。

关键配置已就绪：
- `capacitor.config.ts`：appId `com.app111.story`、appName `111`、`CapacitorHttp.enabled`（绕过 WebView CORS）、`server.cleartext`
- `AndroidManifest.xml`：`INTERNET` 权限 + `usesCleartextTraffic="true"`

## 文件结构

```
storyforge/
├── index.html           # 单文件 SPA（改名111，直连DeepSeek）
├── manifest.json        # PWA 配置
├── service-worker.js    # 离线缓存
├── icon-192.png / icon-512.png
├── capacitor.config.ts  # Capacitor 配置
├── package.json
├── copy-web.js          # 根→www 同步脚本
├── .github/workflows/build-apk.yml  # 云编译
├── android/             # Capacitor 生成的 Android 项目
├── www/                 # Capacitor webDir（由 copy-web.js 生成，勿手改）
├── server.py            # 【已废弃】旧 Python 后端，可删
└── README.md
```

## 前端路由（SPA hash）

```
#/texts        文字库          #/images     图片库
#/texts/new    新建文字         #/videos     视频库
#/texts/:id    编辑文字         #/chat       AI 讨论区
#/materials    素材库（同上）    #/settings   设置
```

底部 Tab：文字 · 素材 · 图片 · 视频 · AI · 设置
