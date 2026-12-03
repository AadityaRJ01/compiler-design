"""
compiler_core.py - Core Grammar, Tokenizer, and LL(1) Parser Engine with Detailed Error Reporting.
Reuses and modularizes the original cdd.py parsing logic without altering grammar specifications.
"""

import re
import copy
from typing import Dict, List, Tuple, Optional, Any, Set

# Canonical identifiers and variables for the greatest-number algorithm grammar
DEFAULT_ARR1 = "L[10]"
DEFAULT_ID = "maxval"
DEFAULT_ARR2 = "L[0]"
DEFAULT_ARR3 = "L[i]"

# Baseline Grammar Productions (Greatest-Number Algorithm)
BASE_RULES = [
    "S -> T M B A D",
    "T -> int",
    "M -> main()",
    "B -> begin",
    "D -> End",
    "A -> E F G W X",
    "E -> T " + DEFAULT_ARR1 + " ;",
    "F -> T " + DEFAULT_ID + " = " + DEFAULT_ARR2 + " ;",
    "G -> for C do",
    "C -> i = 1 to n - 1",
    "W -> if " + DEFAULT_ARR3 + " > " + DEFAULT_ID + " P Q R",
    "P -> " + DEFAULT_ID + " = " + DEFAULT_ARR3 + " ;",
    "Q -> endif",
    "R -> endfor",
    "X -> return ( " + DEFAULT_ID + " )"
]

# Generalized LL(1) Mini-C Grammar (supports arbitrary identifiers, arrays, expressions, loops, conditionals)
GENERAL_MINI_C_RULES = [
    "S -> int main() Block",
    "Block -> begin StmtList End | { StmtList }",
    "StmtList -> Stmt StmtList | #",
    "Stmt -> DeclStmt | AssignStmt | ForStmt | IfStmt | ReturnStmt",
    "DeclStmt -> int ID DeclTail ;",
    "DeclTail -> [ Expr ] | = Expr | #",
    "AssignStmt -> ID VarTail = Expr ;",
    "ForStmt -> for ID = Expr to Expr do StmtList endfor",
    "IfStmt -> if Cond StmtList ElsePart endif",
    "ElsePart -> else StmtList | #",
    "ReturnStmt -> return Expr OptSemi",
    "OptSemi -> ; | #",
    "Cond -> Expr RelOp Expr",
    "RelOp -> > | < | >= | <= | == | !=",
    "Expr -> Term Expr'",
    "Expr' -> + Term Expr' | - Term Expr' | #",
    "Term -> Factor Term'",
    "Term' -> * Factor Term' | / Factor Term' | #",
    "Factor -> ID VarTail | NUM | ( Expr )",
    "VarTail -> [ Expr ] | #"
]

GENERAL_KEYWORDS = {
    "int", "main()", "begin", "End", "for", "to", "do", "endfor",
    "if", "else", "endif", "return", "while"
}
GENERAL_OPERATORS = {">=", "<=", "==", "!=", ">", "<", "=", "+", "-", "*", "/", ";", "(", ")", "[", "]", "{", "}"}

RESERVED_ADAPTIVE_KEYWORDS = {
    "int", "float", "double", "char", "void", "bool", "long", "short",
    "main()", "begin", "End", "for", "to", "do", "if", "else",
    "endif", "endfor", "return", "while"
}

NONTERM_USERDEF = ['S', 'T', 'M', 'B', 'D', 'A', 'E', 'F', 'K', 'Z', 'G', 'W', 'P', 'Q', 'R', 'X', 'C']
TERM_USERDEF = [
    DEFAULT_ID, DEFAULT_ARR1, DEFAULT_ARR2, DEFAULT_ARR3, 'n', 'int', 'main()', 'End',
    'for', 'if', 'begin', 'do', 'i', 'to', '(', ')', '+', '-', 'endif', 'endfor',
    'return', '>', '=', '1', ',', ';'
]

# Explanation dictionary for production rules to provide human-readable diagnostics
RULE_EXPLANATIONS = {
    'S': "Program root: expects type, main(), begin block, statements, and End keyword.",
    'T': "Type specifier: expects 'int'.",
    'M': "Main function signature: expects 'main()'.",
    'B': "Block entry marker: expects 'begin'.",
    'D': "Program termination marker: expects 'End'.",
    'A': "Statement sequence: array declaration, initialization, loop, conditional check, and return statement.",
    'E': "Array declaration: expects 'int L[10] ;'.",
    'F': "Variable initialization: expects 'int maxval = L[0] ;'.",
    'G': "For loop header: expects 'for i = 1 to n - 1 do'.",
    'C': "Loop condition/range: expects 'i = 1 to n - 1'.",
    'W': "Conditional construct: expects 'if L[i] > maxval' followed by assignment, endif, and endfor.",
    'P': "Conditional assignment: expects 'maxval = L[i] ;'.",
    'Q': "If-block closure: expects 'endif'.",
    'R': "Loop closure: expects 'endfor'.",
    'X': "Function return statement: expects 'return ( maxval )'."
}


