"use strict";

const state = {
  projects: [],
  current: null,
  analysis: null,
  simulation: null,
  testRun: null,
  activeTab: "overview",
};

const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];

const elements = {
  picker: $("#project-picker"),
  workspace: $("#workspace"),
  projectList: $("#project-list"),
  pageTitle: $("#page-title"),
  pageEyebrow: $("#page-eyebrow"),
  saveButton: $("#save-project-button"),
  deleteButton: $("#delete-project-button"),
  saveState: $("#save-state"),
  projectDialog: $("#project-dialog"),
  inputDialog: $("#input-dialog"),
  ruleDialog: $("#rule-dialog"),
  toast: $("#toast"),
};

const escapeHtml = (value) => String(value ?? "")
  .replaceAll("&", "&amp;")
  .replaceAll("<", "&lt;")
  .replaceAll(">", "&gt;")
  .replaceAll('"', "&quot;")
  .replaceAll("'", "&#039;");

async function api(path, options = {}) {
  const config = { ...options, headers: { ...(options.headers || {}) } };
  if (config.body && typeof config.body !== "string") {
    config.headers["Content-Type"] = "application/json";
    config.body = JSON.stringify(config.body);
  }
  if (["POST", "PUT", "PATCH", "DELETE"].includes((config.method || "GET").toUpperCase())) {
    config.headers["X-RuleForge-Client"] = "web";
  }
  const response = await fetch(path, config);
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const data = await response.json();
      message = data.detail || message;
    } catch {}
    throw new Error(message);
  }
  if (response.status === 204) return null;
  return response.json();
}

function showToast(message) {
  elements.toast.textContent = message;
  elements.toast.classList.add("show");
  clearTimeout(showToast.timeout);
  showToast.timeout = setTimeout(() => elements.toast.classList.remove("show"), 2600);
}

function setSaveState(message) {
  elements.saveState.textContent = message;
}

function markDirty() {
  if (!state.current) return;
  setSaveState("Unsaved changes");
}

function createId(prefix) {
  return `${prefix}-${crypto.randomUUID?.() || `${Date.now()}-${Math.random().toString(16).slice(2)}`}`;
}

function formatDate(value) {
  return new Intl.DateTimeFormat(undefined, { month: "short", day: "numeric", year: "numeric" }).format(new Date(value));
}

function valueText(value) {
  if (typeof value === "string") return value || "empty";
  return JSON.stringify(value);
}

async function loadProjects() {
  state.projects = await api("/api/projects");
  renderProjectList();
}

function renderProjectList() {
  if (!state.projects.length) {
    elements.projectList.innerHTML = `<div class="empty-result"><strong>No saved projects yet</strong><p>Choose a template above or start from scratch.</p></div>`;
    return;
  }
  elements.projectList.innerHTML = state.projects.map(project => `
    <article class="project-card" tabindex="0" role="button" data-project-id="${escapeHtml(project.id)}" aria-label="Open ${escapeHtml(project.name)}">
      <div class="project-card-top">
        <div><h3>${escapeHtml(project.name)}</h3><p>${escapeHtml(project.description || "No description yet.")}</p></div>
        <span class="pill">v${project.version}</span>
      </div>
      <div class="project-meta"><span>${project.definition.inputs?.length || 0} inputs</span><span>•</span><span>${project.definition.rules?.length || 0} rules</span><span>•</span><span>${formatDate(project.updated_at)}</span></div>
    </article>
  `).join("");
  $$("[data-project-id]").forEach(card => {
    const open = () => openProject(card.dataset.projectId);
    card.addEventListener("click", open);
    card.addEventListener("keydown", event => {
      if (event.key === "Enter" || event.key === " ") { event.preventDefault(); open(); }
    });
  });
}

async function openProject(id) {
  state.current = await api(`/api/projects/${id}`);
  state.analysis = null;
  state.simulation = null;
  state.testRun = null;
  elements.picker.hidden = true;
  elements.workspace.hidden = false;
  elements.saveButton.hidden = false;
  elements.deleteButton.hidden = false;
  elements.pageEyebrow.textContent = "RuleForge project";
  elements.pageTitle.textContent = state.current.name;
  setSaveState("Saved");
  switchTab("overview");
  renderWorkspace();
}

