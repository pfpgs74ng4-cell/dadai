# Dadai

> AI that learns with children, not for them.

An open-source AI learning companion designed to help children think, create, and solve problems — while protecting the learning process instead of replacing it.

## Core Principles

- Guide, don't answer.
- Encourage, don't replace.
- Create, don't consume.
- Think together, grow together.

## English

Dadai is an AI chat entry point for children: no ads, no recommendation feeds, and constrained by parent-defined rules.

By default, it listens only on `127.0.0.1`, which is suitable for local experiments or SSH tunnels. Model calls use the OpenAI-compatible Chat Completions API. The default path is public or third-party model APIs; if local hardware is available, Dadai can also connect to Ollama, vLLM, or llama.cpp server.

If a newer computer can already run a small local model, Dadai can use it directly. Supported local OpenAI-compatible backends include Ollama, LM Studio, llama.cpp server, and vLLM.

### Documentation

- [Introduction](docs/INTRODUCTION.md)
- [Development Guide](docs/DEVELOPMENT.md)
- [Configuration Guide](docs/CONFIGURATION.md)
- [Deployment Guide](docs/DEPLOYMENT.md)
- [Legal and Safety Notice](docs/LEGAL.md)

### Quick Start

```bash
cd dadai
cp .env.example .env
docker compose up --build
```

Before starting, fill in a usable model API in `.env`:

```text
DADAI_MODEL_BASE_URL=https://your-api.example.com/v1
DADAI_MODEL=your-model
DADAI_API_KEY=your-api-key
```

Open:

```text
http://127.0.0.1:8787
```

Windows users can also run:

```powershell
.\scripts\start_windows.ps1
```

### License

MIT. See [LICENSE](LICENSE).

## 中文

Dadai 是一个给儿童使用的 AI 对话入口：无广告、无推荐、受家长规则约束。

默认只监听 `127.0.0.1`，适合先在本机或 SSH 隧道里实验。模型调用统一使用 OpenAI-compatible Chat Completions API，默认面向公共或第三方模型 API；如果有本地硬件，也可以接 Ollama、vLLM 或 llama.cpp server。

如果新电脑已经能运行小模型，也可以直接用本地模型服务。Dadai 支持 Ollama、LM Studio、llama.cpp server、vLLM 等 OpenAI-compatible 本地后端。

### 文档

- [项目介绍](docs/INTRODUCTION.md)
- [开发文档](docs/DEVELOPMENT.md)
- [配置文档](docs/CONFIGURATION.md)
- [部署说明](docs/DEPLOYMENT.md)
- [法律和安全说明](docs/LEGAL.md)

### 快速启动

```bash
cd dadai
cp .env.example .env
docker compose up --build
```

启动前先在 `.env` 里填入可用的模型 API：

```text
DADAI_MODEL_BASE_URL=https://your-api.example.com/v1
DADAI_MODEL=your-model
DADAI_API_KEY=your-api-key
```

打开：

```text
http://127.0.0.1:8787
```

Windows 用户也可以直接运行：

```powershell
.\scripts\start_windows.ps1
```

### License

MIT. See [LICENSE](LICENSE).
