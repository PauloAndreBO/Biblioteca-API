import { request } from "./api.js";
import { $, showMessage, requireAuth, bindLogout, safely } from "./ui.js";

const PAGE_SIZE = 10;
let page = 1;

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

  li.append(info, remove);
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

    await request("/books", { method: "POST", json: book });
    form.reset();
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

function init() {
  if (!requireAuth()) return;
  bindLogout();

  $("book-form").addEventListener("submit", onCreate);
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