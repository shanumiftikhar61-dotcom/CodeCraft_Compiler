import operator
import math

from compiler.ast_nodes import (
    Assignment, BinaryExpr, Block, IfStmt, LiteralExpr, PrintStmt, Program,
    UnaryExpr, VarDecl, VariableExpr, WhileStmt,
)


SAFE_BINARY_OPERATORS = {
    "+": operator.add,
    "-": operator.sub,
    "*": operator.mul,
    "/": operator.truediv,
    "%": operator.mod,
    "==": operator.eq,
    "!=": operator.ne,
    "<": operator.lt,
    "<=": operator.le,
    ">": operator.gt,
    ">=": operator.ge,
}


class Optimizer:
    def __init__(self):
        self.optimizations: list[str] = []

    def optimize(self, program: Program) -> tuple[Program, list[str]]:
        statements = self._statements(program.statements)
        return Program(statements, program.line), self.optimizations

    def _statements(self, statements: list) -> list:
        optimized = []
        for statement in statements:
            result = self._statement(statement)
            if result is not None:
                optimized.append(result)
        return optimized

    def _statement(self, statement):
        if isinstance(statement, VarDecl):
            initializer = self._expression(statement.initializer) if statement.initializer else None
            return VarDecl(statement.type_name, statement.name, initializer, statement.line)
        if isinstance(statement, Assignment):
            return Assignment(statement.name, self._expression(statement.value), statement.line)
        if isinstance(statement, PrintStmt):
            return PrintStmt(self._expression(statement.expression), statement.line)
        if isinstance(statement, Block):
            return Block(self._statements(statement.statements), statement.line)
        if isinstance(statement, IfStmt):
            condition = self._expression(statement.condition)
            then_block = Block(self._statements(statement.then_block.statements), statement.then_block.line)
            else_block = (Block(self._statements(statement.else_block.statements), statement.else_block.line)
                          if statement.else_block else None)
            if isinstance(condition, LiteralExpr) and condition.value_type == "bool":
                chosen = then_block if condition.value else else_block
                self.optimizations.append(
                    f"Removed unreachable if branch at line {statement.line}."
                )
                return chosen or Block([], statement.line)
            return IfStmt(condition, then_block, else_block, statement.line)
        if isinstance(statement, WhileStmt):
            condition = self._expression(statement.condition)
            body = Block(self._statements(statement.body.statements), statement.body.line)
            if isinstance(condition, LiteralExpr) and condition.value_type == "bool" and not condition.value:
                self.optimizations.append(
                    f"Removed loop with a constant-false condition at line {statement.line}."
                )
                return None
            return WhileStmt(condition, body, statement.line)
        return statement

    def _expression(self, expression):
        if expression is None or isinstance(expression, (LiteralExpr, VariableExpr)):
            return expression
        if isinstance(expression, UnaryExpr):
            operand = self._expression(expression.operand)
            if isinstance(operand, LiteralExpr) and operand.value_type in {"int", "float"}:
                value = -operand.value
                self.optimizations.append(f"Folded constant unary expression at line {expression.line}.")
                return LiteralExpr(value, operand.value_type, expression.line)
            return UnaryExpr(expression.operator, operand, expression.line)
        if isinstance(expression, BinaryExpr):
            left = self._expression(expression.left)
            right = self._expression(expression.right)
            if isinstance(left, LiteralExpr) and isinstance(right, LiteralExpr):
                try:
                    if expression.operator == "/" and left.value_type == right.value_type == "int":
                        value = left.value // right.value
                    else:
                        value = SAFE_BINARY_OPERATORS[expression.operator](left.value, right.value)
                except (ArithmeticError, TypeError, ValueError):
                    return BinaryExpr(left, expression.operator, right, expression.line)
                if ((isinstance(value, int) and value.bit_length() > 4096)
                        or (isinstance(value, float) and not math.isfinite(value))):
                    return BinaryExpr(left, expression.operator, right, expression.line)
                value_type = ("bool" if expression.operator in {"==", "!=", "<", "<=", ">", ">="}
                              else "string" if isinstance(value, str)
                              else "int" if expression.operator == "/" and left.value_type == right.value_type == "int"
                              else "float" if isinstance(value, float) or expression.operator == "/"
                              else "int")
                self.optimizations.append(f"Folded constant expression at line {expression.line}.")
                return LiteralExpr(value, value_type, expression.line)
            return BinaryExpr(left, expression.operator, right, expression.line)
        return expression


def optimize(program: Program) -> tuple[Program, list[str]]:
    return Optimizer().optimize(program)