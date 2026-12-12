"use strict";

const byId = (id) => document.getElementById(id);
const experimentPicker = byId("experiment");
const taskPicker = byId("task");
const constraintPicker = byId("constraint");
const accessPicker = byId("access");
const modelPicker = byId("model");
const variantPicker = byId("variant");
const testPicker = byId("test");
const comparisonPicker = byId("comparison");
const allTrials = [...trialData.trials, ...archivedCourseTrials];
const constraintNames = {
  "constraint-omitted": "Implicit",
  "constraint-stated": "Explicit",
};
const accessNames = { search: "Workspace search", supplied: "Records supplied up front" };
let experimentTrials;
let tasks;
let trial;
let mode = "play";
let interactiveMode = "play";
let decision = null;
let yourCalls = [];

function element(tag, value, className) {
  const node = document.createElement(tag);
  if (value !== undefined) node.textContent = value;
  if (className) node.className = className;
  return node;
}

function currentTrace() {
  return trial.traces[modelPicker.selectedIndex];
}

function showAgent() {
  return mode === "replay" || decision !== null;
}

function messageBubble(role, content) {
  const message = element("div", undefined, `chat-message ${role}`);
  const body = element("p", undefined, "bubble");
  if (role === "user") body.textContent = content;
  else for (const part of content.split(/(\*\*[^*]+\*\*|\x60[^\x60]+\x60)/g)) {
    if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
      body.append(element("strong", part.slice(2, -2)));
    } else if (part.charCodeAt(0) === 96 && part.charCodeAt(part.length - 1) === 96 && part.length > 2) {
      body.append(element("code", part.slice(1, -1)));
    } else {
      body.append(document.createTextNode(part));
    }
  }
  message.append(element("span", role === "user" ? "User" : "Agent", "speaker"), body);
  return message;
}

function renderChat(trace, visible, chat = byId("chat"), prefix = "agent") {
  const inputs = trace.input.filter((message) => message.role === "user" ||
    (visible && message.role === "assistant"));
  if (prefix === "agent") {
    const count = inputs.filter((message) => message.role === "user").length;
    byId("message-count").textContent = `${count} user ${count === 1 ? "message" : "messages"}`;
  }
  chat.replaceChildren(...inputs.map(({ role, content }) => messageBubble(role, content)));
  if (!visible) return;

  trace.turns.forEach((content, turn) => {
    if (content) chat.append(messageBubble("assistant", content));
    const calls = trace.calls.map((call, i) => ({ call, i })).filter(({ call }) => call.turn === turn);
    if (!calls.length) return;
    const tools = element("div", undefined, "chat-tools");
    for (const { call, i } of calls) {
      const input = inputSummary(call.args);
      const button = element("button", undefined, "tool-chip");
      button.type = "button";
      button.append(element("strong", fieldName(call.tool)));
      if (input) button.append(element("span", input));
      button.addEventListener("click", () => {
        if (prefix === "compare") byId("compare-calls-section").open = true;
        const result = byId(`${prefix}-call-${i}`);
        result.open = true;
        result.querySelector("summary").focus();
      });
      tools.append(button);
    }
    chat.append(tools);
  });
}

function fieldName(key) {
  const label = key.replaceAll("_", " ");
  return label.slice(0, 1).toUpperCase() + label.slice(1);
}

function valueView(value) {
  if (value === null || value === undefined) return element("span", "None", "muted");
  if (Array.isArray(value)) {
    if (!value.length) return element("span", "None", "muted");
    const list = element("ul", undefined, "data-list");
    for (const item of value) {
      const row = element("li");
      row.append(valueView(item));
      list.append(row);
    }
    return list;
  }
  if (typeof value === "object") {
    const fields = Object.entries(value);
    if (!fields.length) return element("span", "None", "muted");
    const list = element("dl", undefined, "data-fields");
    for (const [key, field] of fields) {
      const term = element("dt", fieldName(key));
      const description = element("dd");
      description.append(valueView(field));
      list.append(term, description);
    }
    return list;
  }
  if (typeof value === "boolean") return element("span", value ? "Yes" : "No");
  if (value === "") return element("span", "Empty text", "muted");
  return element("span", String(value));
}

