const fields = {
  newParentPassword: document.querySelector("#newParentPassword"),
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
const passwordDialog = document.querySelector("#passwordDialog");
const passwordForm = document.querySelector("#passwordForm");
const passwordPromptInput = document.querySelector("#passwordPromptInput");
const cancelPassword = document.querySelector("#cancelPassword");
const parentPasswordStorageKey = "dadai.parentPassword";
let parentPassword = sessionStorage.getItem(parentPasswordStorageKey) || "";

function getParentPassword() {
  if (parentPassword) {
    return Promise.resolve(parentPassword);
  }

  if (!passwordDialog || typeof passwordDialog.showModal !== "function") {
    const password = window.prompt(t("password_prompt"));
    if (password === null) throw new Error(t("password_required"));
    parentPassword = password.trim();
    sessionStorage.setItem(parentPasswordStorageKey, parentPassword);
    return Promise.resolve(parentPassword);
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
      parentPassword = password;
      sessionStorage.setItem(parentPasswordStorageKey, parentPassword);
      resolve(parentPassword);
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

async function headers() {
  const password = await getParentPassword();
  if (!password) {
    throw new Error(t("password_required"));
  }
  return { "Content-Type": "application/json", "X-Dadai-Parent-Password": password };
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
    parent_password: fields.newParentPassword.value.trim() || undefined,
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

function parseApiErrorMessage(data, fallback) {
  const detail = data?.detail;
  if (typeof detail === "string" && detail.trim()) {
    return detail;
  }
  if (Array.isArray(detail) && detail.length) {
    const first = detail[0];
    if (first && typeof first === "object" && typeof first.msg === "string") {
      return first.msg;
    }
  }
  if (detail && typeof detail === "object") {
    try {
      return JSON.stringify(detail);
    } catch {
      return fallback;
    }
  }
  return fallback;
}

async function loadConfig() {
  statusEl.textContent = t("loading");
  const response = await fetch("/api/config", { headers: await headers() });
  const data = await response.json();
  if (!response.ok) throw new Error(parseApiErrorMessage(data, t("load_failed")));
  renderConfig(data);
  fields.newParentPassword.value = "";
  statusEl.textContent = t("loaded");
}

async function saveConfig() {
  statusEl.textContent = t("saving");
  const response = await fetch("/api/config", {
    method: "PUT",
    headers: await headers(),
    body: JSON.stringify(collectConfig()),
  });
  const data = await response.json();
  if (!response.ok) throw new Error(parseApiErrorMessage(data, t("save_failed")));
  renderConfig(data);
  if (fields.newParentPassword.value.trim()) {
    parentPassword = fields.newParentPassword.value.trim();
    sessionStorage.setItem(parentPasswordStorageKey, parentPassword);
  }
  fields.newParentPassword.value = "";
  statusEl.textContent = t("saved");
}

document.querySelector("#loadConfig").addEventListener("click", () => {
  loadConfig().catch((error) => {
    if (error.message === "Invalid parent password") {
      parentPassword = "";
      sessionStorage.removeItem(parentPasswordStorageKey);
      statusEl.textContent = t("password_invalid");
      return;
    }
    statusEl.textContent = error.message;
  });
});

document.querySelector("#saveConfig").addEventListener("click", () => {
  saveConfig().catch((error) => {
    if (error.message === "Invalid parent password") {
      parentPassword = "";
      sessionStorage.removeItem(parentPasswordStorageKey);
      statusEl.textContent = t("password_invalid");
      return;
    }
    statusEl.textContent = error.message;
  });
});

loadConfig().catch((error) => {
  statusEl.textContent = error.message === "Invalid parent password" ? t("password_invalid") : error.message;
});
