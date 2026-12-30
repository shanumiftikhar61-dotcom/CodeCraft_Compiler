import math

from compiler.errors import CompilerError
from compiler.tokens import Token


KEYWORDS = {
    "int": "TYPE_INT",
    "float": "TYPE_FLOAT",
    "string": "TYPE_STRING",
    "print": "PRINT",
    "if": "IF",
    "else": "ELSE",
    "while": "WHILE",
}


class Lexer:
    def __init__(self, source: str):
        self.source = source
        self.position = 0
        self.line = 1
        self.column = 1
        self.tokens: list[Token] = []

    def tokenize(self) -> list[Token]:
        while not self._at_end():
            char = self._peek()
            if char in " \t\r":
                self._advance()
            elif char == "\n":
                self._advance()
            elif char == "/" and self._peek_next() == "/":
                self._skip_comment()
            elif char.isascii() and char.isdigit():
                self._number()
            elif char == '"':
                self._string()
            elif char.isascii() and (char.isalpha() or char == "_"):
                self._identifier()
            else:
                self._symbol()
        self.tokens.append(Token("EOF", "", self.line, self.column))
        return self.tokens

    def _at_end(self) -> bool:
        return self.position >= len(self.source)

    def _peek(self) -> str:
        if self._at_end():
            return "\0"
        return self.source[self.position]

    def _peek_next(self) -> str:
        if self.position + 1 >= len(self.source):
            return "\0"
        return self.source[self.position + 1]

    def _advance(self) -> str:
        char = self.source[self.position]
        self.position += 1
        if char == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        return char

    def _add(self, kind: str, value: object, line: int, column: int) -> None:
        self.tokens.append(Token(kind, value, line, column))

    def _skip_comment(self) -> None:
        while not self._at_end() and self._peek() != "\n":
            self._advance()

    def _number(self) -> None:
        line, column = self.line, self.column
        digits = []
        while not self._at_end() and self._peek().isascii() and self._peek().isdigit():
            digits.append(self._advance())
        is_float = False
        if (not self._at_end() and self._peek() == "."
                and self._peek_next().isascii() and self._peek_next().isdigit()):
            is_float = True
            digits.append(self._advance())
            while not self._at_end() and self._peek().isascii() and self._peek().isdigit():
                digits.append(self._advance())
        text = "".join(digits)
        try:
            value = float(text) if is_float else int(text)
        except ValueError:
            raise CompilerError("Numeric literal is too large", line, column, "Lexical") from None
        if ((isinstance(value, int) and value.bit_length() > 4096)
                or (isinstance(value, float) and not math.isfinite(value))):
            raise CompilerError("Numeric literal is outside the supported range", line, column, "Lexical")
        self._add("FLOAT_LITERAL" if is_float else "INT_LITERAL", value, line, column)

    def _string(self) -> None:
        line, column = self.line, self.column
        self._advance()
        characters = []
        escapes = {"n": "\n", "t": "\t", '"': '"', "\\": "\\"}
        while not self._at_end() and self._peek() != '"':
            char = self._advance()
            if char == "\n":
                raise CompilerError("String literal cannot span multiple lines", line, column, "Lexical")
            if char == "\\":
                if self._at_end() or self._peek() not in escapes:
                    raise CompilerError("Unsupported or incomplete string escape", self.line, self.column, "Lexical")
                characters.append(escapes[self._advance()])
            else:
                characters.append(char)
        if self._at_end():
            raise CompilerError("Unterminated string literal", line, column, "Lexical")
        self._advance()
        self._add("STRING_LITERAL", "".join(characters), line, column)

    def _identifier(self) -> None:
        line, column = self.line, self.column
        characters = []
        while not self._at_end():
            char = self._peek()
            if not (char.isascii() and (char.isalnum() or char == "_")):
                break
            characters.append(self._advance())
        value = "".join(characters)
        self._add(KEYWORDS.get(value, "IDENTIFIER"), value, line, column)

    def _symbol(self) -> None:
        line, column = self.line, self.column
        char = self._advance()
        pairs = {"==": "EQ", "!=": "NE", "<=": "LE", ">=": "GE"}
        single = {
            "+": "PLUS", "-": "MINUS", "*": "STAR", "/": "SLASH", "%": "PERCENT",
            "=": "ASSIGN", "<": "LT", ">": "GT", "(": "LPAREN", ")": "RPAREN",
            "{": "LBRACE", "}": "RBRACE", ";": "SEMICOLON",
        }
        pair = char + self._peek()
        if pair in pairs:
            self._advance()
            self._add(pairs[pair], pair, line, column)
        elif char in single:
            self._add(single[char], char, line, column)
        else:
            raise CompilerError(f"Unexpected character {char!r}", line, column, "Lexical")


def tokenize(source: str) -> list[Token]:
    return Lexer(source).tokenize()