from phase3_semantic.symbol_table import (
    create_symbol_table, open_scope, close_scope, current_scope_name,
    add_entry, find_entry, find_closed_entry
)


def identifier_name(id_node):
    return id_node["children"][0]["lexeme"]


def report(state, id_node, category, message):
    state["errors"].append({
        "category": category,
        "line": id_node["line"],
        "col": id_node["col"],
        "name": identifier_name(id_node),
        "message": message
    })


def list_items(node, item_name, tail_name):
    items = []

    for child in node["children"]:
        if child["name"] == item_name:
            items.append(child)
        elif child["name"] == tail_name:
            items = items + list_items(child, item_name, tail_name)

    return items


def declared_type(node):
    # The type keyword's text; the LL tree wraps it in a "type" node
    return node["children"][0]["name"] if node["name"] == "type" else node["name"]


def parameter_types(params_node):
    # Each parameter's type is the child just before its ID
    types = []
    for position, child in enumerate(params_node["children"]):
        if child["name"] == "ID":
            types.append(declared_type(params_node["children"][position - 1]))
        elif child["name"] == "paramtail":
            types = types + parameter_types(child)
    return types


def first_value(node):
    # The first ID or number inside a node, to point an error at
    if node["name"] in ["ID", "num"]:
        return node
    for child in node["children"]:
        found = first_value(child)
        if found is not None:
            return found
    return None


def plural(count, word):
    if count == 1:
        return f"1 {word}"
    return f"{count} {word}s"


# PASS 1: building the symbol table

def declare(state, id_node, entry_type, parameter_count=None):
    name = identifier_name(id_node)
    entry = add_entry(state["table"], name, entry_type, parameter_count)

    if entry is None:
        report(state, id_node, "Duplicate declaration", f"is declared twice in {current_scope_name(state['table'])}")
    else:
        id_node["entry"] = entry


def build_function(state, node):
    function_id = node["children"][1]
    params_node = node["children"][3]
    body_node = node["children"][6]

    parameters = list_items(params_node, "ID", "paramtail")

    declare(state, function_id, "function", len(parameters))

    state["current_function"] = identifier_name(function_id)
    state["block_counts"] = {"if": 0, "for": 0}
    open_scope(state["table"], state["current_function"])

    for parameter, parameter_type in zip(parameters, parameter_types(params_node)):
        declare(state, parameter, parameter_type)

    build(state, body_node)
    close_scope(state["table"])


def build_declaration(state, node):
    if node["children"][2]["name"] == "=":
        build(state, node["children"][3])
        declare(state, node["children"][1], declared_type(node["children"][0]))
    else:
        idlist_node = node["children"][1]
        for id_node in list_items(idlist_node, "ID", "idlisttail"):
            declare(state, id_node, declared_type(node["children"][0]))


def build_block_statement(state, node):
    kind = node["children"][0]["name"]

    for child in node["children"]:
        if child["name"] == "body":
            state["block_counts"][kind] += 1
            block_name = f"{state['current_function']} > {kind} block {state['block_counts'][kind]}"
            open_scope(state["table"], block_name)
            build(state, child)
            close_scope(state["table"])
        else:
            build(state, child)


def build_identifier_use(state, id_node):
    name = identifier_name(id_node)
    entry = find_entry(state["table"], name)

    if entry is not None:
        id_node["entry"] = entry
        return

    closed_entry = find_closed_entry(state["table"], name)

    if closed_entry is None:
        report(state, id_node, "Undeclared variable", "is undeclared")
    else:
        report(state, id_node, "Out of scope", f"is undeclared here (it only exists inside {closed_entry['scope']})")


def build(state, node):
    if node["name"] == "function":
        build_function(state, node)
    elif node["name"] == "declaration":
        build_declaration(state, node)
    elif node["name"] in ["ifstmt", "floop"]:
        build_block_statement(state, node)
    elif node["name"] == "ID":
        build_identifier_use(state, node)
    else:
        for child in node["children"]:
            build(state, child)


# PASS 2: semantic checking (types and arguments)

def check_assignment_target(state, node):
    target = node["children"][0]

    if "entry" in target and target["entry"]["type"] == "function":
        report(state, target, "Invalid assignment", "is a function, so it can't be assigned to")
    elif "entry" in target:
        target["type"] = target["entry"]["type"]

    for child in node["children"][1:]:
        check(state, child)


def check_call(state, node):
    function_id = node["children"][0]
    arguments = list_items(node["children"][2], "expression", "argtail")

    for argument in arguments:
        check(state, argument)

    if "entry" in function_id:
        entry = function_id["entry"]

        if entry["type"] != "function":
            report(state, function_id, "Invalid call", "is a variable, not a function")

        elif len(arguments) != entry["parameter_count"]:
            report(state, function_id, "Wrong number of arguments",
                   f"needs {plural(entry['parameter_count'], 'argument')}, "
                   f"but {len(arguments)} {'was' if len(arguments) == 1 else 'were'} given")

    node["type"] = "int"


def check_identifier_value(state, id_node):
    if "entry" not in id_node:
        return

    if id_node["entry"]["type"] == "function":
        report(state, id_node, "Invalid use of function", "is a function, so it needs ( ) to be called")

    id_node["type"] = "int" if id_node["entry"]["type"] == "function" else id_node["entry"]["type"]