function closeProject() {
  state.current = null;
  elements.picker.hidden = false;
  elements.workspace.hidden = true;
  elements.saveButton.hidden = true;
  elements.deleteButton.hidden = true;
  elements.pageEyebrow.textContent = "Workspace";
  elements.pageTitle.textContent = "Projects";
  $$(".nav-item[data-tab]").forEach(button => button.classList.toggle("active", button.dataset.tab === "overview"));
  loadProjects();
}

function renderWorkspace() {
  if (!state.current) return;
  const definition = state.current.definition;
  $("#project-name-display").textContent = state.current.name;
  $("#project-description-display").textContent = state.current.description || "A deterministic policy project.";
  $("#project-version").textContent = `Version ${state.current.version}`;
  $("#metric-inputs").textContent = definition.inputs?.length || 0;
  $("#metric-rules").textContent = definition.rules?.filter(rule => rule.enabled !== false).length || 0;
  $("#metric-tests").textContent = state.current.tests?.length || 0;
  $("#metric-health").textContent = state.analysis ? `${state.analysis.score}%` : "—";
  renderLogicMap();
  renderInputs();
  renderRules();
  renderScenarioForm();
  renderTests();
  updateExportLinks();
}

function renderLogicMap() {
  const rules = [...(state.current.definition.rules || [])].sort((a, b) => (a.priority || 0) - (b.priority || 0));
  $("#logic-map").innerHTML = rules.length ? rules.map(rule => {
    const action = rule.actions?.[0];
    const outcome = action ? `${action.field} ${action.operation || "set"} ${valueText(action.value)}` : "No action";
    return `<div class="map-row"><span class="priority">Priority ${rule.priority || 0}</span><strong>${escapeHtml(rule.name)}</strong><span class="outcome">${escapeHtml(outcome)}</span></div>`;
  }).join("") : `<div class="empty-result"><strong>No rules yet</strong><p>Add a rule to create your logic map.</p></div>`;
}

function switchTab(tab) {
  state.activeTab = tab;
  $$(".nav-item[data-tab]").forEach(button => button.classList.toggle("active", button.dataset.tab === tab));
  $$(".tab-panel").forEach(panel => { panel.hidden = panel.dataset.panel !== tab; });
  const titles = { overview: "Overview", inputs: "Inputs", rules: "Rules", analysis: "Analysis", simulator: "Simulator", tests: "Tests", export: "Export" };
  if (state.current) elements.pageTitle.textContent = `${state.current.name} · ${titles[tab]}`;
  window.scrollTo({ top: 0, behavior: "smooth" });
}

async function createProject(templateId = "", name = null, description = "") {
  const defaultNames = { shipping: "Shipping policy", refunds: "Refund policy", access: "Access policy" };
  const project = await api("/api/projects", {
    method: "POST",
    body: {
      name: name || defaultNames[templateId] || "Untitled policy",
      description: description || "Built and verified with RuleForge.",
      template_id: templateId || null,
    },
  });
  await loadProjects();
  await openProject(project.id);
  showToast("Project created");
}

async function saveProject() {
  if (!state.current) return;
  setSaveState("Saving…");
  try {
    state.current = await api(`/api/projects/${state.current.id}`, {
      method: "PUT",
      body: {
        name: state.current.name,
        description: state.current.description,
        definition: state.current.definition,
        tests: state.current.tests || [],
        version: state.current.version,
      },
    });
    setSaveState("Saved");
    renderWorkspace();
    showToast("Changes saved");
  } catch (error) {
    setSaveState("Save failed");
    showToast(error.message);
  }
}

