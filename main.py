from phase1_lexer.lexer import tokenize

def display_tokens(tokens):
    print("\nTOKEN TABLE")
    print("-" * 65)
    print(f"{'Lexeme':<15} {'Type':<20} {'Line':<10} {'Column':<10}")
    print("-" * 65)

    for token in tokens:
        print(
            f"{token['lexeme']:<15} "
            f"{token['type']:<20} "
            f"{token['line']:<10} "
            f"{token['col']:<10}"
        )

    print("-" * 65)

print("Enter your source code.")
print("Type END on a separate line when finished.\n")

source_code = []

while True:
    line = input()

    if line == "END":
        break

    source_code.append(line)

source_code = "\n".join(source_code)

tokens, errors = tokenize(source_code)

display_tokens(tokens)

if errors:
    print("\nLEXICAL ERRORS:")
    for error in errors:
        print(error)
else:
    print("\nNo lexical errors.")