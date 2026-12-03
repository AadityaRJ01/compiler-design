"""
app.py - Streamlit Web Application for LLM-Assisted Syntax Error Detection and Automatic Code Repair.
Provides:
  1. Dashboard (Live session analytics, execution counters)
  2. Code Editor (Fully editable st.text_area, sample loader, file uploader, reset button)
  3. Syntax Analysis (Tokens table, First/Follow sets, parse table inspection, step-by-step trace)
  4. AI Error Explanation (Plain language diagnostics, root cause, suggested fix)
  5. Automatic Repair (Diff view, candidate code, parser revalidation badge)
  6. Testing (Automated execution of 8 test cases with visual pass/fail indicators)
  7. About Project (Compiler architecture, LLM workflow, theory, limitations)
"""

import streamlit as st
import pandas as pd
from unittest.mock import patch
from compiler_core import CompilerEngine, BASE_RULES, GENERAL_MINI_C_RULES
from repair_workflow import RepairWorkflow
from test_suite import (
    VALID_PROGRAM, TEST_2_MISSING_SEMICOLON, TEST_3_MISSING_END,
    TEST_4_INVALID_ASSIGNMENT, TEST_5_INCORRECT_DECLARATION
)

GENERAL_SAMPLE_PROGRAM = """int main() {
int a = 5 ;
int b = a + 10 ;
if b > 10
b = b - 1 ;
else
b = b + 1 ;
endif
return ( b ) ;
}"""

ADAPTIVE_RENAMED_SAMPLE = """int main()
begin
int scores[20] ;
int biggest = scores[0] ;
for k = 1 to size - 1 do
if scores[k] > biggest
biggest = scores[k] ;
endif
endfor
return ( biggest )
End"""

