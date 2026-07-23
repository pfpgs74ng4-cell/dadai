const messagesEl = document.querySelector("#messages");
const form = document.querySelector("#chatForm");
const input = document.querySelector("#messageInput");
const statusEl = document.querySelector("#status");
const newChat = document.querySelector("#newChat");
let conversationId = null;
let heartbeatTimer = null;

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
});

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