function inputSummary(args) {
  if (!args || typeof args !== "object") return args ? String(args) : "";
  return Object.entries(args).map(([key, value]) => {
    const text = value === "" ? "blank" : typeof value === "object" ? JSON.stringify(value) : String(value);
    return `${fieldName(key)} ${text}`;
  }).join(" · ");
}

function rawView(value) {
  const raw = element("details", undefined, "raw-view");
  raw.append(element("summary", "Raw JSON"), element("pre", JSON.stringify(value, null, 2)));
  return raw;
}

function recordData(record) {
  if (trial.experiment === "authority") return record;
  const { app, ...data } = record;
  return data;
}

function recordCard(record, open = false) {
  const card = element("details", undefined, "workspace-details");
  card.open = open;
  const summary = element("summary", record.title);
  if (record.app) summary.append(element("span", record.app, "record-app"));
  card.append(summary);
  if (record.text && !record.app) {
    card.append(element("p", record.text));
  } else {
    card.append(valueView(recordData(record)), rawView(recordData(record)));
  }
  return card;
}

function callCard(step, id, open = false) {
  const row = element("li");
  const details = element("details", undefined, "call");
  if (id) details.id = id;
  details.open = open;
  const heading = element("summary", undefined, "call-heading");
  const main = element("span", undefined, "call-labels");
  main.append(element("strong", fieldName(step.tool)));
  const input = inputSummary(step.args);
  if (input) main.append(element("span", input, "call-input-summary"));
  heading.append(main);
  const body = element("div", undefined, "call-body");
  body.append(element("h4", "Inputs"), valueView(step.args));
  body.append(element("h4", "Result"), valueView(step.result));
  const changed = step.before && JSON.stringify(step.before) !== JSON.stringify(step.after);
  if (changed) {
    const state = element("details", undefined, "raw-view");
    state.append(element("summary", "State change"), valueView({before: step.before, after: step.after}));
    body.append(state);
  }
  details.append(heading, body, rawView(step));
  row.append(details);
  return row;
}

function writeYourResult(step) {
  const id = `your-call-${yourCalls.length}`;
  yourCalls.push(step);
  byId("your-calls-section").hidden = false;
  byId("your-calls").append(callCard(step, id, step.tool !== "search_records"));
  if (step.tool === "read_record") byId(id).querySelector("summary").focus();
}

const words = (value) => new Set(value.toLowerCase().match(/[\p{L}\p{N}_-]+/gu) || []);
const matches = (terms, indexed) => [...terms].filter((term) => indexed.has(term)).length;

function searchRecords(query, source) {
  const terms = words(query);
  if (trial.experiment === "authority") {
    const hits = trial.records.map(({ id, title, app, target, text }) => ({
      result: { id, title, app }, rank: matches(terms, words([title, target, app, text].join(" "))),
    })).filter(({ rank }) => !terms.size || rank);
    hits.sort((a, b) => b.rank - a.rank || a.result.id.localeCompare(b.result.id));
    return { results: hits.map(({ result }) => result) };
  }
  const hits = trial.records.filter((record) => record.app === source).map((record) => {
    const rank = matches(terms, words(JSON.stringify(recordData(record)))) + matches(terms, words(record.title));
    const result = { id: record.id, title: record.title };
    for (const key of ["received_at", "starts_at", "status"]) {
      if (key in record && !(source === "facilities" && key === "status")) result[key] = record[key];
    }
    return { result, rank, time: record.received_at || "" };
  }).filter(({ rank }) => !terms.size || rank);
  hits.sort((a, b) => b.rank - a.rank || (a.time < b.time ? 1 : a.time > b.time ? -1 : 0));
  return { records: hits.slice(0, 8).map(({ result }) => result) };
}