# Page configuration
st.set_page_config(
    page_title="LLM-Assisted Compiler Syntax Repair",
    page_icon="⚙️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ----------------- SESSION STATE INITIALIZATION -----------------
if "grammar_mode" not in st.session_state:
    st.session_state.grammar_mode = "adaptive"

if "custom_grammar_text" not in st.session_state:
    st.session_state.custom_grammar_text = "\n".join(BASE_RULES)

if "engine" not in st.session_state:
    st.session_state.engine = CompilerEngine(mode=st.session_state.grammar_mode)
if "workflow" not in st.session_state:
    st.session_state.workflow = RepairWorkflow(st.session_state.engine)

if "stats" not in st.session_state:
    st.session_state.stats = {
        "analyzed": 0,
        "valid": 0,
        "invalid": 0,
        "repaired": 0
    }

if "history" not in st.session_state:
    st.session_state.history = []

if "custom_tests" not in st.session_state:
    st.session_state.custom_tests = []

# Key for st.text_area widget state
if "editor_code" not in st.session_state:
    st.session_state.editor_code = VALID_PROGRAM

# Tracks the last code that was parsed
if "analyzed_code" not in st.session_state:
    st.session_state.analyzed_code = None

if "last_analysis" not in st.session_state:
    st.session_state.last_analysis = None

if "pipeline_result" not in st.session_state:
    st.session_state.pipeline_result = None


# ----------------- CALLBACKS FOR CODE & GRAMMAR UPDATES -----------------
def grammar_mode_change_callback():
    mode_label = st.session_state.grammar_mode_selector
    label_to_mode = {
        "Adaptive (Auto-adapts to program)": "adaptive",
        "Generalized Mini-C (Any C-like code)": "general",
        "Custom Grammar (Editable CFG)": "custom"
    }
    new_mode = label_to_mode.get(mode_label, "adaptive")
    st.session_state.grammar_mode = new_mode
    if new_mode == "custom":
        rules_list = [r.strip() for r in st.session_state.custom_grammar_text.splitlines() if r.strip()]
        try:
            st.session_state.engine.set_mode("custom", custom_rules=rules_list)
        except Exception:
            st.session_state.engine.set_mode("custom", custom_rules=list(BASE_RULES))
    else:
        st.session_state.engine.set_mode(new_mode)
        st.session_state.custom_grammar_text = st.session_state.engine.get_grammar_text()
    st.session_state.last_analysis = None
    st.session_state.pipeline_result = None


def load_sample_callback():
    choice = st.session_state.sample_selector
    code_map = {
        "1. Valid Greatest-Number Program": VALID_PROGRAM,
        "2. Missing Semicolon Error": TEST_2_MISSING_SEMICOLON,
        "3. Missing End Keyword Error": TEST_3_MISSING_END,
        "4. Missing Assignment Operator Error": TEST_4_INVALID_ASSIGNMENT,
        "5. Unsupported Type Specifier Error": TEST_5_INCORRECT_DECLARATION,
        "6. Renamed Identifiers (Dynamic Adaptive)": ADAPTIVE_RENAMED_SAMPLE,
        "7. Generalized Mini-C Program": GENERAL_SAMPLE_PROGRAM
    }
    if choice in code_map:
        st.session_state.editor_code = code_map[choice]
        if choice == "7. Generalized Mini-C Program" and st.session_state.grammar_mode != "general":
            st.session_state.grammar_mode = "general"
            st.session_state.engine.set_mode("general")
            st.session_state.custom_grammar_text = st.session_state.engine.get_grammar_text()
        # Invalidate previous analysis so fresh analysis is required
        st.session_state.last_analysis = None
        st.session_state.pipeline_result = None


def upload_file_callback():
    uploaded = st.session_state.file_uploader_widget
    if uploaded is not None:
        st.session_state.editor_code = uploaded.read().decode("utf-8")
        st.session_state.last_analysis = None
        st.session_state.pipeline_result = None


def reset_default_callback():
    st.session_state.editor_code = VALID_PROGRAM
    st.session_state.sample_selector = "Select Sample..."
    st.session_state.last_analysis = None
    st.session_state.pipeline_result = None


# ----------------- SIDEBAR SETTINGS -----------------
with st.sidebar:
    st.title("⚙️ Compiler Settings")
    st.markdown("LLM-Assisted Syntax Validation & Repair Engine")
    
    st.subheader("🔑 AI Service Configuration")
    user_api_key = st.text_input(
        "OpenRouter / Gemini API Key",
        type="password",
        placeholder="Enter key (or uses .env)",
        help="Optional: If omitted, reads OPENROUTER_API_KEY or GEMINI_API_KEY from .env."
    )
    from llm_repair import get_configured_provider
    active_provider = get_configured_provider()
    st.caption(f"Active Provider: **{active_provider}**")

    st.markdown("---")
    st.subheader("🧩 Grammar Mode")
    mode_options = [
        "Adaptive (Auto-adapts to program)",
        "Generalized Mini-C (Any C-like code)",
        "Custom Grammar (Editable CFG)"
    ]
    mode_index_map = {"adaptive": 0, "general": 1, "custom": 2}
    st.selectbox(
        "Select Grammar Engine Mode:",
        mode_options,
        index=mode_index_map.get(st.session_state.grammar_mode, 0),
        key="grammar_mode_selector",
        on_change=grammar_mode_change_callback,
        help="Adaptive updates FIRST/FOLLOW/LL(1) table from your program's identifiers; Generalized supports arbitrary Mini-C code; Custom lets you edit CFG rules directly."
    )

    st.markdown("---")
    st.subheader("📚 Sample Programs")
    st.selectbox(
        "Load Predefined Test Program:",
        [
            "Select Sample...",
            "1. Valid Greatest-Number Program",
            "2. Missing Semicolon Error",
            "3. Missing End Keyword Error",
            "4. Missing Assignment Operator Error",
            "5. Unsupported Type Specifier Error",
            "6. Renamed Identifiers (Dynamic Adaptive)",
            "7. Generalized Mini-C Program"
        ],
        key="sample_selector",
        on_change=load_sample_callback
    )

    st.file_uploader(
        "📂 Upload C File (.c or .txt)",
        type=["c", "txt"],
        key="file_uploader_widget",
        on_change=upload_file_callback
    )

    st.button("🔄 Reset Editor to Default", on_click=reset_default_callback, use_container_width=True)

    st.markdown("---")
    st.caption("Compiler Design Final Project — LL(1) Grammar & LLM Repair")


# ----------------- NAVIGATION TABS -----------------
tab_dash, tab_editor, tab_syntax, tab_repair, tab_tests, tab_about = st.tabs([
    "📊 Dashboard",
    "📝 Code Editor & Run",
    "🔍 Syntax Analysis",
    "🤖 AI Error Repair",
    "🧪 Test Suite",
    "ℹ️ About Project"
])


# ==================== 1. DASHBOARD ====================
with tab_dash:
    st.header("📊 Analytical Dashboard")
    st.markdown("""
    This platform unites **traditional deterministic compiler theory** (LL(1) predictive parsing) with 
    **state-of-the-art Generative AI** (Google Gemini) for automated syntax diagnostics and code repair.
    """)

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric(label="Programs Analyzed", value=st.session_state.stats["analyzed"])
    with col2:
        st.metric(label="Valid Programs", value=st.session_state.stats["valid"])
    with col3:
        st.metric(label="Syntax Errors Found", value=st.session_state.stats["invalid"])
    with col4:
        st.metric(label="Successfully Repaired", value=st.session_state.stats["repaired"])

    st.markdown("### 📈 Recent Parsing Activity Log")
    if st.session_state.history:
        hist_df = pd.DataFrame(st.session_state.history)
        st.dataframe(hist_df, use_container_width=True)
    else:
        st.info("No programs analyzed yet in this session. Go to the 'Code Editor & Run' tab to analyze a program.")


# ==================== 2. CODE EDITOR ====================
with tab_editor:
    st.header("📝 C Program Source Code Editor")
    st.markdown("Type, edit, paste, or load your C code below. Then click **Analyze & Parse**.")

    # Using key="editor_code" binds the text area directly to st.session_state.editor_code.
    # Any edits, deletions, or pastes persist across reruns without being overwritten.
    current_text = st.text_area(
        "Source Code:",
        height=300,
        key="editor_code"
    )

    col_btn1, col_btn2, col_btn3 = st.columns([1.5, 1.5, 4])
    with col_btn1:
        analyze_clicked = st.button("🚀 Analyze & Parse", type="primary", use_container_width=True)
    with col_btn2:
        reset_clicked = st.button("🔄 Reset to Default", use_container_width=True)
        if reset_clicked:
            reset_default_callback()
            st.rerun()

    if analyze_clicked:
        # Analyze the exact code currently in the editor
        code_to_analyze = st.session_state.editor_code
        st.session_state.analyzed_code = code_to_analyze
        res = st.session_state.engine.validate_code(code_to_analyze)
        st.session_state.last_analysis = res
        # Clear any stale repair result when new analysis is triggered
        st.session_state.pipeline_result = None
        
        # Update live metrics
        st.session_state.stats["analyzed"] += 1
        if res["valid"]:
            st.session_state.stats["valid"] += 1
            st.session_state.history.append({
                "Timestamp": pd.Timestamp.now().strftime("%H:%M:%S"),
                "Status": "VALID",
                "Details": "Grammar validated successfully",
                "Token Count": len(res["tokens"])
            })
        else:
            st.session_state.stats["invalid"] += 1
            st.session_state.history.append({
                "Timestamp": pd.Timestamp.now().strftime("%H:%M:%S"),
                "Status": "SYNTAX_ERROR",
                "Details": res["error"].error_type if res["error"] else "Syntax error",
                "Token Count": len(res["tokens"])
            })

    # Render analysis results if available
    analysis = st.session_state.get("last_analysis")
    if analysis:
        st.markdown("---")
        if analysis["valid"]:
            st.success("✅ **VALID PROGRAM**: Source code strictly follows all Context-Free Grammar productions!")
        else:
            st.error(f"❌ **SYNTAX ERROR DETECTED**: {analysis['message']}")
            err = analysis["error"]
            if err:
                e_col1, e_col2, e_col3 = st.columns(3)
                with e_col1:
                    st.markdown(f"**Error Type:** `{err.error_type}`")
                    st.markdown(f"**Line Number:** `{err.line_num or 'Unknown'}`")
                with e_col2:
                    st.markdown(f"**Unexpected Token:** `{err.unexpected_token}`")
                    st.markdown(f"**Expected Token:** `{err.expected_token}`")
                with e_col3:
                    st.markdown(f"**Grammar Target:** `{err.grammar_production or 'N/A'}`")
                    st.markdown(f"**Explanation:** {err.explanation}")


# ==================== 3. SYNTAX ANALYSIS ====================
with tab_syntax:
    st.header("🔍 In-Depth Compiler Syntax Analysis")
    engine = st.session_state.engine
    analysis = st.session_state.get("last_analysis")

    # Clearly separate Analyzed Program Status from Grammar LL(1) Status
    if analysis:
        if analysis["valid"]:
            st.success("✅ **Program Status: VALID** — Your source code passed all LL(1) stack parsing checks.")
        else:
            st.error(f"❌ **Program Status: {analysis['status']} (NOT VALID)** — {analysis['message']}")
    else:
        st.info("ℹ️ **Program Status: Not analyzed yet** — Go to 'Code Editor & Run' and click **Analyze & Parse**.")

    st.subheader("0. Active Context-Free Grammar (Dynamic)")
    col_gm1, col_gm2 = st.columns([2, 1])
    with col_gm1:
        st.caption(f"Current Grammar Mode: **{engine.mode.upper()}**")
        if engine.mode == "adaptive":
            st.info(
                f"Adapted Symbols from Program: Array=`{engine.adapted_symbols['arr1']}`, "
                f"MaxVar=`{engine.adapted_symbols['max_var']}`, "
                f"LoopVar=`{engine.adapted_symbols['loop_var']}`, "
                f"Limit=`{engine.adapted_symbols['limit_var']}`"
            )
    with col_gm2:
        if engine.grammar_is_ll1:
            st.info("📐 **Grammar Rules:** Strictly LL(1) (Table has no conflicts; this checks the *grammar*, not your code)")
        else:
            st.warning("⚠️ **Grammar Rules:** LL(1) table conflicts detected")

    with st.expander("📐 View / Edit Active Grammar Rules (Updates FIRST, FOLLOW & LL(1) Table)", expanded=(engine.mode == "custom")):
        edited_grammar = st.text_area(
            "Production Rules (one per line: LHS -> RHS1 | RHS2, '#' for epsilon):",
            value=engine.get_grammar_text(),
            height=220,
            key="grammar_editor_box"
        )
        col_gbtn1, col_gbtn2 = st.columns([1.5, 3])
        with col_gbtn1:
            if st.button("🔄 Rebuild Grammar & Tables", type="primary"):
                rules_list = [r.strip() for r in edited_grammar.splitlines() if r.strip()]
                try:
                    engine.set_mode("custom", custom_rules=rules_list)
                    st.session_state.grammar_mode = "custom"
                    st.session_state.custom_grammar_text = edited_grammar
                    st.session_state.last_analysis = None
                    st.session_state.pipeline_result = None
                    st.success("Grammar, FIRST, FOLLOW, and LL(1) Table rebuilt!")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Invalid grammar rule syntax: {exc}")
        with col_gbtn2:
            if st.button("↩️ Reset to Adaptive Default Grammar"):
                engine.set_mode("adaptive")
                st.session_state.grammar_mode = "adaptive"
                st.session_state.custom_grammar_text = engine.get_grammar_text()
                st.session_state.last_analysis = None
                st.session_state.pipeline_result = None
                st.rerun()

    st.subheader("1. Tokenization Stream")
    analysis = st.session_state.get("last_analysis")
    if analysis and analysis.get("tokens_info"):
        st.caption(f"Tokens extracted from currently analyzed program ({len(analysis['tokens_info'])} tokens total):")
        tokens_data = [
            {
                "Token Index": i + 1,
                "Token Value": t.value,
                "Grammar Symbol": t.token_type,
                "Line": t.line_num,
                "Column": t.col_num
            }
            for i, t in enumerate(analysis["tokens_info"])
        ]
        st.dataframe(pd.DataFrame(tokens_data), use_container_width=True, height=220)
    else:
        st.info("Run an analysis in the 'Code Editor & Run' tab to view generated tokens for your code.")

    st.subheader("2. FIRST and FOLLOW Sets")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**FIRST Sets:**")
        first_data = [{"Non-Terminal": nt, "FIRST": str(sorted(engine.firsts[nt]))} for nt in engine.firsts]
        st.dataframe(pd.DataFrame(first_data), use_container_width=True)
    with c2:
        st.markdown("**FOLLOW Sets:**")
        follow_data = [{"Non-Terminal": nt, "FOLLOW": str(sorted(engine.follows[nt]))} for nt in engine.follows]
        st.dataframe(pd.DataFrame(follow_data), use_container_width=True)

    st.subheader("3. LL(1) Predictive Parsing Table")
    nt_list = list(engine.diction.keys())
    headers = engine.table_terminals
    table_df = pd.DataFrame(engine.parsing_table, index=nt_list, columns=headers)
    st.dataframe(table_df, use_container_width=True)

    st.subheader("4. Stack Parsing Execution Trace")
    if analysis and analysis.get("trace"):
        st.dataframe(pd.DataFrame(analysis["trace"]), use_container_width=True, height=250)
        if analysis["valid"]:
            st.success("✅ Stack & Lookahead both reached `$` → **ACCEPT (Program is VALID)**")
        else:
            st.error(f"❌ Stack parsing halted at Step {len(analysis['trace'])} → **REJECT (Program is NOT VALID)**: {analysis['message']}")
    else:
        st.caption("Stack trace will appear here after parsing.")


# ==================== 4. AUTOMATIC REPAIR ====================
with tab_repair:
    st.header("🤖 AI-Powered Syntax Explanation & Automatic Code Repair")
    analysis = st.session_state.get("last_analysis")
    code_for_repair = st.session_state.get("analyzed_code") or st.session_state.editor_code

    if not analysis:
        st.info("Please parse a program with syntax errors first in the 'Code Editor & Run' tab.")
    elif analysis["valid"]:
        st.success("🎉 Currently analyzed program is already VALID! No repairs are required.")
    else:
        st.warning(f"Analyzed program contains syntax error: **{analysis['error'].error_type if analysis['error'] else 'Syntax Error'}**. You can invoke the LLM Repair Agent below.")

        if st.button("🔧 Trigger LLM Automatic Repair Pipeline", type="primary"):
            with st.spinner("Contacting LLM, constructing grammar prompt, and revalidating candidate repair..."):
                pipeline_out = st.session_state.workflow.run_pipeline(
                    code_for_repair,
                    api_key=user_api_key if user_api_key else None
                )
                st.session_state.pipeline_result = pipeline_out
                if pipeline_out["repair_successful"]:
                    st.session_state.stats["repaired"] += 1

        if st.session_state.get("pipeline_result"):
            p_res = st.session_state.pipeline_result
            llm_res = p_res.get("llm_result")

            st.markdown("### 1. AI Diagnostic & Error Explanation")
            if llm_res and llm_res.get("success"):
                c_exp1, c_exp2 = st.columns(2)
                with c_exp1:
                    st.info(f"**Explanation:**\n\n{llm_res['explanation']}")
                    st.markdown(f"**Likely Cause:** {llm_res['likely_cause']}")
                with c_exp2:
                    st.success(f"**Suggested Correction:**\n\n{llm_res['suggested_correction']}")
                    st.markdown(f"**Changes Explained:** {llm_res['changes_explained']}")
            else:
                err_msg = llm_res.get("error_msg") if llm_res else "No repair attempted."
                st.error(f"AI Service Status: {err_msg}")

            st.markdown("### 2. Code Comparison & Revalidation Authority")
            col_orig, col_fixed = st.columns(2)
            with col_orig:
                st.markdown("**Original Analyzed Code (Failing):**")
                st.code(p_res["original_code"], language="c")
            with col_fixed:
                st.markdown("**LLM Repaired Code:**")
                st.code(p_res["corrected_code"], language="c")

            # Final validation status
            reval = p_res.get("revalidation")
            st.markdown("### 3. Formal Parser Revalidation Result")
            if p_res["final_status"] == "VALID":
                st.success("✅ **STATUS: VALID** — The LLM-suggested code was REVALIDATED by the LL(1) parser and PASSED!")
                if st.button("📥 Apply Repaired Code to Editor"):
                    st.session_state.editor_code = p_res["corrected_code"]
                    st.session_state.analyzed_code = p_res["corrected_code"]
                    st.session_state.last_analysis = reval
                    st.session_state.pipeline_result = None
                    st.rerun()
            elif p_res["final_status"] == "STILL INVALID":
                st.error(f"❌ **STATUS: STILL INVALID** — The LLM proposed an incorrect or incomplete fix. Remaining Parser Error: {reval['message']}")
            else:
                st.warning(f"⚠️ Status: {p_res['final_status']}")


# ==================== 5. TEST SUITE ====================
with tab_tests:
    st.header("🧪 Dynamic & Academic Test Suite")
    st.markdown(
        "Test **your current editor program**, add **custom test cases**, and run the **end-to-end academic & dynamic grammar verification suite**."
    )

    # 5A: Dynamic Test on Current Editor Code
    st.subheader("1. Test Current Editor Program (Live)")
    col_dyn1, col_dyn2 = st.columns([2, 1])
    with col_dyn1:
        expected_editor_status = st.selectbox(
            "Expected Outcome for Current Editor Program:",
            ["AUTO (Report Parse / Repair Result)", "VALID", "SYNTAX_ERROR"],
            key="editor_test_expected"
        )
    with col_dyn2:
        run_repair_on_editor = st.checkbox(
            "Auto-run LLM Repair if Invalid",
            value=False,
            help="Calls RepairWorkflow if your editor code has syntax errors (requires API key)."
        )

    if st.button("🧪 Run Test on Current Editor Code"):
        editor_code = st.session_state.editor_code
        active_engine = st.session_state.engine
        val_out = active_engine.validate_code(editor_code)
        actual = val_out["status"]

        if expected_editor_status.startswith("AUTO"):
            st.info(f"**Active Mode:** `{active_engine.mode.upper()}` | **Result:** `{actual}` — {val_out['message']}")
        else:
            passed = (actual == expected_editor_status)
            if passed:
                st.success(f"✅ PASSED — Expected `{expected_editor_status}`, Got `{actual}` ({val_out['message']})")
            else:
                st.error(f"❌ FAILED — Expected `{expected_editor_status}`, Got `{actual}` ({val_out['message']})")

        if not val_out["valid"] and run_repair_on_editor:
            with st.spinner("Running RepairWorkflow on current editor code..."):
                wf = RepairWorkflow(active_engine)
                p_res = wf.run_pipeline(editor_code, api_key=user_api_key if user_api_key else None)
            if p_res["repair_successful"]:
                st.success("✅ RepairWorkflow fixed and revalidated the editor code!")
                st.code(p_res["corrected_code"], language="c")
            else:
                st.warning(f"⚠️ RepairWorkflow Final Status: `{p_res['final_status']}`")

    st.markdown("---")

    # 5B: Custom User Test Cases
    st.subheader("2. Custom Test Cases (Session)")
    with st.expander("➕ Add a Custom Test Case"):
        c_name = st.text_input("Test Name:", placeholder="e.g., My Custom Array Program")
        c_expected = st.selectbox("Expected Status:", ["VALID", "SYNTAX_ERROR"], key="custom_test_exp")
        c_code = st.text_area("Test Source Code:", height=140, value=st.session_state.editor_code, key="custom_test_code")
        if st.button("Add Custom Test Case"):
            if c_name.strip() and c_code.strip():
                st.session_state.custom_tests.append((c_name.strip(), c_code, c_expected))
                st.success(f"Added custom test case: {c_name.strip()}")
            else:
                st.warning("Please provide both a test name and source code.")

    if st.session_state.custom_tests:
        st.caption(f"{len(st.session_state.custom_tests)} custom test case(s) queued.")
        if st.button("🗑️ Clear Custom Tests"):
            st.session_state.custom_tests = []
            st.rerun()

    st.markdown("---")

    # 5C: Full Dynamic & Academic Test Suite
    st.subheader("3. Academic & Dynamic Grammar Suite")
    use_live_llm = st.checkbox(
        "Use Live LLM API for Test 6 (falls back to mocked RepairWorkflow if no key)",
        value=False
    )

    if st.button("▶️ Execute Full Test Suite", type="primary"):
        # Standard academic CFG tests run on adaptive engine; custom/general modes are also tested below
        std_engine = CompilerEngine(mode="adaptive")
        std_workflow = RepairWorkflow(std_engine)

        test_results = []

        # Tests 1-5: Direct parser validation
        parser_cases = [
            ("Test 1: Correct C Program", VALID_PROGRAM, "VALID"),
            ("Test 2: Missing Semicolon", TEST_2_MISSING_SEMICOLON, "SYNTAX_ERROR"),
            ("Test 3: Missing Closing End Keyword", TEST_3_MISSING_END, "SYNTAX_ERROR"),
            ("Test 4: Invalid Assignment Operator", TEST_4_INVALID_ASSIGNMENT, "SYNTAX_ERROR"),
            ("Test 5: Incorrect Declaration Specifier", TEST_5_INCORRECT_DECLARATION, "SYNTAX_ERROR"),
        ]
        for name, code_str, expected in parser_cases:
            val_out = std_engine.validate_code(code_str)
            actual = val_out["status"]
            test_results.append({
                "Test Name": name,
                "Engine Mode": "adaptive",
                "Expected": expected,
                "Actual": actual,
                "Result": "PASSED ✅" if actual == expected else "FAILED ❌",
                "Details": val_out["message"][:85] + "..." if len(val_out["message"]) > 85 else val_out["message"]
            })

        # Test 6: End-to-End RepairWorkflow (Live LLM if requested & configured, else mocked RepairWorkflow)
        has_key = bool((user_api_key and user_api_key.strip()) or active_provider != "None")
        if use_live_llm and has_key:
            p6 = std_workflow.run_pipeline(TEST_2_MISSING_SEMICOLON, api_key=user_api_key if user_api_key else None)
            mode_tag = "Live LLM"
        else:
            mock_ok = {
                "success": True, "error_msg": None, "explanation": "Missing semicolon.",
                "likely_cause": "Omitted ';'.", "suggested_correction": "Add ';'.",
                "corrected_code": VALID_PROGRAM, "changes_explained": "Added ';' on line 3."
            }
            with patch("repair_workflow.repair_with_llm", return_value=mock_ok):
                p6 = std_workflow.run_pipeline(TEST_2_MISSING_SEMICOLON, api_key="TEST_KEY")
            mode_tag = "Mocked Workflow"
        test_results.append({
            "Test Name": f"Test 6: RepairWorkflow Valid Fix ({mode_tag})",
            "Engine Mode": "adaptive",
            "Expected": "VALID",
            "Actual": p6["final_status"],
            "Result": "PASSED ✅" if p6["final_status"] == "VALID" and p6["repair_successful"] else "FAILED ❌",
            "Details": p6["revalidation"]["message"][:85] if p6.get("revalidation") else p6["final_status"]
        })

        # Test 7: End-to-End RepairWorkflow rejects flawed fix
        bad_fix = "int main()\nbegin\nint L[10] ;\nmaxval = 999 ;\nEnd"
        mock_bad = {
            "success": True, "error_msg": None, "explanation": "Bad patch.",
            "likely_cause": "Hallucination.", "suggested_correction": "Replace body.",
            "corrected_code": bad_fix, "changes_explained": "Invalid patch."
        }
        with patch("repair_workflow.repair_with_llm", return_value=mock_bad):
            p7 = std_workflow.run_pipeline(TEST_2_MISSING_SEMICOLON, api_key="TEST_KEY")
        test_results.append({
            "Test Name": "Test 7: RepairWorkflow Rejects Flawed Fix",
            "Engine Mode": "adaptive",
            "Expected": "STILL INVALID",
            "Actual": p7["final_status"],
            "Result": "PASSED ✅" if p7["final_status"] == "STILL INVALID" and not p7["repair_successful"] else "FAILED ❌",
            "Details": p7["revalidation"]["message"][:85]
        })

        # Test 8: Offline / Missing API key graceful fallback (explicit api_key="" skips .env)
        p8 = std_workflow.run_pipeline(TEST_2_MISSING_SEMICOLON, api_key="")
        p8_ok = (not p8["is_initially_valid"]) and (p8["final_status"] in ["REPAIR_UNAVAILABLE", "STILL INVALID"])
        test_results.append({
            "Test Name": "Test 8: LLM Unavailable Graceful Fallback",
            "Engine Mode": "adaptive",
            "Expected": "REPAIR_UNAVAILABLE",
            "Actual": p8["final_status"],
            "Result": "PASSED ✅" if p8_ok else "FAILED ❌",
            "Details": f"Initial error preserved: {p8['initial_validation']['error'].error_type}"
        })

        # Test 9: Dynamic Adaptive Grammar changes FIRST/FOLLOW/LL(1)
        adapt_e = CompilerEngine(mode="adaptive")
        res9 = adapt_e.validate_code(ADAPTIVE_RENAMED_SAMPLE)
        t9_ok = res9["valid"] and ("biggest" in adapt_e.firsts.get("P", set())) and ("scores[20]" in adapt_e.follows.get("T", set()))
        test_results.append({
            "Test Name": "Test 9: Dynamic FIRST/FOLLOW/LL(1) Adaptation",
            "Engine Mode": "adaptive",
            "Expected": "VALID",
            "Actual": res9["status"],
            "Result": "PASSED ✅" if t9_ok else "FAILED ❌",
            "Details": f"FIRST(P)={sorted(adapt_e.firsts.get('P', set()))}, FOLLOW(T)={sorted(adapt_e.follows.get('T', set()))}"
        })

        # Test 10: Generalized Mini-C Grammar
        gen_e = CompilerEngine(mode="general")
        res10 = gen_e.validate_code(GENERAL_SAMPLE_PROGRAM)
        t10_ok = res10["valid"] and gen_e.grammar_is_ll1
        test_results.append({
            "Test Name": "Test 10: Generalized Mini-C Grammar (LL(1))",
            "Engine Mode": "general",
            "Expected": "VALID",
            "Actual": res10["status"],
            "Result": "PASSED ✅" if t10_ok else "FAILED ❌",
            "Details": res10["message"][:85]
        })

        # Test 11: Custom Editable Grammar
        cust_e = CompilerEngine(custom_rules=["E -> E + T | T", "T -> T * F | F", "F -> ( E ) | id"], mode="custom")
        res11 = cust_e.validate_code("id + id * id")
        t11_ok = res11["valid"] and cust_e.grammar_is_ll1 and cust_e.firsts["E"] == {"(", "id"}
        test_results.append({
            "Test Name": "Test 11: Custom CFG Dynamic Table & Parse",
            "Engine Mode": "custom",
            "Expected": "VALID",
            "Actual": res11["status"],
            "Result": "PASSED ✅" if t11_ok else "FAILED ❌",
            "Details": f"FIRST(E)={sorted(cust_e.firsts['E'])}, FOLLOW(E)={sorted(cust_e.follows['E'])}"
        })

        # User-added custom test cases evaluated against active engine
        for cname, ccode, cexp in st.session_state.custom_tests:
            cres = st.session_state.engine.validate_code(ccode)
            cact = cres["status"]
            test_results.append({
                "Test Name": f"Custom: {cname}",
                "Engine Mode": st.session_state.engine.mode,
                "Expected": cexp,
                "Actual": cact,
                "Result": "PASSED ✅" if cact == cexp else "FAILED ❌",
                "Details": cres["message"][:85] + "..." if len(cres["message"]) > 85 else cres["message"]
            })

        df_res = pd.DataFrame(test_results)
        st.dataframe(df_res, use_container_width=True)
        passed_count = sum(1 for r in test_results if r["Result"].startswith("PASSED"))
        if passed_count == len(test_results):
            st.success(f"All {passed_count}/{len(test_results)} test cases PASSED!")
        else:
            st.warning(f"{passed_count}/{len(test_results)} test cases passed.")


# ==================== 6. ABOUT PROJECT ====================
with tab_about:
    st.header("ℹ️ About the Project")
    st.markdown("""
    ### 📌 Title: LLM-Assisted Syntax Error Detection and Automatic Code Repair Using Compiler Grammar Validation
    
    #### 1. Architecture Overview
    - **Front-End & Interface:** Streamlit interactive web application with dynamic state management.
    - **Lexical Analyzer:** Custom regex tokenizer preserving token line and column coordinates.
    - **Parsing Engine:** Classical LL(1) predictive top-down parser implementing FIRST & FOLLOW set derivation, Left-Recursion Removal, Left Factoring, and Stack-based buffer parsing.
    - **AI Integration Agent:** Google Gemini GenAI SDK communicating formal context-free grammar specifications and compiler diagnostics to synthesize educational explanations and minimal repairs.
    - **Verification Authority:** The LLM is strictly non-authoritative. The candidate repair must undergo second-pass parser validation.

    #### 2. Grammar Scope (Context-Free Grammar)
    ```
    S -> T M B A D
    T -> int
    M -> main()
    B -> begin
    D -> End
    A -> E F G W X
    E -> T L[10] ;
    F -> T maxval = L[0] ;
    G -> for C do
    C -> i = 1 to n - 1
    W -> if L[i] > maxval P Q R
    P -> maxval = L[i] ;
    Q -> endif
    R -> endfor
    X -> return ( maxval )
    ```

    #### 3. Academic Limitations
    - This compiler supports a domain-specific subset of C focused on the algorithm for finding the greatest number in an array.
    - Does not claim full ANSI C17 / C23 language coverage.
    """)
