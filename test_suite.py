"""
test_suite.py - Academic and Comprehensive Test Suite for Grammar Validation, Error Detection, and LLM Repair.
Covers:
  Test 1: Correct C program (Expected: VALID)
  Test 2: Missing semicolon (Expected: SYNTAX ERROR)
  Test 3: Missing closing bracket / End keyword (Expected: SYNTAX ERROR)
  Test 4: Invalid assignment syntax (Expected: SYNTAX ERROR)
  Test 5: Incorrect declaration (Expected: SYNTAX ERROR)
  Test 6: LLM repairs missing semicolon (Mock & End-to-End revalidation -> VALID)
  Test 7: LLM returns incorrect correction (Expected: STILL INVALID)
  Test 8: LLM API unavailable (Expected: Existing parser continues working)
"""

import unittest
from unittest.mock import patch
from compiler_core import CompilerEngine
from repair_workflow import RepairWorkflow

# Standard valid greatest-number array program from original project
VALID_PROGRAM = """int main()
begin
int L[10] ;
int maxval = L[0] ;
for i = 1 to n - 1 do
if L[i] > maxval
maxval = L[i] ;
endif
endfor
return ( maxval )
End"""

# Test cases with intentional syntactical deviations
TEST_2_MISSING_SEMICOLON = """int main()
begin
int L[10]
int maxval = L[0] ;
for i = 1 to n - 1 do
if L[i] > maxval
maxval = L[i] ;
endif
endfor
return ( maxval )
End"""

TEST_3_MISSING_END = """int main()
begin
int L[10] ;
int maxval = L[0] ;
for i = 1 to n - 1 do
if L[i] > maxval
maxval = L[i] ;
endif
endfor
return ( maxval )"""

TEST_4_INVALID_ASSIGNMENT = """int main()
begin
int L[10] ;
int maxval L[0] ;
for i = 1 to n - 1 do
if L[i] > maxval
maxval = L[i] ;
endif
endfor
return ( maxval )
End"""

TEST_5_INCORRECT_DECLARATION = """int main()
begin
float L[10] ;
int maxval = L[0] ;
for i = 1 to n - 1 do
if L[i] > maxval
maxval = L[i] ;
endif
endfor
return ( maxval )
End"""