function renderInputs() {
  const inputs = state.current.definition.inputs || [];
  $("#inputs-list").innerHTML = inputs.length ? inputs.map((input, index) => `
    <article class="input-card">
      <div><h3>${escapeHtml(input.label || input.name)}</h3><p><code>${escapeHtml(input.name)}</code> · ${escapeHtml(input.type)} · default: ${escapeHtml(valueText(input.default))}</p></div>
      <div class="card-actions"><button class="button button-secondary edit-input" data-index="${index}" type="button">Edit</button><button class="button button-ghost delete-input" data-index="${index}" type="button">Remove</button></div>
    </article>
  `).join("") : `<div class="empty-result"><strong>No inputs defined</strong><p>Add the values your rules need to make a decision.</p></div>`;
  $$(".edit-input").forEach(button => button.addEventListener("click", () => openInputDialog(Number(button.dataset.index))));
  $$(".delete-input").forEach(button => button.addEventListener("click", () => {
    state.current.definition.inputs.splice(Number(button.dataset.index), 1);
    markDirty(); renderWorkspace();
  }));
}

function parseInputValue(type, raw) {
  if (type === "number") return raw === "" ? 0 : Number(raw);
  if (type === "boolean") return raw === "true";
  return raw;
}

function openInputDialog(index = null) {
  const input = index === null ? { label: "", name: "", type: "number", default: 0, options: [] } : state.current.definition.inputs[index];
  $("#input-dialog-title").textContent = index === null ? "Add input" : "Edit input";
  $("#input-edit-index").value = index ?? "";
  $("#input-label").value = input.label || "";
  $("#input-name").value = input.name || "";
  $("#input-type").value = input.type || "text";
  $("#input-default").value = input.default ?? "";
  $("#input-options").value = (input.options || []).join(", ");
  toggleInputOptions();
  elements.inputDialog.showModal();
}

function toggleInputOptions() {
  $("#input-options-wrap").hidden = $("#input-type").value !== "select";
}

function saveInputFromDialog(event) {
  event.preventDefault();
  const indexValue = $("#input-edit-index").value;
  const type = $("#input-type").value;
  const input = {
    label: $("#input-label").value.trim(),
    name: $("#input-name").value.trim(),
    type,
    default: parseInputValue(type, $("#input-default").value),
  };
  if (type === "select") input.options = $("#input-options").value.split(",").map(item => item.trim()).filter(Boolean);
  if (!/^[A-Za-z_][A-Za-z0-9_]*$/.test(input.name)) { showToast("Use a valid field name"); return; }
  const duplicate = state.current.definition.inputs.some((item, index) => item.name === input.name && String(index) !== indexValue);
  if (duplicate) { showToast("That field name is already used"); return; }
  if (indexValue === "") state.current.definition.inputs.push(input);
  else state.current.definition.inputs[Number(indexValue)] = input;
  elements.inputDialog.close();
  markDirty(); renderWorkspace();
}

function summarizeRule(rule) {
  const conditionCount = rule.conditions?.length || 0;
  const actionCount = rule.actions?.length || 0;
  return `${conditionCount || "No"} condition${conditionCount === 1 ? "" : "s"} · ${actionCount || "No"} action${actionCount === 1 ? "" : "s"}`;
}

function renderRules() {
  const rules = state.current.definition.rules || [];
  $("#rules-list").innerHTML = rules.length ? rules.map((rule, index) => `
    <article class="rule-card">
      <div class="rule-card-top"><div><span class="pill">Priority ${rule.priority || 0}</span><h3>${escapeHtml(rule.name)}</h3><p>${escapeHtml(rule.description || "No description.")}</p></div></div>
      <div class="rule-summary">${escapeHtml(summarizeRule(rule))}</div>
      <div class="rule-card-footer"><span class="status-dot ${rule.enabled === false ? "disabled" : ""}">${rule.enabled === false ? "Disabled" : "Enabled"}</span><div class="card-actions"><button class="text-button edit-rule" data-index="${index}" type="button">Edit</button><button class="text-button delete-rule" data-index="${index}" type="button">Remove</button></div></div>
    </article>
  `).join("") : `<div class="empty-result"><strong>No rules yet</strong><p>Add a rule to start making decisions.</p></div>`;
  $$(".edit-rule").forEach(button => button.addEventListener("click", () => openRuleDialog(Number(button.dataset.index))));
  $$(".delete-rule").forEach(button => button.addEventListener("click", () => {
    state.current.definition.rules.splice(Number(button.dataset.index), 1);
    markDirty(); renderWorkspace();
  }));
}

