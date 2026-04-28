# 智能问答助手（纯 Python 版）

本项目当前包含两部分：

- `Flask` 多页面演示应用（可视化知识库与聊天页面）
- `FastAPI` Agent API（对齐 Java 版接口命名：`/api/agent/*`）
- `SQLite` 本地持久化（知识库/文档/会话会落盘，重启后保留）

## 项目结构

```text
campus-rag-agent/
├─ app.py
├─ agent_api/
│  ├─ __init__.py
│  └─ main.py
├─ data/
│  └─ app.db
├─ sample_data/
│  └─ demo_kbs.json
├─ seed_demo_data.py
├─ requirements.txt
├─ templates/
│  ├─ base.html
│  ├─ index.html
│  ├─ kb_list.html
│  ├─ kb_docs.html
│  └─ chat.html
└─ static/
   └─ style.css
```

## 一、先安装 Python（如果你还没装）

1. 下载安装 Python 3.10+（推荐 3.11/3.12）
2. 安装时勾选 `Add python.exe to PATH`
3. 打开新 PowerShell，执行：

```powershell
python --version
```

如果能看到版本号，说明安装成功。

## 二、编译/运行（Windows PowerShell）

进入项目目录后执行：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python app.py
```

启动后访问：

- `http://127.0.0.1:8000/`

## 三、运行 Agent API（FastAPI）

如果你要按“Python-Agent-初学路线”验证 API 闭环，运行：

```powershell
.\.venv\Scripts\Activate.ps1
uvicorn agent_api.main:app --host 0.0.0.0 --port 8001 --reload
```

> 说明：`0.0.0.0` 是服务监听地址（启动参数），浏览器访问请使用 `127.0.0.1` 或 `localhost`。

接口地址：

- `http://127.0.0.1:8001/docs`（Swagger）
- `GET /api/agent/health`
- `POST /api/agent/chat`
- `POST /api/agent/chat/session`
- `POST /api/agent/ingest`
- `POST /api/agent/upload`（multipart/form-data）
- `POST /api/agent/ask`
- `POST /api/agent/ask/session`
- `GET /api/agent/session/{sessionId}`
- `POST /api/agent/session/clear?sessionId=...`

### 示例请求

`POST /api/agent/ingest`

```json
{
  "docId": "campus-guide-001",
  "content": "图书馆开放时间是周一到周日 8:00-22:00。教务处电话是 010-12345678。"
}
```

`POST /api/agent/ask/session`

```json
{
  "sessionId": "demo-001",
  "question": "图书馆几点关门？"
}
```

`POST /api/agent/upload`（form-data）

- `file`: 文件（txt/md/docx）
- `docId`: 可选

> 说明：当前检索为“关键词重叠打分 + 中文 bigram 增强”的教学版，便于先跑通流程；后续可替换为 embedding + 向量库。

## 四、错误返回与限流

统一错误 JSON 格式：

```json
{
  "code": "VALIDATION_ERROR",
  "message": "question Field required",
  "timestamp": "2026-04-27T07:00:00Z",
  "path": "/api/agent/chat"
}
```

限流超限时：

- HTTP 429
- `code = RATE_LIMIT`

## 五、可配置项（环境变量）

- `AGENT_RATE_LIMIT_MAX_REQUESTS_PER_MINUTE`：每分钟每 IP 限流（默认 60）
- `AGENT_UPLOAD_MAX_BYTES`：上传大小上限（默认 5242880）
- `LLM_OPENAI_TIMEOUT_SECONDS`：LLM 调用超时秒数（默认 120）
- `OPENAI_BASE_URL`：模型网关地址
- `OPENAI_MODEL`：模型名称
- `OPENAI_API_KEY`：模型 key
- `KB_MODE`：知识库模式标识（默认 `in-memory`，当前展示用途）
- `DATABASE_URL`：数据库连接串（默认 SQLite；生产建议 MySQL）

## 六、数据持久化说明

- 默认使用 `SQLite`，数据库文件：`data/app.db`
- `Flask` 页面上传的知识库与聊天记录会持久化
- `FastAPI` 的 chunks 与 session 历史也会持久化
- 删除 `data/app.db` 可重置本地数据
- 项目内已提供 `sample_data/demo_kbs.json`，可用于生成多知识库演示数据

切换 MySQL（企业部署）：

```text
DATABASE_URL=mysql+pymysql://用户名:密码@127.0.0.1:3306/campus_rag?charset=utf8mb4
```

> 首次启动会自动建表（`knowledge_bases`、`documents`、`chat_messages`、`rag_chunks`、`rag_sessions`）。

## 六点五、从 SQL 文件导入（MySQL）

如果你已经导出了数据库（例如 Navicat 导出），可以直接使用项目内的 SQL 文件初始化：

- 文件位置：`sql/campus_rag.sql`

导入方式：

- **Navicat**：右键库 `campus_rag` -> 运行 SQL 文件 -> 选择 `sql/campus_rag.sql` -> 执行
- **命令行（可选）**：

```powershell
mysql -uroot -p campus_rag < sql/campus_rag.sql
```

> 提示：该 SQL 会 `DROP TABLE IF EXISTS` 后重建表并写入示例数据，请在空库或测试库中使用。

## 七、批量导入演示数据

项目已内置多套知识库样例，包括：

- 图书馆小知识
- 教务处办事指南
- 宿舍与后勤
- 奖助学金政策
- 实验室安全规范
- 校园生活服务

一键生成本地演示数据库：

```powershell
python seed_demo_data.py
```

说明：

- 默认写入 `data/app.db`
- 如果配置了 `DATABASE_URL`，则会写入你指定的数据库（例如 MySQL）
- 该脚本会清空现有知识库/文档/会话后重新灌入演示数据

如果你要把演示数据库一起打包到远程仓库，可在确认内容均为样例数据后，一并提交 `data/app.db`。

## 八、常见问题

- 提示 `python 不是内部或外部命令`：Python 未安装或未加入 PATH，重新安装并勾选 PATH。
- PowerShell 禁止执行脚本：先执行

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

然后再激活虚拟环境。

- 端口被占用：修改 `app.py` 末尾的 `port=8000` 为其他端口，例如 `8001`。
