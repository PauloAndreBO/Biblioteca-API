import { request, setToken, getToken, clearToken, ApiError } from "./api.js";
import { $, showMessage, hideMessage } from "./ui.js";


const $ = (id) => document.getElementById(id);

function showMessage(text, kind = "error") {
  const el = $("message");
  el.textContent = text; // textContent: nunca interpreta HTML
  el.className = `message ${kind}`;
  el.hidden = false;
}

function hideMessage() {
  $("message").hidden = true;
}

function showForm(name) {
  $("login-form").hidden = name !== "login";
  $("register-form").hidden = name !== "register";
  hideMessage();
}

function showAuth() {
  $("auth-section").hidden = false;
  $("session-section").hidden = true;
  showForm("login");
}

async function showSession() {
  const me = await request("/users/me");
  $("user-email").textContent = me.email;
  $("auth-section").hidden = true;
  $("session-section").hidden = false;
}

async function login(email, password) {
  // O login da API é um FORMULÁRIO, e o e-mail vai no campo "username".
  const data = await request("/auth/login", {
    method: "POST",
    form: { username: email, password },
    auth: false,
  });
  setToken(data.access_token);
}

async function onLogin(form) {
  const email = form.elements.email.value.trim();
  const password = form.elements.password.value;
  await login(email, password);
  await showSession();
}

async function onRegister(form) {
  const email = form.elements.email.value.trim();
  const password = form.elements.password.value;
  await request("/users", { method: "POST", json: { email, password }, auth: false });
  await login(email, password);
  await showSession();
}

function onLogout() {
  clearToken();
  showAuth();
  showMessage("Você saiu da conta.", "info");
}

async function handleSubmit(event, action) {
  event.preventDefault();
  hideMessage();
  const form = event.currentTarget;
  const button = form.querySelector("button[type='submit']");
  button.disabled = true;
  try {
    await action(form);
  } catch (error) {
    if (error instanceof ApiError) {
      showMessage(error.message);
    } else {
      console.error(error);
      showMessage("Erro inesperado no front-end.");
    }
  } finally {
    button.disabled = false;
  }
}

async function init() {
  $("login-form").addEventListener("submit", (e) => handleSubmit(e, onLogin));
  $("register-form").addEventListener("submit", (e) => handleSubmit(e, onRegister));
  $("go-register").addEventListener("click", () => showForm("register"));
  $("go-login").addEventListener("click", () => showForm("login"));
  $("logout").addEventListener("click", onLogout);

  const expired = new URLSearchParams(window.location.search).get("sessao") === "expirada";
  if (expired) history.replaceState(null, "", "/");

  if (getToken()) {
    try {
      await showSession();
      return;
    } catch (error) {
      if (error.status === 401) return; // o wrapper já está redirecionando
      showAuth();
      showMessage(error.message);
      return;
    }
  }

  showAuth();
  if (expired) showMessage("Sua sessão expirou. Entre novamente.", "info");
}

init();