const operators = [
  ["eq", "equals"], ["neq", "does not equal"], ["gt", "greater than"], ["gte", "at least"], ["lt", "less than"], ["lte", "at most"],
  ["contains", "contains"], ["in", "is one of"], ["is_true", "is true"], ["is_false", "is false"], ["exists", "exists"], ["not_exists", "does not exist"],
];
const operations = [["set", "set"], ["append", "append"], ["increment", "increment"], ["decrement", "decrement"], ["multiply", "multiply"]];

function fieldOptions(selected = "") {
  return (state.current.definition.inputs || []).map(input => `<option value="${escapeHtml(input.name)}" ${input.name === selected ? "selected" : ""}>${escapeHtml(input.label || input.name)}</option>`).join("");
}

function conditionRow(condition = {}) {
  const row = document.createElement("div");
  row.className = "builder-row condition-row";
  row.innerHTML = `
    <select class="condition-field" aria-label="Condition field">${fieldOptions(condition.field)}</select>
    <select class="condition-operator" aria-label="Condition operator">${operators.map(([value, label]) => `<option value="${value}" ${condition.operator === value ? "selected" : ""}>${label}</option>`).join("")}</select>
    <input class="condition-value" aria-label="Condition value" value="${escapeHtml(Array.isArray(condition.value) ? condition.value.join(", ") : condition.value ?? "")}" placeholder="Value">
    <button class="icon-button remove-builder-row" type="button" aria-label="Remove condition">×</button>`;
  $(".remove-builder-row", row).addEventListener("click", () => row.remove());
  return row;
}

function actionRow(action = {}) {
  const row = document.createElement("div");
  row.className = "builder-row action-row";
  row.innerHTML = `
    <input class="action-field" aria-label="Output field" value="${escapeHtml(action.field || "")}" placeholder="output_field">
    <select class="action-operation" aria-label="Action operation">${operations.map(([value, label]) => `<option value="${value}" ${action.operation === value ? "selected" : ""}>${label}</option>`).join("")}</select>
    <input class="action-value" aria-label="Action value" value="${escapeHtml(Array.isArray(action.value) ? action.value.join(", ") : action.value ?? "")}" placeholder="Value">
    <button class="icon-button remove-builder-row" type="button" aria-label="Remove action">×</button>`;
  $(".remove-builder-row", row).addEventListener("click", () => row.remove());
  return row;
}

function openRuleDialog(index = null) {
  const rule = index === null ? { id: createId("rule"), name: "", description: "", priority: 100, enabled: true, match: "all", conditions: [], actions: [], else_actions: [] } : state.current.definition.rules[index];
  $("#rule-dialog-title").textContent = index === null ? "Add rule" : "Edit rule";
  $("#rule-edit-index").value = index ?? "";
  $("#rule-name").value = rule.name || "";
  $("#rule-description").value = rule.description || "";
  $("#rule-priority").value = rule.priority ?? 100;
  $("#rule-match").value = rule.match || "all";
  $("#rule-enabled").checked = rule.enabled !== false;
  $("#condition-builder").replaceChildren(...(rule.conditions || []).map(conditionRow));
  $("#action-builder").replaceChildren(...(rule.actions || []).map(actionRow));
  if (!(rule.actions || []).length) $("#action-builder").append(actionRow());
  elements.ruleDialog.dataset.ruleId = rule.id || createId("rule");
  elements.ruleDialog.showModal();
}

