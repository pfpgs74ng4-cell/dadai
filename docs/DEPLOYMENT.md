# 部署说明 / Deployment Guide

## 中文

Dadai 默认只监听 `127.0.0.1`，适合先做个人或家庭实验。不要在没有认证和 HTTPS 的情况下直接暴露到公网。

### 推荐方式：Docker

适合 Linux、macOS、Windows Docker Desktop。

```bash
cp .env.example .env
docker compose up --build
```

打开：

```text
http://127.0.0.1:8787
```

### 模型 API

Dadai 不要求本地部署模型。普通用户可以直接使用公共或第三方模型 API，只要它兼容 OpenAI-style `/chat/completions`。

如果新电脑本地已经能跑小模型，也可以直接使用本地模型服务。常见选择包括 Ollama、LM Studio、llama.cpp server 和 vLLM。

`.env` 示例：

```text
DADAI_MODEL_PROVIDER=public_api
DADAI_MODEL_BASE_URL=https://your-api.example.com/v1
DADAI_MODEL=your-model
DADAI_API_KEY=your-api-key
```

### Linux 直接运行

```bash
cd dadai
python -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8787
```

### Windows 部署

Windows 下部署是方便的，推荐三种方式。

#### 方式一：Windows 启动脚本

这是最直接的方式。

1. 安装 Python 3.12 或更新版本，并确保 `python` 在 PATH 中。
2. 在 Dadai 目录运行：

```powershell
.\scripts\start_windows.ps1
```

如果 PowerShell 执行策略阻止脚本，可以改用：

```cmd
scripts\start_windows.bat
```

脚本会自动创建 `.env`、创建 `.venv`、安装依赖并启动服务。

启动前请编辑 `.env`，填入模型 API：

```text
DADAI_MODEL_PROVIDER=public_api
DADAI_MODEL_BASE_URL=https://your-api.example.com/v1
DADAI_MODEL=your-model
DADAI_API_KEY=your-api-key
```

打开：

```text
http://127.0.0.1:8787
```

#### 方式二：Docker Desktop

这是最省心的方式。

1. 安装 Docker Desktop for Windows。
2. 在 Dadai 目录复制配置：

```powershell
copy .env.example .env
```

3. 在 `.env` 里填入模型 API：

```text
DADAI_MODEL_PROVIDER=public_api
DADAI_MODEL_BASE_URL=https://your-api.example.com/v1
DADAI_MODEL=your-model
DADAI_API_KEY=your-api-key
```

4. 启动：

```powershell
docker compose up --build
```

5. 打开：

```text
http://127.0.0.1:8787
```

#### 方式三：Windows 原生 Python

