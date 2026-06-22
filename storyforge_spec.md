# 故事工坊 (StoryForge) — 项目需求文档

## 1. 项目概述

**故事工坊**是一款面向写作者的本地素材管理 + AI 剧情讨论工具。

- **目标平台**：Android（APK），先 PC 浏览器调试
- **使用场景**：写小说/漫画脚本时，需要快速查阅角色设定、场景参考图，并与 AI 讨论剧情走向

---

## 2. 技术架构

| 层 | 技术 |
|---|---|
| 前端 | 纯 HTML + CSS + JS（单页应用） |
| 本地存储 | IndexedDB（离线可用） |
| 后端 | Python HTTP Server @ localhost:8080 |
| AI 接口 | Python 层中转 → OpenClaw API / DeepSeek API |
| 打包 | WebView 套壳 → APK |

---

## 3. 五大模块

### 3.1 文字库（Text Library）

**用途**：存储和管理用户正在创作的故事素材——角色设定、世界观笔记、对话片段、情节大纲、章节草稿等。

- 新建/编辑/删除文字条目
- 富文本编辑（粗体、斜体、下划线、列表）
- 标签系统 + 标签筛选
- 全文搜索
- AI 可读取文字库内容用于剧情讨论
- AI 可通过任务模式修改/创建文字库条目（详见 3.4.2）
- 导出为 Markdown
- 批量导入（粘贴长文自动按规则拆分）

### 3.2 素材库（Material Library）

**用途**：AI 的「长期记忆 / 脑子」——喂给 AI 的外部知识库，让 AI 在讨论剧情时有理论支撑和参考范例。

用户可以录入：
- 成熟的故事（小说、漫画剧本、电影剧情、游戏剧情等）
- 写作理论（编剧理论、叙事结构、人物塑造方法论、对白技巧等）
- 参考资料（历史背景、科学设定、文化考据、民俗传说等）
- 用户自己的旧作、废稿、灵感碎片

素材库与文字库的区别：
| | 文字库 | 素材库 |
|---|---|---|
| 内容 | 用户**正在写的**故事 | 喂给 AI 的**外部知识** |
| 修改者 | 用户 + AI | 用户（AI 不修改素材库） |
| 用途 | 创作输出 | AI 上下文参考 |
| 举例 | 第三章大纲、角色 A 设定 | 《冰与火之歌》POV 手法分析 |

- 新建/编辑/删除素材条目
- 标签系统 + 按标签筛选（如"编剧理论""名作分析""历史考据"）
- 全文搜索
- 批量导入（粘贴长文/上传 txt）
- 勾选条目作为当次对话的 AI 上下文

存储：复用文字库的 `texts` ObjectStore，通过 `type` 字段区分（`"work"` / `"material"`）。

### 3.3 图片库（Image Library）

**用途**：管理参考图、角色立绘、场景图等视觉素材。

- 拖拽或点击上传图片
- 缩略图网格浏览
- 内置预览层（左右滑动切换、ESC 关闭）
- 图片标签/备注
- 按标签筛选
- 批量操作（多选打标签/删除）
- 上传时自动压缩大图

### 3.4 AI 讨论区（AI Discussion）—— 聊天模式

**用途**：与 AI 编剧搭档自由讨论剧情、碰撞灵感。

- AI 同时读取**文字库（当前作品）**和**素材库（外部知识）**作为上下文
- 对话历史持久化存储于 IndexedDB，下次打开可继续
- 用户可在发送消息前**勾选投喂的条目**（文字库 + 素材库均可勾选）
- 聊天界面风格：消息气泡（用户右、AI 左），支持 Markdown 渲染
- AI 只讨论剧情、给建议、帮忙梳理思路，**不生成图片**
- 支持**引用**：用户可将某条文字/素材以卡片形式插入对话，AI 看到被引用内容

### 3.5 AI 任务区（AI Tasks）—— 任务模式

**用途**：给 AI 下指令，让它像「OpenClaw 操控电脑」一样直接读写文字库。

#### 3.5.1 任务类型

| 操作 | 示例指令 | AI 行为 |
|---|---|---|
| **创建** | 「把刚才的讨论整理成角色语录」 | AI 新建文字条目，写入内容 |
| **修改** | 「把第三章大纲改成双线叙事结构」 | AI 生成新版本，展示 diff |
| **梳理** | 「把所有角色设定按关系图整理成表格」 | AI 遍历文字库，输出结构化结果 |
| **拆分** | 「把长章节按场景拆成独立条目」 | AI 自动切分，建议新条目标题 |
| **合并** | 「把零散的灵感碎片合并成世界观设定」 | AI 合并多条为一个条目 |
| **导出** | 「帮我把大纲导出成 Markdown」 | AI 输出结构化文档，用户复制 |

#### 3.5.2 任务执行流程

```
用户输入任务指令
    ↓
前端发送到 /api/ai/task（携带文字库+素材库上下文）
    ↓
AI 返回操作计划列表 [{ type, title/id, content, diff }]
    ↓
前端展示 diff 预览（新增/修改/删除高亮标注）
    ↓
用户逐条确认 ✓ 或拒绝 ✗
    ↓
前端执行确认的操作 → 写入 IndexedDB
    ↓
用户看到「完成，已更新 X 条」
```

所有修改需用户逐条预览确认后生效——**AI 不能自动写入，必须用户点头**。

#### 3.5.3 聊天区与任务区的关系

聊天区和任务区共享同一个 AI 面板（同一个 Tab），上部是聊天区域，下部是任务输入栏：

