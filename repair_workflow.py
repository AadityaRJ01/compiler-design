"""
repair_workflow.py - Orchestrates the End-to-End Automatic Code Repair Pipeline.
Pipeline:
  Original C Program -> Existing Parser -> Syntax Error Detection
  -> LLM Repair Suggestion -> Corrected C Program -> Existing Parser Again
  -> Final Validation Result (VALID or STILL INVALID).
"""

from typing import Dict, Any, Optional
from compiler_core import CompilerEngine
from llm_repair import repair_with_llm


class RepairWorkflow:
    def __init__(self, engine: Optional[CompilerEngine] = None):
        self.engine = engine if engine else CompilerEngine()

    def run_pipeline(self, code: str, api_key: Optional[str] = None) -> Dict[str, Any]:
        """
        Executes the full validation and automatic repair workflow.
        Ensures strict authority: LLM never decides validity; original parser always revalidates.
        """
        # Step 1: Initial Parsing
        initial_val = self.engine.validate_code(code)

        pipeline_result = {
            "original_code": code,
            "initial_validation": initial_val,
            "is_initially_valid": initial_val["valid"],
            "llm_result": None,
            "corrected_code": code,
            "revalidation": None,
            "final_status": "VALID" if initial_val["valid"] else "PENDING_REPAIR",
            "repair_successful": False
        }

        # If already valid, no repair needed
        if initial_val["valid"]:
            return pipeline_result

        # Step 2: Extract Error Info & Request LLM Repair
        err_obj = initial_val["error"]
        err_dict = err_obj.to_dict() if err_obj else {}
        llm_res = repair_with_llm(
            code,
            err_dict,
            api_key=api_key,
            grammar_rules_text=self.engine.get_grammar_text(),
            grammar_mode=self.engine.mode
        )
        pipeline_result["llm_result"] = llm_res

        # If LLM API call failed or is unavailable
        if not llm_res["success"]:
            pipeline_result["final_status"] = "REPAIR_UNAVAILABLE"
            pipeline_result["revalidation"] = initial_val
            pipeline_result["repair_successful"] = False
            return pipeline_result

        # Step 3: Revalidate Corrected Code Using the ORIGINAL Parser
        candidate_code = llm_res.get("corrected_code", code)
        pipeline_result["corrected_code"] = candidate_code

        reval_res = self.engine.validate_code(candidate_code)
        pipeline_result["revalidation"] = reval_res

        # Step 4: Strict Decision Based EXCLUSIVELY on Original Parser
        if reval_res["valid"]:
            pipeline_result["final_status"] = "VALID"
            pipeline_result["repair_successful"] = True
        else:
            pipeline_result["final_status"] = "STILL INVALID"
            pipeline_result["repair_successful"] = False

        return pipeline_result
