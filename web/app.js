const messagesEl = document.querySelector("#messages");
const form = document.querySelector("#chatForm");
const input = document.querySelector("#messageInput");
const statusEl = document.querySelector("#status");
const newChat = document.querySelector("#newChat");
const conversationList = document.querySelector("#conversationList");
const appShell = document.querySelector("#appShell");
const sidebarToggle = document.querySelector("#sidebarToggle");
const parentRulesLink = document.querySelector("#parentRulesLink");
const passwordDialog = document.querySelector("#passwordDialog");
const passwordForm = document.querySelector("#passwordForm");
const passwordPromptInput = document.querySelector("#passwordPromptInput");
const cancelPassword = document.querySelector("#cancelPassword");
let conversationId = null;
let currentMode = "study";
let heartbeatTimer = null;
const sidebarStorageKey = "dadai.sidebarCollapsed";
const parentPasswordStorageKey = "dadai.parentPassword";
const mathPromptPattern = /(\d+\s*[+\-*/xX×÷=]\s*\d+|怎么算|计算|解方程|分数|乘法|除法|加法|减法|几何|面积|周长|方程|口算|数学题)/;
const scrollBottomThreshold = 96;
const keyboardOpenThreshold = 120;
let autoScrollPinnedToBottom = true;
let isProgrammaticScroll = false;

document.body.classList.add("chat-page");

function keyboardInsetFromViewport() {
  if (!window.visualViewport) {
    return 0;
  }
  const viewport = window.visualViewport;
  const inset = Math.max(0, window.innerHeight - (viewport.height + viewport.offsetTop));
  const hasInputFocus = document.activeElement === input;
  if (!hasInputFocus) {
    return 0;
  }
  return Math.round(inset);
}

function applyKeyboardInset() {
  const inset = keyboardInsetFromViewport();
  const keyboardOpen = document.activeElement === input && inset >= keyboardOpenThreshold;
  document.body.classList.toggle("keyboard-open", keyboardOpen);
  document.documentElement.style.setProperty("--keyboard-offset", `${inset}px`);
  if (keyboardOpen && window.scrollY !== 0) {
    window.scrollTo(0, 0);
  }
  if (autoScrollPinnedToBottom) {
    scrollMessagesToBottom(false);
  }
}

function isNearBottom(element) {
  const distanceToBottom = element.scrollHeight - element.scrollTop - element.clientHeight;
  return distanceToBottom <= scrollBottomThreshold;
}

function scrollMessagesToBottom(force = false) {
  if (!force && !autoScrollPinnedToBottom) {
    return;
  }
  isProgrammaticScroll = true;
  messagesEl.scrollTop = messagesEl.scrollHeight;
  window.requestAnimationFrame(() => {
    isProgrammaticScroll = false;
    autoScrollPinnedToBottom = isNearBottom(messagesEl);
  });
}

messagesEl.addEventListener("scroll", () => {
  if (isProgrammaticScroll) {
    return;
  }
  autoScrollPinnedToBottom = isNearBottom(messagesEl);
});

if (window.visualViewport) {
  window.visualViewport.addEventListener("resize", applyKeyboardInset);
  window.visualViewport.addEventListener("scroll", applyKeyboardInset);
}
window.addEventListener("resize", applyKeyboardInset);
input.addEventListener("focus", () => {
  window.setTimeout(applyKeyboardInset, 60);
});
input.addEventListener("blur", () => {
  window.setTimeout(applyKeyboardInset, 120);
  window.setTimeout(() => {
    if (document.activeElement !== input) {
      document.body.classList.remove("keyboard-open");
      document.documentElement.style.setProperty("--keyboard-offset", "0px");
    }
  }, 180);
});

function escapeHtml(text) {
  return String(text)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/\"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function coerceDisplayText(value) {
  if (value === null || value === undefined) {
    return "";
  }
  if (typeof value === "string") {
    return value;
  }
  if (typeof value === "number" || typeof value === "boolean") {
    return String(value);
  }
  if (Array.isArray(value)) {
    return value.map((item) => coerceDisplayText(item)).filter(Boolean).join("\n");
  }
  if (typeof value === "object") {
    if (typeof value.content === "string") {
      return value.content;
    }
    if (typeof value.message === "string") {
      return value.message;
    }
    if (typeof value.text === "string") {
      return value.text;
    }
    try {
      return JSON.stringify(value);
    } catch {
      return String(value);
    }
  }
  return String(value);
}