```
┌─────────────────────────────┐
│  AI 讨论区                   │
├─────────────────────────────┤
│  [聊天消息列表...]            │
│  ┌──────────────────────┐   │
│  │ 用户: 大纲结构怎么样   │   │
│  ├──────────────────────┤   │
│  │ AI: 建议三幕结构...   │   │
│  └──────────────────────┘   │
├─────────────────────────────┤
│  讨论输入: [___________] 📤  │ ← 聊天模式
├─────────────────────────────┤
│  任务输入: [___________] 🚀  │ ← 任务模式
├─────────────────────────────┤
│  ☑ 角色A设定  ☑ 写作理论   │ ← 上下文勾选
└─────────────────────────────┘
```

#### 3.5.4 AI 调用链路

前端 → Python Server (`/api/ai/chat` 或 `/api/ai/task`) → OpenClaw API → DeepSeek → 降级为提示用户配置 API

---

## 4. 数据存储

使用 **IndexedDB**：

```
Database: StoryForgeDB
├── ObjectStore: texts        // 文字条目 + 素材条目
│   {
│     id: string (UUID),
│     type: "work" | "material",
│     title: string,
│     content: string (Markdown),
│     tags: string[],
│     createdAt: number (timestamp),
│     updatedAt: number (timestamp)
│   }
├── ObjectStore: images       // 图片条目
│   {
│     id: string (UUID),
│     filename: string,
│     data: string (Base64),
│     tags: string[],
│     note: string,
│     createdAt: number
│   }
└── ObjectStore: chatHistory  // AI 对话记录
    {
      id: string (UUID),
      role: "user" | "assistant" | "system",
      content: string (Markdown),
      timestamp: number,
      contextEntryIds: string[],   // 投喂的条目 ID 快照
      taskId: string | null,       // 关联的任务 ID
      taskActions: object[] | null // 任务操作结果
    }
```

---

## 5. Python 后端 API

```
Base URL: http://localhost:8080

POST /api/ai/chat        ← 聊天模式
POST /api/ai/task        ← 任务模式
GET  /api/health
```

### 5.1 聊天接口

```
POST /api/ai/chat
  Body: {
    "messages": [
      { "role": "user|assistant", "content": "..." }
    ],
    "context": {
      "works": [{ "id": "...", "title": "...", "content": "..." }],
      "materials": [{ "id": "...", "title": "...", "content": "..." }]
    }
  }
  Response: { "reply": "AI 回复内容 (Markdown)" }
```

### 5.2 任务接口

```
POST /api/ai/task
  Body: {
    "instruction": "用户任务描述",
    "conversationHistory": [{ "role": "...", "content": "..." }],
    "works": [{ "id": "...", "title": "...", "content": "..." }],
    "materials": [{ "id": "...", "title": "...", "content": "..." }],
    "targetEntryIds": ["id1", "id2"]   // 可选，指定要修改的条目
  }
  Response: {
    "reply": "AI 的说明文字",
    "actions": [
      { "type": "create", "title": "...", "content": "...", "tags": [...] },
      { "type": "update", "id": "xxx", "title": "...", "content": "...", "diff": "变更说明" },
      { "type": "delete", "id": "xxx" }
    ]
  }
```

### 5.3 健康检查

```
GET /api/health
  Response: { "status": "ok" }
```

### 5.4 AI 调用链路

1. 尝试 OpenClaw 本地 API（`http://127.0.0.1:19999/...`）
2. 失败 → 尝试 DeepSeek API（前端传 Key 或环境变量 `DEEPSEEK_API_KEY`）
3. 都不可用 → 返回 `{ "error": "请配置 API" }`

---

## 6. 前端路由（SPA）

```
#/texts       → 文字库主页（type=work）
#/texts/new   → 新建文字
#/texts/:id   → 查看/编辑文字
#/materials   → 素材库主页（type=material）
#/images      → 图片库主页
#/chat        → AI 讨论区（聊天+任务双模式）
#/settings    → 设置（API Key、导出/导入数据、清空数据）
```

底部 Tab 导航栏固定切换五个模块：**文字** | **素材** | **图片** | **AI** | **设置**

---

## 7. UI 设计要点

- **配色**：黑白为主，极简风格
  - 背景：白色 `#FFFFFF` / 浅灰 `#F5F5F5`
  - 文字：黑色 `#1A1A1A` / 深灰 `#666666`
  - 卡片：白色 + 细灰边框 `#E0E0E0`
  - 选中/激活：黑色背景 `#1A1A1A` + 白字
  - 用户气泡：浅灰底 `#F0F0F0`
  - AI 气泡：白底 + 左边框 `#333333 3px solid`
  - diff 新增行：浅绿底 `#E8F5E9`
  - diff 删除行：浅红底 `#FFEBEE`
  - **无彩色装饰**，全靠灰阶层次和留白区分
- **移动优先**：触摸友好，按钮 ≥ 44px，列表项 ≥ 48px 高
- **搜索栏**：顶部固定，全局可用
- **标签输入**：输入框 + 已选标签 pill 展示，回车添加
- **图片预览层**：点击缩略图 → 全屏遮罩层，左右滑动切换，单击空白处关闭
- **AI 讨论区**：聊天气泡界面，任务操作用 diff 卡片展示，逐条确认按钮

---

## 8. 开发要求

1. 代码放一个目录，不要散落
2. 前端尽量单文件（`index.html`），功能多再拆 JS 模块
3. Python 依赖最小化：优先用标准库，AI 调用用 `requests` 或 `urllib`
4. 先跑通 PC 端，完全 OK 后再考虑 WebView 打包 APK
5. 启动方式：`python server.py`，浏览器打开 `http://localhost:8080`
6. **配色严格执行黑白灰**，不要用彩色
7. 所有 AI 写操作必须用户确认——不可静默写入 IndexedDB