class TokenInfo:
    def __init__(self, value: str, line_num: Optional[int], col_num: Optional[int], token_type: Optional[str] = None):
        self.value = value
        self.line_num = line_num
        self.col_num = col_num
        self.token_type = token_type or value

    def __repr__(self):
        return f"TokenInfo('{self.value}', line={self.line_num}, col={self.col_num}, type={self.token_type})"


class ParseError:
    def __init__(self, error_type: str, line_num: Optional[int], col_num: Optional[int],
                 unexpected_token: Optional[str], expected_token: Optional[str],
                 explanation: str, grammar_production: Optional[str] = None):
        self.error_type = error_type
        self.line_num = line_num
        self.col_num = col_num
        self.unexpected_token = unexpected_token
        self.expected_token = expected_token
        self.explanation = explanation
        self.grammar_production = grammar_production

    def to_dict(self) -> Dict[str, Any]:
        return {
            "error_type": self.error_type,
            "line_number": self.line_num,
            "column_number": self.col_num,
            "unexpected_token": self.unexpected_token,
            "expected_token": self.expected_token,
            "explanation": self.explanation,
            "grammar_production": self.grammar_production
        }

    def __str__(self):
        loc = f"Line {self.line_num}" if self.line_num is not None else "Line Unknown"
        if self.col_num is not None:
            loc += f", Col {self.col_num}"
        return (f"[{self.error_type}] at {loc}: Unexpected token '{self.unexpected_token}'. "
                f"Expected: '{self.expected_token or self.grammar_production}'. {self.explanation}")


def remove_left_recursion(rules_dict: Dict[str, List[List[str]]]) -> Dict[str, List[List[str]]]:
    """Preserves original removeLeftRecursion algorithm from cdd.py."""
    store = {}
    for lhs in rules_dict:
        alpha_rules = []
        beta_rules = []
        allrhs = rules_dict[lhs]
        for subrhs in allrhs:
            if subrhs[0] == lhs:
                alpha_rules.append(subrhs[1:])
            else:
                beta_rules.append(subrhs)

        if len(alpha_rules) != 0:
            lhs_ = lhs + "'"
            while lhs_ in rules_dict.keys() or lhs_ in store.keys():
                lhs_ += "'"
            for b in range(0, len(beta_rules)):
                beta_rules[b].append(lhs_)
            rules_dict[lhs] = beta_rules
            for a in range(0, len(alpha_rules)):
                alpha_rules[a].append(lhs_)
            alpha_rules.append(['#'])
            store[lhs_] = alpha_rules
    for left in store:
        rules_dict[left] = store[left]
    return rules_dict


def left_factoring(rules_dict: Dict[str, List[List[str]]]) -> Dict[str, List[List[str]]]:
    """Performs left factoring on grammar rules, handling empty suffixes as epsilon ('#')."""
    new_dict = {}
    for lhs in rules_dict:
        allrhs = rules_dict[lhs]
        temp = dict()
        for subrhs in allrhs:
            if not subrhs:
                continue
            if subrhs[0] not in list(temp.keys()):
                temp[subrhs[0]] = [subrhs]
            else:
                temp[subrhs[0]].append(subrhs)
        new_rule = []
        tempo_dict = {}
        for term_key in temp:
            all_starting = temp[term_key]
            if len(all_starting) > 1:
                lhs_ = lhs + "'"
                while lhs_ in rules_dict.keys() or lhs_ in tempo_dict.keys() or lhs_ in new_dict.keys():
                    lhs_ += "'"
                new_rule.append([term_key, lhs_])
                ex_rules = []
                for g in temp[term_key]:
                    suffix = g[1:] if len(g) > 1 else ['#']
                    ex_rules.append(suffix)
                tempo_dict[lhs_] = ex_rules
            else:
                new_rule.append(all_starting[0])
        new_dict[lhs] = new_rule
        for key in tempo_dict:
            new_dict[key] = tempo_dict[key]
    return new_dict


