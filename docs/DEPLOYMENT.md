# 部署说明 / Deployment Guide

## 中文

这份文档只做一件事：帮你快速选一个启动方式并跑起来。

### 先选一种启动方式

1. Docker（推荐，跨平台统一）
2. Windows 脚本（不想装 Docker）
3. Linux 本地 Python（开发/调试）

### 0. 先准备模型配置（所有方式都需要）

```bash
cp .env.example .env
```

编辑 `.env`。最少修改 `DADAI_API_KEY`；其余两项是可选覆盖：

```text
DADAI_API_KEY=your-api-key
# DADAI_MODEL_BASE_URL=https://your-api.example.com/v1
# DADAI_MODEL=your-model
```

### 1) Docker（推荐）

```bash
docker compose up --build
```

默认是局域网可访问（`DADAI_HOST=0.0.0.0`）：

```text
本机: http://127.0.0.1:8787
局域网: http://<你的局域网IP>:8787
```

如果你只想本机访问，把 `.env` 改成：

```text
DADAI_HOST=127.0.0.1
```

#### Windows 开机自动启动（Docker Desktop + Dadai）

本项目提供了 `scripts/autostart_dadai.ps1`，会在开机后等待 Docker 引擎就绪，再执行：

```text
docker compose up -d
```

日志写入：

```text
data/autostart.log
```

可通过当前用户启动项启用自动启动（只需执行一次）：

```powershell
$runKey = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run'
$dockerExe = Join-Path $Env:ProgramFiles 'Docker\Docker\Docker Desktop.exe'
$script = 'd:\1-GitRepos\dadai\scripts\autostart_dadai.ps1'
New-ItemProperty -Path $runKey -Name 'Docker Desktop' -PropertyType String -Value ('"' + $dockerExe + '" --autostart') -Force
New-ItemProperty -Path $runKey -Name 'DadaiAutoStart' -PropertyType String -Value ('powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "' + $script + '"') -Force
```

如果需要关闭自动启动，删除这两个启动项即可。

### 2) Windows 脚本（不使用 Docker）

```powershell
.\scripts\start_windows.ps1
```

如果 PowerShell 执行策略限制：

```cmd
scripts\start_windows.bat
```

### 3) Linux 本地 Python（不使用 Docker）

```bash
./scripts/start_linux.sh
```

### 可选：本地模型服务

如果你有本地硬件，可改为本地 OpenAI-compatible 服务：

```text
Ollama:   DADAI_MODEL_BASE_URL=http://localhost:11434/v1
LM Studio:DADAI_MODEL_BASE_URL=http://localhost:1234/v1
llama.cpp:DADAI_MODEL_BASE_URL=http://localhost:8080/v1
vLLM:     DADAI_MODEL_BASE_URL=http://localhost:8000/v1
```

Docker 容器访问宿主机 Ollama 请用：

```text
DADAI_MODEL_BASE_URL=http://host.docker.internal:11434/v1
```

### 登录与访客额度

首次公网部署前，在 `.env` 设置：

```text
DADAI_BOOTSTRAP_ADMIN_USERNAME=admin
DADAI_BOOTSTRAP_ADMIN_PASSWORD=足够长的随机密码
DADAI_BOOTSTRAP_CHILD_USERNAME=Sugar
DADAI_BOOTSTRAP_CHILD_PIN=私密PIN
DADAI_SECURE_COOKIES=true
DADAI_GUEST_CONVERSATION_LIMIT=10
DADAI_GUEST_TOKEN_LIMIT_24H=20000
DADAI_GUEST_GLOBAL_TOKEN_LIMIT_24H=500000
```

首次启动会使用 Argon2id 将账号密码哈希后写入数据库；之后修改这些环境变量不会覆盖已有账号。家长账号进入管理页，可修改规则、查看和永久删除全部聊天记录，但不能聊天。儿童只能访问自己的聊天记录。访客额度采用滚动 24 小时窗口，全站额度用于防止访客清除 Cookie 后反复领取额度。

公网必须使用 HTTPS 并保持 `DADAI_SECURE_COOKIES=true`；只有本地 HTTP 调试时才设置为 `false`。

### 安全提醒

