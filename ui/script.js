const sourceCode = document.getElementById("sourceCode");
const runBtn = document.getElementById("runBtn");
const clearBtn = document.getElementById("clearBtn");
const parserSelect = document.getElementById("parserSelect");
const statusBadge = document.getElementById("statusBadge");
const message = document.getElementById("message");

function updateLineCount() {
    const count = sourceCode.value.split("\n").length;
    document.getElementById("lineCount").textContent = `${count} ${count === 1 ? "line" : "lines"}`;
}
sourceCode.addEventListener("input", updateLineCount);
updateLineCount();

clearBtn.addEventListener("click", () => {
    sourceCode.value = "";
    updateLineCount();
    resetResults();
});

function activateTab(tabName) {
    document.querySelectorAll(".tab").forEach(tab => {
        tab.classList.toggle("active", tab.dataset.tab === tabName);
    });
    document.querySelectorAll(".tab-content").forEach(panel => {
        panel.classList.toggle("active", panel.id === `tab-${tabName}`);
    });
}

document.querySelectorAll(".tab").forEach(button => {
    button.addEventListener("click", () => {
        activateTab(button.dataset.tab);
    });
});

function escapeHtml(value) {
    return String(value ?? "").replace(/[&<>"']/g, char => ({
        "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#039;"
    })[char]);
}

function table(headers, rows) {
    if (!rows || rows.length === 0) return '<div class="empty-state">No results.</div>';
    return `<table><thead><tr>${headers.map(h => `<th>${escapeHtml(h)}</th>`).join("")}</tr></thead>
        <tbody>${rows.map(row => `<tr>${row.map(cell => `<td>${escapeHtml(cell ?? "—")}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
}

function renderErrors(errors, emptyMessage) {
    if (!errors || errors.length === 0) return `<div class="success-text">${emptyMessage}</div>`;
    return `<div class="error-list">${errors.map(error => {
        if (typeof error === "string") return `<div class="error-item">${escapeHtml(error)}</div>`;
        const location = `Line ${error.line ?? "?"}, column ${error.col ?? "?"}`;
        return `<div class="error-item"><strong>${escapeHtml(location)}</strong>: ${escapeHtml(error.name ?? "")} ${escapeHtml(error.message ?? "")}</div>`;
    }).join("")}</div>`;
}

function renderTree(node) {
    if (!node) return '<div class="empty-state">No parse tree available.</div>';
    const label = node.lexeme !== undefined
        ? `${node.name}: ${node.lexeme}`
        : node.name;
    const detail = node.type ? ` <span class="tree-detail">[${escapeHtml(node.type)}]</span>` : "";
    const children = (node.children || []).filter(child => child && child.name !== "λ");
    return `<li><span class="tree-node">${escapeHtml(label)}</span>${detail}${
        children.length ? `<ul>${children.map(renderTree).join("")}</ul>` : ""
    }</li>`;
}

function renderQuads(items) {
    return table(["#", "Operation", "Argument 1", "Argument 2", "Result", "3AC"], (items || []).map(q =>
        [q.step, q.op, q.arg1, q.arg2, q.result, q.text]
    ));
}

function resetResults() {
    ["tokensOutput", "syntaxOutput", "semanticOutput", "symbolsOutput", "tacOutput", "beforeOutput", "afterOutput", "treeOutput"].forEach(id => {
        document.getElementById(id).innerHTML = '<div class="empty-state">Run the compiler to see results.</div>';
    });
    document.getElementById("derivationOutput").textContent = "";
    const llTraceEl = document.getElementById("llTraceOutput");
    if (llTraceEl) llTraceEl.innerHTML = "";
    const llSummaryEl = document.getElementById("llSummaryOutput");
    if (llSummaryEl) llSummaryEl.textContent = "";
    statusBadge.className = "status-badge idle";
    statusBadge.textContent = "Waiting to compile";
    message.textContent = "Run your program to see the compiler results.";
}

function showResult(data) {
    const success = data.status === "success";
    const failed = ["lexical_error", "syntax_error", "semantic_error", "internal_error"].includes(data.status);
    statusBadge.className = `status-badge ${success ? "success" : failed ? "error" : "idle"}`;
    statusBadge.textContent = success ? "Compilation successful" : data.status.replaceAll("_", " ");
    message.textContent = data.message || data.error || "";

    document.getElementById("tokensOutput").innerHTML = table(
        ["Lexeme", "Type", "Line", "Column"],
        (data.tokens || []).map(t => [t.lexeme, t.type, t.line, t.col])
    );

    const syntaxErrors = data.syntax_errors || [];
    document.getElementById("syntaxOutput").innerHTML =
        renderErrors(syntaxErrors, "No syntax errors. The program passed syntax analysis.");
    document.getElementById("derivationOutput").textContent = data.derivation || "";

    const llTraceEl = document.getElementById("llTraceOutput");
    if (llTraceEl) {
        llTraceEl.innerHTML = (data.ll_trace && data.ll_trace.length)
            ? table(
                ["Parser Stack", "Input", "Parser Action"],
                data.ll_trace.map(row => [row.stack, row.input, row.action])
              )
            : "";
    }

    const llSummaryEl = document.getElementById("llSummaryOutput");
    if (llSummaryEl) {
        llSummaryEl.textContent = data.ll_summary || "";
    }

    document.getElementById("treeOutput").innerHTML = data.parse_tree
        ? `<ul>${renderTree(data.parse_tree)}</ul>`
        : '<div class="empty-state">A parse tree is not available because syntax analysis did not pass.</div>';

    document.getElementById("semanticOutput").innerHTML =
        renderErrors(data.semantic_errors, "No semantic errors.");

    document.getElementById("symbolsOutput").innerHTML = table(
        ["Identifier", "Type", "Scope", "Parameter count"],
        (data.symbol_table || []).map(e => [e.identifier, e.type, e.scope, e.parameter_count])
    );

    document.getElementById("tacOutput").innerHTML = renderQuads(data.three_address_code);
    document.getElementById("beforeOutput").innerHTML = renderQuads(data.optimization_before);
    document.getElementById("afterOutput").innerHTML = renderQuads(data.optimized_code);

    if (data.error && data.status === "internal_error") {
        document.getElementById("syntaxOutput").innerHTML = `<div class="error-item">${escapeHtml(data.error)}</div>`;
    }

    if (parserSelect.value === "ll" || parserSelect.value === "rmd") {
        activateTab("syntax");
    }
}

runBtn.addEventListener("click", async () => {
    runBtn.disabled = true;
    runBtn.textContent = "Compiling...";
    statusBadge.className = "status-badge";
    statusBadge.textContent = "Running";
    message.textContent = "Sending source code to your Python compiler...";

    try {
        const response = await fetch("/compile", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                source: sourceCode.value,
                parser: parserSelect.value
            })
        });
        const data = await response.json();
        showResult(data);
    } catch (error) {
        statusBadge.className = "status-badge error";
        statusBadge.textContent = "Connection error";
        message.textContent = "Could not contact Flask. Make sure you started the server with python app.py.";
    } finally {
        runBtn.disabled = false;
        runBtn.innerHTML = "<span>▶</span> Run Compiler";
    }
});