from dataclasses import dataclass, fields, is_dataclass
from typing import Any


class Node:
    line: int

    def to_dict(self) -> dict:
        result = {"node": type(self).__name__}
        for field in fields(self):
            result[field.name] = _serialize(getattr(self, field.name))
        return result


@dataclass
class Program(Node):
    statements: list[Node]
    line: int = 1


@dataclass
class Block(Node):
    statements: list[Node]
    line: int


@dataclass
class VarDecl(Node):
    type_name: str
    name: str
    initializer: Node | None
    line: int


@dataclass
class Assignment(Node):
    name: str
    value: Node
    line: int


@dataclass
class PrintStmt(Node):
    expression: Node
    line: int


@dataclass
class IfStmt(Node):
    condition: Node
    then_block: Block
    else_block: Block | None
    line: int


@dataclass
class WhileStmt(Node):
    condition: Node
    body: Block
    line: int


@dataclass
class BinaryExpr(Node):
    left: Node
    operator: str
    right: Node
    line: int


@dataclass
class UnaryExpr(Node):
    operator: str
    operand: Node
    line: int


@dataclass
class LiteralExpr(Node):
    value: int | float | str
    value_type: str
    line: int


@dataclass
class VariableExpr(Node):
    name: str
    line: int


def _serialize(value: Any) -> Any:
    if isinstance(value, Node):
        return value.to_dict()
    if isinstance(value, list):
        return [_serialize(item) for item in value]
    if is_dataclass(value):
        return {field.name: _serialize(getattr(value, field.name)) for field in fields(value)}
    return value