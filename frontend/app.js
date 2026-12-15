"use strict";

const STATUSES = ["a_fazer", "em_andamento", "concluida"];
const LABELS = { a_fazer: "A fazer", em_andamento: "Em andamento", concluida: "Concluída" };

const state = {
  tasks: [],        // todas as tarefas, ordenadas por posição
  assignees: [],
  stats: null,      // contadores vindos de /api/stats (respeitam o filtro)
  filter: "",       // responsável selecionado ("" = todos)
  dragId: null,
  editing: null,    // tarefa em edição no modal (null = criando)
};

const $ = (sel, root = document) => root.querySelector(sel);
const lists = Object.fromEntries(STATUSES.map((s) => [s, $(`.list[data-status="${s}"]`)]));

// --------------------------------------------------------------------- API
async function api(path, options = {}) {
  const init = { ...options };
  if (options.body !== undefined) {
    init.headers = { "Content-Type": "application/json" };
    init.body = JSON.stringify(options.body);
  }
  let res;
  try {
    res = await fetch(`/api${path}`, init);
  } catch {
    throw new Error("Não foi possível falar com o servidor.");
  }
  if (!res.ok) {
    let message = `Erro ${res.status}`;
    try {
      const data = await res.json();
      if (typeof data.detail === "string") message = data.detail;
      else if (Array.isArray(data.detail)) message = "Verifique os campos preenchidos.";
    } catch { /* corpo sem JSON */ }
    throw new Error(message);
  }
  return res.status === 204 ? null : res.json();
}

async function load() {
  const query = state.filter ? `?assignee=${encodeURIComponent(state.filter)}` : "";
  const [tasks, assignees, stats] = await Promise.all([
    api("/tasks"),
    api("/assignees"),
    api(`/stats${query}`),
  ]);
  Object.assign(state, { tasks, assignees, stats });

  // Se o responsável filtrado não existe mais, volta para "Todos".
  if (state.filter && !assignees.includes(state.filter)) {
    state.filter = "";
    state.stats = await api("/stats");
  }
  render();
}

// ------------------------------------------------------------------ helpers
const visible = (task) => !state.filter || task.assignee === state.filter;
const inColumn = (status) => state.tasks.filter((t) => t.status === status);

function initials(name) {
  const parts = name.trim().split(/\s+/);
  return ((parts[0]?.[0] ?? "") + (parts.length > 1 ? parts[parts.length - 1][0] : "")).toUpperCase();
}

function avatarColor(name) {
  let hash = 0;
  for (const ch of name) hash = (hash * 31 + ch.charCodeAt(0)) >>> 0;
  return `hsl(${hash % 360} 50% 36%)`;
}

function showError(message) {
  const box = $("#error");
  box.textContent = message;
  box.hidden = !message;
}

let toastTimer;
function toast(message) {
  const el = $("#toast");
  el.textContent = message;
  el.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (el.hidden = true), 3500);
}

// ------------------------------------------------------------------- render
function render() {
  renderFilter();
  renderSummary();
  for (const status of STATUSES) renderColumn(status);
}

function renderFilter() {
  const select = $("#filter");
  select.replaceChildren(new Option("Todos", ""));
  for (const name of state.assignees) select.append(new Option(name, name));
  select.value = state.filter;

  $("#assignee-options").replaceChildren(...state.assignees.map((n) => new Option(n)));
}

function renderSummary() {
  const { stats } = state;
  for (const status of STATUSES) $(`[data-count="${status}"]`).textContent = stats[status];
  const who = state.filter ? ` de ${state.filter}` : "";
  $("#summary").textContent =
    `${stats.total} ${stats.total === 1 ? "tarefa" : "tarefas"}${who} · ` +
    STATUSES.map((s) => {
      const label = s === "concluida" && stats[s] !== 1 ? "concluídas" : LABELS[s].toLowerCase();
      return `${stats[s]} ${label}`;
    }).join(" · ");
}

function renderColumn(status) {
  const items = inColumn(status).filter(visible);
  const list = lists[status];
  if (!items.length) {
    const empty = document.createElement("p");
    empty.className = "empty";
    empty.textContent = "Nenhuma tarefa aqui";
    list.replaceChildren(empty);
    return;
  }
  list.replaceChildren(...items.map(cardElement));
}

function cardElement(task) {
  const card = document.createElement("article");
  card.className = "card";
  card.draggable = true;
  card.tabIndex = 0;
  card.dataset.id = task.id;
  card.dataset.status = task.status;
  card.setAttribute("aria-label", `${task.title}, ${task.assignee}. Pressione Enter para editar.`);

  const title = document.createElement("div");
  title.className = "card__title";
  title.textContent = task.title;
  card.append(title);

  if (task.description) {
    const desc = document.createElement("div");
    desc.className = "card__desc";
    desc.textContent = task.description;
    card.append(desc);
  }

  const foot = document.createElement("div");
  foot.className = "card__foot";
  const avatar = document.createElement("span");
  avatar.className = "avatar";
  avatar.textContent = initials(task.assignee);
  avatar.style.background = avatarColor(task.assignee);
  avatar.setAttribute("aria-hidden", "true");
  const name = document.createElement("span");
  name.textContent = task.assignee;
  foot.append(avatar, name);
  card.append(foot);
  return card;
}

// ------------------------------------------------------- arrastar e soltar
function dropTarget(list, y) {
  // Primeiro cartão (não arrastado) cujo ponto médio está abaixo do cursor.
  const cards = [...list.querySelectorAll(".card:not(.dragging)")];
  return cards.find((card) => {
    const box = card.getBoundingClientRect();
    return y < box.top + box.height / 2;
  }) ?? null;
}

