from dataclasses import dataclass


@dataclass(frozen=True)
class Token:
    kind: str
    value: object
    line: int
    column: int

    def to_dict(self) -> dict:
        return {
            "type": self.kind,
            "value": self.value,
            "line": self.line,
            "column": self.column,
        }