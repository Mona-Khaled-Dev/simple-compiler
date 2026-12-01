import unittest

from phase1_lexer.lexer import tokenize
class TestLexer(unittest.TestCase):

    def test_basic_tokens(self):
        source = "int age = 20;"

        tokens, errors = tokenize(source)

        expected = [
            ("int", "RESERVED_WORD"),
            ("age", "IDENTIFIER"),
            ("=", "OPERATOR"),
            ("20", "CONSTANT"),
            (";", "PUNCTUATION")
        ]

        actual = [
            (token["lexeme"], token["type"])
            for token in tokens
        ]

        self.assertEqual(actual, expected)
        self.assertEqual(errors, [])

    def test_reserved_words_and_identifiers(self):
        source = "int for if return integer"

        tokens, errors = tokenize(source)

        expected_types = [
            "RESERVED_WORD", "RESERVED_WORD", "RESERVED_WORD", "RESERVED_WORD", "IDENTIFIER"
        ]

        actual_types = [
            token["type"] for token in tokens
        ]

        self.assertEqual(actual_types, expected_types)
        self.assertEqual(errors, [])

    def test_operators(self):
        source = "++ -- <= >= == != = + - * / < >"

        tokens, errors = tokenize(source)

        expected = [
            "OPERATOR", "OPERATOR", "OPERATOR", "OPERATOR", "OPERATOR", "OPERATOR",
            "OPERATOR", "OPERATOR", "OPERATOR", "OPERATOR", "OPERATOR", "OPERATOR", "OPERATOR"
        ]

        actual = [token["type"] for token in tokens]

        self.assertEqual(actual, expected)
        self.assertEqual(errors, [])

    def test_operator_with_space(self):
        source = "< ="

        tokens, errors = tokenize(source)

        self.assertEqual(
            [token["type"] for token in tokens],
            ["OPERATOR", "OPERATOR"]
        )
        self.assertEqual(errors, [])

    def test_line_and_column(self):
        source = "int age;\nreturn 20;"

        tokens, errors = tokenize(source)

        self.assertEqual(tokens[0]["line"], 1)
        self.assertEqual(tokens[0]["col"], 1)

        self.assertEqual(tokens[3]["line"], 2)
        self.assertEqual(tokens[3]["col"], 1)

        self.assertEqual(errors, [])

    def test_invalid_character(self):
        source = "int age @ 20;"

        tokens, errors = tokenize(source)

        self.assertEqual(len(errors), 1)
        self.assertIn("@", errors[0])


if __name__ == "__main__":
    unittest.main()