function clearIndicators() {
  document.querySelectorAll(".over, .drop-end, .drop-before").forEach((el) =>
    el.classList.remove("over", "drop-end", "drop-before"));
}

const board = $("#board");

board.addEventListener("dragstart", (e) => {
  const card = e.target.closest?.(".card");
  if (!card) return;
  state.dragId = Number(card.dataset.id);
  e.dataTransfer.effectAllowed = "move";
  e.dataTransfer.setData("text/plain", String(state.dragId));
  requestAnimationFrame(() => card.classList.add("dragging"));
});

board.addEventListener("dragend", () => {
  state.dragId = null;
  document.querySelectorAll(".dragging").forEach((el) => el.classList.remove("dragging"));
  clearIndicators();
});

board.addEventListener("dragover", (e) => {
  const list = e.target.closest?.(".list");
  if (!list || state.dragId === null) return;
  e.preventDefault();
  e.dataTransfer.dropEffect = "move";
  clearIndicators();
  list.classList.add("over");
  const before = dropTarget(list, e.clientY);
  if (before) before.classList.add("drop-before");
  else list.classList.add("drop-end");
});

board.addEventListener("dragleave", (e) => {
  const list = e.target.closest?.(".list");
  if (list && !list.contains(e.relatedTarget)) clearIndicators();
});

board.addEventListener("drop", async (e) => {
  const list = e.target.closest?.(".list");
  if (!list || state.dragId === null) return;
  e.preventDefault();

  const id = state.dragId;
  const status = list.dataset.status;
  const before = dropTarget(list, e.clientY);
  clearIndicators();

  // A posição é calculada na coluna completa (o filtro só esconde cartões).
  const column = inColumn(status).filter((t) => t.id !== id);
  let position;
  if (before) {
    position = column.findIndex((t) => t.id === Number(before.dataset.id));
  } else {
    const shown = column.filter(visible);
    position = shown.length ? column.indexOf(shown[shown.length - 1]) + 1 : column.length;
  }

  try {
    showError("");
    await api(`/tasks/${id}/move`, { method: "PATCH", body: { status, position } });
  } catch (err) {
    showError(err.message);
  }
  await refresh();
});

// -------------------------------------------------------------------- modal
const dialog = $("#task-dialog");
const form = $("#task-form");

function openModal(task = null) {
  state.editing = task;
  $("#dialog-title").textContent = task ? "Editar tarefa" : "Nova tarefa";
  $("#f-title").value = task?.title ?? "";
  $("#f-description").value = task?.description ?? "";
  $("#f-assignee").value = task?.assignee ?? state.filter;
  $("#f-status").value = task?.status ?? "a_fazer";
  $("#btn-delete").hidden = !task;
  $("#form-error").hidden = true;
  dialog.showModal();
  $("#f-title").focus();
}

function closeModal() {
  dialog.close();
  state.editing = null;
}

async function save() {
  const data = {
    title: $("#f-title").value.trim(),
    description: $("#f-description").value.trim(),
    assignee: $("#f-assignee").value.trim(),
  };
  const status = $("#f-status").value;
  const task = state.editing;

  if (task) {
    await api(`/tasks/${task.id}`, { method: "PUT", body: data });
    if (status !== task.status) {
      const end = inColumn(status).length; // vai para o fim da nova coluna
      await api(`/tasks/${task.id}/move`, { method: "PATCH", body: { status, position: end } });
    }
  } else {
    await api("/tasks", { method: "POST", body: { ...data, status } });
  }
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  if (!form.checkValidity()) {
    form.reportValidity();
    return;
  }
  const button = $("#btn-save");
  button.disabled = true;
  try {
    const editing = Boolean(state.editing);
    await save();
    closeModal();
    toast(editing ? "Tarefa atualizada." : "Tarefa criada.");
    await refresh();
  } catch (err) {
    const box = $("#form-error");
    box.textContent = err.message;
    box.hidden = false;
  } finally {
    button.disabled = false;
  }
});

$("#btn-cancel").addEventListener("click", closeModal);
// Não zere `state.editing` no evento "close": ele dispara depois (assíncrono) e pode
// apagar a tarefa de um modal reaberto. O openModal() sempre redefine o estado.
// Clique fora da caixa (no fundo escurecido) fecha o modal.
dialog.addEventListener("mousedown", (e) => {
  if (e.target === dialog) closeModal();
});

$("#btn-delete").addEventListener("click", async () => {
  const task = state.editing;
  if (!task || !confirm(`Excluir a tarefa "${task.title}"? Isso não pode ser desfeito.`)) return;
  try {
    await api(`/tasks/${task.id}`, { method: "DELETE" });
    closeModal();
    toast("Tarefa excluída.");
    await refresh();
  } catch (err) {
    const box = $("#form-error");
    box.textContent = err.message;
    box.hidden = false;
  }
});

// ------------------------------------------------------------------ eventos
$("#new-task").addEventListener("click", () => openModal());

$("#filter").addEventListener("change", async (e) => {
  state.filter = e.target.value;
  await refresh();
});

board.addEventListener("click", (e) => {
  const card = e.target.closest(".card");
  if (card) openModal(state.tasks.find((t) => t.id === Number(card.dataset.id)));
});

board.addEventListener("keydown", (e) => {
  const card = e.target.closest?.(".card");
  if (card && e.target === card && (e.key === "Enter" || e.key === " ")) {
    e.preventDefault();
    openModal(state.tasks.find((t) => t.id === Number(card.dataset.id)));
  }
});

async function refresh() {
  try {
    await load();
  } catch (err) {
    showError(err.message);
  }
}

refresh();
