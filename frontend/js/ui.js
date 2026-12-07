// Funções de interface compartilhadas entre as páginas.
import { getToken, clearToken, ApiError } from "./api.js";

export const $ = (id) => document.getElementById(id);

export function showMessage(text, kind = "error") {
  const el = $("message");
  el.textContent = text; // textContent: nunca interpreta HTML
  el.className = `message ${kind}`;
  el.hidden = false;
}

export function hideMessage() {
  $("message").hidden = true;
}

// Páginas protegidas: sem token, volta ao login.
export function requireAuth() {
  if (!getToken()) {
    window.location.href = "/";
    return false;
  }
  return true;
}

export function bindLogout() {
  $("logout").addEventListener("click", () => {
    clearToken();
    window.location.href = "/";
  });
}

// Executa uma ação e mostra na tela qualquer erro da API.
export async function safely(action) {
  hideMessage();
  try {
    await action();
  } catch (error) {
    if (error instanceof ApiError) {
      // 401: o wrapper já está redirecionando para o login.
      if (error.status !== 401) showMessage(error.message);
    } else {
      console.error(error);
      showMessage("Erro inesperado no front-end.");
    }
  }
}