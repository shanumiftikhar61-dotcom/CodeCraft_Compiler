from compiler.ast_nodes import (
    Assignment, BinaryExpr, Block, IfStmt, LiteralExpr, PrintStmt, Program,
    UnaryExpr, VarDecl, VariableExpr, WhileStmt,
)


class PythonCodeGenerator:
    def __init__(self):
        self.lines: list[str] = []
        self.indent = 0
        self.scopes: list[dict[str, str]] = [{}]
        self.variable_types: dict[str, str] = {}
        self.variable_number = 0

    def generate(self, program: Program) -> str:
        for statement in program.statements:
            self._statement(statement)
        return "\n".join(self.lines) + ("\n" if self.lines else "")

    def _statement(self, statement) -> None:
        if isinstance(statement, VarDecl):
            name = self._declare(statement.name)
            self.variable_types[name] = statement.type_name
            value = self._expression(statement.initializer) if statement.initializer else "None"
            self._emit(f"{name} = {value}")
        elif isinstance(statement, Assignment):
            self._emit(f"{self._resolve(statement.name)} = {self._expression(statement.value)}")
        elif isinstance(statement, PrintStmt):
            self._emit(f"print({self._expression(statement.expression)})")
        elif isinstance(statement, Block):
            self._block(statement)
        elif isinstance(statement, IfStmt):
            self._emit(f"if {self._expression(statement.condition)}:")
            self._block(statement.then_block)
            if statement.else_block is not None:
                self._emit("else:")
                self._block(statement.else_block)
        elif isinstance(statement, WhileStmt):
            self._emit(f"while {self._expression(statement.condition)}:")
            self._block(statement.body)

    def _block(self, block: Block) -> None:
        self.scopes.append({})
        start = len(self.lines)
        self.indent += 1
        try:
            for statement in block.statements:
                self._statement(statement)
        finally:
            self.indent -= 1
            self.scopes.pop()
        if len(self.lines) == start:
            self._emit("pass")

    def _expression(self, expression) -> str:
        if isinstance(expression, LiteralExpr):
            return repr(expression.value)
        if isinstance(expression, VariableExpr):
            return self._resolve(expression.name)
        if isinstance(expression, UnaryExpr):
            return f"({expression.operator}{self._expression(expression.operand)})"
        if isinstance(expression, BinaryExpr):
            operator = expression.operator
            if operator == "/" and self._expression_type(expression.left) == "int" \
                    and self._expression_type(expression.right) == "int":
                operator = "//"
            return (
                f"({self._expression(expression.left)} {operator} "
                f"{self._expression(expression.right)})"
            )
        raise TypeError(f"Unsupported expression node: {type(expression).__name__}")

    def _expression_type(self, expression) -> str:
        if isinstance(expression, LiteralExpr):
            return expression.value_type
        if isinstance(expression, UnaryExpr):
            return self._expression_type(expression.operand)
        if isinstance(expression, BinaryExpr):
            left = self._expression_type(expression.left)
            right = self._expression_type(expression.right)
            if expression.operator in {"+", "-", "*", "%"}:
                if expression.operator == "+" and left == right == "string":
                    return "string"
                if "float" in {left, right}:
                    return "float"
                return "int"
            if expression.operator == "/":
                return "int" if left == right == "int" else "float"
            return "bool"
        if isinstance(expression, VariableExpr):
            for scope in reversed(self.scopes):
                if expression.name in scope:
                    python_name = scope[expression.name]
                    return self.variable_types.get(python_name, "float")
            return "float"
        return "float"

    def _declare(self, name: str) -> str:
        self.variable_number += 1
        python_name = f"_cc_{name}_{self.variable_number}"
        self.scopes[-1][name] = python_name
        return python_name

    def _resolve(self, name: str) -> str:
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        raise ValueError(f"Missing semantic binding for '{name}'")

    def _emit(self, line: str) -> None:
        self.lines.append("    " * self.indent + line)


def generate_python(program: Program) -> str:
    return PythonCodeGenerator().generate(program)