function getMarkedText(value) {
  if (typeof value === "string") {
    return value;
  }
  if (value && typeof value === "object") {
    if (typeof value.text === "string") {
      return value.text;
    }
    if (typeof value.raw === "string") {
      return value.raw;
    }
    if (Array.isArray(value.tokens)) {
      return value.tokens.map((item) => getMarkedText(item)).join("");
    }
  }
  return "";
}

function renderMarkedInline(renderer, value) {
  if (typeof value === "string") {
    return value;
  }
  if (value && typeof value === "object") {
    if (Array.isArray(value.tokens) && renderer && renderer.parser && typeof renderer.parser.parseInline === "function") {
      return renderer.parser.parseInline(value.tokens);
    }
    if (typeof value.text === "string") {
      return value.text;
    }
  }
  return escapeHtml(getMarkedText(value));
}

function sanitizeLinkHref(href) {
  const raw = coerceDisplayText(href).trim();
  if (!raw) {
    return "";
  }
  if (raw.startsWith("#") || raw.startsWith("/") || raw.startsWith("./") || raw.startsWith("../")) {
    return raw;
  }

  const lowered = raw.toLowerCase();
  if (lowered.startsWith("javascript:") || lowered.startsWith("data:") || lowered.startsWith("vbscript:")) {
    return "";
  }

  try {
    const parsed = new URL(raw, window.location.origin);
    if (["http:", "https:", "mailto:"].includes(parsed.protocol)) {
      return parsed.href;
    }
  } catch {
    return "";
  }
  return "";
}

function normalizeMathExpression(expression) {
  return expression
    .replace(/\\times/g, "×")
    .replace(/\\cdot/g, "·")
    .replace(/\\div/g, "÷")
    .replace(/\\frac\s*\{([^{}]+)\}\s*\{([^{}]+)\}/g, "$1/$2")
    .replace(/\\left/g, "")
    .replace(/\\right/g, "")
    .replace(/\\,/g, " ")
    .replace(/\\!/g, "")
    .replace(/\s+/g, " ")
    .trim();
}

function looksLikeMathLine(text) {
  const trimmed = text.trim();
  if (!trimmed) {
    return false;
  }
  const normalized = normalizeMathExpression(trimmed);
  if (!isMostlyPureMathLine(normalized)) {
    return false;
  }
  if (!hasBalancedMathDelimiters(normalized)) {
    return false;
  }
  const hasOperator = /[=+\-×÷*/()]/.test(normalized);
  const numberCount = (normalized.match(/\d+/g) || []).length;
  const mathWords = /(分配律|等于|乘以|除以|加上|减去|平方|立方|方程|结果|答案)/.test(normalized);
  if (mathWords && /\d/.test(normalized)) {
    return true;
  }
  if (hasOperator && numberCount >= 2) {
    return true;
  }
  return /^[()\d\s=+\-×÷*/.]+$/.test(normalized) && numberCount >= 1;
}

function isMostlyPureMathLine(text) {
  const cleaned = text
    .replace(/(分配律|等于|乘以|除以|加上|减去|平方|立方|方程|结果|答案|先算|再算|接下来算)/g, "")
    .replace(/[\d\s=+\-×÷*/().,:：]/g, "")
    .trim();
  return cleaned.length === 0;
}

function hasBalancedMathDelimiters(text) {
  const pairs = {
    "(": ")",
    "（": "）",
    "[": "]",
    "【": "】",
  };
  const closers = new Set(Object.values(pairs));
  const stack = [];
  for (const char of text) {
    if (pairs[char]) {
      stack.push(pairs[char]);
      continue;
    }
    if (closers.has(char)) {
      if (!stack.length || stack.pop() !== char) {
        return false;
      }
    }
  }
  return stack.length === 0;
}

function wrapPlainMathLines(text) {
  return text
    .split("\n")
    .map((line) => {
      if (!looksLikeMathLine(line)) {
        return line;
      }
      const expression = escapeHtml(normalizeMathExpression(line));
      return `<div class="math-block">${expression}</div>`;
    })
    .join("\n");
}

