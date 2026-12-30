from compiler.ast_nodes import (
    Assignment, BinaryExpr, Block, IfStmt, LiteralExpr, PrintStmt, Program,
    UnaryExpr, VarDecl, VariableExpr, WhileStmt,
)
from compiler.errors import CompilerError


MAX_EXECUTION_STEPS = 10_000
MAX_OUTPUT_CHARACTERS = 10_000


class SafeInterpreter:
    def __init__(self):
        self.scopes: list[dict[str, dict]] = [{}]
        self.output: list[str] = []
        self.steps = 0
        self.output_characters = 0
        self.final_values: dict[str, object] = {}

    def run(self, program: Program) -> dict:
        for statement in program.statements:
            self._statement(statement)
        return {
            "output": self.output,
            "symbols": self.final_values,
            "steps": self.steps,
        }

    def _tick(self, line: int) -> None:
        self.steps += 1
        if self.steps > MAX_EXECUTION_STEPS:
            raise CompilerError(
                f"Execution stopped after {MAX_EXECUTION_STEPS} steps.",
                line, 1, "Execution",
            )

    def _statement(self, statement) -> None:
        self._tick(statement.line)
        if isinstance(statement, VarDecl):
            value = None
            initialized = statement.initializer is not None
            if initialized:
                value = self._expression(statement.initializer)
                if statement.type_name == "float":
                    value = float(value)
            self.scopes[-1][statement.name] = {
                "type": statement.type_name,
                "value": value,
                "initialized": initialized,
                "line": statement.line,
            }
            self.final_values[f"{statement.line}:{statement.name}"] = value
        elif isinstance(statement, Assignment):
            symbol = self._resolve(statement.name, statement.line)
            value = self._expression(statement.value)
            if symbol["type"] == "float":
                value = float(value)
            symbol["value"] = value
            symbol["initialized"] = True
            self.final_values[f"{symbol['line']}:{statement.name}"] = value
        elif isinstance(statement, PrintStmt):
            text = str(self._expression(statement.expression))
            self.output_characters += len(text)
            if self.output_characters > MAX_OUTPUT_CHARACTERS:
                raise CompilerError(
                    f"Output exceeded {MAX_OUTPUT_CHARACTERS} characters.",
                    statement.line, 1, "Execution",
                )
            self.output.append(text)
        elif isinstance(statement, Block):
            self._block(statement)
        elif isinstance(statement, IfStmt):
            if self._expression(statement.condition):
                self._block(statement.then_block)
            elif statement.else_block is not None:
                self._block(statement.else_block)
        elif isinstance(statement, WhileStmt):
            while self._expression(statement.condition):
                self._block(statement.body)
                self._tick(statement.line)

    def _block(self, block: Block) -> None:
        self.scopes.append({})
        try:
            for statement in block.statements:
                self._statement(statement)
        finally:
            self.scopes.pop()

    def _expression(self, expression):
        self._tick(expression.line)
        if isinstance(expression, LiteralExpr):
            return expression.value
        if isinstance(expression, VariableExpr):
            symbol = self._resolve(expression.name, expression.line)
            if not symbol["initialized"]:
                raise CompilerError(
                    f"Variable '{expression.name}' is not initialized.",
                    expression.line, 1, "Execution",
                )
            return symbol["value"]
        if isinstance(expression, UnaryExpr):
            return -self._expression(expression.operand)
        if isinstance(expression, BinaryExpr):
            left = self._expression(expression.left)
            right = self._expression(expression.right)
            operations = {
                "+": lambda: left + right,
                "-": lambda: left - right,
                "*": lambda: left * right,
                "/": lambda: left // right if isinstance(left, int) and isinstance(right, int)
                else left / right,
                "%": lambda: left % right,
                "==": lambda: left == right,
                "!=": lambda: left != right,
                "<": lambda: left < right,
                "<=": lambda: left <= right,
                ">": lambda: left > right,
                ">=": lambda: left >= right,
            }
            try:
                value = operations[expression.operator]()
            except ZeroDivisionError:
                raise CompilerError("Division by zero.", expression.line, 1, "Execution") from None
            if ((isinstance(value, int) and value.bit_length() > 4096)
                    or (isinstance(value, float) and not math.isfinite(value))):
                raise CompilerError("Numeric result is outside the supported range.",
                                    expression.line, 1, "Execution")
            return value
        raise TypeError(f"Unsupported expression node: {type(expression).__name__}")

    def _resolve(self, name: str, line: int) -> dict:
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        raise CompilerError(f"Undefined variable '{name}'.", line, 1, "Execution")


def execute(program: Program) -> dict:
    return SafeInterpreter().run(program)
import math

