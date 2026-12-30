from compiler.code_generator import generate_python
from compiler.errors import CompilerError
from compiler.intermediate_code import generate_intermediate_code
from compiler.lexer import tokenize
from compiler.optimizer import optimize
from compiler.parser import parse
from compiler.runtime import execute
from compiler.semantic import analyze


def compile_source(source: str) -> dict:
    result = {
        "success": False,
        "tokens": [],
        "ast": None,
        "semantic": None,
        "symbols": [],
        "intermediate_code": [],
        "optimized_code": [],
        "optimizations": [],
        "generated_code": "",
        "execution": {"success": False, "output": [], "symbols": {}, "steps": 0},
        "errors": [],
    }

    try:
        tokens = tokenize(source)
        result["tokens"] = [token.to_dict() for token in tokens]
        program = parse(tokens)
        result["ast"] = program.to_dict()
        semantic, symbol_table = analyze(program)
        result["semantic"] = semantic
        result["symbols"] = symbol_table.to_list()

        intermediate = generate_intermediate_code(program)
        result["intermediate_code"] = intermediate
        optimized_program, optimizations = optimize(program)
        result["optimizations"] = optimizations
        result["optimized_code"] = generate_intermediate_code(optimized_program)
        result["generated_code"] = generate_python(optimized_program)
        result["success"] = True

        try:
            execution = execute(optimized_program)
            result["execution"] = {"success": True, **execution}
            result["symbols"] = symbol_table.to_list(execution["symbols"])
        except CompilerError as error:
            result["execution"] = {
                "success": False,
                "output": [],
                "symbols": {},
                "steps": 0,
                "error": error.to_dict(),
            }
        return result
    except CompilerError as error:
        result["errors"].append(error.to_dict())
        if result["semantic"] is None and error.phase == "Semantic":
            result["semantic"] = {"success": False, "message": error.message}
        return result