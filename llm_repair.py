"""
llm_repair.py - Large Language Model integration for compiler syntax error explanation and code repair.
Supports:
  1. OpenRouter API (supports google/gemini-2.5-flash, etc.)
  2. Google Gemini GenAI SDK directly
Strictly adheres to formal compiler grammar validation without conferring validation authority to the LLM.
"""

import os
import re
import json
import requests
from typing import Dict, Any, Optional
from dotenv import load_dotenv

# Load environment variables from .env file if present
load_dotenv()

# Predefined Grammar context to feed into the LLM
GRAMMAR_CONTEXT = """
The target C-like language follows this exact Context-Free Grammar (CFG) for finding the greatest number in an array:
Production Rules:
1. S -> T M B A D
2. T -> int
3. M -> main()
4. B -> begin
5. D -> End
6. A -> E F G W X
7. E -> T L[10] ;
8. F -> T maxval = L[0] ;
9. G -> for C do
10. C -> i = 1 to n - 1
11. W -> if L[i] > maxval P Q R
12. P -> maxval = L[i] ;
13. Q -> endif
14. R -> endfor
15. X -> return ( maxval )

Canonical Tokens and Syntax:
- Keywords & tokens: 'int', 'main()', 'begin', 'End', 'for', 'to', 'do', 'if', 'endif', 'endfor', 'return', '(', ')', ';', '=', '>', '-', '1', 'n', 'i'
- Variables and Array references: 'L[10]', 'maxval', 'L[0]', 'L[i]'
- Every statement in E, F, P must end with a semicolon ';'.
- Function block starts with 'begin' and ends with 'End'.
- Loop starts with 'for i = 1 to n - 1 do' and terminates with 'endfor'.
- Conditional starts with 'if L[i] > maxval' and terminates with 'endif'.
"""


def get_configured_provider() -> str:
    if os.getenv("OPENROUTER_API_KEY"):
        return "OpenRouter (Gemini 2.5 Flash)"
    if os.getenv("GEMINI_API_KEY"):
        return "Google Gemini Direct"
    return "None"