def compute_first(rule: List[str], diction: Dict[str, List[List[str]]], term_userdef: List[str],
                  visited: Optional[Set[str]] = None) -> List[str]:
    """Computes FIRST set for a symbol sequence with cycle protection and accurate epsilon propagation."""
    if visited is None:
        visited = set()

    if not rule:
        return ['#']

    first_sym = rule[0]
    if first_sym == '#':
        return ['#']
    if first_sym in term_userdef or first_sym not in diction:
        return [first_sym]

    if first_sym in visited:
        return []

    next_visited = visited | {first_sym}
    fres: List[str] = []
    for itr in diction[first_sym]:
        indiv_res = compute_first(itr, diction, term_userdef, next_visited)
        for item in indiv_res:
            if item not in fres:
                fres.append(item)

    if '#' not in fres:
        return fres

    # Remove epsilon and check remaining symbols in rule
    non_eps = [x for x in fres if x != '#']
    if len(rule) > 1:
        ans_new = compute_first(rule[1:], diction, term_userdef, visited)
        for item in ans_new:
            if item != '#' and item not in non_eps:
                non_eps.append(item)
        if '#' in ans_new and '#' not in non_eps:
            non_eps.append('#')
    else:
        non_eps.append('#')
    return non_eps


def compute_follow(nt: str, start_symbol: str, diction: Dict[str, List[List[str]]],
                   term_userdef: List[str], visited: Optional[set] = None) -> List[str]:
    """Follow set computation with cycle protection."""
    if visited is None:
        visited = set()
    solset = set()
    if nt == start_symbol:
        solset.add('$')

    visited.add(nt)

    for cur_nt in diction:
        rhs = diction[cur_nt]
        for subrule in rhs:
            if nt in subrule:
                sub_copy = list(subrule)
                while nt in sub_copy:
                    index_nt = sub_copy.index(nt)
                    following_symbols = sub_copy[index_nt + 1:]
                    sub_copy = following_symbols
                    if len(following_symbols) != 0:
                        res = compute_first(following_symbols, diction, term_userdef)
                        if '#' in res:
                            res.remove('#')
                            for g in res:
                                solset.add(g)
                            if cur_nt not in visited:
                                fol_res = compute_follow(cur_nt, start_symbol, diction, term_userdef, visited.copy())
                                for g in fol_res:
                                    solset.add(g)
                        else:
                            for g in res:
                                solset.add(g)
                    else:
                        if nt != cur_nt and cur_nt not in visited:
                            fol_res = compute_follow(cur_nt, start_symbol, diction, term_userdef, visited.copy())
                            for g in fol_res:
                                solset.add(g)
    return list(solset)


