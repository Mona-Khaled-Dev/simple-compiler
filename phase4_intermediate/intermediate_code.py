# PHASE 4: intermediate code generation (three-address code)
#
# Input : the annotated parse tree from phase 3 (identifier nodes carry "entry")
# Output: a list of quadruples (op, arg1, arg2, result)
#
# Quadruple forms produced:
#   ("func",     name, parameter_count, None)   start of a function
#   ("param_in", None, None, name)              a formal parameter of the function
#   ("endfunc",  name, None, None)              end of a function
#   ("label",    None, None, "L1")
#   ("=",        source, None, destination)     copy
#   ("+",        left, right, destination)      also - * / < > <= >= == !=
#   ("goto",     None, None, "L1")
#   ("if_false", condition, None, "L1")
#   ("param",    value, None, None)             push an argument for a call
#   ("call",     function, argument_count, destination)
#   ("return",   value, None, None)


def identifier_name(id_node):
    return id_node["children"][0]["lexeme"]


def list_items(node, item_name, tail_name):
    items = []

    for child in node["children"]:
        if child["name"] == item_name:
            items.append(child)
        elif child["name"] == tail_name:
            items = items + list_items(child, item_name, tail_name)

    return items


# Helpers

def emit(state, op, arg1=None, arg2=None, result=None):
    state["code"].append((op, arg1, arg2, result))


def new_temp(state):
    state["temp_count"] += 1
    return f"t{state['temp_count']}"


def new_label(state):
    state["label_count"] += 1
    return f"L{state['label_count']}"


def variable_name(state, id_node):
    """
    Name used in the generated code. A variable declared in an inner block
    with the same name as an outer one gets a suffix (x, x_2, ...) so the two
    stay distinguishable once the scopes are gone.
    """
    name = identifier_name(id_node)
    entry = id_node.get("entry")

    if entry is None or entry["type"] == "function":
        return name

    if "ir_name" not in entry:
        count = state["name_counts"].get(name, 0) + 1
        state["name_counts"][name] = count
        entry["ir_name"] = name if count == 1 else f"{name}_{count}"

    return entry["ir_name"]


# Expressions: every function returns the "place" holding the value
# (a variable name, a constant, or a temporary).
# If `destination` is given, the result is written straight into it.

def gen_expression(state, node, destination=None):
    # expression -> term etail and term -> operand ttail have the same shape:
    # the first part, then (operator, next part) pairs in the tail, worked out left to right
    # (the parse-tree parser leaves out empty tails, the LL parser keeps them as λ)
    first = node["children"][0]
    tail = node["children"][1] if len(node["children"]) > 1 else None
    has_tail = tail is not None and tail["children"][0]["name"] != "λ"
    place = gen_part(state, first, None if has_tail else destination)   # no tail: write straight into it

    while has_tail:
        operator = tail["children"][0]["lexeme"]
        right = gen_part(state, tail["children"][1])
        tail = tail["children"][2] if len(tail["children"]) > 2 else None
        has_tail = tail is not None and tail["children"][0]["name"] != "λ"

        result = destination if not has_tail and destination is not None else new_temp(state)
        emit(state, operator, place, right, result)
        place = result

    if destination is not None and place != destination:
        emit(state, "=", place, None, destination)
        return destination

    return place


def gen_part(state, node, destination=None):
    # One part of an expression: a term, an operand, or (in the short tree) the number, name or call itself
    if node["name"] == "term":
        return gen_expression(state, node, destination)
    if node["name"] != "operand":
        node = {"children": [node]}
    return gen_operand(state, node)


def gen_operand(state, node):
    child = node["children"][0]
    name = child["name"]

    if name == "(":
        return gen_expression(state, node["children"][1])
    if name == "call":
        return gen_call(state, child)
    if name == "ID":
        return variable_name(state, child)
    return child["children"][0]["lexeme"]  # num


def gen_call(state, node, destination=None):
    function_name = identifier_name(node["children"][0])
    arguments = list_items(node["children"][2], "expression", "argtail")

    # Evaluate every argument first, then push them in order
    places = [gen_expression(state, argument) for argument in arguments]

    for place in places:
        emit(state, "param", place)

    result = destination if destination is not None else new_temp(state)
    emit(state, "call", function_name, len(arguments), result)
    return result


def gen_condition(state, node):
    left = gen_operand(state, node["children"][0])
    operator = node["children"][1]["children"][0]["lexeme"]
    right = gen_operand(state, node["children"][2])

    result = new_temp(state)
    emit(state, operator, left, right, result)
    return result


# Statements

def gen_assignment(state, node):
    target = variable_name(state, node["children"][0])
    gen_expression(state, node["children"][2], target)


