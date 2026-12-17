# PHASE 2: top-down parser (driven directly by GRAMMAR_RULES)
#
# Input : the token list from phase 1
# Output: (tree, errors)
#
# Tree node shapes (these are exactly what phase 3 and phase 4 index into):
#   non-terminal : {"name": "ifstmt", "children": [...], "line": L, "col": C}
#   ID / num     : {"name": "ID", "children": [leaf], ...}     leaf holds the lexeme
#   other token  : {"name": "=", "lexeme": "=", "children": [], ...}
#   empty rule   : {"name": "λ", "children": [], ...}
#
# Why not a plain LL(1) table?
# This grammar is not LL(1): "statement" has four alternatives that all start
# with ID (a = ..., a++, a--, a(...)), "expression"/"operand" cannot be told
# apart by one token (a, a + b, a(b), a(b) + c), and the two "declaration"
# forms share "int ID". So the parser tries every alternative of a rule and
# keeps the one that consumes the most tokens (longest match). Results are
# memoized per (symbol, position), so it still runs in linear time.

import sys

from phase2_parser.grammar import (
    GRAMMAR_RULES, START_SYMBOL, is_non_terminal, token_to_grammar_symbol
)


def node_position(state, children, token_index):
    """Line and column of a node: where its first child starts."""
    if children and children[0].get("line") is not None:
        return children[0]["line"], children[0]["col"]

    tokens = state["tokens"]

    if token_index < len(tokens):
        return tokens[token_index]["line"], tokens[token_index]["col"]

    if tokens:
        last = tokens[-1]
        return last["line"], last["col"] + len(last["lexeme"])

    return 1, 1


def record_failure(state, position, expected):
    # Only the failure that got furthest into the input is worth reporting
    if position > state["furthest"]:
        state["furthest"] = position
        state["expected"] = {expected}
    elif position == state["furthest"]:
        state["expected"].add(expected)


def make_leaf(token):
    return {
        "name": token["lexeme"],
        "lexeme": token["lexeme"],
        "children": [],
        "line": token["line"],
        "col": token["col"]
    }


def parse_terminal(state, symbol, position):
    tokens = state["tokens"]

    if position >= len(tokens):
        record_failure(state, position, symbol)
        return None

    token = tokens[position]

    if token_to_grammar_symbol(token) != symbol:
        record_failure(state, position, symbol)
        return None

    leaf = make_leaf(token)

    if symbol in ("ID", "num"):
        # Phase 3 reads the lexeme from ID/num nodes' first child
        node = {"name": symbol, "children": [leaf], "line": token["line"], "col": token["col"]}
        return node, position + 1

    return leaf, position + 1


def parse_sequence(state, symbols, position):
    children = []

    for symbol in symbols:
        result = parse_symbol(state, symbol, position)

        if result is None:
            return None

        child, position = result
        children.append(child)

    return children, position


def parse_non_terminal(state, symbol, position):
    best = None  # (children, end_position)

    for alternative in GRAMMAR_RULES[symbol]:
        if alternative == []:
            line, col = node_position(state, [], position)
            lambda_node = {"name": "λ", "children": [], "line": line, "col": col}
            result = ([lambda_node], position)
        else:
            result = parse_sequence(state, alternative, position)

        # Longest match wins; on a tie the earlier alternative is kept
        if result is not None and (best is None or result[1] > best[1]):
            best = result

    if best is None:
        return None

    children, end_position = best
    line, col = node_position(state, children, position)

    return {"name": symbol, "children": children, "line": line, "col": col}, end_position


def parse_symbol(state, symbol, position):
    key = (symbol, position)

    if key in state["memo"]:
        return state["memo"][key]

    if is_non_terminal(symbol):
        result = parse_non_terminal(state, symbol, position)
    else:
        result = parse_terminal(state, symbol, position)

    state["memo"][key] = result
    return result


def describe_symbol(symbol):
    if symbol == "ID":
        return "an identifier"
    if symbol == "num":
        return "a number"
    return f"'{symbol}'"


