import json
import ast
import operator
import math
from difflib import get_close_matches

# --------------------------- Math System ---------------------------

allowed_ops = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
    ast.USub: operator.neg
}

# Allowed math functions
allowed_funcs = {
    name: getattr(math, name)
    for name in dir(math)
    if callable(getattr(math, name))
}

variables = {}  # store user-defined variables

# --- NEW: preload math constants ---
variables.update({
    "pi": math.pi,
    "e": math.e,
    "tau": math.tau
})


def preprocess_expression(expr: str) -> str:
    """Convert implied multiplication: 3x -> 3*x, 2(x+1) -> 2*(x+1),
    but DO NOT break math functions like sin(...)."""

    import re

    # number followed by variable → 3x → 3*x
    expr = re.sub(r"(\d)([a-zA-Z])", r"\1*\2", expr)

    # number followed by parenthesis → 2( → 2*(
    expr = re.sub(r"(\d)\(", r"\1*(", expr)

    # variable followed by parenthesis → x( → x*(
    # BUT DO NOT apply if it's a known function like sin(
    def replace_var_paren(match):
        text = match.group(1)
        if text in allowed_funcs:  # sin, cos, tan, log, sqrt, etc.
            return text + "("
        return text + "*("

    expr = re.sub(r"([a-zA-Z]+)\(", replace_var_paren, expr)

    return expr



def safe_eval(node):
    """Safely evaluate AST math expression."""

    if isinstance(node, ast.Constant):  # numbers and constants
        return node.value

    if isinstance(node, ast.Name):  # variable
        if node.id in variables:
            return variables[node.id]
        raise ValueError(f"Unknown variable: {node.id}")

    if isinstance(node, ast.BinOp) and type(node.op) in allowed_ops:
        return allowed_ops[type(node.op)](
            safe_eval(node.left),
            safe_eval(node.right)
        )

    if isinstance(node, ast.UnaryOp) and type(node.op) in allowed_ops:
        return allowed_ops[type(node.op)](
            safe_eval(node.operand)
        )

    if isinstance(node, ast.Call):  # function call
        func_name = node.func.id
        if func_name not in allowed_funcs:
            raise ValueError(f"Unknown function: {func_name}")
        args = [safe_eval(arg) for arg in node.args]
        return allowed_funcs[func_name](*args)

    raise ValueError("Invalid or unsupported expression")


def solve_math_expression(expr: str):
    """Try to evaluate a math expression OR store variables."""
    try:
        # Handle variable assignment first
        if "=" in expr:
            var, value_expr = expr.split("=", 1)
            var = var.strip()

            if not var.isidentifier():
                return None  # not a valid variable name

            value_expr = preprocess_expression(value_expr.strip())
            value_expr = value_expr.replace("^", "**")

            parsed = ast.parse(value_expr, mode='eval')
            value = safe_eval(parsed.body)

            variables[var] = value
            return f"{var} = {value}"

        # Normal math evaluation
        expr = preprocess_expression(expr)
        expr = expr.replace("^", "**")
        parsed = ast.parse(expr, mode='eval')
        return safe_eval(parsed.body)

    except Exception:
        return None


# --------------------------- KB Functions ---------------------------

def load_knowledge_base(file_path: str) -> dict:
    with open(file_path, 'r') as file:
        return json.load(file)


def save_knowledge_base(file_path: str, data: dict):
    with open(file_path, 'w') as file:
        json.dump(data, file, indent=2)


def find_best_match(user_question: str, questions: list) -> str | None:
    matches = get_close_matches(user_question, questions, n=1, cutoff=0.6)
    return matches[0] if matches else None


def get_answer_for_question(question: str, knowledge_base: dict) -> str:
    for q in knowledge_base["questions"]:
        if q["question"] == question:
            return q["answer"]


# --------------------------- Chat Bot ---------------------------

def chat_bot():
    knowledge_base = load_knowledge_base('knowledge_base.json')

    print("GooglBot: Hello! I am GooglBot! How can I assist you today? 🙂")

    while True:
        user_input = input('You: ').strip()

        if user_input.lower() == 'quit':
            break

        # FIRST: attempt math solving
        math_result = solve_math_expression(user_input)
        if math_result is not None:
            print("GooglBot:", math_result)
            continue

        # SECOND: check knowledge base
        best_match = find_best_match(
            user_input,
            [q["question"] for q in knowledge_base["questions"]]
        )

        if best_match:
            answer = get_answer_for_question(best_match, knowledge_base)
            print("GooglBot:", answer)
            continue

        # THIRD: learning response
        print("GooglBot: I don't know the answer. Can you teach me?")
        new_answer = input('Type the answer or "skip" to skip: ').strip()

        if new_answer.lower() == 'skip':
            print("GooglBot: Okay, maybe next time.")
            continue

        knowledge_base['questions'].append({
            "question": user_input,
            "answer": new_answer
        })

        save_knowledge_base('knowledge_base.json', knowledge_base)
        print('GooglBot: Thank you! I learned a new response!')


if __name__ == '__main__':
    chat_bot()
