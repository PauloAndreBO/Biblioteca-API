// Único ponto de contato do front-end com a API.
const TOKEN_KEY = "access_token";

export const getToken = () => sessionStorage.getItem(TOKEN_KEY);
export const setToken = (token) => sessionStorage.setItem(TOKEN_KEY, token);
export const clearToken = () => sessionStorage.removeItem(TOKEN_KEY);

export class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

const FIELD_NAMES = {
  email: "E-mail",
  password: "Senha",
  title: "Título",
  author: "Autor",
  genre: "Gênero",
  year: "Ano",
  rating: "Nota",
  comment: "Resenha",
};

// 422: "detail" é uma LISTA de objetos {loc, msg, type}.
function formatValidationErrors(detail) {
  if (!Array.isArray(detail)) return "Dados inválidos.";
  return detail
    .map((err) => {
      const field = err.loc?.at(-1);
      return `${FIELD_NAMES[field] ?? field}: ${err.msg}`;
    })
    .join("; ");
}

// 429: Retry-After vem em segundos.
function formatRetryAfter(header) {
  const seconds = Number.parseInt(header, 10);
  if (Number.isNaN(seconds)) return "alguns instantes";
  if (seconds < 60) return `${seconds} segundos`;
  return `${Math.ceil(seconds / 60)} minutos`;
}

function buildError(response, data) {
  const { status } = response;
  const detail = data?.detail;

  if (status === 422) {
    return new ApiError(status, formatValidationErrors(detail));
  }
  if (status === 429) {
    const wait = formatRetryAfter(response.headers.get("Retry-After"));
    return new ApiError(status, `Muitas tentativas. Tente novamente em ${wait}.`);
  }
  if (status === 502 || status === 504) {
    return new ApiError(
      status,
      "O serviço externo de livros está indisponível ou lento. Tente novamente em instantes."
    );
  }
  // 404, 409 e outros: "detail" é um texto.
  if (typeof detail === "string") return new ApiError(status, detail);
  return new ApiError(status, "Ocorreu um erro inesperado. Tente novamente.");
}

/**
 * request("/books", { method: "POST", json: {...} })
 * request("/auth/login", { method: "POST", form: {...}, auth: false })
 */
export async function request(path, { method = "GET", json, form, auth = true } = {}) {
  const headers = {};
  let body;

  if (json !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(json);
  } else if (form !== undefined) {
    // O navegador define o Content-Type de formulário sozinho.
    body = new URLSearchParams(form);
  }

  if (auth) {
    const token = getToken();
    if (token) headers.Authorization = `Bearer ${token}`;
  }

  let response;
  try {
    response = await fetch(path, { method, headers, body });
  } catch {
    throw new ApiError(0, "Não foi possível conectar ao servidor.");
  }

  // Só em rotas autenticadas: token inválido ou expirado volta ao login.
  if (response.status === 401 && auth) {
    clearToken();
    window.location.href = "/?sessao=expirada";
    throw new ApiError(401, "Sessão expirada.");
  }

  // Respostas sem corpo (ex.: 204) viram null.
  const data = await response.json().catch(() => null);

  if (!response.ok) throw buildError(response, data);
  return data;
}