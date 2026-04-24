# 校园知识库问答系统（campus-rag-agent）

一个面向 Java 初学者的校园知识库问答系统，基于 `Spring Boot + LangChain4j + RAG`。

## 核心功能

- `chat`：纯模型对话（不走知识库）
- `chat/session`：多轮会话聊天（按 `sessionId` 保留上下文）
- `ingest`：导入文本到知识库并切块
- `upload`：上传 **txt / md** 文件并自动入库（`multipart/form-data`）
- `ask`：基于检索增强（RAG）的问答，返回答案和引用片段
- `ask/session`：带会话上下文的 RAG 问答（历史对话仅用于理解，不作为事实来源）

## 当前进度（已完成）

- 已跑通服务启动与健康检查：`GET /api/agent/health`
- 已跑通对话接口：`POST /api/agent/chat`
- 已跑通知识导入接口：`POST /api/agent/ingest`
- 已跑通 RAG 问答接口：`POST /api/agent/ask`（可返回引用片段）
- 已完成中文检索优化（中文问题命中率提升）
- 已完成知识库抽象：`KnowledgeBase`（支持 `in-memory` / `jdbc` 模式切换）
- 已实现文件上传入库：`POST /api/agent/upload`（txt、md）
- 已实现统一错误 JSON：`ApiErrorResponse`（`code` / `message` / `timestamp` / `path`）
- 已实现基础限流：对 `chat` / `ask` / `ingest` / `upload` 按 IP 每分钟次数限制（可配置）
- 已配置 LLM 调用超时：`llm.openai.timeout-seconds`（默认 120 秒）

## 环境要求

- JDK 17+
- Maven 3.9+
- 可用的 OpenAI 兼容模型 Key（如 DeepSeek）

## 启动方式

### 方式 A：IDEA 直接运行（当前常用）

在 `Run/Debug Configurations -> CampusRagAgentApplication` 中配置：

- `Program arguments`：

```text
--llm.openai.base-url=https://api.deepseek.com/v1 --llm.openai.model=deepseek-chat
```

在 `Environment variables` 中配置（推荐把 key 放这里）：

```text
OPENAI_API_KEY=你的KEY
```

说明：

- 使用该方式时，服务端口默认是 `8083`
- 不建议把 key 放在 Program arguments 里（会写入本地 IDE 配置文件）

## 前端最小页面（已实现）

项目已提供单页前端（无构建步骤），对接后端接口；布局为**侧栏 + 主区标签页**，问答区采用**气泡式展示**与**引用折叠**，更接近常见 Agent 产品形态。

- 页面地址：`http://localhost:8083/`
- 功能：健康检查、多轮聊天、知识导入、**文件上传**、带会话记忆的 RAG 问答、会话记忆查看/清理
- 对接接口：`/api/agent/health`、`/api/agent/chat/session`、`/api/agent/ingest`、`/api/agent/upload`、`/api/agent/ask/session`、`/api/agent/session/{sessionId}`

### 错误返回格式

业务或校验失败时，接口返回 JSON 形如：

```json
{
  "code": "VALIDATION_ERROR",
  "message": "question 不能为空",
  "timestamp": "2026-04-24T00:00:00Z",
  "path": "/api/agent/chat"
}
```

限流时 HTTP 状态码为 `429`，`code` 为 `RATE_LIMIT`。

### 可配置项（`application.yml`）

- `agent.rate-limit.max-requests-per-minute`：每分钟每 IP 对受限接口的最大请求数（默认 60）
- `agent.upload.max-bytes`：上传文件最大字节（默认 5MB）
- `llm.openai.timeout-seconds`：模型 HTTP 超时秒数（默认 120）

## 接口测试（最小闭环）

### 1) 健康检查

`GET /api/agent/health`

用于确认服务已启动、并查看当前生效的 `llmBaseUrl` / `llmModel`。

### 2) 纯聊天

`POST /api/agent/chat`

请求体示例：

```json
{
  "question": "你好，介绍一下你自己"
}
```

### 3) 导入知识

`POST /api/agent/ingest`

```json
{
  "docId": "campus-guide-001",
  "content": "图书馆开放时间是周一到周日 8:00-22:00。"
}
```

### 3.1) 上传文件入库（txt / md）

`POST /api/agent/upload`（`multipart/form-data`）

- 表单字段：`file`（必填）
- 表单字段：`docId`（可选，不传则根据文件名自动生成）

### 4) RAG 问答

`POST /api/agent/ask`

```json
{
  "question": "图书馆几点关门？"
}
```

期望结果：

- 回答中出现知识内容（例如 `22:00`）
- `references` 返回对应文档片段

## 常见问题

- `health` 通但 `chat` 失败：通常是模型配置或账户额度问题。
- 若返回 `Insufficient Balance`：请到模型平台充值或更换有额度的 Key。
- 端口不一致：IDEA 启动默认 `8083`；脚本启动会自动选择可用端口。
- 出现 `Connection refused 127.0.0.1:7890`：本地/IDE 代理配置未关闭或代理服务未启动。

## 下一步计划
P0（必须先做，2-3周）

- [x] 文件上传：**txt / md** 已支持；**pdf / docx** 解析待做（建议 Apache Tika）
- [ ] 真实向量检索：`pgvector` + **embedding**（当前为文本相似度 / JDBC 文本存储）
- [x] 会话管理：多轮上下文、`sessionId`、查看/清空历史（内存；**持久化会话**待做）
- [x] 错误与稳定性：**统一错误 JSON**、**LLM 超时**、**基础限流**；**自动重试/熔断**待做


P1（提升效果，2-4周）
混合检索：向量 + 关键词（BM25）
重排（Rerank）：提升 Top-K 质量
查询改写：用户问题先规范化再检索（提高命中）
答案置信度：低置信时拒答/追问


P2（产品化能力）
权限体系：登录、角色、按用户隔离知识库
知识库管理后台：文档列表、状态、版本、删除/重建索引
可观测性：日志、token消耗、响应时延、命中率面板
评测系统：标准题集 + 自动评分（正确率/引用率/幻觉率）

页面接下来怎么改（前端最小升级）
你现在页面能用，但还不“像产品”。优先加这些：

会话区：左侧会话列表 + 右侧消息流
引用卡片：把 references 做成可展开卡片，不是原始 JSON
知识库管理页：文档上传、文档列表、删除、重建
状态栏：模型、知识库模式、当前命中数、耗时
调试开关：显示“检索片段TopK + 分数”



<!-- 功能拓展
1. **校园地图与导航**：整合校园内建筑、教室、实验室、食堂等位置信息，支持路线规划，方便新生或访客查找。
2. **活动日历与通知**：实时更新学校讲座、社团活动、考试安排等，支持用户按日期或类型筛选。
3. **个性化提醒**：基于用户身份（如学生、教师）推送课程表、作业截止日期、图书馆借阅到期等提醒。
4. **失物招领中心**：用户可发布或查询丢失/拾到的物品详情，提高找回效率。
5. **学术资源推荐**：结合课程内容推荐相关文献、数据库或校友经验分享。
6. **匿名反馈渠道**：允许用户匿名提交对校园设施、课程或管理问题的建议，增强互动性。
7. **多语言支持**：针对国际学生提供英语或其他主要语种界面和问答服务。
 -->

