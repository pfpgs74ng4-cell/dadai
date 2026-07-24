# 配置文档 / Configuration Guide

## 中文

### 家长配置

文件：[config/child.yaml](../config/child.yaml)

```yaml
child_name: Sugar
age: 10
parent_password: dadai
daily_minutes: 120
keep_history: true

rules:
  essay_generation: forbidden
  direct_math_answer: forbidden
  code_generation: guided
  image_generation: allowed
  web_access: forbidden
```

`parent_password` 用来保护家长规则页面的配置接口。给孩子使用前请把默认值改掉。

### 角色和策略配置

文件：[config/modes.yaml](../config/modes.yaml)

`modes` 定义角色：

```yaml
modes:
  writing:
    label:
      zh: 写作陪练
      en: Writing coach
    prompt: writing_coach
    visible: false
    intents:
      - writing_direct_generation
      - writing_coach
```

`intent_policies` 定义限制策略和中英文 guidance：

```yaml
intent_policies:
  writing_direct_generation:
    when_rule:
      essay_generation: forbidden
    guidance:
      zh: 孩子疑似要求代写作文...
      en: The child may be asking for essay ghostwriting...
```

### 策略参数

文件：[config/policies.yaml](../config/policies.yaml)

这里放可复用的教育策略参数：

```yaml
writing:
  max_outline_items: 6

math:
  hint_levels: 3
```

`config/modes.yaml` 的 guidance 可以引用这些变量：

```text
{max_outline_items}
{hint_levels}
```

### 模型配置

文件：[config/model.yaml](../config/model.yaml)

Dadai 统一使用 OpenAI-compatible Chat Completions API。默认配置面向公共或第三方模型 API，不要求用户部署本地模型或购买 GPU。新电脑如果能跑小模型，也可以切换成本地后端。

日常使用建议只改 `.env`，不要先改 `config/model.yaml`。`config/model.yaml` 更适合作为 provider 模板库和高级默认值。

优先级（高 -> 低）：

```text
进程环境变量 > .env > config/model.yaml
```

最小必填（大多数用户）：

```text
DADAI_API_KEY=your-api-key
```

可选覆盖（需要切换服务或模型时再填）：

```text
# DADAI_MODEL_PROVIDER=public_api
# DADAI_MODEL_BASE_URL=https://your-api.example.com/v1
# DADAI_MODEL=your-model
```

```yaml
active_provider: public_api

providers:
  public_api:
    type: openai_compatible
    base_url: https://api.openai.com/v1
    api_key_env: DADAI_API_KEY
    requires_api_key: true
    model: gpt-4.1-mini
```

### 公共或第三方 API

只要服务兼容 `/chat/completions`，就可以这样配置：

```text
DADAI_MODEL_PROVIDER=public_api
DADAI_MODEL_BASE_URL=https://your-api.example.com/v1
DADAI_MODEL=your-model
DADAI_API_KEY=your-api-key
```

不同服务的免费额度、模型名称、隐私政策和速率限制会变化，请以服务商自己的文档为准。

### OpenAI

如果使用 OpenAI：

```text
DADAI_MODEL_PROVIDER=public_api
DADAI_MODEL_BASE_URL=https://api.openai.com/v1
DADAI_MODEL=gpt-4.1-mini
DADAI_API_KEY=your-openai-api-key
```

也可以使用 `openai` provider，并设置：

```text
OPENAI_API_KEY=your-openai-api-key
```

### 本地模型可选

如果电脑能运行小模型，可以使用本地模型服务。Dadai 不关心底层是 Ollama、LM Studio、llama.cpp server 还是 vLLM，只要它暴露 OpenAI-compatible `/v1/chat/completions` 接口即可。

常见本地后端：

```text
Ollama:            http://localhost:11434/v1
LM Studio:         http://localhost:1234/v1
llama.cpp server:  http://localhost:8080/v1
vLLM:              http://localhost:8000/v1
```

### Ollama