适合不想装 Docker 的情况。

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
$env:DADAI_MODEL_PROVIDER="public_api"
$env:DADAI_MODEL_BASE_URL="https://your-api.example.com/v1"
$env:DADAI_MODEL="your-model"
$env:DADAI_API_KEY="your-api-key"
.venv\Scripts\uvicorn app.main:app --host 127.0.0.1 --port 8787
```

打开：

```text
http://127.0.0.1:8787
```

### 可选：本地模型

本地模型服务只要兼容 OpenAI-style `/chat/completions` 即可。

常见配置：

```text
Ollama:            DADAI_MODEL_BASE_URL=http://localhost:11434/v1
LM Studio:         DADAI_MODEL_BASE_URL=http://localhost:1234/v1
llama.cpp server:  DADAI_MODEL_BASE_URL=http://localhost:8080/v1
vLLM:              DADAI_MODEL_BASE_URL=http://localhost:8000/v1
```

#### Ollama

如果用户有本地硬件，也可以使用 Ollama：

```bash
ollama serve
ollama pull devstral
```

本机直接运行：

```text
DADAI_MODEL_PROVIDER=ollama_local
DADAI_MODEL_BASE_URL=http://localhost:11434/v1
DADAI_MODEL=devstral:latest
```

Docker 运行：

```text
DADAI_MODEL_PROVIDER=ollama_local
DADAI_MODEL_BASE_URL=http://host.docker.internal:11434/v1
DADAI_MODEL=devstral:latest
```

#### LM Studio

在 LM Studio 里启动 Local Server 后：

```text
DADAI_MODEL_PROVIDER=lm_studio
DADAI_MODEL_BASE_URL=http://localhost:1234/v1
DADAI_MODEL=local-model
```

### 局域网访问

如果要让家庭局域网设备访问，可以把 `.env` 改成：

```text
DADAI_HOST=0.0.0.0
```

然后用服务器局域网 IP 访问：

```text
http://服务器局域网IP:8787
```

局域网访问前建议至少确认：

- 家庭路由器没有把端口暴露到公网。
- 电脑防火墙只允许可信网络访问。
- 家长规则和对话记录设置已经检查过。

### 公网部署

第一版不建议直接公网部署。若必须公网部署，应至少增加：

- 登录认证
- HTTPS
- 访问日志和错误日志
- 数据删除机制
- 对话记录加密或脱敏
- 反向代理和限流
- 更严格的内容安全策略

## English

Dadai listens only on `127.0.0.1` by default, which is suitable for personal or family experiments. Do not expose it directly to the public internet without authentication and HTTPS.

### Recommended: Docker

Works on Linux, macOS, and Windows Docker Desktop.

```bash
cp .env.example .env
docker compose up --build
```

Open:

```text
http://127.0.0.1:8787
```

### Model API

Dadai does not require a locally deployed model. Most users can use a public or third-party model API as long as it is compatible with OpenAI-style `/chat/completions`.

If a newer computer can already run a small local model, Dadai can use a local model server directly. Common options include Ollama, LM Studio, llama.cpp server, and vLLM.

Example `.env`:

```text
DADAI_MODEL_PROVIDER=public_api
DADAI_MODEL_BASE_URL=https://your-api.example.com/v1
DADAI_MODEL=your-model
DADAI_API_KEY=your-api-key
```

### Native Linux Run

```bash
cd dadai
python -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8787
```

### Windows Deployment

Windows deployment is straightforward. Three options are recommended.

#### Option 1: Windows Start Script

This is the most direct path.

1. Install Python 3.12 or newer, and make sure `python` is available in PATH.
2. Run this in the Dadai directory:

```powershell
.\scripts\start_windows.ps1
```

If PowerShell execution policy blocks the script, use:

```cmd
scripts\start_windows.bat
```

The script creates `.env`, creates `.venv`, installs dependencies, and starts the service.

Before chatting, edit `.env` and fill in the model API:

```text
DADAI_MODEL_PROVIDER=public_api
DADAI_MODEL_BASE_URL=https://your-api.example.com/v1
DADAI_MODEL=your-model
DADAI_API_KEY=your-api-key
```

Open:

```text
http://127.0.0.1:8787
```

#### Option 2: Docker Desktop

This is the simplest path.

1. Install Docker Desktop for Windows.
2. Copy the example config in the Dadai directory:

```powershell
copy .env.example .env
```

3. Fill in the model API in `.env`:

```text
DADAI_MODEL_PROVIDER=public_api
DADAI_MODEL_BASE_URL=https://your-api.example.com/v1
DADAI_MODEL=your-model
DADAI_API_KEY=your-api-key
```

4. Start:

```powershell
docker compose up --build
```

5. Open:

```text
http://127.0.0.1:8787
```

#### Option 3: Native Windows Python

Use this if you do not want Docker.

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
$env:DADAI_MODEL_PROVIDER="public_api"
$env:DADAI_MODEL_BASE_URL="https://your-api.example.com/v1"
$env:DADAI_MODEL="your-model"
$env:DADAI_API_KEY="your-api-key"
.venv\Scripts\uvicorn app.main:app --host 127.0.0.1 --port 8787
```

Open:

```text
http://127.0.0.1:8787
```

### Optional: Local Models

Any local model server compatible with OpenAI-style `/chat/completions` can work.

Common settings:

```text
Ollama:            DADAI_MODEL_BASE_URL=http://localhost:11434/v1
LM Studio:         DADAI_MODEL_BASE_URL=http://localhost:1234/v1
llama.cpp server:  DADAI_MODEL_BASE_URL=http://localhost:8080/v1
vLLM:              DADAI_MODEL_BASE_URL=http://localhost:8000/v1
```

#### Ollama

If users have local hardware, they can use Ollama:

```bash
ollama serve
ollama pull devstral
```

Native local run:

```text
DADAI_MODEL_PROVIDER=ollama_local
DADAI_MODEL_BASE_URL=http://localhost:11434/v1
DADAI_MODEL=devstral:latest
```

#### LM Studio

After starting Local Server in LM Studio:

```text
DADAI_MODEL_PROVIDER=lm_studio
DADAI_MODEL_BASE_URL=http://localhost:1234/v1
DADAI_MODEL=local-model
```

Docker run:

```text
DADAI_MODEL_PROVIDER=ollama_local
DADAI_MODEL_BASE_URL=http://host.docker.internal:11434/v1
DADAI_MODEL=devstral:latest
```

### LAN Access

To allow devices on a home LAN to access Dadai, set:

```text
DADAI_HOST=0.0.0.0
```

Then open it through the server's LAN IP:

```text
http://SERVER_LAN_IP:8787
```

Before enabling LAN access, check:

- The router is not exposing the port to the public internet.
- The computer firewall allows only trusted networks.
- Parent rules and chat history settings have been reviewed.

### Public Internet Deployment

The first version is not recommended for direct public deployment. If public deployment is required, add at least:

- Authentication
- HTTPS
- Access and error logs
- Data deletion mechanisms
- Chat history encryption or redaction
- Reverse proxy and rate limiting
- Stricter content safety policy
