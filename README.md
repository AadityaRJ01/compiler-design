# LLM-Assisted Syntax Error Detection and Automatic Code Repair Using Compiler Grammar Validation

An academic compiler design and neuro-symbolic engineering platform that integrates a deterministic **LL(1) predictive parser** with **Google Gemini Large Language Models** for educational syntax error diagnosis and automatic code repair.

---

## 📌 Architecture Overview

```
                      +-----------------------------+
                      |   C Program Source Code     |
                      +-----------------------------+
                                     |
                                     v
                      +-----------------------------+
                      |   Lexical Analyzer (Lexer)  |
                      |   (Token coordinate mapping)|
                      +-----------------------------+
                                     |
                                     v
                      +-----------------------------+
                      |   Classical LL(1) Parser    |
                      |   (Stack-Buffer Automaton)  |
                      +-----------------------------+
                                     |
                     +---------------+---------------+
                     |                               |
                     v                               v
             [No Syntax Errors]              [Syntax Error Found]
                     |                               |
              Status: VALID                          v
                                     +-----------------------------+
                                     | Error Diagnostic Extractor  |
                                     | (Token, Line, Grammar Rule) |
                                     +-----------------------------+
                                                     |
                                                     v
                                     +-----------------------------+
                                     | Google Gemini LLM API       |
                                     | (Prompt with Grammar & Err) |
                                     +-----------------------------+
                                                     |
                                                     v
                                     +-----------------------------+
                                     | Candidate Repaired Code     |
                                     +-----------------------------+
                                                     |
                                                     v
                                     +-----------------------------+
                                     | Original LL(1) Parser       |
                                     | (STRICT REVALIDATION PASS)  |
                                     +-----------------------------+
                                                     |
                                     +---------------+---------------+
                                     |                               |
                                     v                               v
                              [Parse Succeeded]              [Parse Failed]
                                     |                               |
                              Status: VALID               Status: STILL INVALID
```

> **Core Principle**: The Large Language Model **NEVER** decides whether code is valid. The deterministic compiler parser remains the sole authority for syntax verification.

---

## 🚀 Features

1. **Deterministic Compiler Foundation**:
   - Computes **FIRST** and **FOLLOW** sets dynamically.
   - Performs **Left Recursion Removal** and **Left Factoring**.
   - Builds a 2D **LL(1) predictive parsing table**.
   - Executes stack-based derivation with step-by-step trace generation.

2. **Precise Syntax Error Diagnostics**:
   - Detects missing semicolons, missing delimiters (`begin`, `End`), malformed array accesses (`L[10]`, `L[0]`, `L[i]`), missing assignment operators (`=`), and ungrammatical type specifiers.
   - Provides line numbers, column positions, unexpected tokens, and expected grammar targets.

3. **Closed-Loop LLM Code Repair**:
   - Integrates Google Gemini (`google-genai` SDK) via environment variables.
   - Prompts the LLM with the formal grammar rules, exact compiler error, and source code.
   - Generates educational explanations, root causes, and candidate code patches.
   - Enforces an automated second-pass revalidation through the compiler before declaring success.

4. **Interactive Streamlit Web Dashboard**:
   - **Dashboard**: Real-time counters of analyzed, valid, invalid, and repaired programs.
   - **Code Editor**: Code runner, preset sample loader, file uploader (`.c` / `.txt`).
   - **Syntax Analysis**: Detailed token streams, FIRST/FOLLOW set displays, parsing table, and stack execution traces.
   - **AI Error Repair**: Side-by-side diff comparison, structured AI explanation, and one-click fix application.
   - **Test Suite**: Automated runner executing 8 academic test cases.
   - **About Project**: In-depth theoretical review, system limitations, and citations.

5. **Academic Deliverables**:
   - Comprehensive DOCX report (`Project_Report.docx`).
   - Full automated unit test suite (`test_suite.py`).
   - Detailed Viva Voce question and answer bank.

---

## 📋 Context-Free Grammar (CFG) Specification

The compiler enforces the formal grammar for finding the maximum element in an array:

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

---

## 🛠️ Installation & Setup

### 1. Prerequisites
- Python 3.9+ (or virtual environment)
- Git

### 2. Clone Repository & Setup Virtual Environment
```bash
cd /path/to/Compiler-Design-Project

# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Gemini API Key (Optional but Recommended)
Copy the example environment file and insert your API key:
```bash
cp .env.example .env
```
Edit `.env`:
```ini
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash
```
*(Note: You can also enter the API key directly in the Streamlit application sidebar).*

---

## 💻 Running the Application

### Launch Streamlit Web UI:
```bash
./venv/bin/streamlit run app.py
```
Open your browser at `http://localhost:8501`.

### Run Existing Standalone Compiler:
```bash
./venv/bin/python3 cdd.py
```

### Run Automated Unit Test Suite:
```bash
./venv/bin/python3 -m unittest -v test_suite.py
```

### Re-generate Academic DOCX Report:
```bash
./venv/bin/python3 generate_report.py
```

---

## 🧪 Academic Test Suite Summary

| Test # | Test Case Description | Expected Result | Revalidation Behavior | Status |
|:---:|:---|:---:|:---|:---:|
| **Test 1** | Standard greatest-number program | `VALID` | Passes parsing directly | PASSED ✅ |
| **Test 2** | Missing semicolon after array declaration | `SYNTAX ERROR` | Accurately identifies missing `;` at line 4 | PASSED ✅ |
| **Test 3** | Missing closing `End` keyword | `SYNTAX ERROR` | Flags missing block termination | PASSED ✅ |
| **Test 4** | Missing assignment operator `=` in initialization | `SYNTAX ERROR` | Flags assignment operator mismatch | PASSED ✅ |
| **Test 5** | Unsupported type specifier `float` | `SYNTAX ERROR` | Rejects non-grammar terminal | PASSED ✅ |
| **Test 6** | LLM repairs missing semicolon | `VALID` | Revalidated and certified by parser | PASSED ✅ |
| **Test 7** | LLM returns flawed / hallucinated fix | `STILL INVALID` | Parser rejects incorrect correction | PASSED ✅ |
| **Test 8** | LLM API unavailable / offline | `SYNTAX ERROR` | Parser handles error gracefully without crash | PASSED ✅ |

---

## 📁 Project Directory Structure

```
Compiler-Design-Project/
├── app.py                  # Streamlit graphical user interface
├── compiler_core.py        # Core modularized LL(1) parser and lexical engine
├── cdd.py                  # Original standalone compiler script (preserved)
├── llm_repair.py           # Google Gemini API connector & prompt engineering
├── repair_workflow.py      # End-to-end closed-loop validation & repair pipeline
├── test_suite.py           # Comprehensive 8-stage automated test suite
├── generate_report.py      # Programmatic generator for DOCX project report
├── Project_Report.docx     # Generated academic project documentation
├── requirements.txt        # Production dependencies
├── .env.example            # Environment template for API keys
├── input.txt               # Sample valid C input file
├── rules.txt / Rules.txt   # Formal grammar production rules
├── tokens.txt              # Generated token output
├── parsingtable.txt        # Generated LL(1) predictive parsing table
├── parsing.txt             # Trace of stack-buffer parsing transitions
└── README.md               # Complete project documentation
```

---

## 🎓 Viva Voce Questions & Answers

See the complete Q&A guide provided below or within the project report for defense preparations covering LL(1) parsing conditions, table construction, FIRST/FOLLOW set derivations, and neuro-symbolic AI verification boundaries.
