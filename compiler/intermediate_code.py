from compiler.ast_nodes import (
    Assignment, BinaryExpr, Block, IfStmt, LiteralExpr, PrintStmt, Program,
    UnaryExpr, VarDecl, VariableExpr, WhileStmt,
)


class IntermediateCodeGenerator:
    def __init__(self):
        self.instructions: list[str] = []
        self.temporary_number = 0
        self.label_number = 0
        self.scopes: list[dict[str, str]] = [{}]
        self.variable_number = 0

    def generate(self, program: Program) -> list[str]:
        for statement in program.statements:
            self._statement(statement)
        return self.instructions

    def _statement(self, statement) -> None:
        if isinstance(statement, VarDecl):
            name = self._declare(statement.name)
            if statement.initializer is None:
                self.instructions.append(f"declare {statement.type_name} {name}")
            else:
                self.instructions.append(f"{name} = {self._expression(statement.initializer)}")
        elif isinstance(statement, Assignment):
            self.instructions.append(
                f"{self._resolve(statement.name)} = {self._expression(statement.value)}"
            )
        elif isinstance(statement, PrintStmt):
            self.instructions.append(f"print {self._expression(statement.expression)}")
        elif isinstance(statement, Block):
            self._block(statement)
        elif isinstance(statement, IfStmt):
            condition = self._expression(statement.condition)
            else_label = self._new_label()
            end_label = self._new_label()
            self.instructions.append(f"ifFalse {condition} goto {else_label}")
            self._block(statement.then_block)
            self.instructions.append(f"goto {end_label}")
            self.instructions.append(f"{else_label}:")
            if statement.else_block is not None:
                self._block(statement.else_block)
            self.instructions.append(f"{end_label}:")
        elif isinstance(statement, WhileStmt):
            start_label = self._new_label()
            end_label = self._new_label()
            self.instructions.append(f"{start_label}:")
            condition = self._expression(statement.condition)
            self.instructions.append(f"ifFalse {condition} goto {end_label}")
            self._block(statement.body)
            self.instructions.append(f"goto {start_label}")
            self.instructions.append(f"{end_label}:")

    def _block(self, block: Block) -> None:
        self.scopes.append({})
        try:
            for statement in block.statements:
                self._statement(statement)
        finally:
            self.scopes.pop()

    def _expression(self, expression) -> str:
        if isinstance(expression, LiteralExpr):
            return repr(expression.value)
        if isinstance(expression, VariableExpr):
            return self._resolve(expression.name)
        if isinstance(expression, UnaryExpr):
            operand = self._expression(expression.operand)
            return self._temporary(f"{expression.operator}{operand}")
        if isinstance(expression, BinaryExpr):
            left = self._expression(expression.left)
            right = self._expression(expression.right)
            return self._temporary(f"{left} {expression.operator} {right}")
        raise TypeError(f"Unsupported expression node: {type(expression).__name__}")

    def _temporary(self, expression: str) -> str:
        self.temporary_number += 1
        name = f"t{self.temporary_number}"
        self.instructions.append(f"{name} = {expression}")
        return name

    def _new_label(self) -> str:
        self.label_number += 1
        return f"L{self.label_number}"

    def _declare(self, name: str) -> str:
        self.variable_number += 1
        alias = f"{name}${self.variable_number}"
        self.scopes[-1][name] = alias
        return alias

    def _resolve(self, name: str) -> str:
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        raise ValueError(f"Missing semantic binding for '{name}'")


def generate_intermediate_code(program: Program) -> list[str]:
    return IntermediateCodeGenerator().generate(program)