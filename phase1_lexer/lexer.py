# Language rules
RESERVED_WORDS = {"int", "float", "double", "for", "if", "return"}

UNSUPPORTED_RESERVED_WORDS = {
    "break", "case", "char", "const", "continue",
    "default", "do", "else", "enum",
    "long", "short", "sizeof", "static",
    "struct", "switch", "typedef", "void", "while" 
}

OPERATORS = ["++", "--", "<=", ">=", "==", "!=", "=", "+", "-", "*", "/", "%", "<", ">"]

PUNCTUATION = ["(", ")", "{", "}", ";", ","]

def is_letter(char):
    # Any identifier can only start with a letter (uppercase or lowercase) or an underscore
    return ("a" <= char <= "z") or ("A" <= char <= "Z") or char == "_"

def is_digit(char):
    return "0" <= char <= "9"

def tokenize(source):
    tokens = []
    errors = []

    index = 0
    line = 1
    col = 1

    while index < len(source):
        current_char = source[index]
        # Language ignores spaces, tabs, and carriage returns
        if current_char in (" ", "\t", "\r"):
            index += 1
            col += 1
            continue
        # Moving to the next line resets the column
        if current_char == "\n":
            index += 1
            line += 1
            col = 1
            continue

        # Where the current token starts
        start_line = line
        start_col = col

        if is_letter(current_char):
            start_index = index
            # The remaining identifier characters
            while index < len(source):
                char = source[index]
                if is_letter(char) or is_digit(char):
                    index += 1
                    col += 1
                else:
                    break

            # Scanning all characters of the identifier
            lexeme = source[start_index:index]
            lowered = lexeme.lower()

            if lowered in UNSUPPORTED_RESERVED_WORDS:
                errors.append(
                    f"Unsupported reserved word '{lexeme}' at line {start_line}, column {start_col}"
                )
                continue

            elif lowered in RESERVED_WORDS:
                if lexeme in RESERVED_WORDS:
                    token_type = "RESERVED_WORD"
                else:
                    errors.append(
                        f"Invalid uppercase reserved word '{lexeme}' at line {start_line}, column {start_col}"
                    )
                    continue
            else:
                token_type = "IDENTIFIER"

            tokens.append({
                "lexeme": lexeme,
                "type": token_type,
                "line": start_line,
                "col": start_col
            })
            continue

        # Recognizes integer constants
        if is_digit(current_char):
            start_index = index
            while index < len(source) and is_digit(source[index]):
                index += 1
                col += 1
            # A decimal part, like the .14 in 3.14
            if index + 1 < len(source) and source[index] == "." and is_digit(source[index + 1]):
                index += 1
                col += 1
                while index < len(source) and is_digit(source[index]):
                    index += 1
                    col += 1
            if index < len(source) and is_letter(source[index]):
                while index < len(source) and (
                        is_letter(source[index]) or is_digit(source[index])):
                    index += 1
                    col += 1

                bad_word = source[start_index:index]
                errors.append(
                    f"Invalid identifier '{bad_word}' at line {start_line}, column {start_col}"
                )
                continue

            lexeme = source[start_index:index]

            tokens.append({
                "lexeme": lexeme,
                "type": "CONSTANT",
                "line": start_line,
                "col": start_col
            })
            continue

        # Recognizes operators
        operator_found = None

        for operator in OPERATORS:
            if source.startswith(operator, index):
                operator_found = operator
                break
            
        if operator_found is not None:
            tokens.append({
                "lexeme": operator_found,                
                "type": "OPERATOR",
                "line": start_line,
                "col": start_col
            })

            index += len(operator_found)
            col += len(operator_found)
            continue

        # Recognizes punctuation
        if current_char in PUNCTUATION:
            tokens.append({
                "lexeme": current_char,               
                "type": "PUNCTUATION",
                "line": start_line,
                "col": start_col
            })

            index += 1
            col += 1
            continue

        # If none of the rules match, report a lexical error
        errors.append(
            f"Invalid character '{current_char}' at line {start_line}, column {start_col}"
        )

        # Move past the invalid character so the lexer can continue scanning the rest of the code
        index += 1
        col += 1

    return tokens, errors