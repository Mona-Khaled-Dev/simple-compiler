import sys

from phase2_parser.grammar import GRAMMAR_RULES, START_SYMBOL, is_non_terminal, token_to_grammar_symbol


def fits(symbol, start, end, search):
    # A terminal fits if it is exactly one token, and the same token
    if not is_non_terminal(symbol):
        if end == start + 1 and search["symbols"][start] == symbol:
            if end > search["furthest"]:
                search["furthest"] = end
            return True
        return False

    # Each question is only worked out once, then its answer is saved
    question = (symbol, start, end)

    if question in search["saved_answers"]:
        return search["saved_answers"][question]

    # A non-terminal fits if one of its rules fits
    answer = False

    for rule in GRAMMAR_RULES[symbol]:
        if split(rule, start, end, search) is not None:
            answer = True
            break

    search["saved_answers"][question] = answer
    return answer


def split(rule, start, end, search):
    # No symbols left: it worked only if no tokens are left either
    if len(rule) == 0:
        if start == end:
            return []
        return None

    first_symbol = rule[0]
    other_symbols = rule[1:]

    # Give the first symbol 0, 1, 2, ... tokens, and the other symbols the rest
    for middle in range(start, end + 1):
        if fits(first_symbol, start, middle, search):
            other_pieces = split(other_symbols, middle, end, search)

            if other_pieces is not None:
                first_piece = {
                    "symbol": first_symbol,
                    "start": start,
                    "end": middle
                }
                return [first_piece] + other_pieces

    return None


def right_most_derivation(tokens):
    sys.setrecursionlimit(20000)

    # Every token written as a grammar symbol (IDENTIFIER becomes ID, CONSTANT becomes num)
    symbols = []

    for token in tokens:
        symbols.append(token_to_grammar_symbol(token))

    search = {
        "symbols": symbols,
        "furthest": 0,
        "saved_answers": {}
    }

    steps = []
    rules_applied = []

    # Check the whole token list first
    if not fits(START_SYMBOL, 0, len(tokens), search):
        error = syntax_error_message(tokens, search["furthest"])
        return steps, rules_applied, [error]

    # Start with the start symbol, which must become all the tokens
    current_line = [{
        "symbol": START_SYMBOL,
        "start": 0,
        "end": len(tokens)
    }]

    while True:
        # Find the right-most non-terminal
        rightmost = None

        for position in range(len(current_line)):
            if is_non_terminal(current_line[position]["symbol"]):
                rightmost = position

        # Only terminals are left, so the derivation is finished
        if rightmost is None:
            steps.append({
                "line": line_as_text(current_line, tokens),
                "arrow_at": None
            })
            break

        steps.append({
            "line": line_as_text(current_line, tokens),
            "arrow_at": arrow_column(current_line, tokens, rightmost)
        })

        # Pick the rule that turns it into exactly its tokens
        piece = current_line[rightmost]

        for rule in GRAMMAR_RULES[piece["symbol"]]:
            new_pieces = split(rule, piece["start"], piece["end"], search)

            if new_pieces is not None:
                break

        rules_applied.append((piece["symbol"], rule))

        # Replace it with what it expands into
        before = current_line[:rightmost]
        after = current_line[rightmost + 1:]
        current_line = before + new_pieces + after

    # Compare the final line with the tokens (count and type)
    for position in range(len(current_line)):
        if current_line[position]["symbol"] != symbols[position]:
            return [], [], ["The derived string differs from the tokens"]

    return steps, rules_applied, []


def word(piece, tokens):
    # Non-terminals show their name, terminals show the real text from the code
    if is_non_terminal(piece["symbol"]):
        return piece["symbol"]

    return tokens[piece["start"]]["lexeme"]


def line_as_text(current_line, tokens):
    if len(current_line) == 0:
        return "λ"

    words = []

    for piece in current_line:
        words.append(word(piece, tokens))

    return " ".join(words)


def arrow_column(current_line, tokens, position):
    # Count the characters before the word, then move to its middle
    column = 0

    for piece in current_line[:position]:
        column += len(word(piece, tokens)) + 1

    return column + len(word(current_line[position], tokens)) // 2


def derivation_as_text(steps):
    lines = []

    for step in steps:
        lines.append(step["line"])

        if step["arrow_at"] is not None:
            lines.append(" " * step["arrow_at"] + "↓")

    return "\n".join(lines)


def syntax_error_message(tokens, position):
    if position >= len(tokens):
        return "Syntax error: unexpected end of input"

    token = tokens[position]

    return f"Syntax error at line {token['line']}, column {token['col']}: unexpected '{token['lexeme']}'"
def display_rmd_window(steps):
    import tkinter as tk

    window = tk.Tk()
    window.title("Compiler - Right-Most Derivation")
    window.geometry("1000x700")

    horizontal_scrollbar = tk.Scrollbar(window, orient="horizontal")
    horizontal_scrollbar.pack(side="bottom", fill="x")

    text_box = tk.Text(window, font=("Courier New", 11), wrap="none",
                       xscrollcommand=horizontal_scrollbar.set)
    text_box.insert("1.0", derivation_as_text(steps))
    text_box.configure(state="disabled")
    text_box.pack(fill="both", expand=True)
    horizontal_scrollbar.configure(command=text_box.xview)

    window.mainloop()