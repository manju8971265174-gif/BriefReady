"use strict";

const $ = (id) => document.getElementById(id);
const GROUPS = ["confirmed", "unclear", "missing"];
const SAMPLE = "I need an e-commerce website with a modern design. Users should be able to buy products. Make it secure and complete it soon.";
const ENGINE_OFFLINE = "offline-rules";

let brief = null;
let engine = "";
let maxChars = 8000;

// ---------- storage helpers (private windows may block localStorage) ----------
function readLocal(key) {
  try { return localStorage.getItem(key); } catch { return null; }
}
function writeLocal(key, value) {
  try { localStorage.setItem(key, value); } catch { /* ignore */ }
}
function makeToken() {
  const bytes = crypto.getRandomValues(new Uint8Array(16));
  return Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
}
const ownerToken = readLocal("briefready.token") || makeToken();
writeLocal("briefready.token", ownerToken);

// ---------- server calls ----------
async function api(path, options = {}) {
  let response;
  try {
    response = await fetch(path, {
      ...options,
      headers: { "Content-Type": "application/json", "X-Owner-Token": ownerToken },
    });
  } catch {
    throw new Error("Cannot reach the BriefReady server. Is it running, and are you connected?");
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(data.error || `Request failed (${response.status}).`);
    error.canUseDemo = data.can_use_demo;
    throw error;
  }
  return data;
}

function setStatus(message, isError = false) {
  $("status").textContent = message;
  $("status").className = isError ? "error" : "muted";
}

async function analyze(useDemo = false) {
  const text = $("requestText").value.trim();
  $("demoBtn").hidden = true;
  if (text.length < 10) return setStatus("Please paste the client's request first.", true);
  if (text.length > maxChars) return setStatus(`Too long: the limit is ${maxChars} characters.`, true);

  $("analyzeBtn").disabled = true;
  $("results").hidden = true;
  brief = null;
  setStatus("Analysing… this can take up to a minute.");
  try {
    const data = await api("/api/analyze", { method: "POST", body: JSON.stringify({ text, demo: useDemo }) });
    showBrief(data.brief, data.engine);
    setStatus("Done. Review the brief below.");
    $("results").scrollIntoView({ behavior: "smooth" });
  } catch (error) {
    setStatus(error.message, true);
    $("demoBtn").hidden = !error.canUseDemo;
  } finally {
    $("analyzeBtn").disabled = false;
  }
}

// ---------- drawing the editable brief ----------
// textContent / value are used everywhere, so AI or client text is never run as HTML.
function el(tag, props = {}) {
  return Object.assign(document.createElement(tag), props);
}

function autoSize(area) {
  area.style.height = "auto";
  area.style.height = `${area.scrollHeight + 2}px`;
}

function editor(value, label, onInput) {
  const area = el("textarea", { rows: 1, value });
  area.setAttribute("aria-label", label);
  area.addEventListener("input", () => { onInput(area.value); autoSize(area); });
  return area;
}

function removeButton(list, index) {
  const button = el("button", { type: "button", className: "remove", textContent: "✕" });
  button.setAttribute("aria-label", "Remove item");
  button.addEventListener("click", () => { list.splice(index, 1); render(); });
  return button;
}

function renderGroup(group) {
  const box = $(group);
  box.replaceChildren();
  brief[group].forEach((item, index) => {
    const row = el("div", { className: "item" });
    const line = el("div", { className: "item-line" });
    line.append(editor(item.text, `${group} item`, (v) => { item.text = v; }), removeButton(brief[group], index));
    row.append(line);
    if (item.evidence) row.append(el("p", { className: "evidence", textContent: `From request: “${item.evidence}”` }));
    if (item.why) row.append(el("p", { className: "why", textContent: item.why }));

    const move = el("select", { className: "move" });
    move.setAttribute("aria-label", "Move to another group");
    GROUPS.forEach((g) => move.append(el("option", { value: g, textContent: `In: ${g}`, selected: g === group })));
    move.addEventListener("change", () => {
      brief[group].splice(index, 1);
      const moved = { ...item };
      if (move.value === "missing") delete moved.evidence; // missing items carry no evidence
      brief[move.value].push(moved);
      render();
    });
    row.append(move);
    box.append(row);
  });
  if (!brief[group].length) box.append(el("p", { className: "muted small", textContent: "Nothing here." }));
  box.parentElement.querySelector(".count").textContent = `(${brief[group].length})`;
}

