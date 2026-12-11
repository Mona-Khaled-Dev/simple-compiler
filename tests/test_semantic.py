import unittest

from phase1_lexer.lexer import tokenize
from phase2_parser.parse_tree import parse
from phase3_semantic.analyzer import analyze


def analyze_source(source):
    tokens, lexical_errors = tokenize(source)
    tree, syntax_errors = parse(tokens)
    symbol_table, semantic_errors = analyze(tree)
    return symbol_table, semantic_errors


def find_in_table(symbol_table, identifier):
    for entry in symbol_table["all_entries"]:
        if entry["identifier"] == identifier:
            return entry
    return None


def find_nodes(node, name):
    found = []
    if node["name"] == name:
        found.append(node)
    for child in node["children"]:
        found = found + find_nodes(child, name)
    return found


class TestSemanticAnalyzer(unittest.TestCase):

    def test_valid_program_has_no_errors(self):
        source = """int add(int a, int b) { return a + b; }
int main() {
  int s = 0;
  int i;
  for (i = 0; i < 10; i++) {
    if (i > 5) { s = s + add(i, 1); }
  }
  return s;
}"""
        symbol_table, errors = analyze_source(source)
        self.assertEqual(errors, [])

    def test_symbol_table_entries(self):
        symbol_table, errors = analyze_source("int add(int a, int b) { int c = a + b; return c; }")
        self.assertEqual(find_in_table(symbol_table, "add")["type"], "function")
        self.assertEqual(find_in_table(symbol_table, "add")["parameter_count"], 2)
        self.assertEqual(find_in_table(symbol_table, "add")["scope"], "global")
        self.assertEqual(find_in_table(symbol_table, "a")["type"], "int")
        self.assertEqual(find_in_table(symbol_table, "c")["scope"], "add")

    def test_block_scope_name(self):
        symbol_table, errors = analyze_source("int main() { int i; for (i = 0; i < 3; i++) { int t = 1; } return i; }")
        self.assertEqual(find_in_table(symbol_table, "t")["scope"], "main > for block 1")

    def test_undeclared_variable(self):
        symbol_table, errors = analyze_source("int main() {\n  x = 15;\n  return 0;\n}")
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0]["line"], 2)
        self.assertEqual(errors[0]["col"], 3)
        self.assertEqual(errors[0]["name"], "x")
        self.assertEqual(errors[0]["message"], "is undeclared")

    def test_used_before_declared(self):
        symbol_table, errors = analyze_source("int main() { x = 15; int x = 10; return x; }")
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0]["message"], "is undeclared")

    def test_multiple_declaration(self):
        symbol_table, errors = analyze_source("int main() { int x = 10; int y = 20; int x = 30; return x; }")
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0]["message"], "is declared twice in main")

    def test_duplicate_parameter(self):
        symbol_table, errors = analyze_source("int f(int a, int a) { return a; }")
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0]["message"], "is declared twice in f")

    def test_duplicate_function(self):
        symbol_table, errors = analyze_source("int f() { return 0; } int f() { return 1; }")
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0]["message"], "is declared twice in global")

    def test_same_name_in_different_functions_is_allowed(self):
        symbol_table, errors = analyze_source("int f() { int x = 1; return x; } int g() { int x = 2; return x; }")
        self.assertEqual(errors, [])

    def test_variable_is_gone_after_its_block(self):
        source = "int main() { int i; for (i = 0; i < 3; i++) { int t = 1; } return t; }"
        symbol_table, errors = analyze_source(source)
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0]["message"], "is undeclared here (it only exists inside main > for block 1)")

    def test_calling_undeclared_function(self):
        symbol_table, errors = analyze_source("int main() { return g(1); } int g(int z) { return z; }")
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0]["name"], "g")
        self.assertEqual(errors[0]["message"], "is undeclared")

    def test_recursive_call_is_allowed(self):
        symbol_table, errors = analyze_source("int f(int n) { return f(n); }")
        self.assertEqual(errors, [])

    def test_wrong_number_of_arguments(self):
        source = "int add(int a, int b) { return a + b; } int main() { int r = add(1); return r; }"
        symbol_table, errors = analyze_source(source)
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0]["message"], "needs 2 arguments, but 1 was given")

    def test_function_used_as_value(self):
        source = "int add(int a, int b) { return a + b; } int main() { int r = 0; r = add; return r; }"
        symbol_table, errors = analyze_source(source)
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0]["message"], "is a function, so it needs ( ) to be called")

    def test_assigning_to_function(self):
        source = "int f() { return 0; } int main() { f = 3; return 0; }"
        symbol_table, errors = analyze_source(source)
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0]["message"], "is a function, so it can't be assigned to")

    def test_calling_a_variable(self):
        symbol_table, errors = analyze_source("int main() { int r = 0; r(2); return r; }")
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0]["message"], "is a variable, not a function")

    def test_errors_are_in_line_order(self):
        source = "int add(int a, int b) { return a; }\nint main() {\n  int r = add(1);\n  y = 2;\n  return r;\n}"
        symbol_table, errors = analyze_source(source)
        self.assertEqual([error["line"] for error in errors], [3, 4])

    def test_tree_is_annotated(self):
        tokens, lexical_errors = tokenize("int main() { int x = 1; return x + 2; }")
        tree, syntax_errors = parse(tokens)
        analyze(tree)

        expressions = find_nodes(tree, "expression")
        self.assertEqual(len(expressions), 2)
        for expression in expressions:
            self.assertEqual(expression["type"], "int")

        uses_of_x = find_nodes(tree, "ID")[-1]
        self.assertEqual(uses_of_x["entry"]["identifier"], "x")
        self.assertEqual(uses_of_x["entry"]["scope"], "main")


if __name__ == "__main__":
    unittest.main()