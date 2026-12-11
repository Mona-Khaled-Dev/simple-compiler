from phase1_lexer.lexer import tokenize
from phase2_parser.parse_tree import parse, display_tree
from phase2_parser.rmd import right_most_derivation, derivation_as_text, display_rmd_window
from phase3_semantic.analyzer import analyze, display_annotated_tree
from phase3_semantic.symbol_table import display_symbol_table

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

def run_semantic_analysis(tokens):
    tree, syntax_errors = parse(tokens)
    symbol_table, semantic_errors = analyze(tree)

    print("\nSEMANTIC ANALYSIS")
    print("-" * 65)

    if semantic_errors:
        print("SEMANTIC ERRORS:")
        for error in semantic_errors:
            print(error)
    else:
        print("No semantic errors.")
        display_symbol_table(symbol_table)
        print("\nANNOTATED TREE:")
        display_annotated_tree(tree)

    print("-" * 65)
tokens = []
errors = []
source_code = []

print("Enter your source code.")
print("Type END on a separate line when finished.\n")

def display_rmd(steps, syntax_errors):
    print("\nRIGHT-MOST DERIVATION (RMD)")
    print("-" * 65)

    if syntax_errors:
        print("SYNTAX ERRORS:")
        for error in syntax_errors:
            print(error)
    else:
        print(derivation_as_text(steps))
        print("\nNo syntax errors.")

    print("-" * 65)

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

        print("\nWhich parser do you want to use?")
        print("1. Parse Tree")
        print("2. Right-Most Derivation (RMD)")
        print("3. LL Parser (Top-Down)")
        choice = input("Enter 1, 2, or 3: ")

        if choice == "1":
            tree, errors = parse(tokens)
            if errors:
                print("\nSYNTAX ERRORS:")
                for error in errors:
                    print(error)

            else:
                print("\nSyntax is valid.")
                run_semantic_analysis(tokens)
                print("\nPARSE TREE:\n")
                display_tree(tree)


        elif choice == "2":
            steps, rules_applied, syntax_errors = right_most_derivation(tokens)
            display_rmd(steps, syntax_errors)
            if not syntax_errors:
                run_semantic_analysis(tokens)
                display_rmd_window(steps)