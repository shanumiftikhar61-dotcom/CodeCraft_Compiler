import unittest

from compiler import compile_source


class CompilerTests(unittest.TestCase):
    def test_constant_folding_and_precedence(self):
        result = compile_source("int answer = 2 + 3 * 4;\nprint(answer);")
        self.assertTrue(result["success"], result["errors"])
        self.assertEqual(result["execution"]["output"], ["14"])
        self.assertTrue(result["optimizations"])
        self.assertIn("_cc_answer_1 = 14", result["generated_code"])
        self.assertIn("answer", [symbol["name"] for symbol in result["symbols"]])

    def test_while_loop_and_three_address_code(self):
        source = """
int count = 1;
int total = 0;
while (count <= 4) {
    total = total + count;
    count = count + 1;
}
print(total);
"""
        result = compile_source(source)
        self.assertTrue(result["success"], result["errors"])
        self.assertEqual(result["execution"]["output"], ["10"])
        self.assertTrue(any("ifFalse" in line for line in result["intermediate_code"]))
        self.assertTrue(any(line.endswith(":") for line in result["intermediate_code"]))

    def test_if_else_and_lexical_block_scope(self):
        source = """
int value = 7;
if (value > 5) {
    int value = 99;
    print(value);
} else {
    print(0);
}
print(value);
"""
        result = compile_source(source)
        self.assertTrue(result["success"], result["errors"])
        self.assertEqual(result["execution"]["output"], ["99", "7"])
        self.assertIn("_cc_value_2", result["generated_code"])

    def test_strings_escapes_and_float_conversion(self):
        result = compile_source('string message = "hi\\nthere";\nfloat amount = 2;\nprint(message);\nprint(amount);')
        self.assertTrue(result["success"], result["errors"])
        self.assertEqual(result["execution"]["output"], ["hi\nthere", "2.0"])

    def test_constant_false_loop_is_removed(self):
        result = compile_source('while (1 > 2) { print("unreachable"); }\nprint("done");')
        self.assertTrue(result["success"], result["errors"])
        self.assertEqual(result["execution"]["output"], ["done"])
        self.assertTrue(any("Removed loop" in item for item in result["optimizations"]))
        self.assertFalse(any("unreachable" in line for line in result["optimized_code"]))

    def test_undefined_variable_reports_semantic_line(self):
        result = compile_source("int first = 1;\nprint(missing);")
        self.assertFalse(result["success"])
        error = result["errors"][0]
        self.assertEqual(error["phase"], "Semantic")
        self.assertEqual(error["line"], 2)
        self.assertIn("Undefined variable", error["message"])

    def test_duplicate_declaration_is_rejected(self):
        result = compile_source("int score = 1;\nint score = 2;")
        self.assertFalse(result["success"])
        self.assertIn("Duplicate declaration", result["errors"][0]["message"])
        self.assertEqual(result["errors"][0]["line"], 2)

    def test_assignment_type_mismatch_is_rejected(self):
        result = compile_source('int score = "high";')
        self.assertFalse(result["success"])
        self.assertEqual(result["errors"][0]["phase"], "Semantic")
        self.assertIn("Cannot use string value", result["errors"][0]["message"])

    def test_uninitialized_variable_after_one_branch_is_rejected(self):
        source = "int value;\nif (1 == 1) { value = 2; }\nprint(value);"
        result = compile_source(source)
        self.assertFalse(result["success"])
        self.assertIn("uninitialized", result["errors"][0]["message"])
        self.assertEqual(result["errors"][0]["line"], 3)

    def test_both_if_branches_can_initialize_variable(self):
        source = "int value;\nif (1 == 1) { value = 2; } else { value = 3; }\nprint(value);"
        result = compile_source(source)
        self.assertTrue(result["success"], result["errors"])
        self.assertEqual(result["execution"]["output"], ["2"])

    def test_syntax_error_has_line_and_phase(self):
        result = compile_source("int value = 1;\nprint(value)")
        self.assertFalse(result["success"])
        self.assertEqual(result["errors"][0]["phase"], "Syntax")
        self.assertEqual(result["errors"][0]["line"], 2)

    def test_division_by_zero_is_an_execution_error(self):
        result = compile_source("int value = 8 / 0;\nprint(value);")
        self.assertTrue(result["success"], result["errors"])
        self.assertFalse(result["execution"]["success"])
        self.assertEqual(result["execution"]["error"]["phase"], "Execution")
        self.assertIn("Division by zero", result["execution"]["error"]["message"])

    def test_execution_step_limit_stops_infinite_loop(self):
        result = compile_source("while (1 == 1) { }")
        self.assertTrue(result["success"], result["errors"])
        self.assertFalse(result["execution"]["success"])
        self.assertIn("10000 steps", result["execution"]["error"]["message"])

    def test_unsupported_character_is_a_lexical_error(self):
        result = compile_source("print(1 @ 2);")
        self.assertFalse(result["success"])
        self.assertEqual(result["errors"][0]["phase"], "Lexical")
        self.assertEqual(result["errors"][0]["line"], 1)


if __name__ == "__main__":
    unittest.main()
