import unittest

from phase1_lexer.lexer import tokenize
from phase2_parser.rmd import right_most_derivation, derivation_as_text


def parse_with_rmd(source):
    tokens, lexical_errors = tokenize(source)
    return right_most_derivation(tokens)


class TestRightMostDerivation(unittest.TestCase):

    def test_empty_program(self):
        steps, rules_applied, errors = parse_with_rmd("")
        self.assertEqual(errors, [])
        self.assertEqual(derivation_as_text(steps), "program\n   ↓\nλ")

    def test_simple_function(self):
        steps, rules_applied, errors = parse_with_rmd("int main() { return 0; }")
        self.assertEqual(errors, [])
        self.assertEqual(steps[0]["line"], "program")
        self.assertEqual(steps[-1]["line"], "int main ( ) { return 0 ; }")
        self.assertIsNone(steps[-1]["arrow_at"])

    def test_declarations_and_assignment(self):
        source = "int main() { int a, b; int c = 5; a = c + 2; return a; }"
        steps, rules_applied, errors = parse_with_rmd(source)
        self.assertEqual(errors, [])

    def test_for_loop(self):
        source = "int main() { int s = 0; for (i = 0; i < 10; i++) { s = s + i; } return s; }"
        steps, rules_applied, errors = parse_with_rmd(source)
        self.assertEqual(errors, [])

    def test_if_condition(self):
        source = "int main() { int x = 3; if (x > 2) { x--; } return x; }"
        steps, rules_applied, errors = parse_with_rmd(source)
        self.assertEqual(errors, [])

    def test_function_with_parameters_and_call(self):
        source = "int add(int a, int b) { return a + b; } int main() { int r = add(1, 2); return r; }"
        steps, rules_applied, errors = parse_with_rmd(source)
        self.assertEqual(errors, [])

    def test_rightmost_non_terminal_is_replaced_first(self):
        steps, rules_applied, errors = parse_with_rmd("int main() { return 0; }")
        self.assertEqual(rules_applied[0], ("program", ["function", "program"]))
        self.assertEqual(rules_applied[1], ("program", []))

    def test_arrow_points_at_rightmost_non_terminal(self):
        steps, rules_applied, errors = parse_with_rmd("int main() { return 0; }")
        self.assertEqual(steps[1]["line"], "function program")
        self.assertEqual(steps[1]["arrow_at"], 12)

    def test_missing_semicolon(self):
        source = "int main() {\n  int x = 5\n  return x;\n}"
        steps, rules_applied, errors = parse_with_rmd(source)
        self.assertEqual(len(errors), 1)
        self.assertIn("line 3, column 3", errors[0])
        self.assertIn("unexpected 'return'", errors[0])

    def test_missing_closing_parenthesis(self):
        steps, rules_applied, errors = parse_with_rmd("int main( { return 0; }")
        self.assertEqual(len(errors), 1)
        self.assertIn("unexpected '{'", errors[0])

    def test_missing_closing_brace(self):
        steps, rules_applied, errors = parse_with_rmd("int main() { return 0;")
        self.assertEqual(errors, ["Syntax error: unexpected end of input"])

    def test_assignment_without_value(self):
        steps, rules_applied, errors = parse_with_rmd("int main() { x = ; }")
        self.assertEqual(len(errors), 1)
        self.assertIn("unexpected ';'", errors[0])

    def test_statement_outside_function(self):
        steps, rules_applied, errors = parse_with_rmd("x = 5;")
        self.assertEqual(len(errors), 1)

    def test_error_gives_no_steps(self):
        steps, rules_applied, errors = parse_with_rmd("int main() { x = ; }")
        self.assertEqual(steps, [])
        self.assertEqual(rules_applied, [])


if __name__ == "__main__":
    unittest.main()