def gen_step(state, node, operator):
    target = variable_name(state, node["children"][0])
    emit(state, operator, target, "1", target)


def gen_declaration(state, node):
    parts = node["children"]

    # "int a, b, c;" produces no code, "int a = expr;" does
    if parts[2]["name"] == "=":
        value = gen_expression(state, parts[3])
        name = variable_name(state, parts[1])
        emit(state, "=", value, None, name)


def gen_if(state, node):
    parts = node["children"]
    end_label = new_label(state)

    condition = gen_condition(state, parts[2])
    emit(state, "if_false", condition, None, end_label)
    gen_body(state, parts[5])
    emit(state, "label", None, None, end_label)


def gen_for(state, node):
    parts = node["children"]
    start_label = new_label(state)
    end_label = new_label(state)

    gen_assignment(state, parts[2])
    emit(state, "label", None, None, start_label)

    condition = gen_condition(state, parts[4])
    emit(state, "if_false", condition, None, end_label)

    gen_body(state, parts[9])
    gen_update(state, parts[6])

    emit(state, "goto", None, None, start_label)
    emit(state, "label", None, None, end_label)


def gen_update(state, node):
    update = node["children"][0]

    if update["name"] == "increment":
        gen_step(state, update, "+")
    elif update["name"] == "decrement":
        gen_step(state, update, "-")
    else:
        gen_assignment(state, update)


def gen_statement(state, statement):
    name = statement["name"]

    if name == "declaration":
        gen_declaration(state, statement)
    elif name == "assignment":
        gen_assignment(state, statement)
    elif name == "increment":
        gen_step(state, statement, "+")
    elif name == "decrement":
        gen_step(state, statement, "-")
    elif name == "call":
        gen_call(state, statement)
    elif name == "ifstmt":
        gen_if(state, statement)
    elif name == "floop":
        gen_for(state, statement)
    elif name == "return_stmt":
        value = gen_expression(state, statement["children"][1])
        emit(state, "return", value)


def gen_body(state, body_node):
    while body_node["children"][0]["name"] != "λ":
        statement = body_node["children"][0]["children"][0]
        gen_statement(state, statement)
        body_node = body_node["children"][1]


def gen_function(state, node):
    name = identifier_name(node["children"][1])
    parameters = list_items(node["children"][3], "ID", "paramtail")

    # Temporaries and variable names restart in every function
    state["temp_count"] = 0
    state["name_counts"] = {}

    emit(state, "func", name, len(parameters))

    for parameter in parameters:
        emit(state, "param_in", None, None, variable_name(state, parameter))

    gen_body(state, node["children"][6])
    emit(state, "endfunc", name)


def generate_code(tree):
    state = {
        "code": [],
        "temp_count": 0,
        "label_count": 0,
        "name_counts": {}
    }

    program_node = tree

    while program_node["children"][0]["name"] == "function":
        gen_function(state, program_node["children"][0])
        program_node = program_node["children"][1]

    return state["code"]


# Displaying the results

def quad_text(quad):
    op, arg1, arg2, result = quad

    if op == "func":
        return f"function {arg1}  ({arg2} {'param' if arg2 == 1 else 'params'})"
    if op == "param_in":
        return f"receive {result}"
    if op == "endfunc":
        return f"end function {arg1}"
    if op == "label":
        return f"{result}:"
    if op == "=":
        return f"{result} = {arg1}"
    if op == "goto":
        return f"goto {result}"
    if op == "if_false":
        return f"ifFalse {arg1} goto {result}"
    if op == "param":
        return f"param {arg1}"
    if op == "call":
        return f"{result} = call {arg1}, {arg2}"
    if op == "return":
        return f"return {arg1}"

    return f"{result} = {arg1} {op} {arg2}"  # arithmetic or relational


def display_three_address_code(code):
    print("\nTHREE-ADDRESS CODE\n")

    number = 0
    for quad in code:
        op = quad[0]

        if op in ("func", "endfunc", "label"):
            if op == "func":
                number = 0
                print()
            indent = "" if op != "label" else "  "
            print(indent + quad_text(quad))
        else:
            print(f"  {number:>3}:  {quad_text(quad)}")
            number += 1


def display_quadruples(code):
    print("\nQUADRUPLES\n")
    print(f"{'step':<9} {'op':<9} {'arg1':<10} {'arg2':<8} {'result':<8}")
    print("-" * 50)

    for index, (op, arg1, arg2, result) in enumerate(code):
        shown = ["-" if value is None else str(value) for value in (arg1, arg2, result)]
        print(f"{index:<9} {op:<9} {shown[0]:<10} {shown[1]:<8} {shown[2]:<8}")