function renderList(key) {
  const box = $(key);
  box.replaceChildren();
  brief[key].forEach((entry, index) => {
    const line = el("div", { className: "item item-line" });
    if (key === "deliverables") {
      const tick = el("input", { type: "checkbox", checked: entry.done });
      tick.setAttribute("aria-label", "Agreed");
      tick.addEventListener("change", () => { entry.done = tick.checked; });
      line.append(tick);
    }
    line.append(editor(entry.text, key, (v) => { entry.text = v; }), removeButton(brief[key], index));
    box.append(line);
  });
}

function renderContradictions() {
  const box = $("contradictions");
  box.hidden = !brief.contradictions.length;
  box.replaceChildren(el("h2", { textContent: "⚠ Conflicting requirements" }));
  brief.contradictions.forEach((item) => {
    const row = el("div", { className: "item" });
    row.append(el("div", { textContent: item.description }));
    item.evidence.forEach((phrase) => row.append(el("p", { className: "evidence", textContent: `“${phrase}”` })));
    box.append(row);
  });
}

function render() {
  GROUPS.forEach(renderGroup);
  renderList("questions");
  renderList("deliverables");
  renderContradictions();
  document.querySelectorAll("#results textarea").forEach(autoSize);
}

// Questions and deliverables become objects so they can be edited in place.
function toEditable(data) {
  const wrap = (x) => (typeof x === "string" ? { text: x, done: false } : x);
  return {
    ...data,
    questions: (data.questions || []).map(wrap),
    deliverables: (data.deliverables || []).map(wrap),
    contradictions: data.contradictions || [],
    confirmed: data.confirmed || [],
    unclear: data.unclear || [],
    missing: data.missing || [],
  };
}

function showBrief(data, usedEngine) {
  brief = toEditable(data);
  engine = usedEngine || brief.engine || "";
  brief.engine = engine;
  $("engineBadge").textContent = engine === ENGINE_OFFLINE ? "Offline keyword draft (not AI)" : `AI draft · ${engine}`;
  $("title").value = brief.project_title || "";
  $("summary").value = brief.summary || "";
  $("actionStatus").textContent = "";
  $("results").hidden = false; // must be visible before heights are measured
  render();
}

// ---------- export ----------
function toText() {
  const lines = [`PROJECT BRIEF: ${brief.project_title}`, "", brief.summary || ""];
  const section = (heading, rows) => {
    if (rows.length) lines.push("", heading, ...rows);
  };
  const item = (i) => `- ${i.text}${i.evidence ? ` (client wrote: "${i.evidence}")` : ""}`;
  section("CONFIRMED", brief.confirmed.map(item));
  section("UNCLEAR", brief.unclear.map(item));
  section("MISSING", brief.missing.map((i) => `- ${i.text}`));
  section("CONFLICTS", brief.contradictions.map((c) => `- ${c.description}`));
  section("QUESTIONS FOR THE CLIENT", brief.questions.map((q, n) => `${n + 1}. ${q.text}`));
  section("DELIVERABLES CHECKLIST", brief.deliverables.map((d) => `[${d.done ? "x" : " "}] ${d.text}`));
  lines.push("", "Draft for discussion; not agreed scope until confirmed by the client.");
  return lines.join("\n");
}

async function copy(text) {
  try {
    await navigator.clipboard.writeText(text);
  } catch {
    // Phones opening http://192.168.x.x have no clipboard API, so use the old way.
    const area = el("textarea", { value: text });
    document.body.append(area);
    area.select();
    const ok = document.execCommand("copy");
    area.remove();
    if (!ok) return ($("actionStatus").textContent = "Copy failed. Use Download instead.");
  }
  $("actionStatus").textContent = "Copied ✓";
}

