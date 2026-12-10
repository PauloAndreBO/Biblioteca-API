import { request } from "./api.js";
import { $, showMessage, requireAuth, bindLogout, safely } from "./ui.js";
import { createReview } from "./avaliacao.js";

const PAGE_SIZE = 10;
const SEARCH_LIMIT = 10;
let page = 1;
let selectedExternalId = null;

// ---------- lista de livros ----------

function renderBook(book) {
  const li = document.createElement("li");
  li.className = "book";

  const info = document.createElement("div");
  info.className = "book-info";

  const title = document.createElement("strong");
  title.textContent = book.title;

  const author = document.createElement("span");
  author.textContent = book.author;

  info.append(title, author);

  // O ano 0 é válido na API, então só descarta null, undefined e vazio.
  const meta = [book.genre, book.year]
    .filter((value) => value !== null && value !== undefined && value !== "")
    .join(" · ");
  if (meta) {
    const metaEl = document.createElement("span");
    metaEl.className = "book-meta";
    metaEl.textContent = meta;
    info.append(metaEl);
  }

  const remove = document.createElement("button");
  remove.type = "button";
  remove.className = "btn-danger";
  remove.textContent = "Excluir";
  remove.setAttribute("aria-label", `Excluir ${book.title}`);
  remove.addEventListener("click", () => onDelete(book, remove));

  const { toggle, panel } = createReview(book);
  const actions = document.createElement("div");
  actions.className = "book-actions";
  actions.append(toggle, remove);

  li.append(info, actions, panel);
  return li;
}

async function loadBooks() {
  const skip = (page - 1) * PAGE_SIZE;
  // Pede um a mais: se vier, existe próxima página.
  const books = await request(`/books?skip=${skip}&limit=${PAGE_SIZE + 1}`);

  // Apagou o último livro de uma página que não é a primeira: volta uma.
  if (books.length === 0 && page > 1) {
    page -= 1;
    return loadBooks();
  }

  const visible = books.slice(0, PAGE_SIZE);
  $("book-list").replaceChildren(...visible.map(renderBook));
  $("empty").hidden = visible.length > 0;
  $("page-info").textContent = `Página ${page}`;
  $("prev").disabled = page === 1;
  $("next").disabled = books.length <= PAGE_SIZE;
}

// ---------- vínculo com a Open Library ----------

function setLinked(externalId) {
  selectedExternalId = externalId || null;
  $("linked").hidden = !selectedExternalId;
  $("linked-id").textContent = selectedExternalId ?? "";
}

// Corta no maxlength do campo: o atributo só vale para digitação.
function fit(input, value) {
  const text = String(value ?? "");
  return input.maxLength > 0 ? text.slice(0, input.maxLength) : text;
}

function useResult(result) {
  $("title").value = fit($("title"), result.title);
  $("author").value = fit($("author"), result.author);
  $("genre").value = fit($("genre"), result.genre);
  $("year").value = result.year ?? "";
  // Atribuir .value por código não dispara "input", então o vínculo não é desfeito aqui.
  setLinked(result.external_id);
  $("title").focus();
}

function renderResult(result) {
  const li = document.createElement("li");
  li.className = "book";

  const info = document.createElement("div");
  info.className = "book-info";

  const title = document.createElement("strong");
  title.textContent = result.title;

  const author = document.createElement("span");
  author.textContent = result.author;

  info.append(title, author);

  const meta = [result.genre, result.year]
    .filter((value) => value !== null && value !== undefined && value !== "")
    .join(" · ");
  if (meta) {
    const metaEl = document.createElement("span");
    metaEl.className = "book-meta";
    metaEl.textContent = meta;
    info.append(metaEl);
  }

  const use = document.createElement("button");
  use.type = "button";
  use.className = "btn-secondary";
  use.textContent = "Usar";
  use.setAttribute("aria-label", `Usar ${result.title} no formulário`);
  use.addEventListener("click", () => useResult(result));

  li.append(info, use);
  return li;
}

async function onSearch(event) {
  event.preventDefault();
  const q = $("search-q").value.trim();
  if (q.length < 2) {
    showMessage("Digite pelo menos 2 caracteres para buscar.", "info");
    return;
  }

  const button = $("search-button");
  button.disabled = true;
  $("search-status").textContent = "Buscando...";
  $("search-empty").hidden = true;
  $("search-results").replaceChildren();

  await safely(async () => {
    const results = await request(
      `/books/search?q=${encodeURIComponent(q)}&limit=${SEARCH_LIMIT}`
    );
    $("search-results").replaceChildren(...results.map(renderResult));
    $("search-empty").hidden = results.length > 0;
  });

  $("search-status").textContent = "";
  button.disabled = false;
}

// ---------- cadastro e exclusão ----------

async function onCreate(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const button = form.querySelector("button[type='submit']");
  button.disabled = true;

  await safely(async () => {
    const data = new FormData(form);
    const book = {
      title: data.get("title").trim(),
      author: data.get("author").trim(),
    };
    const genre = data.get("genre").trim();
    if (genre) book.genre = genre;
    if (data.get("year") !== "") book.year = Number(data.get("year"));
    if (selectedExternalId) book.external_id = selectedExternalId;

    await request("/books", { method: "POST", json: book });
    form.reset();
    setLinked(null);
    page = 1;
    await loadBooks();
    showMessage("Livro adicionado.", "success");
  });

  button.disabled = false;
}

async function onDelete(book, button) {
  const ok = window.confirm(
    `Excluir "${book.title}"? A avaliação deste livro também será removida.`
  );
  if (!ok) return;

  button.disabled = true;
  await safely(async () => {
    await request(`/books/${book.id}`, { method: "DELETE" });
    await loadBooks();
    showMessage("Livro excluído.", "success");
  });
  button.disabled = false; // se a lista foi recarregada, o botão antigo já saiu da página
}

// ---------- inicialização ----------

function init() {
  if (!requireAuth()) return;
  bindLogout();

  $("search-form").addEventListener("submit", onSearch);
  $("book-form").addEventListener("submit", onCreate);

  // Editar título ou autor invalida o vínculo com o livro escolhido na busca.
  $("title").addEventListener("input", () => setLinked(null));
  $("author").addEventListener("input", () => setLinked(null));

  $("prev").addEventListener("click", () => {
    page -= 1;
    safely(loadBooks);
  });
  $("next").addEventListener("click", () => {
    page += 1;
    safely(loadBooks);
  });

  safely(loadBooks);
}

init();