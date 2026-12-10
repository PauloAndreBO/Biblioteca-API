import { request, ApiError } from "./api.js";
import { showMessage, safely } from "./ui.js";

// Cria o botão "Avaliar" e o painel de avaliação de um livro.
export function createReview(book) {
  const url = `/books/${book.id}/review`;
  let loaded = false;

  const toggle = document.createElement("button");
  toggle.type = "button";
  toggle.className = "btn-secondary";
  toggle.textContent = "Avaliar";
  toggle.setAttribute("aria-expanded", "false");
  toggle.setAttribute("aria-label", `Avaliar ${book.title}`);

  const panel = document.createElement("div");
  panel.className = "review-panel";
  panel.hidden = true;

  const form = document.createElement("form");
  form.className = "review-form";
  form.hidden = true; // só aparece depois de carregar a avaliação atual

  const fieldset = document.createElement("fieldset");
  const legend = document.createElement("legend");
  legend.textContent = "Nota";
  fieldset.append(legend);

  const radios = [];
  for (let n = 1; n <= 5; n += 1) {
    const label = document.createElement("label");
    label.className = "rating-option";
    const input = document.createElement("input");
    input.type = "radio";
    input.name = `rating-${book.id}`;
    input.value = String(n);
    input.required = true;
    label.append(input, ` ${n}`);
    fieldset.append(label);
    radios.push(input);
  }

  const comment = document.createElement("textarea");
  comment.rows = 3;
  comment.maxLength = 500;
  comment.placeholder = "Resenha (opcional, até 500 caracteres)";
  comment.setAttribute("aria-label", `Resenha de ${book.title}`);

  const buttons = document.createElement("div");
  buttons.className = "actions";

  const save = document.createElement("button");
  save.type = "submit";
  save.className = "btn-primary";

  const remove = document.createElement("button");
  remove.type = "button";
  remove.className = "btn-danger";
  remove.textContent = "Remover avaliação";

  buttons.append(save, remove);
  form.append(fieldset, comment, buttons);
  panel.append(form);

  // review === null: o livro ainda não tem avaliação.
  function fill(review) {
    radios.forEach((r) => {
      r.checked = review !== null && Number(r.value) === review.rating;
    });
    comment.value = review?.comment ?? "";
    remove.hidden = review === null;
    save.textContent = review === null ? "Salvar avaliação" : "Atualizar avaliação";
    form.hidden = false;
  }

  async function load() {
    try {
      fill(await request(url));
    } catch (error) {
      // 404 aqui só quer dizer "sem avaliação ainda".
      if (error instanceof ApiError && error.status === 404) fill(null);
      else throw error;
    }
    loaded = true;
  }

  toggle.addEventListener("click", async () => {
    const opening = panel.hidden;
    panel.hidden = !opening;
    toggle.setAttribute("aria-expanded", String(opening));
    if (opening && !loaded) await safely(load);
  });

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    save.disabled = true;
    await safely(async () => {
      const checked = radios.find((r) => r.checked);
      const payload = { rating: Number(checked.value) };
      const text = comment.value.trim();
      if (text) payload.comment = text;

      const review = await request(url, { method: "PUT", json: payload });
      fill(review);
      showMessage("Avaliação salva.", "success");
    });
    save.disabled = false;
  });

  remove.addEventListener("click", async () => {
    if (!window.confirm(`Remover a avaliação de "${book.title}"?`)) return;
    remove.disabled = true;
    await safely(async () => {
      await request(url, { method: "DELETE" });
      fill(null);
      showMessage("Avaliação removida.", "success");
    });
    remove.disabled = false;
  });

  return { toggle, panel };
}