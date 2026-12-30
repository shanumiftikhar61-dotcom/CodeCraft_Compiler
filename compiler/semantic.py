from compiler.ast_nodes import (
    Assignment, BinaryExpr, Block, IfStmt, LiteralExpr, PrintStmt, Program,
    UnaryExpr, VarDecl, VariableExpr, WhileStmt,
)
from compiler.errors import CompilerError
from compiler.symbol_table import SymbolTable


NUMERIC_TYPES = {"int", "float"}
VALID_TYPES = {"int", "float", "string"}


class SemanticAnalyzer:
    def __init__(self):
        self.symbols = SymbolTable()

    def analyze(self, program: Program) -> dict:
        for statement in program.statements:
            self._statement(statement)
        return {
            "success": True,
            "message": "Semantic analysis completed without errors.",
            "declarations": self.symbols.to_list(),
        }

    def _statement(self, statement) -> None:
        if isinstance(statement, VarDecl):
            if statement.type_name not in VALID_TYPES:
                self._error(statement, f"Unknown type '{statement.type_name}'")
            symbol = self.symbols.declare(statement.name, statement.type_name, statement.line)
            if symbol is None:
                self._error(statement, f"Duplicate declaration of '{statement.name}'")
            if statement.initializer is not None:
                actual_type = self._expression(statement.initializer)
                self._check_assignment_type(symbol.type_name, actual_type, statement)
                symbol.initialized = True
            return

        if isinstance(statement, Assignment):
            symbol = self.symbols.resolve(statement.name)
            if symbol is None:
                self._error(statement, f"Assignment to undefined variable '{statement.name}'")
            actual_type = self._expression(statement.value)
            self._check_assignment_type(symbol.type_name, actual_type, statement)
            symbol.initialized = True
            return

        if isinstance(statement, PrintStmt):
            self._expression(statement.expression)
            return

        if isinstance(statement, IfStmt):
            self._require_boolean(statement.condition, "if")
            baseline = self.symbols.snapshot()
            self._block(statement.then_block)
            then_state = self.symbols.snapshot()
            self.symbols.restore(baseline)
            if statement.else_block is not None:
                self._block(statement.else_block)
                else_state = self.symbols.snapshot()
            else:
                else_state = baseline
            else_by_symbol = {id(symbol): initialized for symbol, initialized in else_state}
            for symbol, initialized in then_state:
                if id(symbol) in else_by_symbol:
                    symbol.initialized = initialized and else_by_symbol[id(symbol)]
            return

        if isinstance(statement, WhileStmt):
            self._require_boolean(statement.condition, "while")
            baseline = self.symbols.snapshot()
            self._block(statement.body)
            self.symbols.restore(baseline)

    def _block(self, block: Block) -> None:
        self.symbols.push_scope()
        try:
            for statement in block.statements:
                self._statement(statement)
        finally:
            self.symbols.pop_scope()

    def _require_boolean(self, expression, construct: str) -> None:
        actual = self._expression(expression)
        if actual != "bool":
            self._error(expression, f"{construct} condition must be a comparison, not {actual}")

    def _expression(self, expression) -> str:
        if isinstance(expression, LiteralExpr):
            return expression.value_type
        if isinstance(expression, VariableExpr):
            symbol = self.symbols.resolve(expression.name)
            if symbol is None:
                self._error(expression, f"Undefined variable '{expression.name}'")
            if not symbol.initialized:
                self._error(expression, f"Variable '{expression.name}' may be uninitialized")
            return symbol.type_name
        if isinstance(expression, UnaryExpr):
            operand_type = self._expression(expression.operand)
            if operand_type not in NUMERIC_TYPES:
                self._error(expression, "Unary '-' requires a numeric value")
            return operand_type
        if isinstance(expression, BinaryExpr):
            left = self._expression(expression.left)
            right = self._expression(expression.right)
            operator = expression.operator
            if operator in {"+", "-", "*", "/", "%"}:
                if operator == "+" and left == right == "string":
                    return "string"
                if left not in NUMERIC_TYPES or right not in NUMERIC_TYPES:
                    self._error(expression, f"Operator '{operator}' requires compatible numeric operands")
                if operator == "/" and left == right == "int":
                    return "int"
                if operator == "/" or "float" in {left, right}:
                    return "float"
                return "int"
            if operator in {"==", "!="}:
                if left == right or (left in NUMERIC_TYPES and right in NUMERIC_TYPES):
                    return "bool"
                self._error(expression, "Equality comparison requires operands of compatible types")
            if left in NUMERIC_TYPES and right in NUMERIC_TYPES:
                return "bool"
            self._error(expression, f"Operator '{operator}' requires numeric operands")
        self._error(expression, "Unsupported expression")

    def _check_assignment_type(self, expected: str, actual: str, node) -> None:
        if expected == actual or (expected == "float" and actual == "int"):
            return
        self._error(node, f"Cannot use {actual} value where {expected} is required")

    @staticmethod
    def _error(node, message: str):
        raise CompilerError(message, node.line, 1, "Semantic")


def analyze(program: Program) -> tuple[dict, SymbolTable]:
    analyzer = SemanticAnalyzer()
    result = analyzer.analyze(program)
    return result, analyzer.symbols