function splitTextAndEquationLine(text) {
  return text.replace(
    /^([^\n]*?[：:])\s*((?:\d+[\d\s()]*)\s*[+\-×÷*/=]\s*(?:[\d\s()]+(?:\s*[+\-×÷*/=]\s*[\d\s()]+)*))([。．.]?)$/gm,
    (_, prefix, expression, suffix) => `${prefix}\n<div class="math-block">${escapeHtml(normalizeMathExpression(expression))}</div>${suffix ? `\n${suffix}` : ""}`
  );
}

function wrapInlineMathExpressions(text) {
  return text.replace(
    /(^|[^\w>])((?:\d+[\d\s()]*)\s*[+\-×÷*/=]\s*(?:[\d\s()]+(?:\s*[+\-×÷*/=]\s*[\d\s()]+)*))(?![^<]*>)/g,
    (match, prefix, expression) => {
      const normalized = normalizeMathExpression(expression);
      return `${prefix}<span class="math-inline">${escapeHtml(normalized)}</span>`;
    }
  );
}

function hydrateMathMarkup(root) {
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  const textNodes = [];
  while (walker.nextNode()) {
    const node = walker.currentNode;
    if (!node || !node.nodeValue) {
      continue;
    }
    if (node.parentElement && node.parentElement.closest("pre, code")) {
      continue;
    }
    if (node.nodeValue.includes("<span class=\"math-inline\">") || node.nodeValue.includes("<div class=\"math-block\">")) {
      textNodes.push(node);
    }
  }

  for (const textNode of textNodes) {
    const fragment = document.createDocumentFragment();
    const text = textNode.nodeValue || "";
    const pattern = /(<span class="math-inline">.*?<\/span>|<div class="math-block">.*?<\/div>)/g;
    let lastIndex = 0;
    let match;
    while ((match = pattern.exec(text)) !== null) {
      if (match.index > lastIndex) {
        fragment.appendChild(document.createTextNode(text.slice(lastIndex, match.index)));
      }
      const token = match[1];
      const isBlock = token.startsWith("<div class=\"math-block\">");
      const element = document.createElement(isBlock ? "div" : "span");
      element.className = isBlock ? "math-block" : "math-inline";
      element.textContent = token
        .replace(/^<div class="math-block">/, "")
        .replace(/^<span class="math-inline">/, "")
        .replace(/<\/div>$/, "")
        .replace(/<\/span>$/, "");
      fragment.appendChild(element);
      lastIndex = match.index + token.length;
    }
    if (lastIndex < text.length) {
      fragment.appendChild(document.createTextNode(text.slice(lastIndex)));
    }
    textNode.parentNode.replaceChild(fragment, textNode);
  }
}

function replaceUnclosedMathDelimiters(text) {
  const withBlockFallback = text.replace(/\\\[\s*([^\n]*)(?=\n|$)/g, (_, expression) => {
    const normalized = normalizeMathExpression(expression || "");
    if (!normalized) {
      return "";
    }
    return `\n<div class="math-block">${escapeHtml(normalized)}</div>\n`;
  });
  const withInlineFallback = withBlockFallback.replace(/\\\(([^\n]*)$/gm, (_, expression) => {
    const normalized = normalizeMathExpression(expression || "");
    if (!normalized) {
      return "";
    }
    return `<span class="math-inline">${escapeHtml(normalized)}</span>`;
  });
  return withInlineFallback.replace(/\\\]|\\\)/g, "");
}

function replaceMathDelimiters(text) {
  const withExplicitMath = text
    .replace(/\\\[([\s\S]*?)\\\]/g, (_, expression) => `\n<div class="math-block">${escapeHtml(normalizeMathExpression(expression))}</div>\n`)
    .replace(/\\\(([\s\S]*?)\\\)/g, (_, expression) => `<span class="math-inline">${escapeHtml(normalizeMathExpression(expression))}</span>`)
    .replace(/\$\$([\s\S]*?)\$\$/g, (_, expression) => `\n<div class="math-block">${escapeHtml(normalizeMathExpression(expression))}</div>\n`)
    .replace(/\$([^$\n]+)\$/g, (_, expression) => `<span class="math-inline">${escapeHtml(normalizeMathExpression(expression))}</span>`);
  const withFallbackMath = replaceUnclosedMathDelimiters(withExplicitMath);
  const withSplitEquations = splitTextAndEquationLine(withFallbackMath);
  const withMathBlocks = wrapPlainMathLines(withSplitEquations);
  return wrapInlineMathExpressions(withMathBlocks);
}

