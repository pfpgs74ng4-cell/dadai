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
const mathActions = document.querySelector("#mathActions");
const moreHelpButton = document.querySelector("#moreHelpButton");
const fullExplanationButton = document.querySelector("#fullExplanationButton");
const modeSelect = document.querySelector("#modeSelect");
let conversationId = null;
let currentMode = "study";
let heartbeatTimer = null;
const sidebarStorageKey = "dadai.sidebarCollapsed";
const parentPasswordStorageKey = "dadai.parentPassword";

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
  renderer.paragraph = (content) => `<p>${escapeHtml(getMarkedText(content))}</p>`;
  const html = window.marked.parse(safeText || "", { renderer, breaks: true });
  const container = document.createElement("div");
  container.innerHTML = html;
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
  const safeText = coerceDisplayText(text);
  if (role === "user") {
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
    messagesEl.scrollTop = messagesEl.scrollHeight;
  }
  if (options.animate) {
    article.classList.add("message-animate-in");
  }
  renderMathActions();
  return content;
}

function renderMathActions() {
  if (currentMode === "math") {
    mathActions.classList.remove("hidden");
  } else {
    mathActions.classList.add("hidden");
  }
}

function focusInput() {
  input.focus();
  const value = input.value;
  input.setSelectionRange(value.length, value.length);
}

newChat.addEventListener("click", () => {
  conversationId = null;
  currentMode = "study";
  modeSelect.value = currentMode;
  messagesEl.innerHTML = "";
  addMessage("assistant", t("new_chat_welcome"));
  renderActiveConversation();
});

moreHelpButton.addEventListener("click", () => {
  sendActionMessage("more_help");
});

fullExplanationButton.addEventListener("click", () => {
  sendActionMessage("full_explanation");
});

function setMode(mode) {
  currentMode = mode;
  modeSelect.value = mode;
  renderMathActions();
}

function sendActionMessage(action) {
  if (!conversationId) {
    return;
  }
  moreHelpButton.disabled = true;
  fullExplanationButton.disabled = true;
  fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      message: action === "more_help" ? "我需要更多提示" : "请完整讲解",
      mode: "math",
      conversation_id: conversationId,
      action,
      language: navigator.language || "zh-CN",
    }),
  })
    .then((response) => response.json())
    .then((data) => {
      if (!data || !data.message) {
        throw new Error("请求失败");
      }
      addMessage("assistant", data.message);
      conversationId = data.conversation_id;
    })
    .catch((error) => {
      addMessage("assistant", t("connection_error", { message: error.message }));
    })
    .finally(() => {
      moreHelpButton.disabled = false;
      fullExplanationButton.disabled = false;
    });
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

modeSelect.addEventListener("change", (event) => {
  currentMode = event.target.value;
  renderMathActions();
});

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
  modeSelect.value = currentMode;
  messagesEl.innerHTML = "";
  messages.forEach((message, index) => {
    const payload = normalizeMessagePayload(message);
    addMessage(payload.role, payload.content, { animate: index >= 0 });
  });
  renderActiveConversation();
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const text = input.value.trim();
  if (!text) return;
  input.value = "";
  addMessage("user", text);
  statusEl.textContent = t("thinking");
  focusInput();

  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ message: text, mode: currentMode, conversation_id: conversationId, language: navigator.language || "zh-CN" }),
    });
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.detail || "请求失败");
    }
    conversationId = data.conversation_id;
    const assistantMessage = addMessage("assistant", "", { silent: true });
    statusEl.textContent = data.limited ? t("limit_reached") : data.guarded ? t("guarded") : t("local_first");
    const messageText = data.message || "";
    const chunks = messageText.split(/(\n+)/);
    let index = 0;
    let streamedText = "";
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
      messagesEl.scrollTop = messagesEl.scrollHeight;
      window.setTimeout(typeText, chunk.length > 0 && !/\s/.test(chunk) ? 24 : 18);
    };
    typeText();
  } catch (error) {
    addMessage("assistant", t("connection_error", { message: error.message }));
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
      statusEl.textContent = `${data.used_minutes}/${data.daily_minutes} 分钟`;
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
loadConversations().catch(() => {});
