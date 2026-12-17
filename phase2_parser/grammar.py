GRAMMAR_RULES = {
    "program":       [["function", "program"], []],
    "function":      [["type", "ID", "(", "params", ")", "{", "body", "}"]],
    "params":        [["type", "ID", "paramtail"], []],
    "paramtail":     [[",", "type", "ID", "paramtail"], []],
    "body":          [["statement", "body"], []],
    "statement":     [["declaration"], ["assignment", ";"], ["increment", ";"],
                      ["decrement", ";"], ["call", ";"], ["ifstmt"], ["floop"],
                      ["return_stmt"]],
    "declaration":   [["type", "idlist", ";"],
                      ["type", "ID", "=", "expression", ";"]],
    "idlist":        [["ID", "idlisttail"]],
    "idlisttail":    [[",", "ID", "idlisttail"], []],
    "type":          [["int"], ["float"], ["double"]],
    "assignment":    [["ID", "=", "expression"]],
    "increment":     [["ID", "++"]],
    "decrement":     [["ID", "--"]],
    "ifstmt":        [["if", "(", "condition", ")", "{", "body", "}"]],
    "floop":         [["for", "(", "assignment", ";", "condition", ";", "update",
                       ")", "{", "body", "}"]],
    "update":        [["increment"], ["decrement"], ["assignment"]],
    "condition":     [["operand", "op", "operand"]],
    "op":            [["<"], [">"], ["<="], [">="], ["=="], ["!="]],
    "expression":    [["term", "etail"]],
    "etail":         [["+", "term", "etail"], ["-", "term", "etail"], []],
    "term":          [["operand", "ttail"]],
    "ttail":         [["*", "operand", "ttail"], ["/", "operand", "ttail"], ["%", "operand", "ttail"], []],
    "operand":       [["num"], ["ID"], ["call"], ["(", "expression", ")"]],
    "call":          [["ID", "(", "args", ")"]],
    "args":          [["expression", "argtail"], []],
    "argtail":       [[",", "expression", "argtail"], []],
    "return_stmt":   [["return", "expression", ";"]],
}

START_SYMBOL = "program"


def is_non_terminal(symbol):
    return symbol in GRAMMAR_RULES


def token_to_grammar_symbol(token):
    if token["type"] == "IDENTIFIER":
        return "ID"
    if token["type"] == "CONSTANT":
        return "num"
    return token["lexeme"]