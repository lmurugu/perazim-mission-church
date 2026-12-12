/* Riddle rounds stay in this browser. Raw guesses are never stored or sent. */
document.addEventListener("DOMContentLoaded", () => {
  "use strict";
  const lib = document.querySelector('[data-resource-library="riddles"]');
  if (!lib) return;
  const weights = Object.freeze({ easy: 1, medium: 3, hard: 5 });
  const key = "perazim-riddles-round-v1";
  const cards = new Map([...lib.querySelectorAll("[data-riddle-card]")].map(el => [el.id, el]));
  const pick = attr => lib.querySelector("[data-riddle-" + attr + "]");
  const progress = pick("progress"), score = pick("score"), tally = pick("tally");
  const reset = pick("reset"), confirmation = pick("reset-confirm"), keep = pick("cancel"), confirm = pick("confirm");
  const storageNotice = pick("storage"), ready = new Map();
  let store;
  try { store = window.localStorage; } catch (_) { store = null; }
  let results = read();

  function storageUnavailable() {
    storageNotice.textContent = "This browser can’t save your progress. The score is available until you leave or reload.";
    storageNotice.hidden = false;
  }
  function read() {
    const cleaned = Object.create(null);
    if (!store) { storageUnavailable(); return cleaned; }
    let raw;
    try { raw = store.getItem(key); } catch (_) { store = null; storageUnavailable(); }
    if (!raw) return cleaned;
    try {
      for (const [id, value] of Object.entries(JSON.parse(raw))) {
        if (cards.has(id) && (value === 1 || value === -1)) cleaned[id] = value;
      }
    } catch (_) { /* An unreadable value starts a fresh round. */ }
    return cleaned;
  }
  function write() {
    if (!store) return;
    try { store.setItem(key, JSON.stringify(results)); } catch (_) { store = null; storageUnavailable(); }
  }
  function fold(value) {
    return value.normalize("NFKD").toLocaleLowerCase("en").replace(/\p{M}/gu, "")
      .replace(/['’‘]/g, "").replace(/[^\p{L}\p{N}]+/gu, " ").trim()
      .replace(/^(?:a|an|the)\s+(?=\S)/, "");
  }
  function answers(card, solution) {
    const canonical = solution.querySelector(".feed-answer").textContent;
    let aliases = [];
    try { aliases = JSON.parse(card.dataset.riddleAliases || "[]"); } catch (_) {}
    return new Set([canonical, ...aliases].map(fold).filter(Boolean));
  }
  function showMarks() {
    for (const [id, card] of cards) {
      const mark = card.querySelector("[data-riddle-indicator]");
      const next = results[id] === 1 ? "Correct" : results[id] === -1 ? "Incorrect" : "";
      if (mark.textContent !== next) mark.textContent = next;
      mark.hidden = !next;
    }
  }
  function updateProgress() {
    let points = 0, correct = 0, attempted = 0;
    for (const [id, value] of Object.entries(results)) {
      points += value * weights[cards.get(id).dataset.filterKey];
      correct += value === 1 ? 1 : 0;
      attempted++;
    }
    score.value = String(points);
    tally.textContent = attempted ? correct + " correct · " + attempted + " answered" : "No answers yet.";
  }
  function render(card, focus) {
    if (!ready.has(card.id)) return;
    const view = ready.get(card.id), verdict = results[card.id];
    view.form.hidden = Boolean(verdict);
    view.solution.hidden = !verdict;
    if (verdict) {
      const points = weights[card.dataset.filterKey];
      view.message.textContent = verdict === 1 ? "Correct. +" + points + " points." : "Incorrect. −" + points + " points.";
      if (focus) view.message.focus();
    } else {
      view.message.textContent = "";
      view.input.value = "";
      view.input.setCustomValidity("");
    }
  }
  function mount(card) {
    if (ready.has(card.id)) return;
    const solution = card.querySelector("[data-riddle-solution]"), interaction = card.querySelector("[data-riddle-interaction]");
    const form = document.createElement("form"), input = document.createElement("input"), label = document.createElement("label");
    const group = document.createElement("div"), button = document.createElement("button"), message = document.createElement("p");
    form.className = "riddle-form";
    group.className = "riddle-entry";
    input.type = "text";
    input.id = card.id + "-guess";
    input.autocomplete = "off";
    input.spellcheck = false;
    input.maxLength = 240;
    input.required = true;
    label.htmlFor = input.id;
    label.textContent = "Your answer";
    button.className = "btn btn-primary";
    button.type = "submit";
    button.textContent = "Check answer";
    message.className = "riddle-verdict";
    message.tabIndex = -1;
    group.append(input, button);
    form.append(label, group);
    interaction.append(form, message);
    const accepted = answers(card, solution);
    ready.set(card.id, { form, input, solution, message });
    input.addEventListener("input", () => input.setCustomValidity(""));
    form.addEventListener("submit", event => {
      event.preventDefault();
      const value = fold(input.value);
      if (!value) {
        input.setCustomValidity("Type an answer using letters or numbers.");
        input.reportValidity();
        return;
      }
      if (store) results = read();
      if (!results[card.id]) {
        results[card.id] = accepted.has(value) ? 1 : -1;
        write();
      }
      input.value = "";
      render(card, true);
      showMarks();
      updateProgress();
    });
    render(card, false);
  }
  for (const card of cards.values()) {
    card.addEventListener("toggle", () => { if (card.open) mount(card); });
    if (card.open) mount(card);
  }
  reset.addEventListener("click", () => {
    confirmation.hidden = false;
    reset.hidden = true;
    keep.focus();
  });
  function closeConfirmation() {
    confirmation.hidden = true;
    reset.hidden = false;
    reset.focus();
  }
  keep.addEventListener("click", closeConfirmation);
  confirm.addEventListener("click", () => {
    results = Object.create(null);
    write();
    for (const card of cards.values()) render(card, false);
    showMarks();
    updateProgress();
    closeConfirmation();
  });
  window.addEventListener("storage", event => {
    if (!store || event.storageArea !== store || (event.key !== key && event.key !== null)) return;
    const previous = results;
    results = read();
    for (const [id] of ready) if (previous[id] !== results[id]) render(cards.get(id), false);
    showMarks();
    updateProgress();
  });
  progress.hidden = false;
  showMarks();
  updateProgress();
});