def repair_with_llm(code: str, error_info: Dict[str, Any], api_key: Optional[str] = None,
                    grammar_rules_text: Optional[str] = None, grammar_mode: str = "adaptive") -> Dict[str, Any]:
    """
    Submits syntax error and code to the LLM to generate an explanation and candidate correction.
    Checks OpenRouter API first, then Google GenAI API.
    Uses active grammar rules if provided so repairs match the current compiler grammar.
    """
    if api_key is not None:
        # Explicit api_key passed by caller/UI/test: do not silently fall back to .env keys
        openrouter_key = api_key if api_key.startswith("sk-or-") else None
        gemini_key = api_key if (api_key and not api_key.startswith("sk-or-")) else None
    else:
        openrouter_key = os.getenv("OPENROUTER_API_KEY")
        gemini_key = os.getenv("GEMINI_API_KEY")

    active_key = openrouter_key or gemini_key
    if not active_key or active_key.strip() in ["", "your_openrouter_api_key_here", "your_gemini_api_key_here"]:
        return {
            "success": False,
            "error_msg": "No LLM API key configured. Set OPENROUTER_API_KEY or GEMINI_API_KEY in .env, or enter it in the sidebar.",
            "explanation": "AI repair unavailable (No API key found).",
            "likely_cause": "Missing API configuration.",
            "suggested_correction": "Add a valid OpenRouter or Gemini API key to enable AI repair.",
            "corrected_code": code,
            "changes_explained": "No changes made."
        }

    if grammar_rules_text and grammar_mode in ("general", "custom"):
        active_grammar_context = (
            f"Active Grammar Mode: {grammar_mode.upper()}\n"
            f"Production Rules (LHS -> RHS, '#' denotes epsilon):\n{grammar_rules_text}\n"
            "Note: In 'general' mode, 'ID' matches any identifier and 'NUM' matches any integer literal."
        )
    elif grammar_rules_text:
        active_grammar_context = (
            f"Active Grammar Mode: {grammar_mode.upper()}\n"
            f"Production Rules:\n{grammar_rules_text}\n\n"
            "Notes:\n"
            "- Every statement in E, F, P must end with a semicolon ';'.\n"
            "- Function block starts with 'begin' and ends with 'End'.\n"
            "- Loop starts with 'for <var> = 1 to <limit> - 1 do' and terminates with 'endfor'.\n"
            "- Conditional starts with 'if <arr[idx]> > <max_var>' and terminates with 'endif'."
        )
    else:
        active_grammar_context = GRAMMAR_CONTEXT

    # Construct the prompt with formal grammar and exact compiler error
    prompt = f"""You are an expert Compiler Design Assistant specialized in formal context-free grammars and syntax repair.
A student's C-like program failed validation under our strictly enforced compiler grammar.

=== FORMAL GRAMMAR SPECIFICATION ===
{active_grammar_context}

=== COMPILER PARSER DIAGNOSTIC ===
- Error Type: {error_info.get('error_type')}
- Error Location: Line {error_info.get('line_number')}, Column {error_info.get('column_number')}
- Unexpected Token: '{error_info.get('unexpected_token')}'
- Expected Token/Grammar: '{error_info.get('expected_token')}'
- Parser Explanation: {error_info.get('explanation')}

=== STUDENT SOURCE CODE ===
{code}

=== INSTRUCTIONS ===
1. Analyze the syntax error based STRICTLY on the formal grammar above.
2. Formulate a minimal syntax repair that will satisfy the LL(1) parser.
3. You MUST output your response as valid JSON with the following exact keys:
{{
    "explanation": "<Clear and educational explanation of what went wrong>",
    "likely_cause": "<Why this syntax error commonly occurs (e.g., omitted semicolon, typo in keyword)>",
    "suggested_correction": "<Concise summary of the fix>",
    "corrected_code": "<The complete repaired C source code>",
    "changes_explained": "<Step-by-step description of modifications applied>"
}}
Do NOT enclose the JSON in markdown code fences if possible, or use standard ```json ... ``` blocks.
Make sure 'corrected_code' contains the entire runnable code so the compiler can revalidate it.
"""

    # Strategy 1: Use OpenRouter if OpenRouter key is available
    if openrouter_key and openrouter_key.startswith("sk-or-"):
        model_name = os.getenv("OPENROUTER_MODEL", "google/gemini-2.5-flash")
        try:
            headers = {
                "Authorization": f"Bearer {openrouter_key}",
                "Content-Type": "application/json",
                "HTTP-Referer": "https://github.com/Compiler-Design-Project",
                "X-Title": "LLM-Assisted Compiler Design"
            }
            payload = {
                "model": model_name,
                "max_tokens": 1500,
                "messages": [
                    {"role": "user", "content": prompt}
                ]
            }
            resp = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers=headers,
                json=payload,
                timeout=25
            )
            if resp.status_code == 200:
                resp_json = resp.json()
                raw_text = resp_json["choices"][0]["message"]["content"]
                return _parse_llm_json_response(raw_text, code)
            else:
                err_body = resp.text
                return {
                    "success": False,
                    "error_msg": f"OpenRouter API Error (HTTP {resp.status_code}): {err_body}",
                    "explanation": "OpenRouter service returned an error status.",
                    "likely_cause": f"Status code {resp.status_code}",
                    "suggested_correction": "Check OpenRouter account credits or key validity.",
                    "corrected_code": code,
                    "changes_explained": "No changes made."
                }
        except Exception as e:
            return {
                "success": False,
                "error_msg": f"OpenRouter Network/Request Error: {str(e)}",
                "explanation": "Could not connect to OpenRouter API.",
                "likely_cause": "Network issue or connection timeout.",
                "suggested_correction": "Check your internet connection or API settings.",
                "corrected_code": code,
                "changes_explained": "No changes made."
            }

    # Strategy 2: Direct Google GenAI SDK
    if gemini_key:
        try:
            from google import genai
            client = genai.Client(api_key=gemini_key)
            model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
            response = client.models.generate_content(
                model=model_name,
                contents=prompt
            )
            return _parse_llm_json_response(response.text.strip(), code)
        except Exception as e:
            return {
                "success": False,
                "error_msg": f"Gemini API Error: {str(e)}",
                "explanation": "Could not contact Gemini service for automatic repair.",
                "likely_cause": "Network failure, invalid API key, or quota exhaustion.",
                "suggested_correction": "Use compiler error messages directly to fix the code manually.",
                "corrected_code": code,
                "changes_explained": "No changes made."
            }

    return {
        "success": False,
        "error_msg": "No viable API key found.",
        "explanation": "Unable to invoke AI repair.",
        "likely_cause": "Configuration missing.",
        "suggested_correction": "Provide an OpenRouter or Gemini API key.",
        "corrected_code": code,
        "changes_explained": "No changes made."
    }


def _parse_llm_json_response(response_text: str, original_code: str) -> Dict[str, Any]:
    """Cleans and extracts JSON payload from LLM responses."""
    clean_text = response_text.strip()
    if clean_text.startswith("```"):
        clean_text = re.sub(r"^```(?:json)?\n?", "", clean_text)
        clean_text = re.sub(r"\n?```$", "", clean_text)
    clean_text = clean_text.strip()

    try:
        parsed = json.loads(clean_text)
        return {
            "success": True,
            "error_msg": None,
            "explanation": parsed.get("explanation", "Syntax error identified."),
            "likely_cause": parsed.get("likely_cause", "Syntax deviation from formal grammar."),
            "suggested_correction": parsed.get("suggested_correction", "Modify syntax to match grammar rules."),
            "corrected_code": parsed.get("corrected_code", original_code),
            "changes_explained": parsed.get("changes_explained", "Applied grammar correction.")
        }
    except json.JSONDecodeError:
        # Fallback regex extraction if model enclosed code in markdown blocks
        code_match = re.search(r"```c?\s*(int main[\s\S]*?End)\s*```", response_text, re.IGNORECASE)
        extracted_code = code_match.group(1) if code_match else original_code
        return {
            "success": True,
            "error_msg": None,
            "explanation": response_text[:300] + "...",
            "likely_cause": "Syntactic deviation from specified LL(1) grammar.",
            "suggested_correction": "Review code structure against rules.txt.",
            "corrected_code": extracted_code,
            "changes_explained": "Extracted candidate code from model response."
        }
