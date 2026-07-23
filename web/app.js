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
let heartbeatTimer = null;
const sidebarStorageKey = "dadai.sidebarCollapsed";
const parentPasswordStorageKey = "dadai.parentPassword";

function addMessage(role, text) {
  const article = document.createElement("article");
  article.className = `message ${role}`;
  const paragraph = document.createElement("p");
  paragraph.textContent = text;
  article.appendChild(paragraph);
  messagesEl.appendChild(article);
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

newChat.addEventListener("click", () => {
  conversationId = null;
  messagesEl.innerHTML = "";
  addMessage("assistant", t("new_chat_welcome"));
  renderActiveConversation();
});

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
    button.textContent = formatTitle(conversation);
    button.addEventListener("click", () => openConversation(conversation.id));
    conversationList.appendChild(button);
  });
  renderActiveConversation();
}

async function openConversation(id) {
  const response = await fetch(`/api/conversations/${encodeURIComponent(id)}`);
  const messages = await response.json();
  if (!response.ok) return;
  conversationId = id;
  messagesEl.innerHTML = "";
  messages.forEach((message) => addMessage(message.role, message.content));
  renderActiveConversation();
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const text = input.value.trim();
  if (!text) return;
  input.value = "";
  addMessage("user", text);
  statusEl.textContent = t("thinking");

  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ message: text, mode: "study", conversation_id: conversationId, language: navigator.language || "zh-CN" }),
    });
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.detail || "请求失败");
    }
    conversationId = data.conversation_id;
    addMessage("assistant", data.message);
    statusEl.textContent = data.limited ? t("limit_reached") : data.guarded ? t("guarded") : t("local_first");
    loadConversations().catch(() => {});
  } catch (error) {
    addMessage("assistant", t("connection_error", { message: error.message }));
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
loadConversations().catch(() => {});
