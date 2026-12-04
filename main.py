from phase1_lexer.lexer import tokenize
from phase2_parser.parse_tree import parse, display_tree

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

tokens = []
errors = []
source_code = []

print("Enter your source code.")
print("Type END on a separate line when finished.\n")

while True:
    line = input()
    
    if line.strip() == "END":
        break

    source_code.append(line)

source_code = "\n".join(source_code)

if not source_code.strip():
    print("\nNo source code was entered.")

else:
    tokens, errors = tokenize(source_code)

    if tokens:
        display_tokens(tokens)

    if errors:
        print("\nLEXICAL ERRORS:")
        for error in errors:
            print(error)

    else:
        print("\nNo lexical errors.")

        tree, errors = parse(tokens)
        
        if errors:
         print("\nSYNTAX ERRORS:")
         for error in errors:
             print(error)
        
        else:
            print("\nSyntax is valid.")
            print("\nPARSE TREE:\n")  
            display_tree(tree)