class CompilerEngine:
    def __init__(self, custom_rules: Optional[List[str]] = None, mode: str = "adaptive"):
        if custom_rules is not None:
            self.mode = "custom" if mode == "adaptive" else mode
            self.rules = [r.strip() for r in custom_rules if r.strip()]
        else:
            self.mode = mode
            self.rules = list(GENERAL_MINI_C_RULES) if mode == "general" else list(BASE_RULES)

        self.nonterm_userdef: List[str] = []
        self.term_userdef: List[str] = []
        self.diction: Dict[str, List[List[str]]] = {}
        self.firsts: Dict[str, set] = {}
        self.follows: Dict[str, set] = {}
        self.parsing_table: List[List[str]] = []
        self.table_terminals: List[str] = []
        self.grammar_is_ll1 = True
        self.start_symbol = 'S'
        self.adapted_symbols: Dict[str, str] = {
            "arr1": DEFAULT_ARR1,
            "max_var": DEFAULT_ID,
            "arr2": DEFAULT_ARR2,
            "arr3": DEFAULT_ARR3,
            "loop_var": "i",
            "limit_var": "n",
        }
        self._build_grammar()

    def set_mode(self, mode: str, custom_rules: Optional[List[str]] = None):
        """Switches grammar mode and rebuilds FIRST, FOLLOW, and LL(1) parsing table."""
        self.mode = mode
        if mode == "general":
            self.rules = list(GENERAL_MINI_C_RULES)
        elif mode == "custom" and custom_rules is not None:
            cleaned = [r.strip() for r in custom_rules if r.strip()]
            if not cleaned:
                raise ValueError("Custom grammar cannot be empty.")
            self.rules = cleaned
        else:
            self.rules = list(BASE_RULES)
        self._build_grammar()

    def build_dynamic_rules_for_program(self, code: str) -> List[str]:
        """
        Synthesizes a minimal, conflict-free LL(1) grammar tailored specifically to the
        constructs, operators, variables, and literals present in the given program,
        so FIRST, FOLLOW, and the LL(1) table change per program while still strictly
        enforcing valid syntax (semicolons, delimiters, types, assignments).
        """
        tokens_info, _ = self.tokenize_with_location(code, split_brackets=True)
        vals = [t.value for t in tokens_info]

        ident_re = re.compile(r'^[a-zA-Z_][a-zA-Z0-9_]*$')
        num_re = re.compile(r'^[0-9]+$')

        var_ids: List[str] = []
        num_lits: List[str] = []
        for v in vals:
            if ident_re.match(v) and v not in RESERVED_ADAPTIVE_KEYWORDS:
                if v not in var_ids:
                    var_ids.append(v)
            elif num_re.match(v):
                if v not in num_lits:
                    num_lits.append(v)

        uses_braces = ('{' in vals or '}' in vals)
        uses_begin_end = ('begin' in vals or 'End' in vals) or not uses_braces
        uses_decl = ('int' in vals[2:]) if len(vals) > 2 else False
        uses_for = ('for' in vals or 'endfor' in vals)
        uses_if = ('if' in vals or 'endif' in vals)
        uses_else = ('else' in vals)
        uses_return = ('return' in vals)
        uses_array = ('[' in vals or ']' in vals)

        # Detect standalone assignments (not `int x = ...` and not `for i = ...`)
        uses_assign = False
        for idx, tok in enumerate(vals):
            if tok == '=':
                is_decl = idx >= 2 and vals[idx - 2] == 'int'
                is_for = idx >= 2 and vals[idx - 2] == 'for'
                if not is_decl and not is_for:
                    uses_assign = True
                    break

        relops_used = [op for op in ['>', '<', '>=', '<=', '==', '!='] if op in vals]
        if uses_if and not relops_used:
            relops_used = ['>']
        addops_used = [op for op in ['+', '-'] if op in vals]
        mulops_used = [op for op in ['*', '/'] if op in vals]
        uses_parens = ('(' in vals or ')' in vals)

        rules: List[str] = ["S -> int main() Block"]
        block_alts = []
        if uses_begin_end:
            block_alts.append("begin StmtList End")
        if uses_braces:
            block_alts.append("{ StmtList }")
        rules.append("Block -> " + " | ".join(block_alts))

        stmt_types: List[str] = []
        if uses_decl:
            stmt_types.append("DeclStmt")
        if uses_assign:
            stmt_types.append("AssignStmt")
        if uses_for:
            stmt_types.append("ForStmt")
        if uses_if:
            stmt_types.append("IfStmt")
        if uses_return:
            stmt_types.append("ReturnStmt")

        if stmt_types:
            rules.append("StmtList -> Stmt StmtList | #")
            rules.append("Stmt -> " + " | ".join(stmt_types))
        else:
            rules.append("StmtList -> #")

        # Ensure VarID exists if any variable-referencing construct is present
        need_var = uses_decl or uses_assign or uses_for or bool(var_ids)
        if need_var and not var_ids:
            var_ids = ["id"]

        if uses_decl:
            rules.append("DeclStmt -> int VarID DeclTail ;")
            decl_tails = []
            if uses_array:
                decl_tails.append("[ Expr ]")
            decl_tails.append("= Expr")
            decl_tails.append("#")
            rules.append("DeclTail -> " + " | ".join(decl_tails))

        if uses_assign:
            if uses_array:
                rules.append("AssignStmt -> VarID VarTail = Expr ;")
            else:
                rules.append("AssignStmt -> VarID = Expr ;")

        if uses_for:
            rules.append("ForStmt -> for VarID = Expr to Expr do StmtList endfor")

        if uses_if:
            if uses_else:
                rules.append("IfStmt -> if Cond StmtList ElsePart endif")
                rules.append("ElsePart -> else StmtList | #")
            else:
                rules.append("IfStmt -> if Cond StmtList endif")
            rules.append("Cond -> Expr RelOp Expr")
            rules.append("RelOp -> " + " | ".join(relops_used))

        if uses_return:
            rules.append("ReturnStmt -> return Expr OptSemi")
            rules.append("OptSemi -> ; | #")

        need_expr = uses_decl or uses_assign or uses_for or uses_if or uses_return
        if need_expr:
            if addops_used:
                rules.append("Expr -> Term Expr'")
                exp_alts = [f"{op} Term Expr'" for op in addops_used] + ["#"]
                rules.append("Expr' -> " + " | ".join(exp_alts))
            else:
                rules.append("Expr -> Term")

            if mulops_used:
                rules.append("Term -> Factor Term'")
                term_alts = [f"{op} Factor Term'" for op in mulops_used] + ["#"]
                rules.append("Term' -> " + " | ".join(term_alts))
            else:
                rules.append("Term -> Factor")

            factor_alts = []
            if need_var:
                factor_alts.append("VarID VarTail" if uses_array else "VarID")
            if num_lits:
                factor_alts.append("NumLit")
            if uses_parens or not factor_alts:
                factor_alts.append("( Expr )")
            rules.append("Factor -> " + " | ".join(factor_alts))

            if uses_array:
                rules.append("VarTail -> [ Expr ] | #")

        if need_var:
            rules.append("VarID -> " + " | ".join(var_ids))
        if num_lits and need_expr:
            rules.append("NumLit -> " + " | ".join(num_lits))

        if rules != self.rules:
            self.rules = rules
            self._build_grammar()

        return rules

    def get_grammar_text(self) -> str:
        """Returns active grammar rules as newline-separated text."""
        return "\n".join(self.rules)

    def _build_grammar(self):
        self.diction = {}
        for rule in self.rules:
            if "->" not in rule:
                raise ValueError(f"Invalid grammar rule (missing '->'): {rule}")
            parts = rule.split("->", 1)
            lhs = parts[0].strip()
            rhs_str = parts[1].strip()
            if not lhs or not rhs_str:
                raise ValueError(f"Invalid grammar rule: {rule}")
            multirhs = rhs_str.split('|')
            rhs_list = []
            for item in multirhs:
                tokens = item.strip().split()
                if tokens:
                    rhs_list.append(tokens)
            if not rhs_list:
                raise ValueError(f"Rule '{rule}' has no valid alternatives.")
            if lhs in self.diction:
                self.diction[lhs].extend(rhs_list)
            else:
                self.diction[lhs] = rhs_list

        self.diction = remove_left_recursion(self.diction)
        self.diction = left_factoring(self.diction)
        self.start_symbol = list(self.diction.keys())[0]

        # Dynamically derive non-terminals and terminals from the processed grammar
        self.nonterm_userdef = list(self.diction.keys())
        nt_set = set(self.nonterm_userdef)
        discovered_terms: List[str] = []
        for lhs in self.diction:
            for rhs in self.diction[lhs]:
                for sym in rhs:
                    if sym != '#' and sym not in nt_set and sym not in discovered_terms:
                        discovered_terms.append(sym)
        self.term_userdef = discovered_terms

        # Compute FIRST sets
        self.firsts = {}
        for nt in self.diction:
            t = set()
            for sub in self.diction[nt]:
                res = compute_first(sub, self.diction, self.term_userdef)
                for u in res:
                    t.add(u)
            self.firsts[nt] = t

        # Compute FOLLOW sets
        self.follows = {}
        for nt in self.diction:
            self.follows[nt] = set(compute_follow(nt, self.start_symbol, self.diction, self.term_userdef))

        # Build Parse Table
        ntlist = list(self.diction.keys())
        if self.mode in ("adaptive", "strict"):
            # Keep the classic academic table focused on predictive lookahead terminals
            hidden_cols = {'(', ')', '+', '-', '=', '1'}
            terminals = [t for t in self.term_userdef if t not in hidden_cols]
        else:
            terminals = list(self.term_userdef)
        terminals.append('$')
        self.table_terminals = terminals

        mat = [['' for _ in terminals] for _ in ntlist]
        self.grammar_is_ll1 = True

        for lhs in self.diction:
            rhs = self.diction[lhs]
            for y in rhs:
                res = compute_first(y, self.diction, self.term_userdef)
                target_terms = set()
                if '#' in res:
                    target_terms.update([r for r in res if r != '#'])
                    target_terms.update(self.follows[lhs])
                else:
                    target_terms.update(res)

                for c in target_terms:
                    if c in terminals:
                        xnt = ntlist.index(lhs)
                        yt = terminals.index(c)
                        production_str = f"{lhs}->{' '.join(y)}"
                        if mat[xnt][yt] == '':
                            mat[xnt][yt] = production_str
                        else:
                            if production_str not in mat[xnt][yt]:
                                self.grammar_is_ll1 = False
                                mat[xnt][yt] += f",{production_str}"

        self.parsing_table = mat

    def adapt_to_program(self, code: str) -> Dict[str, str]:
        """
        Extracts variable/array identifiers from the given program (safely ignoring
        keywords and syntax errors) and rebuilds grammar rules, FIRST/FOLLOW sets,
        and the LL(1) parsing table dynamically for that program.
        """
        tokens_info, _ = self.tokenize_with_location(code, split_brackets=False)
        vals = [t.value for t in tokens_info]

        arr1 = DEFAULT_ARR1
        max_var = DEFAULT_ID
        arr2 = DEFAULT_ARR2
        arr3 = DEFAULT_ARR3
        loop_var = "i"
        limit_var = "n"

        arr_num_re = re.compile(r'^[a-zA-Z][a-zA-Z0-9_]*\[[0-9]+\]$')
        arr_var_re = re.compile(r'^[a-zA-Z][a-zA-Z0-9_]*\[[a-zA-Z][a-zA-Z0-9_]*\]$')
        ident_re = re.compile(r'^[a-zA-Z][a-zA-Z0-9_]*$')

        # 1. Detect array declaration (e.g., int arr[20] ;)
        for idx, tok in enumerate(vals):
            if arr_num_re.match(tok):
                # Prefer the first numeric-indexed array not preceded by '=' as declaration
                if idx > 0 and vals[idx - 1] == '=':
                    continue
                arr1 = tok
                break

        arr_base = arr1.split('[')[0]

        # 2. Detect scalar max variable and initial element (e.g., int big = arr[0] ;)
        for idx, tok in enumerate(vals):
            if tok == '=' and idx >= 1 and idx + 1 < len(vals):
                lhs_tok = vals[idx - 1]
                rhs_tok = vals[idx + 1]
                if (ident_re.match(lhs_tok) and lhs_tok not in RESERVED_ADAPTIVE_KEYWORDS
                        and arr_num_re.match(rhs_tok)):
                    max_var = lhs_tok
                    arr2 = rhs_tok
                    break

        # 3. Detect loop variable and upper bound (e.g., for k = 1 to limit - 1 do)
        for idx, tok in enumerate(vals):
            if tok == 'for' and idx + 1 < len(vals):
                cand_loop = vals[idx + 1]
                if ident_re.match(cand_loop) and cand_loop not in RESERVED_ADAPTIVE_KEYWORDS:
                    loop_var = cand_loop
                # Look ahead for 'to <limit>'
                for j in range(idx + 2, min(idx + 8, len(vals) - 1)):
                    if vals[j] == 'to':
                        cand_limit = vals[j + 1]
                        if ident_re.match(cand_limit) and cand_limit not in RESERVED_ADAPTIVE_KEYWORDS:
                            limit_var = cand_limit
                        break
                break

        # 4. Detect indexed array access (e.g., arr[k])
        for tok in vals:
            if arr_var_re.match(tok):
                if tok.startswith(arr_base + "[") or arr1 == DEFAULT_ARR1:
                    arr3 = tok
                    break

        # Fallback: if user renamed scalar variable without initialization pattern, check return ( var )
        if max_var == DEFAULT_ID:
            for idx in range(len(vals) - 2):
                if vals[idx] == 'return' and vals[idx + 1] == '(' and idx + 2 < len(vals):
                    cand = vals[idx + 2]
                    if ident_re.match(cand) and cand not in RESERVED_ADAPTIVE_KEYWORDS:
                        max_var = cand
                        break

        adapted = {
            "arr1": arr1,
            "max_var": max_var,
            "arr2": arr2,
            "arr3": arr3,
            "loop_var": loop_var,
            "limit_var": limit_var,
        }

        new_rules = [
            "S -> T M B A D",
            "T -> int",
            "M -> main()",
            "B -> begin",
            "D -> End",
            "A -> E F G W X",
            f"E -> T {arr1} ;",
            f"F -> T {max_var} = {arr2} ;",
            "G -> for C do",
            f"C -> {loop_var} = 1 to {limit_var} - 1",
            f"W -> if {arr3} > {max_var} P Q R",
            f"P -> {max_var} = {arr3} ;",
            "Q -> endif",
            "R -> endfor",
            f"X -> return ( {max_var} )"
        ]

        if new_rules != self.rules or adapted != self.adapted_symbols:
            self.adapted_symbols = adapted
            self.rules = new_rules
            self._build_grammar()

        return adapted

    def tokenize_with_location(self, code: str, split_brackets: Optional[bool] = None) -> Tuple[List[TokenInfo], Optional[ParseError]]:
        """
        Tokenizes source text while preserving exact line and column locations.
        In 'general' mode, brackets/braces are tokenized individually and identifiers/numbers
        are classified as 'ID'/'NUM' token types for general LL(1) parsing.
        """
        if split_brackets is None:
            split_brackets = (self.mode in ("general", "dynamic"))

        tokens: List[TokenInfo] = []
        lines = code.splitlines()

        if split_brackets:
            token_regex = re.compile(
                r'(main\(\))|'
                r'(begin|End|endif|endfor|else|return|int|for|if|do|to|while)\b|'
                r'([a-zA-Z_][a-zA-Z0-9_]*)|'
                r'([0-9]+)|'
                r'(>=|<=|==|!=|>|<|=|\+|\-|\*|\/|\;|\(|\)|\[|\]|\{|\})|'
                r'(\S+)'
            )
        else:
            token_regex = re.compile(
                r'(main\(\))|'
                r'([a-zA-Z][a-zA-Z0-9_]*\[[0-9a-zA-Z]+\])|'
                r'(begin|End|endif|endfor|return|int|for|if|do|to)|'
                r'([a-zA-Z][a-zA-Z0-9_]*)|'
                r'([0-9]+)|'
                r'(>=|<=|==|!=|>|<|=|\+|\-|\;|\(|\))|'
                r'(\S+)'
            )

        for line_idx, line in enumerate(lines, start=1):
            col = 0
            while col < len(line):
                if line[col].isspace():
                    col += 1
                    continue

                match = token_regex.match(line, col)
                if match:
                    tok_str = match.group(0)
                    start_col = col + 1
                    if self.mode == "general":
                        if tok_str in GENERAL_KEYWORDS or tok_str in GENERAL_OPERATORS:
                            tok_type = tok_str
                        elif re.match(r'^[0-9]+$', tok_str):
                            tok_type = "NUM"
                        elif re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', tok_str):
                            tok_type = "ID"
                        else:
                            tok_type = tok_str
                    else:
                        tok_type = tok_str

                    tokens.append(TokenInfo(tok_str, line_idx, start_col, token_type=tok_type))
                    col = match.end()
                else:
                    bad_char = line[col]
                    return tokens, ParseError(
                        error_type="Lexical / Invalid Token Error",
                        line_num=line_idx,
                        col_num=col + 1,
                        unexpected_token=bad_char,
                        expected_token="Valid grammar symbol or identifier",
                        explanation=f"Illegal character '{bad_char}' encountered."
                    )

        return tokens, None

    def validate_code(self, code: str) -> Dict[str, Any]:
        """
        Executes LL(1) parsing with comprehensive stack-trace tracking and syntax error classification.
        In 'adaptive' mode, adapts identifiers/arrays to the current program before parsing.
        """
        if self.mode == "adaptive":
            self.adapt_to_program(code)
        elif self.mode == "dynamic":
            self.build_dynamic_rules_for_program(code)

        tokens_info, lex_error = self.tokenize_with_location(code)
        if lex_error:
            return {
                "valid": False,
                "status": "LEXICAL_ERROR",
                "tokens": [t.value for t in tokens_info],
                "tokens_info": tokens_info,
                "trace": [],
                "error": lex_error,
                "message": str(lex_error)
            }

        if not tokens_info:
            err = ParseError(
                error_type="Empty Input Error",
                line_num=1,
                col_num=1,
                unexpected_token="<EOF>",
                expected_token=self.start_symbol,
                explanation="Source code is empty. Expected valid input matching the active grammar."
            )
            return {
                "valid": False,
                "status": "EMPTY_INPUT",
                "tokens": [],
                "tokens_info": [],
                "trace": [],
                "error": err,
                "message": str(err)
            }

        tokens_list = [t.value for t in tokens_info]

        if self.mode in ("adaptive", "strict"):
            for tok in tokens_info:
                v = tok.value
                if '[' in v and ']' in v:
                    if not re.match(r'^[a-zA-Z][a-zA-Z0-9_]*\[[a-zA-Z0-9_]+\]$', v):
                        err = ParseError(
                            error_type="Malformed Array Access",
                            line_num=tok.line_num,
                            col_num=tok.col_num,
                            unexpected_token=v,
                            expected_token="Array with identifier or index, e.g., L[10], L[0], L[i]",
                            explanation=f"Invalid array subscription syntax in '{v}'."
                        )
                        return {"valid": False, "status": "SYNTAX_ERROR", "tokens": tokens_list, "tokens_info": tokens_info, "trace": [], "error": err, "message": str(err)}

        # Run LL(1) Stack Parsing
        stack: List[str] = [self.start_symbol, '$']
        buffer_tokens = list(tokens_info)
        buffer_tokens.reverse()
        buffer_tokens = [TokenInfo('$', None, None, token_type='$')] + buffer_tokens

        nt_keys = list(self.diction.keys())
        trace = []

        while True:
            top_stack = stack[0]
            current_tok_info = buffer_tokens[-1]
            lookahead_lexeme = current_tok_info.value
            lookahead = current_tok_info.token_type if self.mode == "general" else current_tok_info.value

            # Success condition
            if top_stack == '$' and lookahead == '$':
                trace.append({
                    "stack": " ".join(stack),
                    "lookahead": lookahead_lexeme,
                    "action": "Accept (Valid Program)"
                })
                return {
                    "valid": True,
                    "status": "VALID",
                    "tokens": tokens_list,
                    "tokens_info": tokens_info,
                    "trace": trace,
                    "error": None,
                    "message": "Valid String! The program strictly follows the LL(1) grammar."
                }

            # Non-terminal expansion
            if top_stack in self.diction:
                x_idx = nt_keys.index(top_stack)
                if lookahead in self.table_terminals:
                    y_idx = self.table_terminals.index(lookahead)
                    production = self.parsing_table[x_idx][y_idx]
                else:
                    production = ''

                if production != '':
                    # If LL(1) conflict exists in a custom grammar, take the first production for trace attempt
                    chosen_prod = production.split(",")[0]
                    trace.append({
                        "stack": " ".join(stack),
                        "lookahead": lookahead_lexeme if lookahead_lexeme == lookahead else f"{lookahead_lexeme} ({lookahead})",
                        "action": f"Expand: {chosen_prod}"
                    })
                    rhs_part = chosen_prod.split("->", 1)[1].replace('#', '').strip()
                    rhs_tokens = rhs_part.split() if rhs_part else []
                    stack = rhs_tokens + stack[1:]
                else:
                    expected_terms = [
                        self.table_terminals[j]
                        for j in range(len(self.table_terminals))
                        if self.parsing_table[x_idx][j] != ''
                    ]
                    trace.append({
                        "stack": " ".join(stack),
                        "lookahead": lookahead_lexeme if lookahead_lexeme == lookahead else f"{lookahead_lexeme} ({lookahead})",
                        "action": f"REJECT / ERROR: No LL(1) rule at Table[{top_stack}][{lookahead}] (Expected: {', '.join(expected_terms)})"
                    })
                    err_type = self._diagnose_syntax_error(top_stack, lookahead, expected_terms, stack)
                    explanation = RULE_EXPLANATIONS.get(
                        top_stack,
                        f"Parser expected one of {expected_terms} to derive non-terminal <{top_stack}>."
                    )

                    err = ParseError(
                        error_type=err_type,
                        line_num=current_tok_info.line_num,
                        col_num=current_tok_info.col_num,
                        unexpected_token=lookahead_lexeme,
                        expected_token=", ".join(expected_terms) if expected_terms else top_stack,
                        explanation=explanation,
                        grammar_production=f"Production under <{top_stack}>"
                    )
                    return {
                        "valid": False,
                        "status": "SYNTAX_ERROR",
                        "tokens": tokens_list,
                        "tokens_info": tokens_info,
                        "trace": trace,
                        "error": err,
                        "message": str(err)
                    }

            # Terminal match
            else:
                if top_stack == lookahead:
                    trace.append({
                        "stack": " ".join(stack),
                        "lookahead": lookahead_lexeme if lookahead_lexeme == lookahead else f"{lookahead_lexeme} ({lookahead})",
                        "action": f"Matched terminal: '{top_stack}'"
                    })
                    buffer_tokens.pop()
                    stack.pop(0)
                else:
                    trace.append({
                        "stack": " ".join(stack),
                        "lookahead": lookahead_lexeme if lookahead_lexeme == lookahead else f"{lookahead_lexeme} ({lookahead})",
                        "action": f"REJECT / ERROR: Expected '{top_stack}', found '{lookahead_lexeme}'"
                    })
                    err_type = self._diagnose_terminal_mismatch(top_stack, lookahead_lexeme)
                    err = ParseError(
                        error_type=err_type,
                        line_num=current_tok_info.line_num,
                        col_num=current_tok_info.col_num,
                        unexpected_token=lookahead_lexeme,
                        expected_token=top_stack,
                        explanation=f"Expected token '{top_stack}' but found '{lookahead_lexeme}'. Check for punctuation, matching keywords, or missing delimiters.",
                        grammar_production=f"Terminal match failed for '{top_stack}'"
                    )
                    return {
                        "valid": False,
                        "status": "SYNTAX_ERROR",
                        "tokens": tokens_list,
                        "tokens_info": tokens_info,
                        "trace": trace,
                        "error": err,
                        "message": str(err)
                    }

    def _diagnose_syntax_error(self, non_term: str, lookahead: str, expected_terms: List[str], stack: List[str]) -> str:
        """Categorizes syntax error based on grammar state and unexpected lookahead."""
        if lookahead == ';':
            return "Unexpected Semicolon or Misplaced Statement"
        if non_term == 'S' and lookahead != 'int':
            return "Incorrect Program Signature / Missing Return Type"
        if non_term == 'M' and lookahead != 'main()':
            return "Missing or Malformed Function Definition 'main()'"
        if non_term == 'B' and lookahead != 'begin':
            return "Missing Block Opening 'begin'"
        if non_term == 'D' and lookahead != 'End':
            return "Missing Closing Block 'End'"
        if non_term == 'E':
            return "Incorrect Array Declaration Structure"
        if non_term == 'F':
            return "Incorrect Initialization / Missing Assignment"
        if non_term == 'G':
            return "Malformed For-Loop Statement"
        if non_term == 'W':
            return "Malformed If-Condition or Missing Conditional Structure"
        if non_term == 'X':
            return "Malformed Return Statement"
        if ';' in expected_terms and lookahead != ';':
            return "Missing Semicolon"
        return "Syntax Error (No LL(1) Table Transition)"

    def _diagnose_terminal_mismatch(self, expected: str, found: str) -> str:
        """Categorizes terminal mismatch into specific grammatical error."""
        if expected == ';':
            return "Missing Semicolon"
        if expected == ')':
            return "Missing Closing Parenthesis"
        if expected == '(':
            return "Missing Opening Parenthesis"
        if expected in ['begin', 'endif', 'endfor', 'End']:
            return f"Missing Keyword / Delimiter '{expected}'"
        if expected == '=':
            return "Missing Assignment Operator"
        if expected in ['main()', 'int', 'return']:
            return f"Keyword/Identifier Mismatch: Expected '{expected}'"
        return "Terminal Symbol Mismatch"
