from phase1_lexer.lexer import tokenize
from phase2_parser.parse_tree import parse
from phase2_parser.rmd import right_most_derivation, derivation_as_text
from phase2_parser.ll import parse as ll_parse, format_ll_slide_trace
from phase3_semantic.analyzer import analyze
from phase4_intermediate.intermediate_code import generate_code, quad_text
from phase5_optimization.optimizer import optimize_and_report


def tree_to_dict(node):
    """Convert the compiler's parse tree into JSON-safe data."""
    if not isinstance(node, dict):
        return str(node)

    result = {"name": node.get("name", "")}

    for key in ("lexeme", "line", "col", "type"):
        if key in node:
            result[key] = node[key]

    if "entry" in node and isinstance(node["entry"], dict):
        entry = node["entry"]
        result["entry"] = {
            "identifier": entry.get("identifier"),
            "type": entry.get("type"),
            "scope": entry.get("scope"),
            "parameter_count": entry.get("parameter_count")
        }

    result["children"] = [
        tree_to_dict(child) for child in node.get("children", [])
    ]
    return result


def quad_to_dict(quad, index):
    op, arg1, arg2, result = quad
    return {
        "step": index,
        "op": op,
        "arg1": arg1,
        "arg2": arg2,
        "result": result,
        "text": quad_text(quad)
    }


def compile_source(source, parser_choice="parse_tree"):
    result = {
        "status": "started",
        "tokens": [],
        "lexical_errors": [],
        "syntax_errors": [],
        "semantic_errors": [],
        "symbol_table": [],
        "parse_tree": None,
        "derivation": "",
        "ll_trace": [],
        "ll_summary": "",
        "three_address_code": [],
        "optimized_code": [],
        "optimization_before": [],
        "message": ""
    }

    # Phase 1: lexical analysis
    tokens, lexical_errors = tokenize(source)
    result["tokens"] = tokens
    result["lexical_errors"] = lexical_errors

    if lexical_errors:
        result["status"] = "lexical_error"
        result["message"] = "Lexical analysis found errors. Later phases were not run."
        return result

    if not tokens:
        result["status"] = "empty"
        result["message"] = "No source code was entered."
        return result

    # Phase 2: select the requested parser.
    if parser_choice == "ll":
        tree, syntax_errors = ll_parse(tokens)
        if not syntax_errors and tree is not None:
            trace_rows, summary = format_ll_slide_trace(tree, tokens, empty_symbol="δ")
            result["ll_trace"] = trace_rows
            result["ll_summary"] = summary
    elif parser_choice == "rmd":
        steps, rules_applied, syntax_errors = right_most_derivation(tokens)
        result["derivation"] = derivation_as_text(steps) if not syntax_errors else ""
        # RMD produces derivation steps; build the ordinary parse tree for phases 3-5.
        tree = None
        if not syntax_errors:
            tree, tree_errors = parse(tokens)
            if tree_errors:
                syntax_errors = tree_errors
    else:
        tree, syntax_errors = parse(tokens)

    result["syntax_errors"] = syntax_errors

    if syntax_errors:
        result["status"] = "syntax_error"
        result["message"] = "Syntax analysis found errors. Semantic analysis was not run."
        return result

    result["parse_tree"] = tree_to_dict(tree)

    # Phase 3: semantic analysis
    symbol_table, semantic_errors = analyze(tree)
    result["semantic_errors"] = semantic_errors
    result["symbol_table"] = symbol_table.get("all_entries", [])

    if semantic_errors:
        result["status"] = "semantic_error"
        result["message"] = "Semantic analysis found errors. Code generation was skipped."
        return result

    # Phase 4: intermediate code generation
    code = generate_code(tree)
    result["three_address_code"] = [
        quad_to_dict(quad, i) for i, quad in enumerate(code)
    ]

    # Phase 5: optimization
    before, after = optimize_and_report(code)
    result["optimized_code"] = [
        quad_to_dict(quad, i) for i, quad in enumerate(after)
    ]
    result["optimization_before"] = [
        quad_to_dict(quad, i) for i, quad in enumerate(before)
    ]

    result["status"] = "success"
    result["message"] = "Compilation completed successfully."
    return result