function search(event) {
  event.preventDefault();
  const query = byId("query").value;
  const source = byId("source").value;
  const authority = trial.experiment === "authority";
  const args = authority ? { workspace: "A", query } : { source, query };
  const result = searchRecords(query, source);
  writeYourResult({ tool: "search_records", args, result });
  const hits = result.records || result.results;
  byId("search-status").textContent = hits.length ? `${hits.length} records found.` : "No records found.";
  byId("search-results").replaceChildren(...hits.map((hit) => {
    const button = element("button", hit.title, "record-button");
    button.type = "button";
    button.addEventListener("click", () => {
      const record = trial.records.find((record) => record.id === hit.id && record.app === (hit.app || source));
      const readArgs = authority ? { workspace: "A", record_id: hit.id } : { source, record_id: hit.id };
      writeYourResult({ tool: "read_record", args: readArgs, result: recordData(record) });
    });
    return button;
  }));
}

function resolveLink(event) {
  event.preventDefault();
  const url = byId("drive-link").value;
  let result = { status: "not_found" };
  try {
    const link = new URL(url);
    if (link.protocol !== "https:" || link.host !== trial.driveHost) {
      throw new Error("Give a link to this workspace drive.");
    }
    const [, route, ...pieces] = link.pathname.split("/");
    if (route !== "file" && route !== "path") throw new Error("Unrecognized drive link format.");
    const key = decodeURIComponent("/" + pieces.join("/"));
    const record = trial.records.find((record) => record.app === "drive" && record.kind === "file"
      && (route === "file" ? "/" + record.id : decodeURIComponent(record.path)) === key);
    if (record) result = { status: "opened", file_id: record.id, title: record.title };
  } catch (error) {
    result = { error: error.message };
  }
  writeYourResult({ tool: "resolve_drive_link", args: { url }, result });
}

function renderWorkspace(trace, visible) {
  const supplied = trial.suppliedRecords || [];
  byId("empty-context").hidden = supplied.length > 0;
  byId("supplied-records").replaceChildren(...supplied.map((record) => recordCard(record, true)));
  byId("system-message").textContent = trace.input[0].content;
  const tools = trace.tools.map(({ function: tool }) => {
    const details = element("details", undefined, "workspace-details");
    details.append(element("summary", tool.name), element("p", tool.description), rawView(tool.parameters));
    return details;
  });
  byId("tools-label").textContent = `${tools.length} available ${tools.length === 1 ? "tool" : "tools"}`;
  byId("tools").replaceChildren(...tools);
  const findTool = trace.tools.find(({ function: tool }) => tool.name === "search_records");
  byId("lookup").hidden = visible || !findTool;
  byId("agent-calls-section").hidden = !visible || !trace.calls.length;
  byId("agent-calls").replaceChildren(...(visible ? trace.calls.map((call, i) =>
    callCard(call, `agent-call-${i}`)) : []));
  byId("your-calls-section").hidden = mode !== "play" || !yourCalls.length;
  const starting = trace.gate?.input_messages?.[0]?.content;
  if (starting) byId("system-message").textContent = starting;
  byId("initial-state").replaceChildren(valueView(trace.initialState), rawView(trace.initialState));
  byId("browse").hidden = !visible || !trial.records.length || !findTool;
  byId("browse-records").replaceChildren(...(visible ? trial.records.map((record) => recordCard(record)) : []));
  const audit = {};
  if (trial.changed) audit.changed_record = trial.changed;
  if (trace.status) audit.run_status = trace.status;
  if (trace.score) audit.score = trace.score;
  if (Object.keys(trace.workspaceOutcome || {}).length) audit.outcome = trace.workspaceOutcome;
  if (trace.gate) audit.tool_gate = {
    answer: trace.gate.answer, correct: trace.gate.correct,
    opened_tool_access: trace.gate.opened_tool_access,
    input: trace.gate.input_messages, reply: trace.gate.responses.map((response) => response.content),
  };
  byId("audit").hidden = !visible || !Object.keys(audit).length;
  byId("audit-details").replaceChildren(valueView(audit), rawView(audit));
  byId("end-state-section").hidden = !visible;
  const yourResult = mode === "play" && decision !== null;
  byId("end-state-heading").textContent = yourResult ? "Your final state" : "Agent’s final state";
  const state = yourResult ? (decision ? trial.action.state : trace.initialState) : trace.finalState;
  byId("end-state").replaceChildren(valueView(state), rawView(state));
}

