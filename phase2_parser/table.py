# Table output for the parsers. Everything is built from the parse tree, so it
# works with all three options in main.py.
#
#   display_parse_tree_table(tree)           node table             (option 1)
#   display_derivation_table(tree, "rightmost")  rightmost derivation (option 2)
#   display_derivation_table(tree, "leftmost")   leftmost derivation  (option 3, LL)


# ---- Reading the tree --------------------------------------------------------

def is_token_node(node):
    return node["name"] in ("ID", "num")


def is_leaf(node):
    return node["children"] == []


def expands(node):
    """True for non-terminals: the nodes that a production was applied to."""
    return not is_leaf(node) and not is_token_node(node)


def symbol_text(node):
    return node["name"]


def form_text(node):
    """How a node is written inside a sentential form."""
    if node["name"] == "λ":
        return ""
    if is_token_node(node):
        return node["children"][0]["lexeme"]
    if is_leaf(node):
        return node["name"]
    return f"<{node['name']}>"


# ---- Printing ----------------------------------------------------------------

def shorten(text, width):
    """Keep the start and the end of a long line, drop the middle (whole words only)."""
    if width is None or len(text) <= width:
        return text

    words = text.split(" ")
    head, tail = [], []
    head_room = (width - 3) * 2 // 5
    tail_room = width - 3 - head_room

    while words and len(" ".join(head + [words[0]])) <= head_room:
        head.append(words.pop(0))

    while words and len(" ".join([words[-1]] + tail)) <= tail_room:
        tail.insert(0, words.pop())

    return " ".join(head) + " … " + " ".join(tail)


def print_table(title, headers, rows):
    widths = [len(header) for header in headers]

    for row in rows:
        for position, cell in enumerate(row):
            widths[position] = max(widths[position], len(str(cell)))

    line = "-" * (sum(widths) + 2 * (len(headers) - 1))

    def format_row(cells):
        return "  ".join(str(cell).ljust(widths[position]) for position, cell in enumerate(cells)).rstrip()

    print("\n" + title)
    print(line)
    print(format_row(headers))
    print(line)

    for row in rows:
        print(format_row(row))

    print(line)


# ---- Parse tree as a node table ------------------------------------------------

def display_parse_tree_table(tree):
    rows = []

    def visit(node, parent_number):
        if is_leaf(node):
            return

        number = len(rows) + 1
        position = f"{node['line']}:{node['col']}" if "line" in node else "-"

        if is_token_node(node):
            rows.append([number, node["name"], parent_number, "", node["children"][0]["lexeme"], position])
            return

        children = " ".join(symbol_text(child) for child in node["children"])
        rows.append([number, node["name"], parent_number, children, "", position])

        for child in node["children"]:
            visit(child, number)

    visit(tree, "-")

    print_table("PARSE TREE TABLE", ["#", "Node", "Parent", "Children", "Token", "Line:Col"], rows)


# ---- Derivation tables -----------------------------------------------------------

def derivation_rows(tree, kind, width):
    """
    kind = "leftmost"  : the production order of a top-down (LL) parser
    kind = "rightmost" : the production order of a right-most derivation
    """
    form = [tree]
    rows = [[0, "(start)", shorten(form_text(tree), width)]]

    def visit(node):
        if not expands(node):
            return

        children = node["children"]
        index = next(i for i, item in enumerate(form) if item is node)
        form[index:index + 1] = [child for child in children if child["name"] != "λ"]

        production = node["name"] + " → " + " ".join(symbol_text(child) for child in children)
        text = " ".join(part for part in (form_text(item) for item in form) if part)
        rows.append([len(rows), production, shorten(text, width)])

        for child in (children if kind == "leftmost" else reversed(children)):
            visit(child)

    visit(tree)
    return rows


def display_derivation_table(tree, kind="leftmost", width=70):
    """width limits the sentential-form column; width=None shows it in full."""
    title = {
        "leftmost": "LEFTMOST DERIVATION (LL PARSER)",
        "rightmost": "RIGHT-MOST DERIVATION (RMD)",
    }[kind]

    rows = derivation_rows(tree, kind, width)
    print_table(title, ["Step", "Production", "Sentential form"], rows)
    print(f"{len(rows) - 1} productions applied.")


# ---- LL parser stack trace (Parser Stack / Input / Parser Action) ---------------

def input_symbols(tree):
    """The program's tokens, read left to right from the leaves of the tree."""
    symbols = []

    def collect(node):
        if node["name"] == "λ":
            return
        if is_token_node(node):
            symbols.append(node["children"][0]["lexeme"])
        elif is_leaf(node):
            symbols.append(node["name"])
        else:
            for child in node["children"]:
                collect(child)

    collect(tree)
    return symbols


def cut_words(words, width, suffix):
    """Join words, and when the text is too long keep the start and end with `suffix`."""
    text = " ".join(words)

    if width is None or len(text) <= width:
        return text + (suffix if suffix.strip() == "$" else "")

    kept = []
    for word in words:
        if len(" ".join(kept + [word])) > width - len(suffix) - 2:
            break
        kept.append(word)

    return " ".join(kept) + " …" + suffix


def ll_trace_rows(tree, width):
    stack = [tree]                 # index 0 is the top of the stack
    remaining = input_symbols(tree)
    rows = []

    while stack:
        node = stack[0]
        stack_text = cut_words([symbol_text(item) for item in stack], width, "")
        input_text = cut_words(remaining, width, " $") if remaining else "$"

        if expands(node):
            children = node["children"]
            rhs = " ".join(symbol_text(child) for child in children)
            rows.append([stack_text, input_text, f"Predict {node['name']} → {rhs}"])
            stack = [child for child in children if child["name"] != "λ"] + stack[1:]
        else:
            if is_token_node(node):
                action = f"Match {node['name']} ({remaining[0]})"
            else:
                action = f"Match {remaining[0]}"
            rows.append([stack_text, input_text, action])
            stack = stack[1:]
            remaining = remaining[1:]

    rows.append(["Empty", "$", "Accept"])
    return rows


def display_ll_trace_table(tree, width=48):
    """
    Parser stack trace like the one in the lecture notes (top of the stack on the left).
    width limits the Stack and Input columns; width=None shows them in full.
    """
    rows = ll_trace_rows(tree, width)
    print_table("LL PARSER (TOP-DOWN): PARSER STACK TRACE",
                ["Parser Stack", "Input", "Parser Action"], rows)

    predicts = sum(1 for row in rows if row[2].startswith("Predict"))
    matches = sum(1 for row in rows if row[2].startswith("Match"))
    print(f"{predicts} predictions, {matches} matches.")
    print("All tokens of the input were scanned and the stack is empty, so the program is legal (Accept).")