function renderMarkdown(text) {
  const safeText = coerceDisplayText(text);
  if (typeof window.marked === "undefined") {
    return `<p>${escapeHtml(safeText)}</p>`;
  }
  const renderer = new window.marked.Renderer();
  renderer.code = (tokenOrCode, language) => {
    const code = typeof tokenOrCode === "string" ? tokenOrCode : getMarkedText(tokenOrCode);
    const lang = typeof tokenOrCode === "string" ? language : (tokenOrCode?.lang || language || "");
    const escaped = escapeHtml(code);
    const langClass = lang ? ` class="lang-${lang}"` : "";
    const copyButton = `<button class="copy-code" type="button" data-code="${escapeHtml(code)}">复制</button>`;
    return `<pre class="code-block"${langClass}><div class="code-block-head"><span>${lang || "code"}</span>${copyButton}</div><code>${escaped}</code></pre>`;
  };
  renderer.table = (tokenOrHeader, body) => {
    const header = typeof tokenOrHeader === "string" ? tokenOrHeader : (tokenOrHeader?.header || "");
    const tableBody = typeof tokenOrHeader === "string" ? body : (tokenOrHeader?.body || body || "");
    return `<table class="markdown-table"><thead>${header}</thead><tbody>${tableBody}</tbody></table>`;
  };
  renderer.blockquote = (quote) => `<blockquote class="markdown-quote">${escapeHtml(getMarkedText(quote))}</blockquote>`;
  renderer.list = (bodyOrToken, ordered, start) => {
    const token = bodyOrToken && typeof bodyOrToken === "object" && !Array.isArray(bodyOrToken) ? bodyOrToken : null;
    const body = token ? token.body || "" : bodyOrToken;
    const isOrdered = token ? Boolean(token.ordered) : Boolean(ordered);
    const startValue = token ? token.start || 1 : start;
    const tag = isOrdered ? "ol" : "ul";
    const className = isOrdered ? "markdown-ordered-list" : "markdown-unordered-list";
    return `<${tag} class="${className}"${isOrdered && startValue !== 1 ? ` start="${startValue}"` : ""}>${body}</${tag}>`;
  };
  renderer.link = (tokenOrHref, title, text) => {
    const token = tokenOrHref && typeof tokenOrHref === "object" && !Array.isArray(tokenOrHref) ? tokenOrHref : null;
    const href = sanitizeLinkHref(token ? token.href : tokenOrHref);
    if (!href) {
      const fallback = token ? renderMarkedInline(renderer, token) : escapeHtml(coerceDisplayText(text || tokenOrHref));
      return fallback;
    }
    const linkTitle = escapeHtml(coerceDisplayText(token ? token.title : title));
    const content = token ? renderMarkedInline(renderer, token) : coerceDisplayText(text || href);
    const titleAttr = linkTitle ? ` title="${linkTitle}"` : "";
    return `<a href="${escapeHtml(href)}" target="_blank" rel="noopener noreferrer"${titleAttr}>${content}</a>`;
  };
  renderer.paragraph = (content) => `<p>${renderMarkedInline(renderer, content)}</p>`;
  const preparedText = replaceMathDelimiters(safeText || "");
  const html = window.marked.parse(preparedText, { renderer, breaks: true });
  const container = document.createElement("div");
  container.innerHTML = html;
  hydrateMathMarkup(container);
  container.querySelectorAll("pre code").forEach((block) => {
    if (!block.className.includes("hljs")) {
      block.classList.add("hljs");
    }
    if (typeof window.hljs !== "undefined") {
      const languageMatch = block.className.match(/language-([\w-]+)/i);
      const language = languageMatch ? languageMatch[1] : "plaintext";
      try {
        window.hljs.highlightElement(block);
      } catch {
        block.classList.add("hljs");
      }
      if (language && language !== "plaintext" && !block.className.includes(language)) {
        block.classList.add(`language-${language}`);
      }
    }
  });
  return container.innerHTML;
}

function normalizeMessagePayload(message) {
  if (!message || typeof message !== "object") {
    return { role: "assistant", content: "" };
  }
  const role = typeof message.role === "string" ? message.role : "assistant";
  const content = coerceDisplayText(message.content ?? message.message ?? message.text ?? "");
  return { role, content };
}