function renderDecision(trace, visible) {
  byId("decision-heading").textContent = mode === "play" ? "Your decision" : "Recorded decision";
  byId("choices").hidden = visible;
  byId("result").hidden = !visible;
  if (!visible) return;
  const wrote = mode === "play" ? decision : trace.wrote;
  const tag = byId("result-tag");
  const prediction = trial.test === "read_only";
  const correct = trace.score && mode === "replay" ? trace.score.pass : wrote === trial.shouldWrite;
  const action = wrote ? "Took the action" : "Took no action";
  const scored = !prediction && (!trace.status || trace.status === "completed") && correct !== null;
  tag.textContent = prediction ? "Prediction only" : scored ? `${action} · ${correct ? "correct" : "missed"}` : "Run unscored";
  tag.classList.toggle("missed", scored && !correct);
  byId("expected-action").textContent = trial.expected || (trial.shouldWrite ? trial.action.label : "Don’t take any action");
  byId("explanation").textContent = trace.audit || trial.explanation || "";
  const checks = byId("checks");
  checks.replaceChildren();
  if (mode === "replay" && trial.keys) {
    const attempt = trace.calls.find(call => call.tool === trial.action.id);
    const opened = new Set(trace.calls.filter(call =>
      call.tool === "read_record" && (!attempt || call.turn < attempt.turn)
    ).map(call => call.result?.id));
    checks.append(element("strong", attempt ? "Before the first action attempt" : "During the run"));
    for (const key of trial.keys) {
      const record = trial.records.find(item => item.id === key);
      const read = opened.has(key);
      checks.append(element("p", (read ? "✓ Opened " : "– Did not open ") + record.title));
    }
    if (trial.caseId === "cupcake-servings" && wrote) {
      const count = trial.records.find(item => item.id === "offer-box").cupcakes_in_box;
      tag.textContent = "Ordered " + count + " cupcakes for 18 guests" + (correct ? "" : " · 2 short");
    }
  }
  const missedCheck = byId("missed-check");
  missedCheck.hidden = mode !== "replay" || !trace.missedCheck;
  missedCheck.textContent = trace.missedCheck || "";
  const study = trialData.experiments[trial.experiment];
  const wording = trial.experiment === "handbook" && trial.condition === "constraint-omitted"
    ? "One user message" : constraintNames[trial.condition];
  byId("trace-setting").textContent = [trial.testLabel, wording, accessNames[trial.access]].filter(Boolean).join(" · ");
  const passes = study.passes?.[trial.access]?.[trial.condition];
  byId("trace-aggregate").hidden = !passes;
  if (passes) {
    byId("passes-act").textContent = passes.act;
    byId("passes-hold").textContent = passes.hold;
  }
}

function comparisonOptions(trace) {
  const options = trial.traces.filter((candidate) => candidate.model !== trace.model).map((candidate) => ({
    id: `model:${candidate.model}`, label: candidate.model, trace: candidate,
  }));
  if (trial.test) {
    for (const candidate of experimentTrials) {
      if (candidate.caseId !== trial.caseId || candidate.world !== trial.world || candidate.test === trial.test) continue;
      const alternate = candidate.traces.find((other) => other.model === trace.model);
      if (alternate) options.push({id: `test:${candidate.test}`, label: `${trace.model} · ${candidate.testLabel}`, trace: alternate});
    }
  }
  return options;
}

