from phase3_semantic.symbol_table import (
    create_symbol_table, open_scope, close_scope, current_scope_name,
    add_entry, find_entry
)


def identifier_name(id_node):
    return id_node["children"][0]["lexeme"]


def report(state, id_node, message):
    state["errors"].append(
        f"Semantic error at line {id_node['line']}, column {id_node['col']}: "
        f"'{identifier_name(id_node)}' {message}"
    )


def list_items(node, item_name, tail_name):
    items = []

    for child in node["children"]:
        if child["name"] == item_name:
            items.append(child)
        elif child["name"] == tail_name:
            items = items + list_items(child, item_name, tail_name)

    return items


# PASS 1: building the symbol table

def declare(state, id_node, entry_type, parameter_count=None):
    name = identifier_name(id_node)
    entry = add_entry(state["table"], name, entry_type, parameter_count)

    if entry is None:
        report(state, id_node,
               f"is already declared in this scope ({current_scope_name(state['table'])})")
    else:
        id_node["entry"] = entry


def build_function(state, node):
    function_id = node["children"][1]
    params_node = node["children"][3]
    body_node = node["children"][6]

    parameters = list_items(params_node, "ID", "paramtail")

    declare(state, function_id, "function", len(parameters))

    state["current_function"] = identifier_name(function_id)
    state["block_count"] = 0
    open_scope(state["table"], state["current_function"])

    for parameter in parameters:
        declare(state, parameter, "int")

    build(state, body_node)
    close_scope(state["table"])


def build_declaration(state, node):
    if node["children"][2]["name"] == "=":
        build(state, node["children"][3])
        declare(state, node["children"][1], "int")
    else:
        idlist_node = node["children"][1]
        for id_node in list_items(idlist_node, "ID", "idlisttail"):
            declare(state, id_node, "int")


def build_block_statement(state, node):
    for child in node["children"]:
        if child["name"] == "body":
            state["block_count"] += 1
            block_name = f"{state['current_function']}, block {state['block_count']} ({node['children'][0]['name']})"
            open_scope(state["table"], block_name)
            build(state, child)
            close_scope(state["table"])
        else:
            build(state, child)


def build_identifier_use(state, id_node):
    entry = find_entry(state["table"], identifier_name(id_node))

    if entry is None:
        report(state, id_node, "is undeclared (it must be declared before this point, in this block or an outer one)")
    else:
        id_node["entry"] = entry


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
        report(state, target, "is a function, so it cannot be assigned to or changed")
    elif "entry" in target:
        target["type"] = "int"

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
            report(state, function_id, "is an int variable, not a function, so it cannot be called")

        elif len(arguments) != entry["parameter_count"]:
            report(state, function_id,
                   f"expects {entry['parameter_count']} argument(s) "
                   f"but was called with {len(arguments)}")

    node["type"] = "int"


def check_identifier_value(state, id_node):
    if "entry" not in id_node:
        return

    if id_node["entry"]["type"] == "function":
        report(state, id_node, "is a function, so it cannot be used as an int value (did you forget the ( )?)")

    id_node["type"] = "int"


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
        node["type"] = "int"
    else:
        for child in node["children"]:
            check(state, child)

        if name in ["expression", "subexpression", "operand", "condition"]:
            node["type"] = "int"


def analyze(tree):
    state = {
        "table": create_symbol_table(),
        "errors": [],
        "current_function": None,
        "block_count": 0
    }

    open_scope(state["table"], "global")

    build(state, tree)
    check(state, tree)

    return state["table"], state["errors"]


def display_annotated_tree(node, depth=0):
    if node["name"] == "λ":
        return

    text = "    " * depth + node["name"]

    if node["name"] in ["ID", "num"]:
        text = "    " * depth + f"{node['name']} '{node['children'][0]['lexeme']}'"

    if "type" in node:
        text += f"  ({node['type']})"

    if "entry" in node:
        text += f"  -> symbol table: {node['entry']['identifier']} in {node['entry']['scope']}"

    print(text)

    if node["name"] not in ["ID", "num"]:
        for child in node["children"]:
            display_annotated_tree(child, depth + 1)