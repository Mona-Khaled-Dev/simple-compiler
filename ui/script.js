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

// Load a source file into the editor
document.getElementById("fileInput").addEventListener("change", async event => {
    sourceCode.value = await event.target.files[0].text();
    updateLineCount();
});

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

// Show only the tab of the parser chosen in the dropdown
function updateParserTabs() {
    document.querySelectorAll(".parser-tab").forEach(tab => {
        tab.hidden = tab.dataset.parser !== parserSelect.value;
    });
    activateTab("tokens");
    resetResults();   // old results belong to the previous parser
}
parserSelect.addEventListener("change", updateParserTabs);
updateParserTabs();

// Pinch on a trackpad (or Ctrl + mouse wheel) over the tree zooms the tree, not the page
let treeZoom = 1;
function setTreeZoom(zoom) {
    const tree = document.querySelector("#treeOutput svg");
    if (!tree) return;
    const fitZoom = (document.getElementById("treeOutput").clientWidth - 24) / tree.getAttribute("width");   // whole tree just fits
    treeZoom = Math.min(Math.max(zoom, Math.min(fitZoom, 1)), 2);   // between "fits" and 200%
    tree.style.zoom = treeZoom;
}
document.getElementById("treeOutput").addEventListener("wheel", event => {
    if (!event.ctrlKey) return;   // a normal scroll still scrolls
    event.preventDefault();
    setTreeZoom(treeZoom * (event.deltaY < 0 ? 1.03 : 0.97));   // small steps: a pinch sends many of these
}, { passive: false });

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
        return `<div class="error-item"><strong>${escapeHtml(error.category ?? "")} · ${escapeHtml(location)}</strong>: ${escapeHtml(error.name ?? "")} ${escapeHtml(error.message ?? "")}</div>`;
    }).join("")}</div>`;
}

// Draws the tree like display_tree() in parse_tree.py:
// boxes joined by lines, green leaves, grey λ, each parent centred over its children.
function drawTree(tree) {
    if (!tree) return '<div class="empty-state">No parse tree available.</div>';
    let nextLeafX = 80;
    let deepestY = 0;

    function placeNode(node, y) {
        node.y = y;
        deepestY = Math.max(deepestY, y);
        if (node.children.length === 0) {
            node.x = nextLeafX;
            nextLeafX += 120;
            return;
        }
        node.children.forEach(child => placeNode(child, y + 60));
        node.x = (node.children[0].x + node.children[node.children.length - 1].x) / 2;
    }

    function drawNode(node) {
        const width = Math.max(60, node.name.length * 9 + 15);
        const kind = node.name === "λ" ? "lambda" : node.children.length === 0 ? "leaf" : "";   // colours are in style.css
        const lines = node.children.map(child =>
            `<line x1="${node.x}" y1="${node.y + 15}" x2="${child.x}" y2="${child.y - 15}"/>`
        ).join("");
        return `${lines}
            <rect class="${kind}" x="${node.x - width / 2}" y="${node.y - 15}" width="${width}" height="30"/>
            <text x="${node.x}" y="${node.y}" text-anchor="middle" dominant-baseline="central">${escapeHtml(node.name)}</text>
            ${node.children.map(drawNode).join("")}`;
    }

    placeNode(tree, 50);
    return `<svg width="${nextLeafX}" height="${deepestY + 70}">${drawNode(tree)}</svg>`;
}

// Draws the RMD one line per step: an arrow (with the rule used) under the word being expanded,
// a box around the words that replaced it, and highlights for non-terminals, keywords and numbers.
function drawDerivation(text) {
    if (!text) return "";
    const steps = [];
    for (const line of text.split("\n")) {
        if (line.trim() === "↓") {
            const step = steps[steps.length - 1];
            step.expanded = step.text.slice(0, line.indexOf("↓")).split(" ").length - 1;   // which word the arrow is under
        } else {
            steps.push({ text: line, words: line.split(" ") });
        }
    }

    // From the last line (all real code) backwards: a word is a non-terminal if it gets expanded later
    for (let number = steps.length - 1; number >= 0; number--) {
        const step = steps[number], next = steps[number + 1];
        step.isNonTerminal = step.words.map((word, index) => !!next && (index === step.expanded ||
            next.isNonTerminal[index < step.expanded ? index : index + next.words.length - step.words.length]));
    }

    return steps.map((step, number) => {
        const next = steps[number + 1], previous = steps[number - 1];
        const parts = step.words.map((word, index) => {
            let kind = step.isNonTerminal[index] ? "rmd-nonterminal"
                : ["int", "float", "double", "if", "for", "return"].includes(word) ? "rmd-keyword"
                : /^[0-9.]+$/.test(word) ? "rmd-number" : "";
            let rule = "";
            if (index === step.expanded) {
                const replacement = next.words.slice(index, index + next.words.length - step.words.length + 1).join(" ") || "λ";
                kind += " rmd-arrow";
                rule = ` data-rule="${escapeHtml(word + " → " + replacement)}"`;
            }
            return `<span class="${kind}"${rule}>${escapeHtml(word)}</span>`;
        });
        if (previous) {   // box the words that replaced the word expanded on the line above
            const start = previous.expanded, count = step.words.length - previous.words.length + 1;
            parts.splice(start, count, `<span class="rmd-new">${parts.slice(start, start + count).join(" ") || "λ"}</span>`);
        }
        return `<div class="rmd-step"><span class="rmd-step-number">${number + 1}</span><span>${parts.join(" ")}</span></div>`;
    }).join("");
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
    document.getElementById("derivationOutput").innerHTML = drawDerivation(data.derivation);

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

    document.getElementById("treeOutput").innerHTML = drawTree(data.parse_tree);
    setTreeZoom(treeZoom);   // a new tree keeps the current zoom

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

    if (data.parse_tree) {
        activateTab(parserSelect.value === "parse_tree" ? "tree" : parserSelect.value);
    } else if (data.status === "syntax_error") {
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