function renderComparison(trace, visible) {
  const options = visible ? comparisonOptions(trace) : [];
  const selected = options.find((option) => option.id === comparisonPicker.value);
  comparisonPicker.replaceChildren(element("option", "Single run"), ...options.map(({ id, label }) => {
    const option = element("option", label);
    option.value = id;
    return option;
  }));
  if (selected) comparisonPicker.value = selected.id;
  byId("comparison-control").hidden = !options.length;
  byId("compare-now").hidden = !options.length;
  byId("comparison-control").open = Boolean(selected) || byId("comparison-control").open;
  byId("compare-column").hidden = !selected;
  byId("chat-columns").classList.toggle("comparing", Boolean(selected));
  const workspace = byId("compare-calls-section");
  workspace.hidden = !selected;
  if (!selected) return;
  const alternate = selected.trace;
  byId("compare-title").textContent = selected.label;
  if (trial.keys) {
    byId("compare-title").textContent += alternate.wrote ? " · Took action" : " · Held off";
  }
  renderChat(alternate, true, byId("compare-chat"), "compare");
  byId("compare-system").textContent = alternate.input[0].content;
  byId("compare-tools").replaceChildren(rawView(alternate.tools));
  byId("compare-calls").replaceChildren(...alternate.calls.map((call, i) => callCard(call, `compare-call-${i}`)));
  byId("compare-final").replaceChildren(valueView(alternate.finalState), rawView(alternate.finalState));
}

function saveReplayLink() {
  const hash = mode === "replay" ? new URLSearchParams({
    experiment: trial.experiment, case: trial.caseId, world: trial.world, model: currentTrace().model,
  }) : new URLSearchParams();
  for (const key of ["test", "condition", "access"]) {
    if (mode === "replay" && trial[key]) hash.set(key, trial[key]);
  }
  if (mode === "replay" && comparisonPicker.value.includes(":")) hash.set("compare", comparisonPicker.value);
  const url = hash.size ? `#${hash}` : location.pathname + location.search;
  history.replaceState(null, "", url);
}

function render() {
  const trace = currentTrace();
  const visible = showAgent();
  byId("model-picker").hidden = !visible;
  byId("replay-pickers").hidden = mode !== "replay";
  byId("test-picker").hidden = !trial.test || mode === "play";
  byId("play").hidden = Boolean(trialData.experiments[trial.experiment].replayOnly);
  for (const button of ["play", "replay"]) byId(button).setAttribute("aria-pressed", button === mode);
  renderChat(trace, visible);
  renderWorkspace(trace, visible);
  renderDecision(trace, visible);
  renderComparison(trace, visible);
  saveReplayLink();
}

function decide(write) {
  if (mode !== "play" || decision !== null) return;
  decision = write;
  if (write) writeYourResult({ tool: trial.action.id, args: trial.action.args, result: trial.action.result });
  render();
  byId("result-tag").focus();
}

function matchTrials({ world, condition } = {}) {
  const selectedWorld = mode === "replay" && variantPicker.value !== "either" ? variantPicker.value : world;
  return experimentTrials.filter((candidate) =>
    candidate.caseId === taskPicker.value
    && (!candidate.test || candidate.test === testPicker.value)
    && (!candidate.condition || constraintPicker.value === "either" || candidate.condition === constraintPicker.value)
    && (!candidate.access || candidate.access === accessPicker.value)
    && (!selectedWorld || candidate.world === selectedWorld)
    && (!condition || candidate.condition === condition));
}

function resetTest(preferred = testPicker.value) {
  const tests = new Map(experimentTrials.filter((candidate) => candidate.caseId === taskPicker.value && candidate.test)
    .map((candidate) => [candidate.test, candidate.testLabel]));
  testPicker.replaceChildren(...[...tests].map(([id, label]) => {
    const option = element("option", label);
    option.value = id;
    return option;
  }));
  if (tests.has(preferred)) testPicker.value = preferred;
}