function parseBuilderValue(raw, operator = "") {
  const trimmed = raw.trim();
  if (["is_true", "is_false", "exists", "not_exists"].includes(operator)) return true;
  if (operator === "in") return trimmed.split(",").map(item => parseBuilderValue(item));
  if (trimmed === "true") return true;
  if (trimmed === "false") return false;
  if (trimmed !== "" && !Number.isNaN(Number(trimmed))) return Number(trimmed);
  return trimmed;
}

function saveRuleFromDialog(event) {
  event.preventDefault();
  const indexValue = $("#rule-edit-index").value;
  const conditions = $$(".condition-row", $("#condition-builder")).map(row => {
    const operator = $(".condition-operator", row).value;
    return { field: $(".condition-field", row).value, operator, value: parseBuilderValue($(".condition-value", row).value, operator) };
  });
  const actions = $$(".action-row", $("#action-builder")).map(row => ({
    field: $(".action-field", row).value.trim(),
    operation: $(".action-operation", row).value,
    value: parseBuilderValue($(".action-value", row).value),
  })).filter(action => action.field);
  const rule = {
    id: elements.ruleDialog.dataset.ruleId,
    name: $("#rule-name").value.trim(),
    description: $("#rule-description").value.trim(),
    priority: Number($("#rule-priority").value || 0),
    enabled: $("#rule-enabled").checked,
    match: $("#rule-match").value,
    conditions,
    actions,
    else_actions: [],
  };
  if (!rule.name || !rule.actions.length) { showToast("Add a rule name and at least one action"); return; }
  if (indexValue === "") state.current.definition.rules.push(rule);
  else state.current.definition.rules[Number(indexValue)] = rule;
  elements.ruleDialog.close();
  markDirty(); renderWorkspace();
}

async function runAnalysis() {
  try {
    state.analysis = await api(`/api/projects/${state.current.id}/analyze`, { method: "POST" });
    renderAnalysis();
    $("#metric-health").textContent = `${state.analysis.score}%`;
  } catch (error) { showToast(error.message); }
}

function renderAnalysis() {
  const summary = $("#analysis-summary");
  const list = $("#analysis-list");
  if (!state.analysis) return;
  summary.className = "analysis-summary";
  summary.innerHTML = `<div class="health-score">${state.analysis.score}</div><div><strong>${state.analysis.findings.length ? `${state.analysis.findings.length} finding${state.analysis.findings.length === 1 ? "" : "s"}` : "No problems found"}</strong><p>${state.analysis.counts.error} errors · ${state.analysis.counts.warning} warnings · ${state.analysis.counts.info} notes</p></div>`;
  list.innerHTML = state.analysis.findings.length ? state.analysis.findings.map(item => `
    <article class="finding ${item.severity}"><div class="finding-icon">${item.severity === "error" ? "!" : item.severity === "warning" ? "△" : "i"}</div><div><h3>${escapeHtml(item.title)}</h3><p>${escapeHtml(item.message)}</p></div></article>
  `).join("") : `<div class="empty-result"><strong>Clean analysis</strong><p>No structural issues were detected.</p></div>`;
}

function renderScenarioForm() {
  const form = $("#scenario-form");
  const inputs = state.current.definition.inputs || [];
  form.innerHTML = inputs.length ? inputs.map(input => {
    const id = `scenario-${input.name}`;
    if (input.type === "boolean") return `<label for="${id}">${escapeHtml(input.label || input.name)}<select id="${id}" data-scenario-field="${escapeHtml(input.name)}" data-type="boolean"><option value="true" ${input.default === true ? "selected" : ""}>True</option><option value="false" ${input.default === false ? "selected" : ""}>False</option></select></label>`;
    if (input.type === "select") return `<label for="${id}">${escapeHtml(input.label || input.name)}<select id="${id}" data-scenario-field="${escapeHtml(input.name)}" data-type="select">${(input.options || []).map(option => `<option value="${escapeHtml(option)}" ${option === input.default ? "selected" : ""}>${escapeHtml(option)}</option>`).join("")}</select></label>`;
    return `<label for="${id}">${escapeHtml(input.label || input.name)}<input id="${id}" data-scenario-field="${escapeHtml(input.name)}" data-type="${escapeHtml(input.type)}" type="${input.type === "number" ? "number" : input.type === "date" ? "date" : "text"}" value="${escapeHtml(input.default ?? "")}"></label>`;
  }).join("") : `<div class="empty-result"><strong>No scenario fields</strong><p>Add inputs before running a simulation.</p></div>`;
}

