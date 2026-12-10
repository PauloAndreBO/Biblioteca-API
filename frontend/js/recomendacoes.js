import { request } from "./api.js";
import { $, showMessage, requireAuth, bindLogout, safely } from "./ui.js";

const LIMIT = 10;

function renderRecommendation(item) {
  const li = document.createElement("li");
  li.className = "book";

  const info = document.createElement("div");
  info.className = "book-info";

  const title = document.createElement("strong");
  title.textContent = item.title;

  const author = document.createElement("span");
  author.textContent = item.author;

  info.append(title, author);

  // O ano 0 é válido na API, então só descarta null, undefined e vazio.
  const meta = [item.genre, item.year]
    .filter((value) => value !== null && value !== undefined && value !== "")
    .join(" · ");
  if (meta) {
    const metaEl = document.createElement("span");
    metaEl.className = "book-meta";
    metaEl.textContent = meta;
    info.append(metaEl);
  }

  const reason = document.createElement("span");
  reason.className = "reason";
  reason.textContent = item.reason;
  info.append(reason);

  const add = document.createElement("button");
  add.type = "button";
  add.className = "btn-secondary";
  add.textContent = "Adicionar";
  add.setAttribute("aria-label", `Adicionar ${item.title} à biblioteca`);
  add.addEventListener("click", () => onAdd(item, li, add));

  li.append(info, add);
  return li;
}

async function onAdd(item, li, button) {
  button.disabled = true;
  await safely(async () => {
    // O resultado já está no formato de entrada do POST /books.
    const book = { title: item.title, author: item.author };
    if (item.genre) book.genre = item.genre;
    if (item.year !== null && item.year !== undefined) book.year = item.year;
    if (item.external_id) book.external_id = item.external_id;

    await request("/books", { method: "POST", json: book });
    li.remove();
    showMessage(`"${item.title}" foi adicionado à sua biblioteca.`, "success");

    if ($("recommendations").children.length === 0) {
      $("empty").textContent = "Você adicionou todas as sugestões. Clique em Atualizar para buscar mais.";
      $("empty").hidden = false;
    }
  });
  button.disabled = false; // se o item saiu da tela, o botão antigo já não existe
}

function renderTaste(data) {
  const parts = [];
  if (data.favorite_author) parts.push(`autor favorito: ${data.favorite_author}`);
  if (data.favorite_genre) parts.push(`gênero favorito: ${data.favorite_genre}`);
  $("taste").textContent = parts.length ? `Baseado no seu ${parts.join(" e no seu ")}.` : "";
  $("taste").hidden = parts.length === 0;
}

async function load() {
  const button = $("reload");
  button.disabled = true;
  $("status").textContent = "Buscando recomendações...";
  $("empty").hidden = true;
  $("taste").hidden = true;
  $("recommendations").replaceChildren();

  await safely(async () => {
    const data = await request(`/recommendations?limit=${LIMIT}`);
    renderTaste(data);
    $("recommendations").replaceChildren(...data.recommendations.map(renderRecommendation));

    if (data.recommendations.length === 0) {
      const noTaste = !data.favorite_author && !data.favorite_genre;
      $("empty").textContent = noTaste
        ? "Ainda não há dados para recomendar. Avalie alguns livros com nota 4 ou 5 em Meus livros."
        : "Não encontramos sugestões novas agora. Tente de novo mais tarde.";
      $("empty").hidden = false;
    }
  });

  $("status").textContent = "";
  button.hidden = false;
  button.disabled = false;
}

function init() {
  if (!requireAuth()) return;
  bindLogout();
  $("reload").addEventListener("click", load);
  load();
}

init();