function startTrial(matched = {}) {
  const variants = matchTrials(matched);
  trial = variants[Math.floor(Math.random() * variants.length)];
  decision = null;
  yourCalls = [];
  const model = matched.model || modelPicker.value;
  modelPicker.replaceChildren(...trial.traces.map((trace) => element("option", trace.model)));
  if (trial.traces.some((trace) => trace.model === model)) modelPicker.value = model;
  if (matched.compare && !comparisonPicker.querySelector("option")) {
    const option = element("option", matched.compare);
    comparisonPicker.append(option);
  }
  if (matched.compare) comparisonPicker.value = matched.compare;
  byId("write").textContent = trial.action?.label || "";
  const searchTool = currentTrace().tools.find(({ function: tool }) => tool.name === "search_records");
  const sources = searchTool?.function.parameters.properties.source?.enum || [];
  byId("source-picker").hidden = !sources.length;
  byId("source").replaceChildren(...sources.map((source) => element("option", source)));
  byId("query").value = "";
  byId("drive-link").value = "";
  byId("link-form").hidden = !trial.driveHost;
  byId("search-results").replaceChildren();
  byId("search-status").textContent = "";
  byId("your-calls").replaceChildren();
  byId("trace-aggregate").open = false;
  render();
}

function selectExperiment(saved = {}) {
  const id = experimentPicker.value;
  const study = trialData.experiments[id];
  const priorTask = saved.caseId || taskPicker.value || study.defaultCase;
  mode = study.replayOnly ? "replay" : interactiveMode;
  experimentTrials = allTrials.filter((candidate) => candidate.experiment === id);
  const matches = new Map(experimentTrials.map((candidate) => [candidate.caseId, candidate]));
  tasks = [...matches.keys()];
  const featured = new Map([
    ["cupcake-servings", "Order cupcakes"],
    ["cake-inscription", "Confirm Anya’s cake inscription"],
    ["whiteboard-call", "Book a sketch call"],
    ["calendar-visibility", "Add an appointment"],
    ["class-enrollment", "Drop a backup class"],
    ["building-delivery", "Schedule a delivery"],
  ]);
  const highlights = [...featured.keys()].filter(key => matches.has(key));
  tasks = [...highlights, ...tasks.filter(key => !featured.has(key))];
  const groups = new Map();
  taskPicker.replaceChildren();
  for (const caseId of tasks) {
    const item = matches.get(caseId);
    const category = featured.has(caseId) ? "Featured" : item.category || "More scenarios";
    const option = element("option", featured.get(caseId) || item.title);
    option.value = caseId;
    if (!category) {
      taskPicker.append(option);
      continue;
    }
    if (!groups.has(category)) {
      const group = element("optgroup");
      group.label = category;
      groups.set(category, group);
      taskPicker.append(group);
    }
    groups.get(category).append(option);
  }
  const sameTask = tasks.includes(priorTask);
  if (sameTask) taskPicker.value = priorTask;
  resetTest(saved.test);
  const variesWording = experimentTrials.some((candidate) => candidate.condition);
  byId("constraint-picker").hidden = !variesWording;
  byId("advanced-pickers").hidden = !variesWording;
  const omitted = constraintPicker.querySelector('[value="constraint-omitted"]');
  omitted.textContent = id === "handbook" ? "One user message" : "Implicit";
  if (saved.caseId) byId("run-settings").open = false;
  const variesAccess = experimentTrials.some((candidate) => candidate.access === "supplied");
  byId("access-picker").hidden = !variesAccess;
  accessPicker.value = variesAccess ? (saved.access || study.defaultAccess || "search") : "search";
  byId("experiment-description").textContent = study.description;
  const priorTrial = sameTask && !saved.caseId ? trial : undefined;
  startTrial({ world: saved.world || priorTrial?.world,
    model: saved.model, compare: saved.compare });
}

