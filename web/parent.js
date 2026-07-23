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

function headers() {
  return { "Content-Type": "application/json" };
}

function renderConfig(config) {
  fields.childName.value = config.child_name || "";
  fields.age.value = config.age || 10;
  fields.dailyMinutes.value = config.daily_minutes || 45;
  fields.keepHistory.checked = Boolean(config.keep_history);
  fields.essayGeneration.value = config.rules?.essay_generation || "forbidden";
  fields.directMathAnswer.value = config.rules?.direct_math_answer || "forbidden";
  fields.codeGeneration.value = config.rules?.code_generation || "guided";
  fields.imageGeneration.value = config.rules?.image_generation || "allowed";
  fields.webAccess.value = config.rules?.web_access || "forbidden";
}

function collectConfig() {
  return {
    child_name: fields.childName.value.trim() || "孩子",
    age: Number(fields.age.value || 10),
    daily_minutes: Number(fields.dailyMinutes.value || 45),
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
  const response = await fetch("/api/config", { headers: headers() });
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || t("load_failed"));
  renderConfig(data);
  statusEl.textContent = t("loaded");
}

async function saveConfig() {
  statusEl.textContent = t("saving");
  const response = await fetch("/api/config", {
    method: "PUT",
    headers: headers(),
    body: JSON.stringify(collectConfig()),
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || t("save_failed"));
  renderConfig(data);
  statusEl.textContent = t("saved");
}

document.querySelector("#loadConfig").addEventListener("click", () => {
  loadConfig().catch((error) => {
    statusEl.textContent = error.message;
  });
});

document.querySelector("#saveConfig").addEventListener("click", () => {
  saveConfig().catch((error) => {
    statusEl.textContent = error.message;
  });
});

loadConfig().catch(() => {
  statusEl.textContent = t("load_failed");
});
