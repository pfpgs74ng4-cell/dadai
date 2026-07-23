# 开发文档 / Development Guide

## 中文

### 目录结构

```text
dadai/
├── app/          # FastAPI 后端、策略引擎、模型接口、SQLite
├── web/          # HTML/CSS/JS 前端和语言包
├── config/       # 家长规则、角色、策略、模型配置
├── prompts/      # 中英文 prompt
├── data/         # 本地 SQLite 数据库
├── docs/         # 文档
├── tests/        # 轻量测试
├── Dockerfile
├── docker-compose.yml
└── README.md
```

### 本地运行

```bash
cd dadai
python -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8787
```

### Docker 运行

```bash
cp .env.example .env
docker compose up --build
```

默认访问：

```text
http://127.0.0.1:8787
```

更完整的 Linux、Windows、Docker 和局域网部署说明见 [部署说明](DEPLOYMENT.md)。

Windows 快速启动脚本：

```powershell
.\scripts\start_windows.ps1
```

### 测试

当前测试不强依赖 pytest，可以直接运行断言：

```bash
python - <<'PY'
from tests.test_intent_classifier import *
from tests.test_policy_engine import *

for name, fn in list(globals().items()):
    if name.startswith("test_"):
        fn()
        print(name, "ok")
PY
```

语法检查：

```bash
python -m compileall app
```

### 主要流程

```text
孩子输入
  -> intent_classifier
  -> policy_engine 读取 config/modes.yaml 和 prompts/
  -> model_client 调用 OpenAI-compatible API
  -> output_guard
  -> 返回前端
```

### 新增角色

1. 在 `prompts/` 新增 prompt，例如 `english_coach.md` 和 `english_coach.en.md`。
2. 在 `config/modes.yaml` 的 `modes` 里增加角色。
3. 在 `intents` 中绑定已有 intent，或扩展 `app/intent_classifier.py`。
4. 在 `intent_policies` 中增加对应 guidance。

前端暂时不显示角色选择，角色用于后端自动判断和 prompt 选择。

### 新增图片或语音能力

当前版本只启用文本聊天。图片生成、语音生成、语音识别等能力先登记在 `config/capabilities.yaml`，默认关闭。

未来扩展建议：

1. 在 `config/capabilities.yaml` 启用能力。
2. 新增独立 provider 配置，不复用聊天模型配置。
3. 新增独立 API，例如 `/api/images/generate` 或 `/api/speech/generate`。
4. 在策略层增加儿童安全规则和家长开关。
5. 前端再暴露对应入口。

不要把图片或语音请求塞进 `/api/chat`。

## English

### Directory Structure

```text
dadai/
├── app/          # FastAPI backend, policy engine, model client, SQLite
├── web/          # HTML/CSS/JS frontend and i18n strings
├── config/       # parent rules, modes, policies, model config
├── prompts/      # Chinese and English prompts
├── data/         # local SQLite database
├── docs/         # documentation
├── tests/        # lightweight tests
├── Dockerfile
├── docker-compose.yml
└── README.md
```

### Local Run

```bash
cd dadai
python -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8787
```

### Docker Run

```bash
cp .env.example .env
docker compose up --build
```

Default URL:

```text
http://127.0.0.1:8787
```

For fuller Linux, Windows, Docker, and LAN instructions, see [Deployment Guide](DEPLOYMENT.md).

Windows quick start script:

```powershell
.\scripts\start_windows.ps1
```

### Tests

The current tests do not require pytest. You can run the assertions directly:

```bash
python - <<'PY'
from tests.test_intent_classifier import *
from tests.test_policy_engine import *

for name, fn in list(globals().items()):
    if name.startswith("test_"):
        fn()
        print(name, "ok")
PY
```

Syntax check:

```bash
python -m compileall app
```

### Main Flow

```text
child input
  -> intent_classifier
  -> policy_engine reads config/modes.yaml and prompts/
  -> model_client calls an OpenAI-compatible API
  -> output_guard
  -> response to frontend
```

### Adding a New Mode

1. Add prompts under `prompts/`, for example `english_coach.md` and `english_coach.en.md`.
2. Add a mode in `config/modes.yaml`.
3. Bind existing intents, or extend `app/intent_classifier.py`.
4. Add guidance under `intent_policies`.

The frontend currently does not show mode selection. Modes are used by the backend for automatic intent-based prompt selection.

### Adding Image or Voice Capabilities

The current version only enables text chat. Image generation, speech generation, speech recognition, and similar capabilities are registered in `config/capabilities.yaml` and disabled by default.

Recommended future path:

1. Enable the capability in `config/capabilities.yaml`.
2. Add a separate provider config instead of reusing chat model settings.
3. Add a separate API, such as `/api/images/generate` or `/api/speech/generate`.
4. Add child-safety rules and parent controls in the policy layer.
5. Expose the entry point in the frontend.

Do not overload `/api/chat` with image or voice requests.