1. 不建议直接暴露公网。
2. 局域网访问前确认路由器未做公网端口映射。
3. 若必须公网部署，至少补齐认证、HTTPS、限流、日志和数据治理。

## English

This guide has one goal: pick one startup path and get Dadai running fast.

### Choose one startup path

1. Docker (recommended, consistent across platforms)
2. Windows script (no Docker)
3. Native Linux Python (dev/debug)

### 0. Prepare model settings first (required for all paths)

```bash
cp .env.example .env
```

Edit `.env`. At minimum, set `DADAI_API_KEY`; the other two are optional overrides:

```text
DADAI_API_KEY=your-api-key
# DADAI_MODEL_BASE_URL=https://your-api.example.com/v1
# DADAI_MODEL=your-model
```

### 1) Docker (recommended)

```bash
docker compose up --build
```

Default is LAN-accessible (`DADAI_HOST=0.0.0.0`):

```text
Local: http://127.0.0.1:8787
LAN:   http://<your-lan-ip>:8787
```

For local-only access, set in `.env`:

```text
DADAI_HOST=127.0.0.1
```

#### Windows auto-start (Docker Desktop + Dadai)

This repo includes `scripts/autostart_dadai.ps1`. On startup it waits for Docker engine readiness, then runs:

```text
docker compose up -d
```

Logs are written to:

```text
data/autostart.log
```

Enable startup entries for current user (run once):

```powershell
$runKey = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run'
$dockerExe = Join-Path $Env:ProgramFiles 'Docker\Docker\Docker Desktop.exe'
$script = 'd:\1-GitRepos\dadai\scripts\autostart_dadai.ps1'
New-ItemProperty -Path $runKey -Name 'Docker Desktop' -PropertyType String -Value ('"' + $dockerExe + '" --autostart') -Force
New-ItemProperty -Path $runKey -Name 'DadaiAutoStart' -PropertyType String -Value ('powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "' + $script + '"') -Force
```

To disable startup, remove these two Run entries.

### 2) Windows script (no Docker)

```powershell
.\scripts\start_windows.ps1
```

If execution policy blocks it:

```cmd
scripts\start_windows.bat
```

### 3) Native Linux Python (no Docker)

```bash
./scripts/start_linux.sh
```

### Optional: local model backends

If you have local hardware, point to an OpenAI-compatible local backend:

```text
Ollama:    DADAI_MODEL_BASE_URL=http://localhost:11434/v1
LM Studio: DADAI_MODEL_BASE_URL=http://localhost:1234/v1
llama.cpp: DADAI_MODEL_BASE_URL=http://localhost:8080/v1
vLLM:      DADAI_MODEL_BASE_URL=http://localhost:8000/v1
```

When Docker needs host Ollama, use:

```text
DADAI_MODEL_BASE_URL=http://host.docker.internal:11434/v1
```

### Login and guest quotas

Before the first public deployment, configure the bootstrap accounts and limits:

```text
DADAI_BOOTSTRAP_ADMIN_USERNAME=admin
DADAI_BOOTSTRAP_ADMIN_PASSWORD=a-long-random-password
DADAI_BOOTSTRAP_CHILD_USERNAME=Sugar
DADAI_BOOTSTRAP_CHILD_PIN=a-private-pin
DADAI_SECURE_COOKIES=true
DADAI_GUEST_CONVERSATION_LIMIT=10
DADAI_GUEST_TOKEN_LIMIT_24H=20000
DADAI_GUEST_GLOBAL_TOKEN_LIMIT_24H=500000
```

The first startup hashes credentials with Argon2id and stores them in the database. Parent accounts manage rules and can inspect or permanently delete all conversations, but cannot chat. Child accounts can only access their own conversations. Guest token limits use a rolling 24-hour window; the global limit also protects against visitors repeatedly clearing cookies.

Public deployments must use HTTPS with `DADAI_SECURE_COOKIES=true`. Set it to `false` only for local HTTP development.

### Security notes

1. Public internet exposure is not recommended.
2. Before LAN use, ensure your router is not exposing this port publicly.
3. If public deployment is required, add auth, HTTPS, rate limits, logs, and data governance controls.