function download() {
  const url = URL.createObjectURL(new Blob([toText()], { type: "text/plain;charset=utf-8" }));
  const link = el("a", { href: url, download: "project-brief.txt" });
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function fillPrintArea() {
  let area = $("printArea");
  if (!area) {
    area = el("div", { id: "printArea" });
    document.body.append(area);
  }
  area.textContent = brief ? toText() : $("requestText").value;
}

// ---------- saved briefs ----------
async function loadHistory() {
  try {
    const { briefs } = await api("/api/briefs");
    $("history").hidden = !briefs.length;
    $("historyList").replaceChildren(...briefs.map((saved) => {
      const row = el("li");
      const open = el("button", { type: "button", className: "open", textContent: `${saved.title} — ${new Date(saved.created_at).toLocaleDateString()}` });
      open.addEventListener("click", async () => {
        try {
          const data = await api(`/api/briefs/${saved.id}`);
          showBrief(data.brief);
          $("results").scrollIntoView({ behavior: "smooth" });
        } catch (error) { setStatus(error.message, true); }
      });
      const remove = el("button", { type: "button", textContent: "Delete" });
      remove.addEventListener("click", async () => {
        if (!confirm(`Delete "${saved.title}"?`)) return;
        try {
          await api(`/api/briefs/${saved.id}`, { method: "DELETE" });
          await loadHistory();
        } catch (error) { setStatus(error.message, true); }
      });
      row.append(open, remove);
      return row;
    }));
  } catch { /* history is optional */ }
}

async function save() {
  try {
    await api("/api/briefs", { method: "POST", body: JSON.stringify({ brief }) });
    $("actionStatus").textContent = "Saved ✓";
    await loadHistory();
  } catch (error) {
    $("actionStatus").textContent = error.message;
  }
}

// ---------- wiring ----------
function updateCounter() {
  $("counter").textContent = `${$("requestText").value.length} / ${maxChars} characters`;
}

$("requestText").addEventListener("input", updateCounter);
$("sampleBtn").addEventListener("click", () => { $("requestText").value = SAMPLE; updateCounter(); });
$("analyzeBtn").addEventListener("click", () => analyze(false));
$("demoBtn").addEventListener("click", () => analyze(true));
$("clearBtn").addEventListener("click", () => {
  $("requestText").value = "";
  brief = null;
  $("results").hidden = true;
  $("demoBtn").hidden = true;
  setStatus("");
  updateCounter();
});
$("title").addEventListener("input", (e) => { if (brief) brief.project_title = e.target.value; });
$("summary").addEventListener("input", (e) => { if (brief) brief.summary = e.target.value; });
document.querySelectorAll("[data-add]").forEach((button) => {
  button.addEventListener("click", () => {
    const key = button.dataset.add;
    brief[key].push({ text: "", done: false });
    render();
    const areas = $(key).querySelectorAll("textarea");
    areas[areas.length - 1].focus();
  });
});
$("copyBtn").addEventListener("click", () => copy(toText()));
$("copyQuestionsBtn").addEventListener("click", () => copy(brief.questions.map((q, n) => `${n + 1}. ${q.text}`).join("\n")));
$("downloadBtn").addEventListener("click", download);
$("printBtn").addEventListener("click", () => { fillPrintArea(); window.print(); });
window.addEventListener("beforeprint", fillPrintArea);
$("saveBtn").addEventListener("click", save);

(async function start() {
  updateCounter();
  if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {});
  try {
    const health = await api("/api/health");
    maxChars = health.max_chars;
    updateCounter();
    if (!health.ai_configured) {
      $("modeNotice").textContent = "Offline demo mode: no API key is set, so results come from simple keyword rules, not AI.";
      $("modeNotice").hidden = false;
    }
    if (health.saving) {
      $("saveBtn").hidden = false;
      await loadHistory();
    }
  } catch (error) {
    setStatus(error.message, true);
  }
})();