class TestCompilerErrorAndRepair(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = CompilerEngine()
        cls.workflow = RepairWorkflow(cls.engine)

    def test_1_correct_c_program(self):
        """Test 1: Correct C program -> Expected: VALID."""
        result = self.engine.validate_code(VALID_PROGRAM)
        self.assertTrue(result["valid"], "Valid program must pass LL(1) parsing.")
        self.assertEqual(result["status"], "VALID")
        self.assertIsNone(result["error"])

    def test_2_missing_semicolon(self):
        """Test 2: Missing semicolon -> Expected: SYNTAX ERROR."""
        result = self.engine.validate_code(TEST_2_MISSING_SEMICOLON)
        self.assertFalse(result["valid"], "Missing semicolon must be rejected.")
        self.assertIsNotNone(result["error"])
        self.assertEqual(result["error"].error_type, "Missing Semicolon")
        self.assertEqual(result["error"].expected_token, ";")

    def test_3_missing_closing_keyword(self):
        """Test 3: Missing End keyword -> Expected: SYNTAX ERROR."""
        result = self.engine.validate_code(TEST_3_MISSING_END)
        self.assertFalse(result["valid"], "Missing End block must be rejected.")
        self.assertIsNotNone(result["error"])
        self.assertIn("End", result["error"].expected_token)

    def test_4_invalid_assignment(self):
        """Test 4: Invalid assignment syntax -> Expected: SYNTAX ERROR."""
        result = self.engine.validate_code(TEST_4_INVALID_ASSIGNMENT)
        self.assertFalse(result["valid"], "Missing '=' must be rejected.")
        self.assertIsNotNone(result["error"])
        self.assertIn(result["error"].error_type, ["Missing Assignment Operator", "Syntax Error (No LL(1) Table Transition)"])

    def test_5_incorrect_declaration(self):
        """Test 5: Incorrect declaration structure (float instead of int) -> Expected: SYNTAX ERROR."""
        result = self.engine.validate_code(TEST_5_INCORRECT_DECLARATION)
        self.assertFalse(result["valid"], "Unsupported type 'float' must fail grammar validation.")
        self.assertIsNotNone(result["error"])

    def test_6_llm_repairs_missing_semicolon(self):
        """Test 6: End-to-end RepairWorkflow revalidates a valid LLM patch -> Expected: VALID."""
        mock_llm_response = {
            "success": True,
            "error_msg": None,
            "explanation": "Missing semicolon after int L[10].",
            "likely_cause": "Omitted statement terminator.",
            "suggested_correction": "Add ';' after int L[10].",
            "corrected_code": VALID_PROGRAM,
            "changes_explained": "Added semicolon on line 3."
        }
        with patch("repair_workflow.repair_with_llm", return_value=mock_llm_response) as mocked_llm:
            pipeline_res = self.workflow.run_pipeline(TEST_2_MISSING_SEMICOLON, api_key="TEST_KEY")
        self.assertTrue(mocked_llm.called)
        self.assertFalse(pipeline_res["is_initially_valid"])
        self.assertTrue(pipeline_res["repair_successful"])
        self.assertEqual(pipeline_res["final_status"], "VALID")

    def test_7_llm_returns_incorrect_correction(self):
        """Test 7: End-to-end RepairWorkflow rejects flawed LLM correction -> Expected: STILL INVALID."""
        bad_repair_code = """int main()
begin
int L[10] ;
maxval = 999 ;
End"""
        mock_bad_response = {
            "success": True,
            "error_msg": None,
            "explanation": "Attempted repair.",
            "likely_cause": "Hallucinated replacement.",
            "suggested_correction": "Replaced body.",
            "corrected_code": bad_repair_code,
            "changes_explained": "Invalid patch."
        }
        with patch("repair_workflow.repair_with_llm", return_value=mock_bad_response):
            pipeline_res = self.workflow.run_pipeline(TEST_2_MISSING_SEMICOLON, api_key="TEST_KEY")
        self.assertFalse(pipeline_res["repair_successful"])
        self.assertEqual(pipeline_res["final_status"], "STILL INVALID")
        self.assertIsNotNone(pipeline_res["revalidation"]["error"])

    def test_8_llm_api_unavailable(self):
        """Test 8: LLM API unavailable -> Existing parser continues working normally."""
        pipeline_res = self.workflow.run_pipeline(TEST_2_MISSING_SEMICOLON, api_key="INVALID_OR_MISSING_KEY")
        # Parser properly identified initial error
        self.assertFalse(pipeline_res["is_initially_valid"])
        self.assertEqual(pipeline_res["initial_validation"]["error"].error_type, "Missing Semicolon")
        # Workflow gracefully handled missing API without crashing
        self.assertIn(pipeline_res["final_status"], ["REPAIR_UNAVAILABLE", "STILL INVALID"])

    def test_9_dynamic_adaptive_grammar_updates_sets_and_table(self):
        """Test 9: Adaptive mode updates rules, FIRST/FOLLOW sets, and LL(1) table for program identifiers."""
        adapt_engine = CompilerEngine(mode="adaptive")
        custom_var_prog = """int main()
begin
int nums[25] ;
int best = nums[0] ;
for idx = 1 to count - 1 do
if nums[idx] > best
best = nums[idx] ;
endif
endfor
return ( best )
End"""
        res = adapt_engine.validate_code(custom_var_prog)
        self.assertTrue(res["valid"], f"Adaptive engine should accept renamed variables: {res['message']}")
        self.assertIn("best", adapt_engine.firsts["P"])
        self.assertIn("nums[25]", adapt_engine.follows["T"])
        self.assertIn("nums[idx]", adapt_engine.table_terminals)
        self.assertTrue(adapt_engine.grammar_is_ll1)

    def test_10_general_mini_c_grammar_supports_arbitrary_programs(self):
        """Test 10: Generalized Mini-C mode validates diverse C-like programs and catches real errors."""
        gen_engine = CompilerEngine(mode="general")
        self.assertTrue(gen_engine.grammar_is_ll1)

        custom_prog = """int main() {
int a = 5 ;
int b = a + 10 ;
if b > 10
b = b - 1 ;
else
b = b + 1 ;
endif
return ( b ) ;
}"""
        res_valid = gen_engine.validate_code(custom_prog)
        self.assertTrue(res_valid["valid"], f"General Mini-C should parse valid program: {res_valid['message']}")

        broken_prog = """int main() {
int a = 5
return a ;
}"""
        res_invalid = gen_engine.validate_code(broken_prog)
        self.assertFalse(res_invalid["valid"])

    def test_11_custom_grammar_rebuilds_first_follow_and_table(self):
        """Test 11: Custom CFG dynamically computes FIRST, FOLLOW, and LL(1) table."""
        custom_engine = CompilerEngine(
            custom_rules=[
                "E -> E + T | T",
                "T -> T * F | F",
                "F -> ( E ) | id"
            ],
            mode="custom"
        )
        self.assertTrue(custom_engine.grammar_is_ll1)
        self.assertEqual(custom_engine.firsts["E"], {"(", "id"})
        self.assertEqual(custom_engine.follows["E"], {"$", ")"})
        self.assertIn("+", custom_engine.table_terminals)
        self.assertTrue(custom_engine.validate_code("id + id * id")["valid"])
        self.assertFalse(custom_engine.validate_code("id + * id")["valid"])


if __name__ == "__main__":
    unittest.main()
