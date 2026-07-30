const LOCALE = (navigator.language || "zh-CN").toLowerCase().startsWith("zh") ? "zh" : "en";

const MESSAGES = {
  zh: {
    new_chat: "新建对话",
    chat_history: "对话历史",
    toggle_sidebar: "折叠侧边栏",
    parent_rules: "家长规则",
    back_to_chat: "返回聊天",
    local_first: "本地优先",
    thinking: "思考中",
    needs_check: "需要检查",
    guarded: "已按规则调整",
    limit_reached: "今日已达上限",
    unlimited: "不限时",
    welcome: "你好，我是 Dadai。你可以问学习、写作或编程问题，我会一步一步陪你做。",
    new_chat_welcome: "新对话开始了。你想先聊什么？",
    ask_placeholder: "问点什么吧",
    send: "发送",
    connection_error: "暂时连接不上模型或服务：{message}",
    child_name: "孩子称呼",
    age: "年龄",
    daily_minutes: "每日分钟",
    keep_history: "保留对话记录",
    essay_generation: "直接写作文",
    direct_math_answer: "直接给数学答案",
    code_generation: "生成代码",
    image_generation: "图片生成",
    web_access: "网页访问",
    forbidden: "禁止",
    allowed: "允许",
    guided: "引导式",
    load_config: "读取配置",
    save_rules: "保存规则",
    cancel: "取消",
    confirm: "确认",
    loading: "读取中",
    loaded: "已读取",
    saving: "保存中",
    saved: "已保存",
    load_failed: "读取失败",
    save_failed: "保存失败",
    parent_password: "家长密码",
    new_parent_password: "新家长密码",
    password_required: "请输入家长密码",
    password_prompt: "请输入家长密码",
    password_on_action: "进入家长规则时需要家长密码",
    password_invalid: "家长密码不正确",
    no_history: "还没有历史对话",
    thinking_reply: "让我想想...",
  },
  en: {
    new_chat: "New chat",
    chat_history: "Chat history",
    toggle_sidebar: "Toggle sidebar",
    parent_rules: "Parent rules",
    back_to_chat: "Back to chat",
    local_first: "Local only",
    thinking: "Thinking",
    needs_check: "Check needed",
    guarded: "Adjusted by rules",
    limit_reached: "Limit reached",
    unlimited: "No limit",
    welcome: "Hi, I am Dadai. Ask me about learning, writing, or coding, and I will help step by step.",
    new_chat_welcome: "New chat started. What would you like to talk about?",
    ask_placeholder: "Ask anything",
    send: "Send",
    connection_error: "Cannot reach the model or service right now: {message}",
    child_name: "Child name",
    age: "Age",
    daily_minutes: "Daily minutes",
    keep_history: "Keep chat history",
    essay_generation: "Full essay writing",
    direct_math_answer: "Direct math answers",
    code_generation: "Code generation",
    image_generation: "Image generation",
    web_access: "Web access",
    forbidden: "Forbidden",
    allowed: "Allowed",
    guided: "Guided",
    load_config: "Load config",
    save_rules: "Save rules",
    cancel: "Cancel",
    confirm: "Confirm",
    loading: "Loading",
    loaded: "Loaded",
    saving: "Saving",
    saved: "Saved",
    load_failed: "Load failed",
    save_failed: "Save failed",
    parent_password: "Parent password",
    new_parent_password: "New parent password",
    password_required: "Enter the parent password",
    password_prompt: "Enter the parent password",
    password_on_action: "Parent password is required to open Parent rules",
    password_invalid: "Invalid parent password",
    no_history: "No chat history yet",
    thinking_reply: "Let me think...",
  },
};

function t(key, values = {}) {
  let text = MESSAGES[LOCALE][key] || MESSAGES.zh[key] || key;
  Object.entries(values).forEach(([name, value]) => {
    text = text.replace(`{${name}}`, value);
  });
  return text;
}

function applyI18n() {
  document.documentElement.lang = LOCALE === "zh" ? "zh-CN" : "en";
  document.querySelectorAll("[data-i18n]").forEach((element) => {
    element.textContent = t(element.dataset.i18n);
  });
  document.querySelectorAll("[data-i18n-placeholder]").forEach((element) => {
    element.setAttribute("placeholder", t(element.dataset.i18nPlaceholder));
  });
}

applyI18n();
