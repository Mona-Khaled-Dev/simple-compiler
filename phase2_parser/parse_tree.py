TYPES = ["int", "float", "double"]

# Converts lexer tokens into CFG terminals
def get_terminal(token):
    if token["type"] == "IDENTIFIER":
        return "ID"

    if token["type"] == "CONSTANT":
        return "num"

    return token["lexeme"]

def create_nonterminal_node(name):
    return {
        "name": name,
        "lexeme": None,
        "children": []
    }

def create_terminal_node(name, token):
    return {
        "name": name,
        "lexeme": token["lexeme"],
        "children": []
    }

def current_terminal(parser):
    if parser["index"] >= len(parser["tokens"]):
        return None

    return get_terminal(parser["tokens"][parser["index"]])

def peek_terminal(parser, offset=0):
    position = parser["index"] + offset

    if position >= len(parser["tokens"]):
        return None

    return get_terminal(parser["tokens"][position])

# Checks whether the current token matches an expected terminal
def expect(parser, expected):
    if current_terminal(parser) != expected:
        if parser["index"] < len(parser["tokens"]):
            token = parser["tokens"][parser["index"]]
            raise ValueError(
                f"Expected '{expected}', but found '{token['lexeme']}' "
                f"at line {token['line']}, column {token['col']}"
            )
        raise ValueError(f"Expected '{expected}', but reached the end of input")

    token = parser["tokens"][parser["index"]]
    parser["index"] += 1

    if expected in ["ID", "num"]:
        return {
            "name": expected,
            "lexeme": None,
            "line": token["line"],
            "col": token["col"],
            "children": [{
                "name": token["lexeme"],
                "lexeme": token["lexeme"],
                "children": []
            }]
        }
    
    return {
        "name": token["lexeme"] if expected not in TYPES + ["for", "if", "return"] else expected,
        "lexeme": token["lexeme"],
        "children": []
    }

# type -> int | float | double
def expect_type(parser):
    terminal = current_terminal(parser)
    return expect(parser, terminal if terminal in TYPES else "int")

# program -> function program | λ
def parse_program(parser):
    node = create_nonterminal_node("program")

    if current_terminal(parser) is None:
        node["children"].append(create_nonterminal_node("λ"))
        return node

    node["children"].append(parse_function(parser))
    node["children"].append(parse_program(parser))

    return node

# function -> int ID ( params ) { body }
def parse_function(parser):
    node = create_nonterminal_node("function")

    node["children"].append(expect_type(parser))
    node["children"].append(expect(parser, "ID"))
    node["children"].append(expect(parser, "("))
    node["children"].append(parse_params(parser))
    node["children"].append(expect(parser, ")"))
    node["children"].append(expect(parser, "{"))
    node["children"].append(parse_body(parser))
    node["children"].append(expect(parser, "}"))

    return node

# params -> int ID paramtail | λ
def parse_params(parser):
    node = create_nonterminal_node("params")

    if current_terminal(parser) == ")":
        node["children"].append(create_nonterminal_node("λ"))
        return node

    node["children"].append(expect_type(parser))
    node["children"].append(expect(parser, "ID"))
    node["children"].append(parse_paramtail(parser))

    return node

# paramtail -> , int ID paramtail | λ
def parse_paramtail(parser):
    node = create_nonterminal_node("paramtail")

    if current_terminal(parser) != ",":
        node["children"].append(create_nonterminal_node("λ"))
        return node

    node["children"].append(expect(parser, ","))
    node["children"].append(expect_type(parser))
    node["children"].append(expect(parser, "ID"))
    node["children"].append(parse_paramtail(parser))

    return node

# body -> statement body | λ
def parse_body(parser):
    node = create_nonterminal_node("body")

    if current_terminal(parser) == "}":
        node["children"].append(create_nonterminal_node("λ"))
        return node

    node["children"].append(parse_statement(parser))
    node["children"].append(parse_body(parser))

    return node

