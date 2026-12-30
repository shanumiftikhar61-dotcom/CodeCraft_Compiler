# CodeCraft – Mini Programming Language Compiler

## Project overview

CodeCraft is a teaching compiler for a deliberately small, statically typed language. It demonstrates the main compiler phases in separate Python modules and provides a Flask page for compiling example programs and inspecting each phase. It uses no compiler-generation framework or AI service.

## Language and grammar

The language uses `int`, `float`, and `string` values. Identifiers start with an ASCII letter or underscore. Numeric literals are decimal integers or decimal fractions; strings use double quotes and support `\\n`, `\\t`, `\\"`, and `\\\\`. `//` starts a comment through the end of the line. Blocks introduce lexical scopes.

An informal grammar (repetition is written with `*`) is:

```text
program       := statement*
statement     := declaration | assignment | print | if-statement | while-statement
declaration   := ("int" | "float" | "string") identifier ("=" expression)? ";"
assignment    := identifier "=" expression ";"
print         := "print" "(" expression ")" ";"
if-statement  := "if" "(" expression ")" block ("else" block)?
while-statement := "while" "(" expression ")" block
block         := "{" statement* "}"
expression    := comparison
comparison    := additive (("==" | "!=" | "<" | "<=" | ">" | ">=") additive)*
additive      := multiplicative (("+" | "-") multiplicative)*
multiplicative := unary (("*" | "/" | "%") unary)*
unary         := "-" unary | primary
primary       := integer | float | string | identifier | "(" expression ")"
```

Precedence, from tightest to loosest, is unary minus, multiplication/division/remainder, addition/subtraction, and comparisons. There are no boolean variables, logical operators, functions, arrays, or input statements. Conditions must be comparisons. Equality accepts values of compatible types; ordered comparisons are numeric. Addition also joins two strings. Integer-to-float assignment is permitted, while float-to-int conversion is rejected.

## Architecture and phase walkthrough

### 1. Lexical analysis

`compiler/lexer.py` scans the source one character at a time and creates immutable `Token` records (`compiler/tokens.py`). Each token retains its kind, decoded value, line, and column. The scanner recognizes keywords, identifiers, literals, paired comparison operators, punctuation, and line comments. It reports unsupported characters, malformed escapes, and out-of-range literals as lexical errors.

### 2. Syntax analysis and AST

`compiler/parser.py` is a recursive-descent parser with a method for each precedence level. It consumes the token list and produces the typed nodes in `compiler/ast_nodes.py`. Those nodes serialize to JSON for the website's AST tab. Syntax errors identify the unexpected token's line and column.

### 3. Semantic analysis

`compiler/semantic.py` walks the AST and checks that names exist before use, declarations are unique within their block, initializers and assignments have compatible types, and expressions use supported operand types. It detects reads before initialization. For an `if/else`, an outer variable is definitely initialized afterward only when both branches initialize it; a loop body does not guarantee initialization because it might run zero times. Nested blocks may shadow names.

### 4. Symbol table

`compiler/symbol_table.py` manages a stack of lexical scopes. Each symbol records its name, declared type, scope, declaration line, and initialization state. The compiler response includes declared symbols and, after successful execution, their final values.

### 5. Intermediate representation

`compiler/intermediate_code.py` emits readable three-address code. Complex expressions are broken into temporary assignments; `if` and `while` constructs use labels and conditional jumps. Variables are given distinct display aliases so shadowed declarations remain distinguishable.

### 6. Optimization

`compiler/optimizer.py` recursively folds constant arithmetic, unary expressions, and comparisons when the operation is safe. It removes an `if` branch made unreachable by a constant condition and drops a loop whose condition is constant false. Division-by-zero and out-of-range operations are left unfurled so they are not silently hidden. The web page shows optimization notes and the resulting intermediate code.

### 7. Python target generation

`compiler/code_generator.py` emits readable Python for the optimized AST. Generated variable names are compiler-prefixed and uniquely numbered, avoiding Python keyword collisions and preserving source block shadowing. Empty blocks are emitted as `pass`.

### 8. Bounded execution

`compiler/runtime.py` evaluates the validated compiler AST itself. It supports only the implemented AST node types and operators, maintains its own lexical scopes, and does not call `exec`, `eval`, imports, or user-provided Python. Execution stops at the step or output budget, rejects numeric results outside its size limits, and reports runtime errors (such as division by zero) separately from compile errors. This is intentionally a small interpreter, not a general sandbox for arbitrary Python.

## Web application

`app.py` provides the page and a JSON `POST /api/compile` endpoint. The endpoint validates input type and size before calling the compiler. `templates/index.html`, `static/style.css`, and `static/script.js` provide a responsive editor, sample programs, line numbers, phase tabs, compiler diagnostics, symbol tables, and execution output. User/program output is rendered as text rather than HTML.

## Tests

The `tests` folder uses Python's built-in `unittest` runner. The cases cover precedence and folding, loops and branches, string escapes, block shadowing, symbols, type and declaration errors, undefined and uninitialized names, syntax and lexical diagnostics, runtime limits and errors, and Flask routes and input validation.

## Run and test

```powershell
py -3.14 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python app.py
```

Visit `http://127.0.0.1:5000` after starting the Flask app. The supported grammar is intentionally limited for clarity in a university demonstration; unsupported language constructs are diagnosed instead of being passed through to generated Python.
