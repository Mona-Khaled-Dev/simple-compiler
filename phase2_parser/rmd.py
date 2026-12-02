import sys

from phase2_parser.grammar import GRAMMAR_RULES, START_SYMBOL, is_non_terminal, token_to_grammar_symbol


def make_search_state(token_symbols, check_right_end_first):
    return {
        "token_symbols": token_symbols,
        "check_right_end_first": check_right_end_first,
        "furthest_token_matched": 0,
        "remembered_can_produce": {},
        "remembered_splits": {},
    }


def can_produce(symbol, start, end, state):
    if not is_non_terminal(symbol):
        return end == start + 1 and state["token_symbols"][start] == symbol

    question = (symbol, start, end)
    if question not in state["remembered_can_produce"]:
        answer = False
        for alternative in GRAMMAR_RULES[symbol]:
            if split_into_pieces(tuple(alternative), start, end, state) is not None:
                answer = True
                break
        state["remembered_can_produce"][question] = answer
    return state["remembered_can_produce"][question]


def split_into_pieces(symbols, start, end, state):
    question = (symbols, start, end)
    if question not in state["remembered_splits"]:
        state["remembered_splits"][question] = try_to_split(symbols, start, end, state)
    return state["remembered_splits"][question]


def try_to_split(symbols, start, end, state):
    if len(symbols) == 0:
        if start == end:
            return []
        return None

    first_symbol = symbols[0]
    other_symbols = symbols[1:]

    last_symbol = symbols[-1]
    if state["check_right_end_first"] and not is_non_terminal(last_symbol):
        if end <= start:
            return None
        if state["token_symbols"][end - 1] != last_symbol:
            return None

    if not is_non_terminal(first_symbol):
        if start < end and state["token_symbols"][start] == first_symbol:
            state["furthest_token_matched"] = max(state["furthest_token_matched"], start + 1)
            remaining = split_into_pieces(other_symbols, start + 1, end, state)
            if remaining is None:
                return None
            return [(first_symbol, start, start + 1)] + remaining
        return None

    for piece_end in range(start, end + 1):
        if can_produce(first_symbol, start, piece_end, state):
            remaining = split_into_pieces(other_symbols, piece_end, end, state)
            if remaining is not None:
                return [(first_symbol, start, piece_end)] + remaining
    return None


def right_most_derivation(tokens):
    sys.setrecursionlimit(20000)
    token_count = len(tokens)
    token_symbols = [token_to_grammar_symbol(token) for token in tokens]
    state = make_search_state(token_symbols, True)

    if not can_produce(START_SYMBOL, 0, token_count, state):
        error_state = make_search_state(token_symbols, False)
        can_produce(START_SYMBOL, 0, token_count, error_state)
        message = syntax_error_message(tokens, error_state["furthest_token_matched"])
        return [], [], [message]

    symbol_list = [{"kind": "non_terminal", "name": START_SYMBOL, "start": 0, "end": token_count}]
    steps = [symbol_list_as_text(symbol_list, tokens)]
    rules_applied = []

    while True:
        rightmost_position = None
        for position in range(len(symbol_list)):
            if symbol_list[position]["kind"] == "non_terminal":
                rightmost_position = position
        if rightmost_position is None:
            break

        item = symbol_list[rightmost_position]

        pieces = None
        chosen_alternative = None
        for alternative in GRAMMAR_RULES[item["name"]]:
            pieces = split_into_pieces(tuple(alternative), item["start"], item["end"], state)
            if pieces is not None:
                chosen_alternative = alternative
                break

        new_items = []
        for symbol, piece_start, piece_end in pieces:
            if is_non_terminal(symbol):
                new_items.append({"kind": "non_terminal", "name": symbol,
                                  "start": piece_start, "end": piece_end})
            else:
                new_items.append({"kind": "terminal", "symbol": symbol,
                                  "token_index": piece_start})
        symbol_list[rightmost_position:rightmost_position + 1] = new_items

        rules_applied.append((item["name"], chosen_alternative))
        steps.append("→ " + symbol_list_as_text(symbol_list, tokens))

    derived_symbols = [item["symbol"] for item in symbol_list]
    if derived_symbols != token_symbols:
        return [], [], ["The derived string differs from the tokens"]
    return steps, rules_applied, []


def symbol_list_as_text(symbol_list, tokens):
    if len(symbol_list) == 0:
        return "λ"
    words = []
    for item in symbol_list:
        if item["kind"] == "non_terminal":
            words.append(item["name"])
        else:
            words.append(tokens[item["token_index"]]["lexeme"])
    return " ".join(words)


def syntax_error_message(tokens, token_position):
    if token_position >= len(tokens):
        return "Syntax error: unexpected end of input"
    token = tokens[token_position]
    return (f"Syntax error at line {token['line']}, column {token['col']}: "
            f"unexpected '{token['lexeme']}'")