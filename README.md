# campus-rag-agent

校园知识库问答系统，当前为 **Python 版**，包含：

- `Flask` 多页面演示应用
- `FastAPI` Agent API
- `SQLAlchemy` 持久化层
- 默认 `SQLite` 落盘，可切换到 `MySQL`

项目适合做课程演示、RAG 入门练习和后续企业化扩展。

## 核心能力

### 页面端（Flask）
- 知识库列表与搜索
- 创建知识库
- 上传文档到知识库
- 多知识库切换聊天
- 回答先给结论，再展示引用片段
- 支持 `txt / md / docx`

### API 端（FastAPI）
- `GET /api/agent/health`
- `POST /api/agent/chat`
- `POST /api/agent/chat/session`
- `POST /api/agent/ingest`
- `POST /api/agent/upload`
- `POST /api/agent/ask`
- `POST /api/agent/ask/session`
- `GET /api/agent/session/{sessionId}`
- `POST /api/agent/session/clear?sessionId=...`

### 工程特性
- 统一错误 JSON
- 简单限流
- 会话上下文
- 本地持久化
- 可切换 MySQL
- 样例数据与 SQL 初始化文件

## 当前技术栈

- Python 3.10+
- Flask
- FastAPI
- OpenAI Python SDK
- SQLAlchemy
- PyMySQL
- python-docx

## 项目结构

```text
campus-rag-agent/
├─ app.py                    # Flask 页面入口
├─ agent_api/
│  ├─ __init__.py
│  └─ main.py               # FastAPI 接口入口
├─ persistence.py           # 持久化层（SQLite/MySQL）
├─ data/
│  └─ app.db                # 默认 SQLite 数据库（本地生成）
├─ sample_data/
│  └─ demo_kbs.json         # 演示知识库源数据
├─ sql/
│  └─ campus_rag.sql        # MySQL 初始化/导出 SQL
├─ seed_demo_data.py        # 一键灌入演示数据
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

## 快速开始

### 1. 安装依赖

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 2. 启动页面版（Flask）

```powershell
python app.py
```

浏览器访问：

- `http://127.0.0.1:8000/`

### 3. 启动接口版（FastAPI）

```powershell
uvicorn agent_api.main:app --host 127.0.0.1 --port 8001 --reload
```

Swagger 地址：

- `http://127.0.0.1:8001/docs`

> 如果你运行配置里写的是 `--host 0.0.0.0`，那只是监听地址；浏览器访问仍然请使用 `127.0.0.1` 或 `localhost`。

## API 示例

### 健康检查

`GET /api/agent/health`

返回示例：

```json
{
  "status": "ok",
  "documents": 6,
  "chunks": 12,
  "kbMode": "in-memory",
  "llmBaseUrl": "https://api.deepseek.com/v1",
  "llmModel": "deepseek-chat",
  "timeoutSeconds": 120,
  "time": "2026-04-28T08:00:00Z"
}
```

### 导入文本知识

`POST /api/agent/ingest`

```json
{
  "docId": "campus-guide-001",
  "content": "图书馆开放时间是周一到周日 8:00-22:00。教务处电话是 010-12345678。"
}
```

### RAG 问答

`POST /api/agent/ask/session`

```json
{
  "sessionId": "demo-001",
  "question": "图书馆几点关门？"
}
```

### 上传文件

`POST /api/agent/upload`

表单字段：

- `file`：必填，支持 `txt / md / docx`
- `docId`：可选

## 错误返回格式

统一错误 JSON：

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

## 配置项

通过环境变量配置：

- `OPENAI_API_KEY`
- `OPENAI_BASE_URL`
- `OPENAI_MODEL`
- `LLM_OPENAI_TIMEOUT_SECONDS`
- `AGENT_RATE_LIMIT_MAX_REQUESTS_PER_MINUTE`
- `AGENT_UPLOAD_MAX_BYTES`
- `KB_MODE`
- `DATABASE_URL`

### 默认数据库

如果不配置 `DATABASE_URL`，默认使用本地 SQLite：

- `data/app.db`

### 切换 MySQL

```text
DATABASE_URL=mysql+pymysql://用户名:密码@127.0.0.1:3306/campus_rag?charset=utf8mb4
```

> 首次启动会自动建表：`knowledge_bases`、`documents`、`chat_messages`、`rag_chunks`、`rag_sessions`

## 数据初始化

### 方式 1：运行演示数据脚本

```powershell
python seed_demo_data.py
```

作用：

- 默认写入 `data/app.db`
- 如果已配置 `DATABASE_URL`，则写入对应数据库
- 会清空现有知识库/文档/会话，再重新导入演示数据

内置的演示知识库包括：

- 图书馆小知识
- 教务处办事指南
- 宿舍与后勤
- 奖助学金政策
- 实验室安全规范
- 校园生活服务

### 方式 2：直接导入 SQL

项目内提供：

- `sql/campus_rag.sql`

导入方法：

- **Navicat**：右键库 `campus_rag` -> 运行 SQL 文件 -> 选择 `sql/campus_rag.sql`
- **命令行**：

```powershell
mysql -uroot -p campus_rag < sql/campus_rag.sql
```

> 注意：该 SQL 会 `DROP TABLE IF EXISTS` 后重建并写入示例数据，请在测试库或空库中使用。

## 当前实现说明

### 已完成
- 页面端知识库与聊天演示
- API 端问答、上传、会话、健康检查
- `docx` 文本提取
- SQLite / MySQL 持久化切换
- 样例数据导入脚本
- MySQL SQL 导出文件

### 当前仍是教学版/演示版的部分
- 检索仍以关键词重叠 + 中文 bigram 增强为主
- 尚未接入真实 embedding 向量库
- 尚未做权限体系、多租户、后台管理、评测系统

## 常见问题

- `python 不是内部或外部命令`：Python 未安装或未加入 PATH
- PowerShell 禁止执行脚本：

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

- `No module named uvicorn` / `No module named fastapi`：当前解释器未安装依赖，重新执行 `pip install -r requirements.txt`
- 页面重启后数据丢失：检查是否用了默认 SQLite，或者是否删除了 `data/app.db`
- 端口占用：修改 `app.py` 或 `uvicorn` 启动端口

## 仓库建议

建议提交：

- 代码文件
- `sample_data/demo_kbs.json`
- `seed_demo_data.py`
- `sql/campus_rag.sql`

默认不建议提交：

- `data/app.db`（除非你明确要把演示成品数据库一起带走）
- `.idea/workspace.xml`