# statement -> declaration | assignment ; | increment ;
#            | decrement ; | call ; | ifstmt | floop | return_stmt
def parse_statement(parser):
    node = create_nonterminal_node("statement")

    terminal = current_terminal(parser)

    if terminal in TYPES:
        node["children"].append(parse_declaration(parser))

    elif terminal == "ID":
        next_terminal = peek_terminal(parser, 1)

        if next_terminal == "=":
            node["children"].append(parse_assignment(parser))
            node["children"].append(expect(parser, ";"))

        elif next_terminal == "++":
            node["children"].append(parse_increment(parser))
            node["children"].append(expect(parser, ";"))

        elif next_terminal == "--":
            node["children"].append(parse_decrement(parser))
            node["children"].append(expect(parser, ";"))

        elif next_terminal == "(":
            node["children"].append(parse_call(parser))
            node["children"].append(expect(parser, ";"))

        else:
            raise ValueError(
                "Expected '=', '++', '--', or '(' after an identifier"
            )

    elif terminal == "if":
        node["children"].append(parse_ifstmt(parser))

    elif terminal == "for":
        node["children"].append(parse_floop(parser))

    elif terminal == "return":
        node["children"].append(parse_return_stmt(parser))

    else:
        raise ValueError(
            f"Unexpected token '{terminal}' in statement"
        )

    return node

# declaration -> int idlist ; | int ID = expression ;
def parse_declaration(parser):
    node = create_nonterminal_node("declaration")

    node["children"].append(expect_type(parser))

    if peek_terminal(parser, 1) == "=":
        node["children"].append(expect(parser, "ID"))
        node["children"].append(expect(parser, "="))
        node["children"].append(parse_expression(parser))

    else:
        node["children"].append(parse_idlist(parser))

    node["children"].append(expect(parser, ";"))

    return node

# idlist -> ID idlisttail
def parse_idlist(parser):
    node = create_nonterminal_node("idlist")

    node["children"].append(expect(parser, "ID"))
    node["children"].append(parse_idlisttail(parser))

    return node

# idlisttail -> , ID idlisttail | λ
def parse_idlisttail(parser):
    node = create_nonterminal_node("idlisttail")

    if current_terminal(parser) != ",":
        node["children"].append(create_nonterminal_node("λ"))
        return node

    node["children"].append(expect(parser, ","))
    node["children"].append(expect(parser, "ID"))
    node["children"].append(parse_idlisttail(parser))

    return node

# assignment -> ID = expression
def parse_assignment(parser):
    node = create_nonterminal_node("assignment")

    node["children"].append(expect(parser, "ID"))
    node["children"].append(expect(parser, "="))
    node["children"].append(parse_expression(parser))

    return node

# increment -> ID ++
def parse_increment(parser):
    node = create_nonterminal_node("increment")

    node["children"].append(expect(parser, "ID"))
    node["children"].append(expect(parser, "++"))

    return node

# decrement -> ID --
def parse_decrement(parser):
    node = create_nonterminal_node("decrement")

    node["children"].append(expect(parser, "ID"))
    node["children"].append(expect(parser, "--"))

    return node


# ifstmt -> if ( condition ) { body }
def parse_ifstmt(parser):
    node = create_nonterminal_node("ifstmt")

    node["children"].append(expect(parser, "if"))
    node["children"].append(expect(parser, "("))
    node["children"].append(parse_condition(parser))
    node["children"].append(expect(parser, ")"))
    node["children"].append(expect(parser, "{"))
    node["children"].append(parse_body(parser))
    node["children"].append(expect(parser, "}"))

    return node

# floop -> for ( assignment ; condition ; update ) { body }
def parse_floop(parser):
    node = create_nonterminal_node("floop")

    node["children"].append(expect(parser, "for"))
    node["children"].append(expect(parser, "("))
    node["children"].append(parse_assignment(parser))
    node["children"].append(expect(parser, ";"))
    node["children"].append(parse_condition(parser))
    node["children"].append(expect(parser, ";"))
    update_node = create_nonterminal_node("update")
    update_node["children"].append(parse_update(parser))
    node["children"].append(update_node)
    node["children"].append(expect(parser, ")"))
    node["children"].append(expect(parser, "{"))
    node["children"].append(parse_body(parser))
    node["children"].append(expect(parser, "}"))

    return node

# update -> increment | decrement | assignment
def parse_update(parser):
    terminal = peek_terminal(parser, 1)

    if terminal == "++":
        return parse_increment(parser)

    if terminal == "--":
        return parse_decrement(parser)

    if terminal == "=":
        return parse_assignment(parser)

    raise ValueError("Expected an increment, decrement, or assignment in update")