def check_modulo(state, term_node):
    # % only works on int values, as in C
    operands = [term_node["children"][0]]
    tail = term_node["children"][1]
    while tail is not None and tail["children"][0]["name"] != "λ":   # the short tree has no λ tails
        operands.append(tail["children"][1])
        tail = tail["children"][2] if len(tail["children"]) > 2 else None
    for operand in operands:
        if operand.get("type") != "int":
            report(state, first_value(operand), "Invalid operand",
                   f"is a {operand.get('type')}, but % only works on int values")


def check(state, node):
    name = node["name"]

    if name == "function":
        check(state, node["children"][6])
    elif name == "declaration":
        if node["children"][2]["name"] == "=":
            check(state, node["children"][3])
    elif name in ["assignment", "increment", "decrement"]:
        check_assignment_target(state, node)
    elif name == "call":
        check_call(state, node)
    elif name == "ID":
        check_identifier_value(state, node)
    elif name == "num":
        node["type"] = "double" if "." in node["children"][0]["lexeme"] else "int"   # 3.14 is a double in C
    else:
        for child in node["children"]:
            check(state, child)

        if name == "condition":
            node["type"] = "int"
        elif name in ["expression", "etail", "term", "ttail", "operand"]:
            # double if any part is a double, else float if any part is a float, else int
            types = [child.get("type") for child in node["children"]]
            node["type"] = "double" if "double" in types else "float" if "float" in types else "int"

        if name == "term" and list_items(node["children"][1], "%", "ttail"):
            check_modulo(state, node)


def analyze(tree):
    state = {
        "table": create_symbol_table(),
        "errors": [],
        "current_function": None,
        "block_counts": {"if": 0, "for": 0}
    }

    open_scope(state["table"], "global")

    build(state, tree)
    check(state, tree)

    state["errors"].sort(key=lambda error: (error["line"], error["col"]))

    return state["table"], state["errors"]


# Displaying the results

def display_errors(errors, source_code):
    source_lines = source_code.split("\n")

    print(f"\nSEMANTIC ERRORS ({len(errors)})\n")

    for number, error in enumerate(errors, start=1):
        print(f"{number}) [{error['category']}] Line {error['line']}, column {error['col']}: '{error['name']}' {error['message']}")

        written_line = source_lines[error["line"] - 1].replace("\t", " ")
        trimmed_line = written_line.lstrip()
        spaces_removed = len(written_line) - len(trimmed_line)

        print("     " + trimmed_line)
        print("     " + " " * (error["col"] - 1 - spaces_removed) + "^")


def code_text(node):
    words = []

    def collect(current_node):
        if current_node["name"] in ["ID", "num"]:
            words.append(current_node["children"][0]["lexeme"])
        elif current_node["name"] != "λ" and current_node["children"] == []:
            words.append(current_node["lexeme"])
        else:
            for child in current_node["children"]:
                collect(child)

    collect(node)

    text = ""
    for word in words:
        if text == "" or word in [")", ",", "++", "--", "("] or text.endswith("("):
            text += word
        else:
            text += " " + word

    return text


def statement_lines(body_node):
    lines = []

    while body_node["children"][0]["name"] != "λ":
        statement = body_node["children"][0]["children"][0]
        lines.append(describe_statement(statement))
        body_node = body_node["children"][1]

    return lines


def describe_statement(statement):
    name = statement["name"]
    parts = statement["children"]

    if name == "declaration":
        if parts[2]["name"] == "=":
            return (f"declare {identifier_name(parts[1])} = {code_text(parts[3])}   : {parts[3]['type']}", [])
        names = [identifier_name(id_node) for id_node in list_items(parts[1], "ID", "idlisttail")]
        return (f"declare {', '.join(names)}   : int", [])

    if name == "assignment":
        return (f"assign {code_text(statement)}   : {parts[2]['type']}", [])

    if name in ["increment", "decrement"]:
        return (f"{code_text(statement)}   : int", [])

    if name == "call":
        return (f"call {code_text(statement)}   : {statement['type']}", [])

    if name == "return_stmt":
        return (f"return {code_text(parts[1])}   : {parts[1]['type']}", [])

    if name == "ifstmt":
        return (f"if ({code_text(parts[2])})", statement_lines(parts[5]))

    if name == "floop":
        return (f"for ({code_text(parts[2])}; {code_text(parts[4])}; {code_text(parts[6])})",
                statement_lines(parts[9]))


def function_lines(tree):
    lines = []
    program_node = tree

    while program_node["children"][0]["name"] == "function":
        function_node = program_node["children"][0]
        name = identifier_name(function_node["children"][1])
        parameters = list_items(function_node["children"][3], "ID", "paramtail")
        parameter_text = ", ".join("int " + identifier_name(parameter) for parameter in parameters)

        lines.append((f"function {name}({parameter_text})   : returns int",
                      statement_lines(function_node["children"][6])))

        program_node = program_node["children"][1]

    return lines


def print_branches(lines, indent):
    for position, (text, inner_lines) in enumerate(lines):
        is_last = position == len(lines) - 1

        if is_last:
            print(indent + "└── " + text)
            print_branches(inner_lines, indent + "    ")
        else:
            print(indent + "├── " + text)
            print_branches(inner_lines, indent + "│   ")


def display_annotated_tree(tree):
    print("\nANNOTATED TREE\n")
    print("program")
    print_branches(function_lines(tree), "")