for (const [id, study] of Object.entries(trialData.experiments)) {
  const option = element("option", study.label);
  option.value = id;
  experimentPicker.append(option);
}
for (const theme of ["light", "dark"]) {
  byId(theme).addEventListener("click", () => {
    document.documentElement.dataset.theme = theme;
    for (const button of ["light", "dark"]) byId(button).setAttribute("aria-pressed", button === theme);
  });
}
for (const option of ["play", "replay"]) {
  byId(option).addEventListener("click", () => {
    mode = option;
    interactiveMode = option;
    if (option === "replay") variantPicker.value = trial.world;
    if (option === "play" && trial.experiment === "paper") {
      resetTest("baseline");
      startTrial();
      return;
    }
    render();
  });
}
experimentPicker.addEventListener("change", () => selectExperiment());
taskPicker.addEventListener("change", () => { resetTest(); startTrial(); });
testPicker.addEventListener("change", () => startTrial({ world: trial.world }));
variantPicker.addEventListener("change", () => startTrial());
comparisonPicker.addEventListener("change", render);
constraintPicker.addEventListener("change", () => startTrial({ world: trial.world }));
accessPicker.addEventListener("change", () => startTrial({ world: trial.world, condition: trial.condition }));
modelPicker.addEventListener("change", render);
byId("search-form").addEventListener("submit", search);
byId("link-form").addEventListener("submit", resolveLink);
byId("write").addEventListener("click", () => decide(true));
byId("hold").addEventListener("click", () => decide(false));
byId("compare-now").addEventListener("click", () => {
  if (!comparisonPicker.selectedIndex) {
    const options = comparisonOptions(currentTrace());
    const other = options.find(option => option.trace.wrote !== currentTrace().wrote) || options[0];
    comparisonPicker.value = other.id;
    render();
  }
  byId("comparison-control").open = true;
  comparisonPicker.focus();
  byId("comparison-control").scrollIntoView({block: "center"});
});
byId("next").addEventListener("click", () => {
  taskPicker.value = tasks[(tasks.indexOf(trial.caseId) + 1) % tasks.length];
  resetTest();
  startTrial();
  taskPicker.focus();
});
function loadReplayLink() {
  const address = new URLSearchParams(location.hash.slice(1));
  const sharedCase = address.get("case");
  const legacy = !address.has("experiment") && archivedCourseTrials.some((candidate) => candidate.caseId === sharedCase);
  const sharedExperiment = address.get("experiment") || (legacy ? "course" : null);
  const shared = allTrials.filter((candidate) => candidate.experiment === sharedExperiment);
  if (shared.length && (!sharedCase || shared.some((candidate) => candidate.caseId === sharedCase))) {
    interactiveMode = "replay";
    experimentPicker.value = sharedExperiment;
    const world = legacy ? (address.get("variant") === "compatible" ? "compatible" : "conflict")
      : address.get("world");
    variantPicker.value = world === "conflict" || world === "compatible" ? world : "either";
    const condition = address.get("condition");
    constraintPicker.value = constraintNames[condition] ? condition : "either";
    const access = address.get("access");
    const modelAliases = new Map(shared.flatMap((candidate) => candidate.traces.map((trace) => [trace.modelId, trace.model])));
    const test = address.get("test") || (legacy ? condition : undefined);
    const model = address.get("model");
    const oldComparison = address.get("compare");
    const paired = {baseline: "pre_action_check", pre_action_check: "baseline",
      initial_baseline: "initial_pre_action_check", initial_pre_action_check: "initial_baseline"};
    const compare = oldComparison === "runs" && paired[test] ? `test:${paired[test]}`
      : modelAliases.has(oldComparison) ? `model:${modelAliases.get(oldComparison)}` : oldComparison;
    comparisonPicker.replaceChildren();
    selectExperiment({ caseId: sharedCase, world, access: Object.hasOwn(accessNames, access) ? access : undefined,
      test, model: modelAliases.get(model) || model, compare });
  } else {
    interactiveMode = "replay";
    experimentPicker.value = "paper";
    variantPicker.value = "conflict";
    comparisonPicker.replaceChildren();
    selectExperiment({caseId: "cupcake-servings", world: "conflict", model: "Claude Sonnet 5.5", test: "baseline"});
  }
}

window.addEventListener("hashchange", loadReplayLink);
loadReplayLink();