function attachCopyCodeHandlers(container) {
  container.querySelectorAll(".copy-code").forEach((button) => {
    button.addEventListener("click", async () => {
      const code = button.dataset.code || "";
      try {
        await navigator.clipboard.writeText(code);
        const original = button.textContent;
        button.textContent = "已复制";
        window.setTimeout(() => {
          button.textContent = original;
        }, 1100);
      } catch {
        button.textContent = "复制失败";
      }
    });
  });
}

function addMessage(role, text, options = {}) {
  const article = document.createElement("article");
  article.className = `message ${role}`;
  const bubble = document.createElement("div");
  bubble.className = "message-bubble";
  const label = document.createElement("div");
  label.className = "message-label";
  label.textContent = role === "user" ? "你" : "Dadai";
  const content = document.createElement("div");
  content.className = "message-content";
  if (!options.silent) {
    content.classList.add("message-content-animated");
  }
  if (options.thinking) {
    content.classList.add("message-content-thinking");
  }
  const safeText = coerceDisplayText(text);
  if (role === "user" || options.plainText) {
    content.innerText = safeText;
  } else {
    content.innerHTML = renderMarkdown(safeText);
    attachCopyCodeHandlers(content);
  }
  bubble.appendChild(label);
  bubble.appendChild(content);
  article.appendChild(bubble);
  messagesEl.appendChild(article);
  if (!options.silent) {
    scrollMessagesToBottom(true);
  }
  if (options.animate) {
    article.classList.add("message-animate-in");
  }
  return content;
}

function inferModeFromInput(text) {
  if (currentMode === "math") {
    return "math";
  }
  return mathPromptPattern.test(text) ? "math" : "study";
}

function focusInput() {
  input.focus();
  const value = input.value;
  input.setSelectionRange(value.length, value.length);
}

newChat.addEventListener("click", () => {
  conversationId = null;
  currentMode = "study";
  messagesEl.innerHTML = "";
  addMessage("assistant", t("new_chat_welcome"));
  renderActiveConversation();
});

function setMode(mode) {
  currentMode = mode;
}

function setSidebarCollapsed(collapsed) {
  appShell.classList.toggle("sidebar-collapsed", collapsed);
  sidebarToggle.setAttribute("aria-expanded", String(!collapsed));
  localStorage.setItem(sidebarStorageKey, collapsed ? "true" : "false");
}

sidebarToggle.setAttribute("aria-label", t("toggle_sidebar"));
sidebarToggle.setAttribute("title", t("toggle_sidebar"));
sidebarToggle.addEventListener("click", () => {
  setSidebarCollapsed(!appShell.classList.contains("sidebar-collapsed"));
});

setSidebarCollapsed(localStorage.getItem(sidebarStorageKey) === "true");

input.addEventListener("keydown", (event) => {
  if (event.key !== "Enter" || event.shiftKey || event.isComposing) return;
  event.preventDefault();
  form.requestSubmit();
});

function askParentPassword() {
  if (!passwordDialog || typeof passwordDialog.showModal !== "function") {
    const password = window.prompt(t("password_prompt"));
    if (password === null) throw new Error(t("password_required"));
    return Promise.resolve(password.trim());
  }

  return new Promise((resolve, reject) => {
    const cleanup = () => {
      passwordForm.removeEventListener("submit", handleSubmit);
      cancelPassword.removeEventListener("click", handleCancel);
      passwordDialog.removeEventListener("cancel", handleCancel);
    };
    const handleSubmit = (event) => {
      event.preventDefault();
      const password = passwordPromptInput.value.trim();
      cleanup();
      passwordDialog.close();
      passwordPromptInput.value = "";
      if (!password) {
        reject(new Error(t("password_required")));
        return;
      }
      resolve(password);
    };
    const handleCancel = (event) => {
      event.preventDefault();
      cleanup();
      passwordDialog.close();
      passwordPromptInput.value = "";
      reject(new Error(t("password_required")));
    };

    passwordForm.addEventListener("submit", handleSubmit);
    cancelPassword.addEventListener("click", handleCancel);
    passwordDialog.addEventListener("cancel", handleCancel);
    passwordDialog.showModal();
    passwordPromptInput.focus();
  });
}