Dadai 通过 Ollama 的 OpenAI-compatible `/v1` 接口连接：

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

Ollama 只是可选本地后端，不是 Dadai 的必要依赖。

### LM Studio

在 LM Studio 中启动 Local Server 后，通常可以这样配置：

```text
DADAI_MODEL_PROVIDER=lm_studio
DADAI_MODEL_BASE_URL=http://localhost:1234/v1
DADAI_MODEL=local-model
```

### llama.cpp server

启动 llama.cpp server 并开启 OpenAI-compatible API 后：

```text
DADAI_MODEL_PROVIDER=llama_cpp
DADAI_MODEL_BASE_URL=http://localhost:8080/v1
DADAI_MODEL=local-model
```

### vLLM

本地或服务器上运行 vLLM OpenAI-compatible server 后：

```text
DADAI_MODEL_PROVIDER=local_vllm
DADAI_MODEL_BASE_URL=http://localhost:8000/v1
DADAI_MODEL=your-local-model
```

### 环境变量覆盖

`.env` 可覆盖模型配置：

```text
DADAI_MODEL_PROVIDER=public_api
DADAI_MODEL_BASE_URL=https://your-api.example.com/v1
DADAI_MODEL=your-model
DADAI_API_KEY=your-api-key
```

如果你不写 `DADAI_MODEL_BASE_URL` 或 `DADAI_MODEL`，系统会回落到 `config/model.yaml` 里的 provider 默认值。

部署端口：

```text
DADAI_HOST=127.0.0.1
DADAI_PORT=8787
```

### 能力配置

文件：[config/capabilities.yaml](../config/capabilities.yaml)

当前只启用文本聊天：

```yaml
text_chat:
  enabled: true
```

图片生成、语音生成、语音识别和独立审核都已经预留为 disabled capability：

```yaml
image_generation:
  enabled: false

speech_generation:
  enabled: false

speech_recognition:
  enabled: false
```

这样未来扩展图片或语音时，可以先在配置中启用能力，再添加对应 provider 和 API endpoint，而不需要把聊天接口改得很复杂。

## English

### Parent Configuration

File: [config/child.yaml](../config/child.yaml)

```yaml
child_name: Sugar
age: 10
parent_password: dadai
daily_minutes: 120
keep_history: true

rules:
  essay_generation: forbidden
  direct_math_answer: forbidden
  code_generation: guided
  image_generation: allowed
  web_access: forbidden
```

`parent_password` controls access to the Parent Rules page API. Change the default value before letting a child use the app.

### Mode and Policy Configuration

File: [config/modes.yaml](../config/modes.yaml)

`modes` defines backend modes:

```yaml
modes:
  writing:
    label:
      zh: 写作陪练
      en: Writing coach
    prompt: writing_coach
    visible: false
    intents:
      - writing_direct_generation
      - writing_coach
```

`intent_policies` defines constraints and bilingual guidance:

```yaml
intent_policies:
  writing_direct_generation:
    when_rule:
      essay_generation: forbidden
    guidance:
      zh: 孩子疑似要求代写作文...
      en: The child may be asking for essay ghostwriting...
```

### Policy Parameters

File: [config/policies.yaml](../config/policies.yaml)

Reusable education policy parameters live here:

```yaml
writing:
  max_outline_items: 6

math:
  hint_levels: 3
```

Guidance in `config/modes.yaml` can reference these variables:

```text
{max_outline_items}
{hint_levels}
```

### Model Configuration

File: [config/model.yaml](../config/model.yaml)

Dadai uses the OpenAI-compatible Chat Completions API for all model calls. The default configuration targets public or third-party model APIs, so users do not need a local model or GPU hardware. If a newer computer can run a small local model, it can be used as a local backend.

For normal usage, edit `.env` first and leave `config/model.yaml` unchanged. Treat `config/model.yaml` as a provider template registry plus advanced defaults.

Precedence (high -> low):

```text
process environment variables > .env > config/model.yaml
```

Minimum required (most users):