def syntax_error(state):
    tokens = state["tokens"]
    position = state["furthest"]

    expected = sorted(state["expected"], key=lambda s: (s == "end of input", s))
    expected_text = ", ".join(
        "end of input" if s == "end of input" else describe_symbol(s) for s in expected
    )

    if position >= len(tokens):
        line, col = node_position(state, [], len(tokens))
        found = "end of input"
    else:
        line, col = tokens[position]["line"], tokens[position]["col"]
        found = f"'{tokens[position]['lexeme']}'"

    return (f"Syntax error at line {line}, column {col}: "
            f"unexpected {found}, expected {expected_text}")


def parse(tokens):
    sys.setrecursionlimit(max(sys.getrecursionlimit(), 20000))

    state = {
        "tokens": tokens,
        "memo": {},
        "furthest": -1,
        "expected": set()
    }

    result = parse_symbol(state, START_SYMBOL, 0)

    if result is not None:
        tree, end_position = result

        if end_position == len(tokens):
            return tree, []

        # Parsed a valid prefix, but something is left over
        record_failure(state, end_position, "end of input")

    return None, [syntax_error(state)]


def format_ll_slide_trace(tree, tokens, empty_symbol="δ"):
    """
    Build slide-style LL parser trace rows:
      [{"stack": ..., "input": ..., "action": ...}, ...]
    and a summary line matching the lecture slide format.
    """
    stack = [tree]
    remaining_lexemes = [t["lexeme"] for t in tokens]
    rows = []

    def item_label(node):
        if node["name"] == "λ":
            return empty_symbol
        if node["name"] in ("ID", "num"):
            return node["children"][0]["lexeme"]
        return node["name"]

    while stack:
        top = stack[0]
        stack_str = " ".join(item_label(n) for n in stack) + " $"   # $ marks the bottom of the stack
        input_str = (" ".join(remaining_lexemes) + " $").strip() if remaining_lexemes else "$"

        if top["children"] and top["name"] not in ("ID", "num"):
            children = top["children"]
            rhs_str = " ".join(
                empty_symbol if c["name"] == "λ" else c["name"]
                for c in children
            )
            rows.append({
                "stack": stack_str,
                "input": input_str,
                "action": f"Predict {top['name']} → {rhs_str}"
            })
            pushed = [c for c in children if c["name"] != "λ"]
            stack = pushed + stack[1:]
        else:
            matched_text = remaining_lexemes[0] if remaining_lexemes else item_label(top)
            if top["name"] in ("ID", "num"):
                action_str = f"Match {top['name']} ({matched_text})"
            else:
                action_str = f"Match {matched_text}"
            rows.append({
                "stack": stack_str,
                "input": input_str,
                "action": action_str
            })
            stack = stack[1:]
            remaining_lexemes = remaining_lexemes[1:]

    rows.append({
        "stack": "$",
        "input": "$",
        "action": "Accept"
    })

    summary = (
        "Since all tokens of the input string are successfully scanned "
        "and the stack is empty, the program is legal (Accept)."
    )
    return rows, summary


# Displaying the results

def display_syntax_errors(errors):
    print(f"\nSYNTAX ERRORS ({len(errors)})\n")

    for number, message in enumerate(errors, start=1):
        print(f"{number}) {message}")


def display_parse_tree(tree):
    print("\nPARSE TREE\n")

    def show(node, indent, is_last):
        if node["name"] == "λ":
            label = "λ"
        elif node["name"] in ("ID", "num"):
            label = f"{node['name']}  ({node['children'][0]['lexeme']})"
        else:
            label = node["name"]

        print(indent + ("└── " if is_last else "├── ") + label)

        if node["name"] in ("ID", "num"):
            return

        child_indent = indent + ("    " if is_last else "│   ")
        for position, child in enumerate(node["children"]):
            show(child, child_indent, position == len(node["children"]) - 1)

    print(tree["name"])
    for position, child in enumerate(tree["children"]):
        show(child, "", position == len(tree["children"]) - 1)