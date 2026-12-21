# safe_expr.py — parse and evaluate the small numeric expressions an LLM policy may contain.
#
# Replaces `eval()` on LLM-written strings in policy_builder. Accepted grammar, nothing more:
#   condition : comparison (AND|OR comparison)*      e.g. "fusion_score > 0.7 AND rr >= 2"
#   formula   : arithmetic over feature names and numbers with + - * / and unary -
# Names must be feature columns the caller allows; anything else (calls, attributes,
# subscripts, strings, lambdas, imports) is rejected at parse time, so no LLM text is ever
# executed as Python.
#
import ast
import math
import operator
import re

_CMP = {ast.Gt: operator.gt, ast.GtE: operator.ge, ast.Lt: operator.lt,
        ast.LtE: operator.le, ast.Eq: operator.eq, ast.NotEq: operator.ne}
_BIN = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
        ast.Div: operator.truediv}
_AND_OR = re.compile(r"\b(AND|OR)\b")


class ExprError(ValueError):
    """The expression is outside the accepted grammar or names an unknown feature."""


def _to_python(text: str) -> str:
    return _AND_OR.sub(lambda m: m.group(1).lower(), text.strip())


def parse(text: str, allowed_names, *, kind: str) -> ast.Expression:
    """Parse `text` as a `condition` or a `formula`; raise ExprError if it is anything else."""
    if kind not in ("condition", "formula"):
        raise ValueError(f"kind must be 'condition' or 'formula', got {kind!r}")
    if not isinstance(text, str) or not text.strip():
        raise ExprError(f"empty {kind}")
    try:
        tree = ast.parse(_to_python(text), mode="eval")
    except SyntaxError as exc:
        raise ExprError(f"{kind} {text!r} is not valid: {exc.msg}") from None
    allowed = set(allowed_names)
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and node.id not in allowed:
            raise ExprError(f"{kind} {text!r} uses unknown feature {node.id!r}")
    _check(tree.body, kind, text)
    return tree


def _check(node, kind: str, text: str, *, boolean: bool = None) -> None:
    boolean = (kind == "condition") if boolean is None else boolean
    if boolean:
        if isinstance(node, ast.BoolOp) and isinstance(node.op, (ast.And, ast.Or)):
            for v in node.values:
                _check(v, kind, text, boolean=True)
            return
        if isinstance(node, ast.Compare) and all(type(op) in _CMP for op in node.ops):
            for v in [node.left, *node.comparators]:
                _check(v, kind, text, boolean=False)
            return
        raise ExprError(f"{kind} {text!r}: expected comparisons joined by AND/OR")
    if isinstance(node, ast.BinOp) and type(node.op) in _BIN:
        _check(node.left, kind, text, boolean=False)
        _check(node.right, kind, text, boolean=False)
        return
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        _check(node.operand, kind, text, boolean=False)
        return
    if isinstance(node, ast.Name):
        return
    if (isinstance(node, ast.Constant) and isinstance(node.value, (int, float))
            and not isinstance(node.value, bool) and math.isfinite(node.value)):
        return
    raise ExprError(f"{kind} {text!r}: {type(node).__name__} is not allowed")


def evaluate(tree: ast.Expression, features: dict):
    """Evaluate a parsed expression. A feature missing or non-numeric in `features` raises
    KeyError/ValueError; division by zero raises ZeroDivisionError. Callers decide the default."""
    return _eval(tree.body, features)


def _eval(node, features):
    if isinstance(node, ast.BoolOp):
        vals = (_eval(v, features) for v in node.values)
        return all(vals) if isinstance(node.op, ast.And) else any(vals)
    if isinstance(node, ast.Compare):
        left = _eval(node.left, features)
        for op, right_node in zip(node.ops, node.comparators):
            right = _eval(right_node, features)
            if not _CMP[type(op)](left, right):
                return False
            left = right
        return True
    if isinstance(node, ast.BinOp):
        return _BIN[type(node.op)](_eval(node.left, features), _eval(node.right, features))
    if isinstance(node, ast.UnaryOp):
        v = _eval(node.operand, features)
        return -v if isinstance(node.op, ast.USub) else v
    if isinstance(node, ast.Name):
        return float(features[node.id])
    return float(node.value)


def try_parse(text: str, allowed_names=None, *, kind: str):
    """Parse for a frozen policy whose feature set is not known here: any name is allowed,
    the grammar is not. Returns None when the text is outside the grammar."""
    try:
        if allowed_names is None:
            allowed_names = {n.id for n in ast.walk(ast.parse(_to_python(text), mode="eval"))
                             if isinstance(n, ast.Name)}
        return parse(text, allowed_names, kind=kind)
    except (ExprError, SyntaxError, ValueError):
        return None
