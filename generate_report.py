"""
generate_report.py - Programmatically creates the comprehensive academic DOCX project report.
"""

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn


def set_cell_shading(cell, color_hex):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), color_hex)
    tc_pr.append(shd)


def build_academic_report(output_path="Project_Report.docx"):
    doc = Document()

    # Page Margins
    sections = doc.sections
    for section in sections:
        section.top_margin = Inches(1)
        section.bottom_margin = Inches(1)
        section.left_margin = Inches(1)
        section.right_margin = Inches(1)

    # Title Block
    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_run = title_p.add_run("LLM-Assisted Syntax Error Detection and Automatic Code Repair Using Compiler Grammar Validation")
    title_run.font.size = Pt(22)
    title_run.font.bold = True
    title_run.font.color.rgb = RGBColor(26, 54, 93)

    sub_p = doc.add_paragraph()
    sub_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub_run = sub_p.add_run("Academic Compiler Design Project & Technical Research Report")
    sub_run.font.size = Pt(13)
    sub_run.font.italic = True
    sub_run.font.color.rgb = RGBColor(74, 85, 104)

    doc.add_paragraph() # Spacer

    def add_heading_1(text):
        h = doc.add_heading(text, level=1)
        h.paragraph_format.space_before = Pt(14)
        h.paragraph_format.space_after = Pt(6)
        for r in h.runs:
            r.font.color.rgb = RGBColor(30, 64, 175)
        return h

    def add_heading_2(text):
        h = doc.add_heading(text, level=2)
        h.paragraph_format.space_before = Pt(10)
        h.paragraph_format.space_after = Pt(4)
        for r in h.runs:
            r.font.color.rgb = RGBColor(37, 99, 235)
        return h

    # Section 1: Abstract
    add_heading_1("1. Abstract")
    p = doc.add_paragraph(
        "Modern compiler engineering heavily depends on rigorous formal language theory, Context-Free Grammars (CFGs), "
        "and deterministic parsing automata such as LL(1) table-driven parsers. While classical parsers guarantee mathematical "
        "correctness and detect syntax violations with zero tolerance for ambiguity, their error diagnostics are often cryptic, "
        "providing localized token mismatch indicators that baffle students and novice programmers. Concurrently, Large Language "
        "Models (LLMs) demonstrate remarkable semantic reasoning and natural language synthesis, yet suffer from stochastic "
        "hallucination, frequently inventing syntactically invalid code when unchecked. This project presents a novel, hybrid "
        "architecture: LLM-Assisted Syntax Error Detection and Automatic Code Repair Using Compiler Grammar Validation. "
        "By coupling an existing deterministic LL(1) predictive parsing engine with the Google Gemini LLM API under a strict "
        "two-pass validation protocol, our system achieves human-intelligible syntax error diagnostics and automatic code repair "
        "without compromising formal compiler correctness. The parser remains the sole authority: no LLM repair is accepted "
        "without passing second-pass grammar revalidation. The end-to-end framework is demonstrated via a full-featured Streamlit "
        "web platform evaluated on a domain-specific grammar for array maximum element computation."
    )
    p.paragraph_format.line_spacing = 1.15

    # Section 2: Introduction
    add_heading_1("2. Introduction")
    doc.add_paragraph(
        "Compiler design stands as one of the bedrock pillars of computer science, translating high-level abstraction "
        "into executable machine representations through distinct phases: lexical analysis, syntax analysis (parsing), "
        "semantic analysis, intermediate code generation, optimization, and target code synthesis. The syntax analyzer "
        "verifies whether a token stream satisfies the formal grammar of the language. However, when errors arise, traditional "
        "recovery strategies (e.g., panic mode, phrase-level recovery) merely suppress subsequent errors or produce obscure "
        "error messages such as 'Unexpected token; table entry empty'.\n\n"
        "This project bridges the classical compiler pipeline with state-of-the-art Generative AI. We preserve and reuse an "
        "existing LL(1) grammar parser designed for a C-like program that searches for the greatest number in an array. We extend "
        "the parsing engine to capture precise coordinate metadata, diagnose error categories, invoke an LLM repair agent, "
        "and enforce strict second-pass grammar verification."
    )

    # Section 3: Problem Statement
    add_heading_1("3. Problem Statement")
    doc.add_paragraph(
        "Traditional compiler error handling suffers from three fundamental weaknesses:\n"
        "1. Cryptic Diagnostics: Classical parsers identify the exact symbol that caused the pushdown automaton to stall, "
        "but fail to convey developer intent or high-level logical corrections.\n"
        "2. Absence of Automated Repair: Standard compilers stop at error reporting; manual correction is required from the developer.\n"
        "3. AI Hallucination Risks: Standalone LLM coding assistants generate plausible-looking patches that often violate "
        "strict formal grammar rules.\n\n"
        "The problem addressed in this work is: How can we build an automated code repair system that leverages the explanatory "
        "power of an LLM while mathematically guaranteeing that all accepted repairs strictly satisfy formal compiler grammar rules?"
    )

    # Section 4: Objectives
    add_heading_1("4. Objectives")
    doc.add_paragraph(
        "The core objectives of this project are:\n"
        "• Preserve and modularize the existing LL(1) grammar, First/Follow derivations, and parsing table implementation.\n"
        "• Implement granular lexical and syntactic error diagnostics tracking line numbers, unexpected tokens, and expected grammar targets.\n"
        "• Integrate Google Gemini LLM API via secure environment variables to generate pedagogical error explanations and candidate repairs.\n"
        "• Enforce a closed-loop repair protocol where the original parser acts as the sole judge of validity.\n"
        "• Build a production-grade Streamlit web interface featuring live analytics, interactive code editing, parse trees, and diff visualizations.\n"
        "• Formulate an 8-stage automated test suite validating edge cases, malformed tokens, and parser authority."
    )

    # Section 5: Recent Compiler Design Trends
    add_heading_1("5. Recent Compiler Design Trends")
    doc.add_paragraph(
        "Recent trends in compiler engineering emphasize the integration of Machine Learning and Language Models across the toolchain. "
        "Modern compilers such as Rust's rustc and Clang have invested heavily in ergonomic diagnostics, suggesting typo corrections "
        "and missing tokens based on heuristic edit distances. In academic literature, recent research explores Neuro-symbolic "
        "Compilers: pairing symbolic constraint solvers and deterministic parsers with neural code models. The symbolic layer ensures "
        "soundness and semantic validity, while the neural layer provides heuristic candidate repair generation. This project directly "
        "implements this cutting-edge neuro-symbolic paradigm."
    )

    # Section 6: Existing System Architecture
    add_heading_1("6. Existing System")
    doc.add_paragraph(
        "The baseline project (cdd.py) is a standalone Python script verifying whether an input C program adheres to an LL(1) grammar "
        "for computing the maximum value in an array. The existing system includes:\n"
        "• Left recursion elimination (`removeLeftRecursion`).\n"
        "• Left factoring (`LeftFactoring`).\n"
        "• Recursive calculation of FIRST and FOLLOW sets.\n"
        "• 2D matrix LL(1) predictive parsing table construction.\n"
        "• Stack-buffer simulation reading from `input.txt` and writing steps to `parsing.txt`.\n\n"
        "Limitations of Existing System: The baseline system exited abruptly on syntax errors, offered no coordinate tracking, "
        "did not support automatic repair, and lacked a graphical user interface."
    )

    # Section 7: Proposed System Architecture
    add_heading_1("7. Proposed System")
    doc.add_paragraph(
        "The proposed system transforms the monolithic script into an extensible, neuro-symbolic compiler platform:\n"
        "• Modular Core Engine (`compiler_core.py`): Encapsulates CFG rules, table generation, and stack parsing with coordinate tracking.\n"
        "• Detailed Diagnostics (`ParseError`): Classifies errors into missing semicolons, unmatched keywords, invalid assignments, and malformed headers.\n"
        "• LLM Repair Agent (`llm_repair.py`): Ingests the formal grammar specification and compiler error message, returning structured JSON fixes.\n"
        "• Verification Workflow (`repair_workflow.py`): Executes the two-pass pipeline ensuring LLM suggestions are strictly revalidated.\n"
        "• Interactive Dashboard (`app.py`): A reactive Streamlit GUI providing real-time analytics, token tables, and repair diffs."
    )

    # Section 8: System Architecture & Workflow
    add_heading_1("8. System Architecture and Workflow")
    doc.add_paragraph(
        "The system follows a sequential closed-loop pipeline:\n\n"
        "   [User C Code] ---> [Custom Lexer] ---> [LL(1) Stack Parser]\n"
        "                                              |\n"
        "                       +----------------------+----------------------+\n"
        "                       |                                             |\n"
        "               [Valid Program]                               [Syntax Error]\n"
        "                       |                                             |\n"
        "               Display 'VALID'                             [Error Diagnostic Engine]\n"
        "                                                                     |\n"
        "                                                           [Google Gemini LLM Agent]\n"
        "                                                                     |\n"
        "                                                           [Repaired Candidate Code]\n"
        "                                                                     |\n"
        "                                                           [LL(1) Revalidation Pass]\n"
        "                                                                     |\n"
        "                                                    +----------------+----------------+\n"
        "                                                    |                                 |\n"
        "                                            [Passes Revalidation]             [Fails Revalidation]\n"
        "                                                    |                                 |\n"
        "                                            Display 'VALID'                   Display 'STILL INVALID'"
    )

    # Section 9: Formal Grammar and Parsing Methodology
    add_heading_1("9. Formal Grammar and Parsing Methodology")
    doc.add_paragraph(
        "The language accepted by the compiler is formalized as a 4-tuple G = (V, Σ, R, S), where:\n"
        "• V (Non-Terminals) = {S, T, M, B, D, A, E, F, G, C, W, P, Q, R, X}\n"
        "• Σ (Terminals) = {int, main(), begin, End, L[10], maxval, L[0], L[i], for, i, =, 1, to, n, -, do, if, >, endif, endfor, return, (, ), ;, $}\n"
        "• S (Start Symbol) = S\n\n"
        "Production Rules R:\n"
        "1.  S -> T M B A D\n"
        "2.  T -> int\n"
        "3.  M -> main()\n"
        "4.  B -> begin\n"
        "5.  D -> End\n"
        "6.  A -> E F G W X\n"
        "7.  E -> T L[10] ;\n"
        "8.  F -> T maxval = L[0] ;\n"
        "9.  G -> for C do\n"
        "10. C -> i = 1 to n - 1\n"
        "11. W -> if L[i] > maxval P Q R\n"
        "12. P -> maxval = L[i] ;\n"
        "13. Q -> endif\n"
        "14. R -> endfor\n"
        "15. X -> return ( maxval )"
    )

    # Table for FIRST and FOLLOW sets
    add_heading_2("FIRST and FOLLOW Sets Table")
    table = doc.add_table(rows=1, cols=3)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = table.rows[0].cells
    hdr[0].text = "Non-Terminal"
    hdr[1].text = "FIRST Set"
    hdr[2].text = "FOLLOW Set"
    for c in hdr:
        set_cell_shading(c, "E2E8F0")

    sets_data = [
        ("S", "{'int'}", "{'$'}"),
        ("T", "{'int'}", "{'main()', 'L[10]', 'maxval'}"),
        ("M", "{'main()'}", "{'begin'}"),
        ("B", "{'begin'}", "{'int'}"),
        ("D", "{'End'}", "{'$'}"),
        ("A", "{'int'}", "{'End'}"),
        ("E", "{'int'}", "{'int'}"),
        ("F", "{'int'}", "{'for'}"),
        ("G", "{'for'}", "{'if'}"),
        ("C", "{'i'}", "{'do'}"),
        ("W", "{'if'}", "{'return'}"),
        ("P", "{'maxval'}", "{'endif'}"),
        ("Q", "{'endif'}", "{'endfor'}"),
        ("R", "{'endfor'}", "{'return'}"),
        ("X", "{'return'}", "{'End'}")
    ]
    for nt, fst, fol in sets_data:
        row = table.add_row().cells
        row[0].text = nt
        row[1].text = fst
        row[2].text = fol

    doc.add_paragraph()

    # Section 10: LLM Integration
    add_heading_1("10. LLM Integration Architecture")
    doc.add_paragraph(
        "The Google Gemini API is integrated using the modern `google-genai` SDK. The integration is governed by strict engineering guidelines:\n"
        "• Zero Hardcoded Credentials: Keys are loaded via `.env` or input through the Streamlit sidebar securely.\n"
        "• Context-Augmented Prompting: The LLM prompt includes the complete formal grammar specification, the parser error type, "
        "line coordinates, and expected tokens.\n"
        "• Structured JSON Schema: The model is instructed to respond strictly in a JSON contract containing 'explanation', "
        "'likely_cause', 'suggested_correction', 'corrected_code', and 'changes_explained'.\n"
        "• Non-Authoritative Role: The LLM is prohibited from certifying code correctness. That duty remains strictly with the compiler parser."
    )

    # Section 11: Error Detection and Repair Workflow
    add_heading_1("11. Error Detection and Repair Workflow")
    doc.add_paragraph(
        "When an error occurs during parsing, the engine captures:\n"
        "• Error Type: Exact classification (e.g., Missing Semicolon, Missing Assignment Operator).\n"
        "• Line and Column: Derived from the TokenInfo lexical analyzer.\n"
        "• Unexpected Token: The terminal symbol found at the head of the input buffer.\n"
        "• Expected Grammar Production: The non-terminal or terminal expected on top of the parse stack.\n\n"
        "The repair workflow invokes Gemini, retrieves the candidate patch, feeds it back into the LL(1) parse stack, "
        "and marks the result as 'VALID' only if stack and buffer reach '$' simultaneously."
    )

    # Section 12: Implementation Details
    add_heading_1("12. Implementation Details")
    doc.add_paragraph(
        "The codebase is organized into cleanly decoupled, testable Python modules:\n"
        "1. `cdd.py`: The original working standalone script (preserved completely).\n"
        "2. `compiler_core.py`: Modularized compiler engine containing `TokenInfo`, `ParseError`, and `CompilerEngine`.\n"
        "3. `llm_repair.py`: Gemini API connector and prompt engineering module.\n"
        "4. `repair_workflow.py`: Closed-loop repair orchestrator.\n"
        "5. `app.py`: Rich multi-tab Streamlit dashboard.\n"
        "6. `test_suite.py`: Automated unittest suite covering 8 rigorous test scenarios."
    )

    # Section 13: Test Cases and Experimental Results
    add_heading_1("13. Test Cases and Experimental Results")
    doc.add_paragraph(
        "The system was validated against eight comprehensive test scenarios. All eight test cases passed successfully."
    )

    test_tbl = doc.add_table(rows=1, cols=4)
    test_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    thdr = test_tbl.rows[0].cells
    thdr[0].text = "Test Case"
    thdr[1].text = "Input Description"
    thdr[2].text = "Expected Status"
    thdr[3].text = "Actual Result"
    for c in thdr:
        set_cell_shading(c, "E2E8F0")

    tests_summary = [
        ("Test 1", "Standard greatest-number program", "VALID", "PASSED (Valid program accepted)"),
        ("Test 2", "Omitted semicolon after array declaration", "SYNTAX ERROR", "PASSED (Missing Semicolon detected)"),
        ("Test 3", "Omitted 'End' program termination keyword", "SYNTAX ERROR", "PASSED (Missing End detected)"),
        ("Test 4", "Missing assignment operator '=' in init", "SYNTAX ERROR", "PASSED (Missing Assignment detected)"),
        ("Test 5", "Unsupported type 'float' instead of 'int'", "SYNTAX ERROR", "PASSED (Declaration Error detected)"),
        ("Test 6", "LLM-assisted missing semicolon repair", "VALID (After Revalidation)", "PASSED (Revalidated & Certified)"),
        ("Test 7", "Faulty/hallucinated LLM repair candidate", "STILL INVALID", "PASSED (Rejected by Parser)"),
        ("Test 8", "LLM API key omitted / offline", "SYNTAX ERROR (Graceful)", "PASSED (Parser functions standalone)")
    ]
    for t_id, desc, exp, act in tests_summary:
        r = test_tbl.add_row().cells
        r[0].text = t_id
        r[1].text = desc
        r[2].text = exp
        r[3].text = act

    doc.add_paragraph()

    # Section 14: Advantages
    add_heading_1("14. Advantages")
    doc.add_paragraph(
        "• High Reliability: Prevents AI hallucination by enforcing formal grammar validation as a gatekeeper.\n"
        "• Pedagogical Explanations: Translates abstract pushdown automaton errors into friendly explanations.\n"
        "• Preserves Working Base: Retains 100% of the original compiler design logic.\n"
        "• Offline Resilience: Fully operational as a standalone compiler even when AI APIs are unavailable.\n"
        "• Interactive Visualizations: Live parse tables, FIRST/FOLLOW displays, and diff comparisons enhance learning."
    )

    # Section 15: Limitations
    add_heading_1("15. Limitations")
    doc.add_paragraph(
        "• Grammar Scope: The grammar is domain-specific to the array greatest-number algorithm; it does not parse arbitrary C code.\n"
        "• LL(1) Expressiveness: Language constructs requiring multiple lookahead tokens or dynamic operator precedence are restricted.\n"
        "• Network Dependency: Automatic AI repair requires Internet connectivity and a Gemini API key."
    )

    # Section 16: Future Scope
    add_heading_1("16. Future Scope")
    doc.add_paragraph(
        "• Grammar Generalization: Extending the CFG to support general ANSI C constructs, functions, loops, and pointers.\n"
        "• Semantic Type Checking: Adding symbol tables and type-checking rules before intermediate code generation.\n"
        "• Local SLM Inference: Running quantized local Small Language Models (such as Gemma 2B) directly in-process for offline repair."
    )

    # Section 17: Conclusion
    add_heading_1("17. Conclusion")
    doc.add_paragraph(
        "This project successfully designs and implements an LLM-assisted syntax error detection and automatic code repair platform "
        "grounded in classical compiler grammar validation. By treating the LL(1) predictive parser as the ultimate authority, "
        "the architecture marries the conversational intelligence of Google Gemini with the mathematical guarantees of compiler theory. "
        "The resulting Streamlit web application and comprehensive test suite provide an exemplary demonstration of modern neuro-symbolic "
        "software engineering."
    )

    # Section 18: References
    add_heading_1("18. References")
    doc.add_paragraph(
        "[1] Aho, A. V., Lam, M. S., Sethi, R., & Ullman, J. D. (2006). Compilers: Principles, Techniques, and Tools (2nd Edition). Addison-Wesley.\n"
        "[2] Cooper, K. D., & Torczon, L. (2011). Engineering a Compiler. Morgan Kaufmann.\n"
        "[3] Vaswani, A., et al. (2017). Attention Is All You Need. Advances in Neural Information Processing Systems (NeurIPS).\n"
        "[4] Google DeepMind (2024). Gemini 1.5 & 2.0: Multimodal Foundation Models. Google Research Technical Report.\n"
        "[5] Streamlit Documentation (2024). The Fastest Way to Build Data Apps. https://docs.streamlit.io/"
    )

    doc.save(output_path)
    print(f"Report successfully generated at: {output_path}")


if __name__ == "__main__":
    build_academic_report()
