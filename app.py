from flask import Flask, jsonify, render_template, request

from compiler import compile_source


MAX_SOURCE_LENGTH = 20_000

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/api/compile")
def compile_program():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict) or not isinstance(payload.get("source"), str):
        return jsonify({"error": "Request body must contain source text."}), 400
    source = payload["source"]
    if len(source) > MAX_SOURCE_LENGTH:
        return jsonify({"error": f"Source must be at most {MAX_SOURCE_LENGTH} characters."}), 413
    return jsonify(compile_source(source))


@app.errorhandler(413)
def request_too_large(_error):
    return jsonify({"error": "Request body is too large."}), 413


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)