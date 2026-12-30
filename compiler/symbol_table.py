from dataclasses import dataclass
from typing import Any


@dataclass
class Symbol:
    name: str
    type_name: str
    scope: str
    line: int
    initialized: bool = False

    def to_dict(self, value: Any = None) -> dict:
        return {
            "name": self.name,
            "type": self.type_name,
            "scope": self.scope,
            "line": self.line,
            "initialized": self.initialized,
            "value": value,
        }


class SymbolTable:
    def __init__(self):
        self.scopes: list[dict[str, Symbol]] = [{}]
        self.scope_names = ["global"]
        self.declarations: list[Symbol] = []
        self._block_number = 0

    def push_scope(self, name: str | None = None) -> None:
        self._block_number += 1
        self.scopes.append({})
        self.scope_names.append(name or f"block {self._block_number}")

    def pop_scope(self) -> None:
        if len(self.scopes) == 1:
            raise RuntimeError("Cannot remove the global symbol scope")
        self.scopes.pop()
        self.scope_names.pop()

    def declare(self, name: str, type_name: str, line: int) -> Symbol | None:
        current = self.scopes[-1]
        if name in current:
            return None
        symbol = Symbol(name, type_name, self.scope_names[-1], line)
        current[name] = symbol
        self.declarations.append(symbol)
        return symbol

    def resolve(self, name: str) -> Symbol | None:
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return None

    def snapshot(self) -> list[tuple[Symbol, bool]]:
        return [(symbol, symbol.initialized)
                for scope in self.scopes for symbol in scope.values()]

    @staticmethod
    def restore(snapshot: list[tuple[Symbol, bool]]) -> None:
        for symbol, initialized in snapshot:
            symbol.initialized = initialized

    def to_list(self, values: dict[str, Any] | None = None) -> list[dict]:
        values = values or {}
        return [
            symbol.to_dict(values.get(f"{symbol.line}:{symbol.name}"))
            for symbol in self.declarations
        ]