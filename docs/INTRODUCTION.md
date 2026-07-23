# 项目介绍 / Introduction

## 中文

Dadai 的出发点是给孩子一个干净、克制、受家长规则约束的 AI 对话入口。

第一版只解决一个核心问题：

> 给孩子一个无广告、无推荐、受家长规则约束的 AI 对话入口。

### 功能

- 孩子端聊天页面：输入、对话、新建对话。
- 家长规则配置：密码保护、年龄、每日使用时长、是否保留记录、作文/数学/代码等规则。
- 策略引擎：识别孩子真实意图，选择合适 prompt 和限制策略。
- 输出检查：防止模型直接输出完整作文、直接数学答案等。
- 多语言：前端按浏览器语言显示中文或英文，后端按语言选择 prompt 和策略 guidance。
- 模型兼容：统一使用 OpenAI-compatible Chat Completions API，优先照顾公共 API 和第三方模型服务，也兼容本地模型。
- 部署轻量：普通用户不需要购买 GPU 或部署本地模型；只要有兼容 API key 就能使用。
- 本地模型可选：新电脑如果能跑小模型，可以接 Ollama、LM Studio、llama.cpp server、vLLM 等本地后端。
- 能力预留：图片生成、语音生成、语音识别等能力在配置中预留，但默认关闭。
- 本地数据：默认只监听 `127.0.0.1`，SQLite 本地保存数据。

### 法律和安全

Dadai 是实验性质项目，不是法律、医疗、心理或正式教育建议工具。儿童使用时仍需要家长或监护人配置、监督和定期检查。详细说明见 [法律和安全说明](LEGAL.md)。

### 不做什么

第一版刻意不做：

- 账号注册
- 多租户
- 手机 App
- 云同步
- 知识库
- 长期记忆
- 语音助手
- 积分商城
- 复杂数据分析

Dadai 表面是聊天页面，核心资产是儿童 AI 使用策略库。

## English

Dadai is designed as a clean, restrained AI chat entry point for children, governed by parent-defined rules.

The first version focuses on one core goal:

> Give children an AI chat entry point with no ads, no recommendation feeds, and parent-controlled rules.

### Features

- Child chat page: input, conversation area, and new chat.
- Parent rules: password protection, age, daily time limit, chat history retention, writing/math/code rules, and more.
- Policy engine: detects the child's real intent, selects the right prompt, and applies the right constraints.
- Output guard: reduces the chance of full essay generation, direct math answers, and similar risky outputs.
- Multilingual UI and prompts: the frontend follows browser language, and the backend selects prompts and policy guidance by language.
- Model compatibility: all model calls use the OpenAI-compatible Chat Completions API, prioritizing public or third-party model services while still supporting local models.
- Lightweight deployment: users do not need to buy a GPU or deploy a local model; any compatible API key can work.
- Optional local models: newer computers that can run small models can connect through Ollama, LM Studio, llama.cpp server, vLLM, or similar local backends.
- Future capability hooks: image generation, speech generation, and speech recognition are reserved in configuration but disabled by default.
- Local data: by default the app listens only on `127.0.0.1`, and SQLite stores data locally.

### Legal and Safety

Dadai is an experimental project. It is not legal, medical, psychological, or formal educational advice. Children still need configuration, supervision, and regular review by parents or guardians. See [Legal and Safety Notice](LEGAL.md).

### Non-goals

The first version intentionally does not include:

- Account registration
- Multi-tenancy
- Mobile apps
- Cloud sync
- Knowledge bases
- Long-term memory
- Voice assistants
- Reward stores
- Complex analytics

Dadai looks like a chat page, but its core asset is a reusable child-oriented AI usage policy library.