# condition -> operand op operand
def parse_condition(parser):
    node = create_nonterminal_node("condition")

    node["children"].append(parse_operand(parser))
    node["children"].append(parse_operator(parser))
    node["children"].append(parse_operand(parser))

    return node

# op -> < | > | <= | >= | == | !=
def parse_operator(parser):
    node = create_nonterminal_node("op")

    operator = current_terminal(parser)

    if operator not in ["<", ">", "<=", ">=", "==", "!="]:
        raise ValueError("Expected a comparison operator")

    node["children"].append(expect(parser, operator))

    return node

# The tree stays short, as before: empty tails (λ) are left out, and a term or operand
# with only one child is replaced by that child, so x = 5 gives expression -> num.

# expression -> term etail
def parse_expression(parser):
    node = create_nonterminal_node("expression")

    node["children"].append(parse_term(parser))
    tail = parse_tail(parser, "etail", ["+", "-"], parse_term)
    if tail is not None:
        node["children"].append(tail)

    return node

# term -> operand ttail
def parse_term(parser):
    node = create_nonterminal_node("term")

    node["children"].append(short_operand(parse_operand(parser)))
    tail = parse_tail(parser, "ttail", ["*", "/", "%"], lambda parser: short_operand(parse_operand(parser)))
    if tail is None:
        return node["children"][0]
    node["children"].append(tail)

    return node

# etail -> + term etail | - term etail | λ
# ttail -> * operand ttail | / operand ttail | % operand ttail | λ
def parse_tail(parser, name, operators, parse_next):
    operator = current_terminal(parser)

    if operator not in operators:
        return None

    node = create_nonterminal_node(name)
    node["children"].append(expect(parser, operator))
    node["children"].append(parse_next(parser))
    tail = parse_tail(parser, name, operators, parse_next)
    if tail is not None:
        node["children"].append(tail)

    return node

# An operand holding one thing (a number, a name or a call) is shown as that thing
def short_operand(node):
    return node["children"][0] if len(node["children"]) == 1 else node

# operand -> num | ID | call | ( expression )
def parse_operand(parser):
    node = create_nonterminal_node("operand")

    terminal = current_terminal(parser)

    if terminal == "num":
        node["children"].append(expect(parser, "num"))

    elif terminal == "ID":
        if peek_terminal(parser, 1) == "(":
            node["children"].append(parse_call(parser))
        else:
            node["children"].append(expect(parser, "ID"))

    elif terminal == "(":
        node["children"].append(expect(parser, "("))
        node["children"].append(parse_expression(parser))
        node["children"].append(expect(parser, ")"))

    else:
        raise ValueError("Expected an identifier, constant, or function call")

    return node

# call -> ID ( args )
def parse_call(parser):
    node = create_nonterminal_node("call")

    node["children"].append(expect(parser, "ID"))
    node["children"].append(expect(parser, "("))
    node["children"].append(parse_args(parser))
    node["children"].append(expect(parser, ")"))

    return node

# args -> expression argtail | λ
def parse_args(parser):
    node = create_nonterminal_node("args")

    if current_terminal(parser) == ")":
        node["children"].append(create_nonterminal_node("λ"))
        return node

    node["children"].append(parse_expression(parser))
    node["children"].append(parse_argtail(parser))

    return node


# argtail -> , expression argtail | λ
def parse_argtail(parser):
    node = create_nonterminal_node("argtail")

    if current_terminal(parser) != ",":
        node["children"].append(create_nonterminal_node("λ"))
        return node

    node["children"].append(expect(parser, ","))
    node["children"].append(parse_expression(parser))
    node["children"].append(parse_argtail(parser))

    return node

# return_stmt -> return expression ;
def parse_return_stmt(parser):
    node = create_nonterminal_node("return_stmt")

    node["children"].append(expect(parser, "return"))
    node["children"].append(parse_expression(parser))
    node["children"].append(expect(parser, ";"))

    return node