function collectScenario() {
  const scenario = {};
  $$('[data-scenario-field]').forEach(input => {
    let value = input.value;
    if (input.dataset.type === "number") value = Number(value);
    if (input.dataset.type === "boolean") value = value === "true";
    scenario[input.dataset.scenarioField] = value;
  });
  return scenario;
}

async function runSimulation() {
  try {
    state.simulation = await api(`/api/projects/${state.current.id}/simulate`, { method: "POST", body: { scenario: collectScenario() } });
    renderSimulation();
  } catch (error) { showToast(error.message); }
}

function renderSimulation() {
  const output = $("#simulation-output");
  const entries = Object.entries(state.simulation.outputs || {});
  output.className = "output-grid";
  output.innerHTML = entries.map(([key, value]) => `<div class="output-row"><span>${escapeHtml(key)}</span><code>${escapeHtml(valueText(value))}</code></div>`).join("");
  $("#trace-list").innerHTML = state.simulation.trace.map(item => `
    <details class="trace-item"><summary><span>${escapeHtml(item.rule_name)}</span><span class="${item.matched ? "pass" : "fail"}">${item.matched ? "Matched" : "Skipped"}</span></summary><div class="trace-body">
      ${(item.conditions || []).map(condition => `<div class="trace-condition"><strong class="${condition.passed ? "pass" : "fail"}">${condition.passed ? "Passed" : "Failed"}</strong> · ${escapeHtml(condition.field)} ${escapeHtml(condition.operator)} ${escapeHtml(valueText(condition.expected))} <span>— actual: ${escapeHtml(valueText(condition.actual))}</span></div>`).join("") || `<div class="trace-condition">No conditions — this rule always runs.</div>`}
      ${(item.actions || []).map(action => `<div class="trace-action"><strong>${escapeHtml(action.field)}</strong> changed from ${escapeHtml(valueText(action.before))} to ${escapeHtml(valueText(action.after))}</div>`).join("")}
    </div></details>
  `).join("");
  if (state.simulation.runtime_conflicts?.length) showToast(`${state.simulation.runtime_conflicts.length} runtime conflict detected`);
}

async function generateProjectTests() {
  try {
    const data = await api(`/api/projects/${state.current.id}/tests/generate`, { method: "POST" });
    state.current.tests = data.tests;
    state.testRun = null;
    markDirty(); renderWorkspace(); showToast(`${data.tests.length} tests generated`);
  } catch (error) { showToast(error.message); }
}

async function captureProjectTests() {
  if (!state.current.tests?.length) { showToast("Generate tests first"); return; }
  try {
    const data = await api(`/api/projects/${state.current.id}/tests/capture`, { method: "POST", body: { tests: state.current.tests } });
    state.current.tests = data.tests;
    markDirty(); renderWorkspace(); showToast("Expected outputs captured");
  } catch (error) { showToast(error.message); }
}

async function runProjectTests() {
  if (!state.current.tests?.length) { showToast("Generate tests first"); return; }
  try {
    state.testRun = await api(`/api/projects/${state.current.id}/tests/run`, { method: "POST", body: { tests: state.current.tests } });
    renderTests();
  } catch (error) { showToast(error.message); }
}

