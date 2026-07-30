const form = document.querySelector("#loginForm");
const username = document.querySelector("#username");
const password = document.querySelector("#password");
const guestButton = document.querySelector("#guestLogin");
const statusEl = document.querySelector("#loginStatus");

function errorMessage(data) {
  const code = data?.detail?.code;
  if (code && MESSAGES[LOCALE][code]) return t(code);
  if (typeof data?.detail === "string") return data.detail;
  return t("login_failed");
}

function enterApp(role) {
  window.location.href = role === "parent" ? "/parent" : "/";
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  statusEl.textContent = t("logging_in");
  const response = await fetch("/api/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username: username.value.trim(), password: password.value }),
  });
  const data = await response.json();
  if (!response.ok) {
    statusEl.textContent = errorMessage(data);
    return;
  }
  enterApp(data.role);
});

guestButton.addEventListener("click", async () => {
  guestButton.disabled = true;
  statusEl.textContent = t("creating_guest");
  try {
    const response = await fetch("/api/auth/guest", { method: "POST" });
    const data = await response.json();
    if (!response.ok) throw new Error(errorMessage(data));
    enterApp(data.role);
  } catch (error) {
    statusEl.textContent = error.message;
    guestButton.disabled = false;
  }
});
