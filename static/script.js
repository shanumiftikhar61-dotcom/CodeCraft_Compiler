"use strict";

const samples = {
  counter: `// A loop, arithmetic, and output
int count = 1;
int total = 0;

while (count <= 5) {
    total = total + count;
    count = count + 1;
}

print("Sum from 1 to 5:");
print(total);
`,
  decisions: `// Branching with a comparison
int temperature = 18;

if (temperature >= 20) {
    print("A warm day");
} else {
    print("Bring a jacket");
}
`,
  strings: `// Mixed numeric types and string values
string greeting = "Hello";
float price = 3.5;
int quantity = 4;
float total = price * quantity;

print(greeting + ", CodeCraft!");
print(total);
`,
};

const editor = document.getElementById("source-code");
const lineNumbers = document.getElementById("line-numbers");
const sampleSelect = document.getElementById("sample-select");
const compileButton = document.getElementById("compile-button");
const statusLabel = document.getElementById("compile-status");
const statusBadge = document.getElementById("status-badge");
const errorsBox = document.getElementById("errors");
const executionOutput = document.getElementById("execution-output");
const executionStatus = document.getElementById("execution-status");
const phasePanels = Object.fromEntries(
  [...document.querySelectorAll("[data-panel]")].map((panel) => [panel.dataset.panel, panel])
);

function updateEditorChrome() {
  const count = editor.value.split("\n").length;
  lineNumbers.textContent = Array.from({ length: count }, (_, index) => index + 1).join("\n");
  document.getElementById("source-count").textContent = `${editor.value.length} chars`;
}

function clearResults() {
  document.querySelectorAll(".output-panel").forEach((panel) => {
    panel.replaceChildren();
    const empty = document.createElement("div");
    empty.className = "empty-state";
    empty.textContent = "Compile a program to see this phase.";
    panel.append(empty);
  });
  errorsBox.replaceChildren();
  errorsBox.hidden = true;
  statusLabel.textContent = "Ready when you are";
  statusBadge.textContent = "READY";
  statusBadge.className = "status-badge";
  executionStatus.textContent = "Not run";
  executionStatus.className = "";
  executionOutput.textContent = "Program output will appear here after compilation.";
}

function addCell(row, value) {
  const cell = document.createElement("td");
  cell.textContent = value === null || value === undefined ? "" : String(value);
  row.append(cell);
}

function showTable(panel, headers, rows) {
  panel.replaceChildren();
  if (!rows.length) {
    const empty = document.createElement("div");
    empty.className = "empty-state";
    empty.textContent = "No entries.";
    panel.append(empty);
    return;
  }
  const table = document.createElement("table");
  table.className = "result-table";
  const head = document.createElement("thead");
  const headerRow = document.createElement("tr");
  headers.forEach((value) => {
    const cell = document.createElement("th");
    cell.scope = "col";
    cell.textContent = value;
    headerRow.append(cell);
  });
  head.append(headerRow);
  const body = document.createElement("tbody");
  rows.forEach((values) => {
    const row = document.createElement("tr");
    values.forEach((value) => addCell(row, value));
    body.append(row);
  });
  table.append(head, body);
  panel.append(table);
}

function showCode(panel, value) {
  panel.replaceChildren();
  const pre = document.createElement("pre");
  pre.className = "output-code";
  pre.textContent = value || "(no instructions)";
  panel.append(pre);
}

function showJson(panel, value) {
  showCode(panel, JSON.stringify(value, null, 2));
}

function showErrors(errors) {
  errorsBox.replaceChildren();
  if (!errors.length) {
    errorsBox.hidden = true;
    return;
  }
  errors.forEach((error) => {
    const item = document.createElement("p");
    item.className = "error-item";
    item.textContent = `Line ${error.line}, column ${error.column} · ${error.phase}: ${error.message}`;
    errorsBox.append(item);
  });
  errorsBox.hidden = false;
}