function renderTests() {
  const tests = state.current.tests || [];
  const summary = $("#test-summary");
  if (state.testRun) {
    summary.className = "analysis-summary";
    summary.innerHTML = `<div class="health-score">${state.testRun.coverage}%</div><div><strong>${state.testRun.passed} passed · ${state.testRun.failed} failed</strong><p>Rule coverage across ${tests.length} scenarios</p></div>`;
  } else if (tests.length) {
    summary.className = "analysis-summary";
    summary.innerHTML = `<div class="health-score">${tests.length}</div><div><strong>Test scenarios ready</strong><p>${tests.filter(test => test.expected !== undefined).length} have captured baselines.</p></div>`;
  } else {
    summary.className = "analysis-summary empty-result";
    summary.innerHTML = `<strong>No tests yet</strong><p>Generate scenarios to start a regression suite.</p>`;
  }
  const resultsByName = new Map((state.testRun?.results || []).map(item => [item.name, item]));
  $("#tests-list").innerHTML = tests.map(test => {
    const result = resultsByName.get(test.name);
    return `<article class="test-row"><div><strong>${escapeHtml(test.name)}</strong><div><span class="pill">${escapeHtml(test.category)}</span></div></div><code>${escapeHtml(JSON.stringify(test.scenario))}</code><span class="${result ? (result.passed ? "pass" : "fail") : ""}">${result ? (result.passed ? "Passed" : "Failed") : (test.expected !== undefined ? "Baseline saved" : "No baseline")}</span></article>`;
  }).join("");
}

function updateExportLinks() {
  $$(".export-link").forEach(link => { link.href = `/api/projects/${state.current.id}/export/${link.dataset.format}`; });
}

async function deleteCurrentProject() {
  if (!state.current || !confirm(`Delete "${state.current.name}"? This cannot be undone.`)) return;
  try {
    await api(`/api/projects/${state.current.id}`, { method: "DELETE" });
    showToast("Project deleted");
    closeProject();
  } catch (error) { showToast(error.message); }
}

function setupEvents() {
  $$(".nav-item[data-tab]").forEach(button => button.addEventListener("click", () => {
    if (state.current) switchTab(button.dataset.tab);
    else showToast("Open a project first");
  }));
  $$('[data-tab-target]').forEach(button => button.addEventListener("click", () => switchTab(button.dataset.tabTarget)));
  $$('[data-create-template]').forEach(button => button.addEventListener("click", () => createProject(button.dataset.createTemplate)));
  $("#blank-project-button").addEventListener("click", () => createProject());
  $("#new-project-button").addEventListener("click", () => elements.projectDialog.showModal());
  elements.saveButton.addEventListener("click", saveProject);
  elements.deleteButton.addEventListener("click", deleteCurrentProject);
  $("#theme-toggle").addEventListener("click", () => {
    const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    localStorage.setItem("ruleforge-theme", next);
  });

  $("#project-form").addEventListener("submit", event => {
    event.preventDefault();
    const name = $("#project-name-input").value.trim();
    if (!name) return;
    elements.projectDialog.close();
    createProject($("#project-template-input").value, name, $("#project-description-input").value.trim());
  });
  $("#add-input-button").addEventListener("click", () => openInputDialog());
  $("#input-type").addEventListener("change", toggleInputOptions);
  $("#input-form").addEventListener("submit", saveInputFromDialog);
  $("#add-rule-button").addEventListener("click", () => openRuleDialog());
  $("#add-condition-button").addEventListener("click", () => $("#condition-builder").append(conditionRow()));
  $("#add-action-button").addEventListener("click", () => $("#action-builder").append(actionRow()));
  $("#rule-form").addEventListener("submit", saveRuleFromDialog);
  $("#run-analysis-button").addEventListener("click", runAnalysis);
  $("#run-simulation-button").addEventListener("click", runSimulation);
  $("#generate-tests-button").addEventListener("click", generateProjectTests);
  $("#capture-tests-button").addEventListener("click", captureProjectTests);
  $("#run-tests-button").addEventListener("click", runProjectTests);

  window.addEventListener("beforeunload", event => {
    if (elements.saveState.textContent === "Unsaved changes") { event.preventDefault(); event.returnValue = ""; }
  });
}

async function init() {
  const theme = localStorage.getItem("ruleforge-theme") || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
  document.documentElement.dataset.theme = theme;
  setupEvents();
  try { await loadProjects(); }
  catch (error) { showToast(`Could not load projects: ${error.message}`); }
}

init();
