from compiler.ast_nodes import (
    Assignment, BinaryExpr, Block, IfStmt, LiteralExpr, PrintStmt, Program,
    UnaryExpr, VarDecl, VariableExpr, WhileStmt,
)
from compiler.errors import CompilerError
from compiler.tokens import Token


class Parser:
    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.position = 0

    def parse(self) -> Program:
        statements = []
        while not self._check("EOF"):
            statements.append(self._statement())
        return Program(statements)

    def _statement(self):
        if self._match("TYPE_INT", "TYPE_FLOAT", "TYPE_STRING"):
            return self._declaration(self._previous())
        if self._match("PRINT"):
            return self._print(self._previous())
        if self._match("IF"):
            return self._if(self._previous())
        if self._match("WHILE"):
            return self._while(self._previous())
        if self._match("IDENTIFIER"):
            name = self._previous()
            self._consume("ASSIGN", "Expected '=' after variable name")
            value = self._expression()
            self._consume("SEMICOLON", "Expected ';' after assignment")
            return Assignment(str(name.value), value, name.line)
        if self._check("EOF"):
            self._error(self._peek(), "Expected a statement")
        self._error(self._peek(), "Expected a declaration, assignment, print, if, or while statement")

    def _declaration(self, type_token: Token) -> VarDecl:
        name = self._consume("IDENTIFIER", "Expected variable name after type")
        initializer = self._expression() if self._match("ASSIGN") else None
        self._consume("SEMICOLON", "Expected ';' after declaration")
        type_names = {"TYPE_INT": "int", "TYPE_FLOAT": "float", "TYPE_STRING": "string"}
        return VarDecl(type_names[type_token.kind], str(name.value), initializer, type_token.line)

    def _print(self, token: Token) -> PrintStmt:
        self._consume("LPAREN", "Expected '(' after print")
        expression = self._expression()
        self._consume("RPAREN", "Expected ')' after print expression")
        self._consume("SEMICOLON", "Expected ';' after print statement")
        return PrintStmt(expression, token.line)

    def _if(self, token: Token) -> IfStmt:
        self._consume("LPAREN", "Expected '(' after if")
        condition = self._expression()
        self._consume("RPAREN", "Expected ')' after if condition")
        then_block = self._block()
        else_block = self._block() if self._match("ELSE") else None
        return IfStmt(condition, then_block, else_block, token.line)

    def _while(self, token: Token) -> WhileStmt:
        self._consume("LPAREN", "Expected '(' after while")
        condition = self._expression()
        self._consume("RPAREN", "Expected ')' after while condition")
        return WhileStmt(condition, self._block(), token.line)

    def _block(self) -> Block:
        opening = self._consume("LBRACE", "Expected '{' to begin block")
        statements = []
        while not self._check("RBRACE") and not self._check("EOF"):
            statements.append(self._statement())
        self._consume("RBRACE", "Expected '}' after block")
        return Block(statements, opening.line)

    def _expression(self):
        return self._comparison()

    def _comparison(self):
        expression = self._term()
        while self._match("EQ", "NE", "LT", "LE", "GT", "GE"):
            operator = self._previous()
            expression = BinaryExpr(expression, str(operator.value), self._term(), operator.line)
        return expression

    def _term(self):
        expression = self._factor()
        while self._match("PLUS", "MINUS"):
            operator = self._previous()
            expression = BinaryExpr(expression, str(operator.value), self._factor(), operator.line)
        return expression

    def _factor(self):
        expression = self._unary()
        while self._match("STAR", "SLASH", "PERCENT"):
            operator = self._previous()
            expression = BinaryExpr(expression, str(operator.value), self._unary(), operator.line)
        return expression

    def _unary(self):
        if self._match("MINUS"):
            operator = self._previous()
            return UnaryExpr(str(operator.value), self._unary(), operator.line)
        return self._primary()

    def _primary(self):
        if self._match("INT_LITERAL"):
            token = self._previous()
            return LiteralExpr(token.value, "int", token.line)
        if self._match("FLOAT_LITERAL"):
            token = self._previous()
            return LiteralExpr(token.value, "float", token.line)
        if self._match("STRING_LITERAL"):
            token = self._previous()
            return LiteralExpr(token.value, "string", token.line)
        if self._match("IDENTIFIER"):
            token = self._previous()
            return VariableExpr(str(token.value), token.line)
        if self._match("LPAREN"):
            expression = self._expression()
            self._consume("RPAREN", "Expected ')' after expression")
            return expression
        self._error(self._peek(), "Expected a number, string, variable, or parenthesized expression")

    def _match(self, *kinds: str) -> bool:
        if self._check(*kinds):
            self.position += 1
            return True
        return False

    def _consume(self, kind: str, message: str) -> Token:
        if self._check(kind):
            token = self._peek()
            self.position += 1
            return token
        self._error(self._peek(), message)

    def _check(self, *kinds: str) -> bool:
        return self._peek().kind in kinds

    def _peek(self) -> Token:
        return self.tokens[self.position]

    def _previous(self) -> Token:
        return self.tokens[self.position - 1]

    @staticmethod
    def _error(token: Token, message: str):
        raise CompilerError(message, token.line, token.column, "Syntax")


def parse(tokens: list[Token]) -> Program:
    return Parser(tokens).parse()