function renderResult(result) {
  statusLabel.textContent = result.success ? "Compilation completed" : "Compilation stopped";
  statusBadge.textContent = result.success ? "COMPILED" : "ERROR";
  statusBadge.className = `status-badge ${result.success ? "success" : "error"}`;
  showErrors(result.errors || []);

  showTable(phasePanels.tokens, ["Token", "Value", "Line", "Column"],
    (result.tokens || []).filter((token) => token.type !== "EOF")
      .map((token) => [token.type, token.value, token.line, token.column]));
  if (result.ast) showJson(phasePanels.ast, result.ast);
  else showCode(phasePanels.ast, "Syntax tree is not available until parsing succeeds.");

  phasePanels.semantic.replaceChildren();
  const semanticMessage = document.createElement("p");
  semanticMessage.className = "semantic-message";
  semanticMessage.textContent = result.semantic
    ? result.semantic.message
    : "Semantic analysis has not run.";
  phasePanels.semantic.append(semanticMessage);
  if (result.semantic && result.semantic.declarations) {
    const detail = document.createElement("pre");
    detail.textContent = JSON.stringify(result.semantic.declarations, null, 2);
    phasePanels.semantic.append(detail);
  }
  showTable(phasePanels.symbols, ["Name", "Type", "Scope", "Value", "Initialized"],
    (result.symbols || []).map((symbol) =>
      [symbol.name, symbol.type, symbol.scope, symbol.value, symbol.initialized ? "yes" : "no"]));
  showCode(phasePanels.intermediate, (result.intermediate_code || []).join("\n"));

  phasePanels.optimized.replaceChildren();
  if (result.optimizations && result.optimizations.length) {
    const list = document.createElement("ul");
    list.className = "optimization-list";
    result.optimizations.forEach((message) => {
      const item = document.createElement("li");
      item.textContent = message;
      list.append(item);
    });
    phasePanels.optimized.append(list);
  }
  const optimizedCode = document.createElement("pre");
  optimizedCode.className = "output-code";
  optimizedCode.textContent = (result.optimized_code || []).join("\n") || "(no instructions)";
  phasePanels.optimized.append(optimizedCode);
  showCode(phasePanels.generated, result.generated_code);

  if (result.execution && result.execution.success) {
    executionStatus.textContent = `Ran safely · ${result.execution.steps} steps`;
    executionStatus.className = "success";
    executionOutput.textContent = result.execution.output.length
      ? result.execution.output.join("\n")
      : "(program produced no output)";
  } else if (result.execution && result.execution.error) {
    const error = result.execution.error;
    executionStatus.textContent = `Stopped at line ${error.line}`;
    executionStatus.className = "error";
    executionOutput.textContent = `${error.phase}: ${error.message}`;
  } else {
    executionStatus.textContent = "Not run";
    executionStatus.className = "";
    executionOutput.textContent = "Fix compilation errors to run this program.";
  }
}

document.querySelectorAll(".tab-button").forEach((button) => {
  button.addEventListener("click", () => {
    document.querySelectorAll(".tab-button").forEach((tab) => {
      const active = tab === button;
      tab.classList.toggle("active", active);
      tab.setAttribute("aria-selected", String(active));
    });
    Object.entries(phasePanels).forEach(([name, panel]) => {
      const active = name === button.dataset.tab;
      panel.hidden = !active;
      panel.classList.toggle("active", active);
    });
  });
});

editor.addEventListener("input", updateEditorChrome);
editor.addEventListener("scroll", () => { lineNumbers.scrollTop = editor.scrollTop; });
sampleSelect.addEventListener("change", () => {
  editor.value = samples[sampleSelect.value];
  updateEditorChrome();
});
document.getElementById("clear-button").addEventListener("click", () => {
  editor.value = "";
  updateEditorChrome();
  clearResults();
});
document.getElementById("reset-button").addEventListener("click", () => {
  editor.value = samples[sampleSelect.value];
  updateEditorChrome();
  clearResults();
});
compileButton.addEventListener("click", async () => {
  compileButton.disabled = true;
  compileButton.querySelector("span").textContent = "Compiling…";
  errorsBox.hidden = true;
  try {
    const response = await fetch("/api/compile", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ source: editor.value }),
    });
    const result = await response.json();
    if (!response.ok) {
      showErrors([{ line: 1, column: 1, phase: "Request", message: result.error || "Request failed." }]);
      statusLabel.textContent = "Request could not be compiled";
      statusBadge.textContent = "ERROR";
      statusBadge.className = "status-badge error";
      return;
    }
    renderResult(result);
  } catch (_error) {
    showErrors([{ line: 1, column: 1, phase: "Network", message: "Could not reach the compiler. Is the Flask server running?" }]);
    statusLabel.textContent = "Compiler unavailable";
    statusBadge.textContent = "OFFLINE";
    statusBadge.className = "status-badge error";
  } finally {
    compileButton.disabled = false;
    compileButton.querySelector("span").textContent = "Compile program";
  }
});

editor.value = samples[sampleSelect.value];
updateEditorChrome();