```text
DADAI_API_KEY=your-api-key
```

Optional overrides (only when switching provider/model):

```text
# DADAI_MODEL_PROVIDER=public_api
# DADAI_MODEL_BASE_URL=https://your-api.example.com/v1
# DADAI_MODEL=your-model
```

```yaml
active_provider: public_api

providers:
  public_api:
    type: openai_compatible
    base_url: https://api.openai.com/v1
    api_key_env: DADAI_API_KEY
    requires_api_key: true
    model: gpt-4.1-mini
```

### Public or Third-party APIs

Any service compatible with `/chat/completions` can be configured like this:

```text
DADAI_MODEL_PROVIDER=public_api
DADAI_MODEL_BASE_URL=https://your-api.example.com/v1
DADAI_MODEL=your-model
DADAI_API_KEY=your-api-key
```

Free tiers, model names, privacy policies, and rate limits vary by provider. Always follow the provider's own documentation.

### OpenAI

For OpenAI:

```text
DADAI_MODEL_PROVIDER=public_api
DADAI_MODEL_BASE_URL=https://api.openai.com/v1
DADAI_MODEL=gpt-4.1-mini
DADAI_API_KEY=your-openai-api-key
```

You can also use the `openai` provider and set:

```text
OPENAI_API_KEY=your-openai-api-key
```

### Optional Local Models

If the computer can run a small model, Dadai can use a local model server. Dadai does not care whether the backend is Ollama, LM Studio, llama.cpp server, or vLLM, as long as it exposes an OpenAI-compatible `/v1/chat/completions` endpoint.

Common local backends:

```text
Ollama:            http://localhost:11434/v1
LM Studio:         http://localhost:1234/v1
llama.cpp server:  http://localhost:8080/v1
vLLM:              http://localhost:8000/v1
```

### Ollama

Dadai connects to Ollama through its OpenAI-compatible `/v1` API:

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

Docker run:

```text
DADAI_MODEL_PROVIDER=ollama_local
DADAI_MODEL_BASE_URL=http://host.docker.internal:11434/v1
DADAI_MODEL=devstral:latest
```

Ollama is optional and not a required dependency.

### LM Studio

After starting Local Server in LM Studio, use:

```text
DADAI_MODEL_PROVIDER=lm_studio
DADAI_MODEL_BASE_URL=http://localhost:1234/v1
DADAI_MODEL=local-model
```

### llama.cpp server

After starting llama.cpp server with an OpenAI-compatible API:

```text
DADAI_MODEL_PROVIDER=llama_cpp
DADAI_MODEL_BASE_URL=http://localhost:8080/v1
DADAI_MODEL=local-model
```

### vLLM

After running a vLLM OpenAI-compatible server locally or on a server:

```text
DADAI_MODEL_PROVIDER=local_vllm
DADAI_MODEL_BASE_URL=http://localhost:8000/v1
DADAI_MODEL=your-local-model
```

### Environment Overrides

`.env` can override model settings:

```text
DADAI_MODEL_PROVIDER=public_api
DADAI_MODEL_BASE_URL=https://your-api.example.com/v1
DADAI_MODEL=your-model
DADAI_API_KEY=your-api-key
```

If `DADAI_MODEL_BASE_URL` or `DADAI_MODEL` is omitted, Dadai falls back to provider defaults in `config/model.yaml`.

Port binding:

```text
DADAI_HOST=127.0.0.1
DADAI_PORT=8787
```

### Capability Configuration

File: [config/capabilities.yaml](../config/capabilities.yaml)

Only text chat is enabled today:

```yaml
text_chat:
  enabled: true
```

Image generation, speech generation, speech recognition, and standalone moderation are reserved as disabled capabilities:

```yaml
image_generation:
  enabled: false

speech_generation:
  enabled: false

speech_recognition:
  enabled: false
```

This keeps the framework ready for image or voice features later. Future work can enable a capability, add its provider, and expose an API endpoint without overloading the chat endpoint.

