from __future__ import annotations

import json

import pytest
from langchain_core.tools import ToolException

from dnd_agent_tools.calc_tool import calculator, safe_eval_expression


@pytest.mark.parametrize(
    ("expr", "expected_num"),
    [
        ("(2 + 3) * 4", 20),
        ("10 / 2", 5),
        ("-3 + 7", 4),
        ("(1.5 + 1.5) * 2", 6),
        ("(((42)))", 42),
        ("0.125 * 8", 1),
    ],
)
def test_calculator_valid_matrix(expr: str, expected_num: int | float) -> None:
    raw = safe_eval_expression(expr)
    data = json.loads(raw)
    assert data["result"] == expected_num


def test_calculator_tool_invoke() -> None:
    out = calculator.invoke({"expression": "3 + 4"})
    assert json.loads(out)["result"] == 7


def test_division_by_zero() -> None:
    with pytest.raises(ToolException, match="Division by zero"):
        safe_eval_expression("1/0")


def test_float_overflow_to_inf() -> None:
    with pytest.raises(ToolException, match="Invalid numeric value"):
        safe_eval_expression("1e308 * 1e308")


def test_rejected_pow() -> None:
    with pytest.raises(ToolException):
        safe_eval_expression("2 ** 3")


def test_rejected_import_call() -> None:
    with pytest.raises(ToolException):
        safe_eval_expression("__import__('os')")


def test_rejected_name() -> None:
    with pytest.raises(ToolException):
        safe_eval_expression("len([1])")


def test_rejected_string_literal() -> None:
    with pytest.raises(ToolException):
        safe_eval_expression("'1'+1")


def test_empty_expression() -> None:
    with pytest.raises(ToolException):
        safe_eval_expression("   ")


def test_expression_too_long(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("dnd_agent_tools.calc_tool.MAX_EXPRESSION_LEN", 5)
    with pytest.raises(ToolException, match="too long"):
        safe_eval_expression("1+2+3+4")


def test_tool_exception_on_invoke() -> None:
    with pytest.raises(ToolException):
        calculator.invoke({"expression": "1//2"})
