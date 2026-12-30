# CodeCraft – Mini Programming Language Compiler

CodeCraft is a small, original compiler-construction project for demonstrating how a program moves through a compiler. It includes a Flask website and a custom compiler written in Python. Compiler phases are implemented in separate beginner-readable modules; no parser-generator or compiler framework is used.

## Requirements

- Python 3.14.11 (the project has also been kept compatible with modern Python 3 releases)
- Flask 3.1.3
- A modern web browser

## Install and run

From this project directory in PowerShell:

```powershell
py -3.14 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000). To run the tests:

```powershell
python -m unittest discover -s tests -v
```

If PowerShell does not have the Python launcher, create the environment with `python -m venv venv` using Python 3.14.11.

## Deploy to Render

The root `render.yaml` defines a free Render web service using Python 3.14.11 and Gunicorn. To deploy:

1. Push this repository to GitHub.
2. In Render, choose **New → Blueprint**, connect the GitHub repository, and select this repository.
3. Review the `codecraft-compiler` web service and apply the Blueprint.

Render builds with `pip install -r requirements.txt` and starts the WSGI application with Gunicorn. The Flask development server in `app.py` is only for local use; Render imports `app:app` and binds Gunicorn to the platform-provided port.

## Try the language

Choose **Counter loop** in the sample selector, then press **Compile program**. The execution output should be:

```text
Sum from 1 to 5:
15
```

The compiler supports:

- `int`, `float`, and `string` declarations, optional initializers, and assignment
- Integer and decimal literals, escaped string literals, unary minus, and `+ - * / %`
- `==`, `!=`, `<`, `<=`, `>`, and `>=` comparisons
- `print(expression);`, `if (...) { ... } else { ... }`, and `while (...) { ... }`
- `//` line comments and braces to create block scopes

Statements end with a semicolon. Conditions must be comparisons. Variables declared in a block are local to it; variables can be shadowed in nested blocks. An uninitialized variable cannot be read. An `int` value can be assigned to a `float`; a `float` cannot be narrowed to `int`.

Example:

```text
int count = 1;
int total = 0;
while (count <= 5) {
    total = total + count;
    count = count + 1;
}
print(total);
```

## Compiler phases

1. `compiler/lexer.py` converts source characters into line- and column-aware tokens.
2. `compiler/parser.py` applies the language grammar and builds nodes defined in `compiler/ast_nodes.py`.
3. `compiler/semantic.py` checks declarations, initialization, types, and block scopes.
4. `compiler/symbol_table.py` stores declared names, types, scope, and initialization state.
5. `compiler/intermediate_code.py` emits three-address instructions with temporaries and labels.
6. `compiler/optimizer.py` folds safe constant expressions and removes constant-false loops or unreachable `if` branches.
7. `compiler/code_generator.py` translates the optimized AST into readable Python.
8. `compiler/runtime.py` interprets the validated AST with operation, output, and numeric-size limits.

The website shows tokens, AST, semantic results, symbols, intermediate and optimized code, generated Python, and program output. The generated Python is for inspection and is **not** passed to Python `exec`; execution uses a small allow-listed interpreter over the compiler's own AST. Source is limited to 20,000 characters, execution to 10,000 steps, output to 10,000 characters, and integer/numeric results to a bounded size. These limits reduce risk; they are not a general-purpose OS sandbox.

For design details, grammar, phase responsibilities, and known limitations, see [documentation/project_report.md](documentation/project_report.md).