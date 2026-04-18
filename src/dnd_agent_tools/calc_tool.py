"""Safe arithmetic calculator tool (no code execution)."""

from __future__ import annotations

import ast
import json
import logging
import operator as op
from typing import Any

from langchain_core.tools import ToolException, tool

logger = logging.getLogger(__name__)

MAX_EXPRESSION_LEN = 512


def _reject(msg: str = "Invalid expression.") -> None:
    raise ToolException(msg)


def _assert_allowed_tree(node: ast.AST) -> None:
    if isinstance(node, ast.Expression):
        _assert_allowed_tree(node.body)
        return
    if isinstance(node, ast.Constant):
        v = node.value
        if type(v) is bool:
            _reject()
        if isinstance(v, (int, float)):
            if isinstance(v, float):
                if not v == v:  # NaN
                    _reject("Invalid numeric value.")
                if v in (float("inf"), float("-inf")):
                    _reject("Numeric overflow.")
            return
        _reject()
    if isinstance(node, ast.UnaryOp):
        if not isinstance(node.op, (ast.UAdd, ast.USub)):
            _reject()
        _assert_allowed_tree(node.operand)
        return
    if isinstance(node, ast.BinOp):
        if not isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)):
            _reject()
        _assert_allowed_tree(node.left)
        _assert_allowed_tree(node.right)
        return
    _reject()


def _eval_node(node: ast.AST) -> float | int:
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)
    if isinstance(node, ast.Constant):
        v = node.value
        assert type(v) is not bool
        assert isinstance(v, (int, float))
        return v
    if isinstance(node, ast.UnaryOp):
        inner = _eval_node(node.operand)
        if isinstance(node.op, ast.UAdd):
            return +inner
        if isinstance(node.op, ast.USub):
            return -inner
        _reject()
    if isinstance(node, ast.BinOp):
        left = _eval_node(node.left)
        right = _eval_node(node.right)
        ops = {
            ast.Add: op.add,
            ast.Sub: op.sub,
            ast.Mult: op.mul,
            ast.Div: op.truediv,
        }
        fn = ops.get(type(node.op))
        if fn is None:
            _reject()
        try:
            return fn(left, right)
        except ZeroDivisionError:
            raise ToolException("Division by zero.") from None
        except OverflowError:
            raise ToolException("Numeric overflow.") from None
    _reject()


def _json_number(n: int | float) -> int | float:
    if isinstance(n, float) and n.is_integer() and abs(n) < 2**53:
        return int(n)
    return n


def safe_eval_expression(expression: str) -> str:
    """Evaluate a restricted arithmetic expression; return JSON ``{\"result\": ...}``."""
    if not isinstance(expression, str):
        _reject("Expression must be a string.")
    stripped = expression.strip()
    if not stripped:
        _reject("Empty expression.")
    if len(stripped) > MAX_EXPRESSION_LEN:
        raise ToolException("Expression too long.")

    try:
        tree = ast.parse(stripped, mode="eval")
    except SyntaxError:
        _reject("Invalid syntax.")

    _assert_allowed_tree(tree)

    try:
        raw = _eval_node(tree)
    except ToolException:
        raise
    except (ArithmeticError, ValueError, TypeError):
        _reject()

    if isinstance(raw, float):
        if not raw == raw or raw in (float("inf"), float("-inf")):
            raise ToolException("Invalid numeric value.")

    try:
        normalized: Any = _json_number(raw)
        return json.dumps({"result": normalized})
    except (OverflowError, ValueError, TypeError):
        raise ToolException("Numeric overflow.") from None


def _calculator_impl(expression: str) -> str:
    """Evaluate safe arithmetic: numbers, + - * /, parentheses, decimals. No variables or functions."""
    raw = expression.strip() if isinstance(expression, str) else ""
    out = safe_eval_expression(expression)
    logger.info(
        "%s",
        json.dumps(
            {
                "event": "agent.calculator",
                "expression_preview": raw[:200],
                "expression_chars": len(raw),
            },
            ensure_ascii=False,
        ),
    )
    return out


calculator = tool("calculator", _calculator_impl)