parentRulesLink.addEventListener("click", async (event) => {
  event.preventDefault();
  statusEl.textContent = t("password_required");
  try {
    const password = await askParentPassword();
    const response = await fetch("/api/parent/verify", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ password }),
    });
    if (!response.ok) {
      throw new Error(t("password_invalid"));
    }
    sessionStorage.setItem(parentPasswordStorageKey, password);
    window.location.href = parentRulesLink.href;
  } catch (error) {
    statusEl.textContent = error.message;
  }
});

function formatTitle(conversation) {
  return conversation.title || t("new_chat");
}

function renderActiveConversation() {
  conversationList.querySelectorAll("button").forEach((button) => {
    button.classList.toggle("active", button.dataset.id === conversationId);
  });
}

async function loadConversations() {
  const response = await fetch("/api/conversations");
  const conversations = await response.json();
  if (!response.ok) return;
  conversationList.innerHTML = "";
  if (!conversations.length) {
    const empty = document.createElement("span");
    empty.className = "empty-history";
    empty.textContent = t("no_history");
    conversationList.appendChild(empty);
    return;
  }
  conversations.forEach((conversation) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "history-item";
    button.dataset.id = conversation.id;
    button.dataset.mode = conversation.mode || "study";
    button.textContent = formatTitle(conversation);
    button.addEventListener("click", () => openConversation(conversation.id, conversation.mode || "study"));
    conversationList.appendChild(button);
  });
  renderActiveConversation();
}

async function openConversation(id, mode = "study") {
  const response = await fetch(`/api/conversations/${encodeURIComponent(id)}`);
  const messages = await response.json();
  if (!response.ok) return;
  conversationId = id;
  currentMode = mode;
  messagesEl.innerHTML = "";
  messages.forEach((message, index) => {
    const payload = normalizeMessagePayload(message);
    addMessage(payload.role, payload.content, { animate: index >= 0 });
  });
  renderActiveConversation();
  scrollMessagesToBottom(true);
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const text = input.value.trim();
  if (!text) return;
  input.value = "";
  const requestMode = inferModeFromInput(text);
  currentMode = requestMode;
  addMessage("user", text);
  scrollMessagesToBottom(true);
  statusEl.textContent = t("thinking");
  focusInput();
  const assistantMessage = addMessage("assistant", t("thinking_reply"), { silent: true, plainText: true, thinking: true });

  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ message: text, mode: requestMode, conversation_id: conversationId, language: navigator.language || "zh-CN" }),
    });
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.detail || "请求失败");
    }
    conversationId = data.conversation_id;
    currentMode = data.learning_state ? "math" : requestMode;
    statusEl.textContent = data.limited ? t("limit_reached") : data.guarded ? t("guarded") : t("local_first");
    const messageText = data.message || "";
    const chunks = messageText.split(/(\n+)/);
    let index = 0;
    let streamedText = "";
    assistantMessage.classList.remove("message-content-thinking");
    const typeText = () => {
      if (index >= chunks.length) {
        assistantMessage.innerHTML = renderMarkdown(messageText);
        attachCopyCodeHandlers(assistantMessage);
        focusInput();
        loadConversations().catch(() => {});
        return;
      }
      const chunk = chunks[index];
      index += 1;
      streamedText += chunk;
      assistantMessage.innerText = streamedText;
      scrollMessagesToBottom(false);
      window.setTimeout(typeText, chunk.length > 0 && !/\s/.test(chunk) ? 24 : 18);
    };
    typeText();
  } catch (error) {
    assistantMessage.classList.remove("message-content-thinking");
    assistantMessage.innerHTML = renderMarkdown(t("connection_error", { message: error.message }));
    focusInput();
    statusEl.textContent = t("needs_check");
  }
});

async function sendHeartbeat() {
  if (document.hidden) return;
  try {
    const response = await fetch("/api/usage/heartbeat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ minutes: 1 }),
    });
    const data = await response.json();
    if (response.ok) {
      if (Number(data.daily_minutes) > 0) {
        statusEl.textContent = `${data.used_minutes}/${data.daily_minutes} 分钟`;
      } else {
        statusEl.textContent = `${data.used_minutes} 分钟 · ${t("unlimited")}`;
      }
    }
  } catch {
    statusEl.textContent = t("local_first");
  }
}

function startHeartbeat() {
  if (heartbeatTimer) return;
  heartbeatTimer = window.setInterval(sendHeartbeat, 60000);
}

startHeartbeat();
setMode(currentMode);
applyKeyboardInset();
loadConversations().catch(() => {});
