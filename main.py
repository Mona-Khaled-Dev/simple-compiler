import sys
from phase1_lexer.lexer import tokenize
from phase2_parser.parse_tree import parse, display_tree
from phase2_parser.rmd import right_most_derivation, derivation_as_text, display_rmd_window
from phase2_parser.ll import parse as ll_parse, display_parse_tree, display_syntax_errors
from phase3_semantic.analyzer import analyze, display_errors, display_annotated_tree
from phase3_semantic.symbol_table import display_symbol_table
from phase4_intermediate.intermediate_code import (
    generate_code, display_three_address_code, display_quadruples
)
from phase5_optimization.optimizer import optimize_and_report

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

def run_semantic_analysis(tree, source_code):
    """Returns True when the program has no semantic errors."""
    symbol_table, semantic_errors = analyze(tree)

    print("\nSEMANTIC ANALYSIS")
    print("-" * 65)

    if semantic_errors:
        display_errors(semantic_errors, source_code)
        print("-" * 65)
        return False

    print("No semantic errors.")
    display_symbol_table(symbol_table)
    display_annotated_tree(tree)
    print("-" * 65)
    return True

def run_code_generation(tree):
    print("\nINTERMEDIATE CODE GENERATION")
    print("-" * 65)

    code = generate_code(tree)
    display_three_address_code(code)
    display_quadruples(code)

    print("-" * 65)

    before, after = optimize_and_report(code)

    print("\nOPTIMIZATION - BEFORE")
    print("-" * 65)
    display_three_address_code(before)
    display_quadruples(before)

    print("\nOPTIMIZATION - AFTER")
    print("-" * 65)
    display_three_address_code(after)
    display_quadruples(after)
    print("-" * 65)

def run_back_end(tree, source_code):
    """Phase 3, then phase 4 only if phase 3 found no errors."""
    if run_semantic_analysis(tree, source_code):
        run_code_generation(tree)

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

tokens = []
errors = []
source_code = []

if len(sys.argv) > 1:   # python main.py program.txt reads the program from a file
    source_code = open(sys.argv[1]).read().split("\n")
else:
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

        print("\nWhich parser do you want to use?")
        print("1. Parse Tree")
        print("2. Right-Most Derivation (RMD)")
        print("3. LL Parser (Top-Down)")
        choice = input("Enter 1, 2, or 3: ").strip()

        if choice == "1":
            tree, errors = parse(tokens)
            if errors:
                print("\nSYNTAX ERRORS:")
                for error in errors:
                    print(error)

            else:
                print("\nSyntax is valid.")
                print("\nPARSE TREE:\n")
                display_tree(tree)
                run_back_end(tree, source_code)

        elif choice == "2":
            steps, rules_applied, syntax_errors = right_most_derivation(tokens)
            display_rmd(steps, syntax_errors)
            if not syntax_errors:
                # The derivation has no tree, so build one for phases 3 and 4
                tree, errors = parse(tokens)
                if errors:
                    print("\nSYNTAX ERRORS:")
                    for error in errors:
                        print(error)
                else:
                    run_back_end(tree, source_code)
                    display_rmd_window(steps)

        elif choice == "3":
            tree, errors = ll_parse(tokens)
            if errors:
                display_syntax_errors(errors)

            else:
                print("\nSyntax is valid.")
                display_parse_tree(tree)
                run_back_end(tree, source_code)

        else:
            print("\nInvalid choice. Please enter 1, 2, or 3.")