# Starts parsing and returns the tree and any syntax errors
def parse(tokens):
    parser = {
        "tokens": tokens,
        "index": 0
    }

    try:
        tree = parse_program(parser)

        if parser["index"] != len(tokens):
            token = tokens[parser["index"]]

            raise ValueError(
                f"Unexpected token '{token['lexeme']}' "
                f"at line {token['line']}, column {token['col']}"
            )

        return tree, []

    except ValueError as error:
        message = str(error)
        if "line" not in message and parser["index"] < len(tokens):   # add where the parser stopped
            token = tokens[parser["index"]]
            message += f" (found '{token['lexeme']}' at line {token['line']}, column {token['col']})"
        return None, [message]

def display_tree(node):
    import tkinter as tk

    def visible_children(current_node):
        return current_node["children"]

    def get_label(current_node):
        return current_node["name"]

    HORIZONTAL_GAP = 60
    VERTICAL_GAP = 60
    NODE_WIDTH = 60
    NODE_HEIGHT = 30

    positions = {}
    next_leaf_x = 0

    def calculate_positions(current_node, depth):
        nonlocal next_leaf_x
        children = visible_children(current_node)

        if not children:
            positions[id(current_node)] = (next_leaf_x, depth * VERTICAL_GAP)
            next_leaf_x += HORIZONTAL_GAP + NODE_WIDTH
            return

        for child in children:
            calculate_positions(child, depth + 1)

        first_child_x = positions[id(children[0])][0]
        last_child_x = positions[id(children[-1])][0]
        parent_x = (first_child_x + last_child_x) / 2

        positions[id(current_node)] = (parent_x, depth * VERTICAL_GAP)

    calculate_positions(node, 0)

    window = tk.Tk()
    window.title("Compiler - Parse Tree")
    window.geometry("1200x800")

    frame = tk.Frame(window)
    frame.pack(fill="both", expand=True)

    canvas = tk.Canvas(frame, background="white")
    horizontal_scrollbar = tk.Scrollbar(frame, orient="horizontal", command=canvas.xview)
    vertical_scrollbar = tk.Scrollbar(frame, orient="vertical", command=canvas.yview)
    canvas.configure(xscrollcommand=horizontal_scrollbar.set, yscrollcommand=vertical_scrollbar.set)

    horizontal_scrollbar.pack(side="bottom", fill="x")
    vertical_scrollbar.pack(side="right", fill="y")
    canvas.pack(side="left", fill="both", expand=True)

    def draw_edges(current_node):
        parent_x, parent_y = positions[id(current_node)]
        for child in visible_children(current_node):
            child_x, child_y = positions[id(child)]
            canvas.create_line(
                parent_x, parent_y + (NODE_HEIGHT / 2),
                child_x, child_y - (NODE_HEIGHT / 2),
                fill="black", width=1.5
            )
            draw_edges(child)

    def draw_nodes(current_node):
        center_x, center_y = positions[id(current_node)]
        label = get_label(current_node)
        current_node_width = max(NODE_WIDTH, len(label) * 9 + 15)

        # Color coding
        if label == "λ":
            fill_color = "#d9d9d9"  # Grey for lambda
        elif not visible_children(current_node):
            fill_color = "#e6ffe6"  # Green for ALL terminal leaves
        else:
            fill_color = "white"    # White for ALL internal nodes

        canvas.create_rectangle(
            center_x - (current_node_width / 2),
            center_y - (NODE_HEIGHT / 2),
            center_x + (current_node_width / 2),
            center_y + (NODE_HEIGHT / 2),
            fill=fill_color, outline="black", width=1.5
        )

        canvas.create_text(
            center_x, center_y,
            text=label, font=("Arial", 10, "bold"), fill="black"
        )

        for child in visible_children(current_node):
            draw_nodes(child)

    draw_edges(node)
    draw_nodes(node)

    canvas.update_idletasks()
    bbox = canvas.bbox("all")
    if bbox:
        canvas.configure(scrollregion=(bbox[0] - 50, bbox[1] - 50, bbox[2] + 50, bbox[3] + 50))

    canvas.xview_moveto(0)
    canvas.yview_moveto(0)
    canvas.bind_all("<MouseWheel>", lambda event: canvas.yview_scroll(int(-event.delta / 120), "units"))
    canvas.bind_all("<Shift-MouseWheel>", lambda event: canvas.xview_scroll(int(-event.delta / 120), "units"))
    window.mainloop()