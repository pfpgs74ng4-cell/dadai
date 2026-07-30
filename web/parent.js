const fields = {
  childName: document.querySelector("#childName"),
  age: document.querySelector("#age"),
  dailyMinutes: document.querySelector("#dailyMinutes"),
  keepHistory: document.querySelector("#keepHistory"),
  essayGeneration: document.querySelector("#essayGeneration"),
  directMathAnswer: document.querySelector("#directMathAnswer"),
  codeGeneration: document.querySelector("#codeGeneration"),
  imageGeneration: document.querySelector("#imageGeneration"),
  webAccess: document.querySelector("#webAccess"),
};
const statusEl = document.querySelector("#status");
const recordList = document.querySelector("#recordList");
const recordMessages = document.querySelector("#recordMessages");

function apiMessage(data, fallback) {
  const code = data?.detail?.code;
  if (code && MESSAGES[LOCALE][code]) return t(code);
  if (typeof data?.detail === "string") return data.detail;
  return data?.detail?.message || fallback;
}

async function api(url, options = {}) {
  const response = await fetch(url, options);
  if (response.status === 401 || response.status === 403) {
    window.location.href = "/login";
    throw new Error(t("parent_required"));
  }
  const data = await response.json();
  if (!response.ok) throw new Error(apiMessage(data, t("request_failed")));
  return data;
}

function renderConfig(config) {
  fields.childName.value = config.child_name || "";
  fields.age.value = config.age || 10;
  fields.dailyMinutes.value = Number.isFinite(Number(config.daily_minutes)) ? Number(config.daily_minutes) : 0;
  fields.keepHistory.checked = Boolean(config.keep_history);
  fields.essayGeneration.value = config.rules?.essay_generation || "forbidden";
  fields.directMathAnswer.value = config.rules?.direct_math_answer || "forbidden";
  fields.codeGeneration.value = config.rules?.code_generation || "guided";
  fields.imageGeneration.value = config.rules?.image_generation || "allowed";
  fields.webAccess.value = config.rules?.web_access || "forbidden";
}

function collectConfig() {
  return {
    child_name: fields.childName.value.trim() || "Sugar",
    age: Number(fields.age.value || 10),
    daily_minutes: Number(fields.dailyMinutes.value || 0),
    keep_history: fields.keepHistory.checked,
    rules: {
      essay_generation: fields.essayGeneration.value,
      direct_math_answer: fields.directMathAnswer.value,
      code_generation: fields.codeGeneration.value,
      image_generation: fields.imageGeneration.value,
      web_access: fields.webAccess.value,
    },
  };
}

async function loadConfig() {
  statusEl.textContent = t("loading");
  renderConfig(await api("/api/config"));
  statusEl.textContent = t("config_loaded");
}

async function saveConfig() {
  statusEl.textContent = t("saving");
  const config = await api("/api/config", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(collectConfig()),
  });
  renderConfig(config);
  statusEl.textContent = t("rules_saved");
}

function messageElement(message) {
  const item = document.createElement("article");
  item.className = `record-message ${message.role}`;
  const label = document.createElement("strong");
  label.textContent = message.role === "user" ? t("user_label") : "Dadai";
  const content = document.createElement("p");
  content.textContent = message.content;
  item.append(label, content);
  return item;
}

async function openRecord(id, title) {
  const messages = await api(`/api/conversations/${encodeURIComponent(id)}`);
  recordMessages.innerHTML = "";
  const heading = document.createElement("h3");
  heading.textContent = title;
  recordMessages.appendChild(heading);
  messages.forEach((message) => recordMessages.appendChild(messageElement(message)));
}

async function removeRecord(id, title) {
  if (!window.confirm(t("delete_record_confirm", { title }))) return;
  await api(`/api/conversations/${encodeURIComponent(id)}`, { method: "DELETE" });
  recordMessages.innerHTML = "";
  const deleted = document.createElement("p");
  deleted.className = "empty-history";
  deleted.textContent = t("record_deleted");
  recordMessages.appendChild(deleted);
  await loadRecords();
}

async function loadRecords() {
  const records = await api("/api/conversations");
  recordList.innerHTML = "";
  if (!records.length) {
    const empty = document.createElement("p");
    empty.className = "empty-history";
    empty.textContent = t("no_records");
    recordList.appendChild(empty);
    return;
  }
  records.forEach((record) => {
    const row = document.createElement("div");
    row.className = "record-row";
    const open = document.createElement("button");
    open.type = "button";
    open.className = "record-open secondary";
    open.textContent = `${record.owner_name} · ${record.title}`;
    open.addEventListener("click", () => openRecord(record.id, record.title));
    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "danger";
    remove.textContent = t("delete");
    remove.addEventListener("click", () => removeRecord(record.id, record.title));
    row.append(open, remove);
    recordList.appendChild(row);
  });
}

document.querySelector("#loadConfig").addEventListener("click", () => loadConfig().catch(showError));
document.querySelector("#saveConfig").addEventListener("click", () => saveConfig().catch(showError));
document.querySelector("#logout").addEventListener("click", async () => {
  await fetch("/api/auth/logout", { method: "POST" });
  window.location.href = "/login";
});

function showError(error) {
  statusEl.textContent = error.message;
}

Promise.all([loadConfig(), loadRecords()]).catch(showError);
