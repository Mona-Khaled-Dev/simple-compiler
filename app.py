from pathlib import Path
from flask import Flask, jsonify, request, send_from_directory
from compiler_bridge import compile_source

BASE_DIR = Path(__file__).resolve().parent
UI_DIR = BASE_DIR / "ui"

app = Flask(__name__, static_folder=str(UI_DIR), static_url_path="/static")

@app.get("/")
def home():
    return send_from_directory(UI_DIR, "index.html")

@app.post("/compile")
def compile_program():
    data = request.get_json(silent=True) or {}
    source = data.get("source", "")
    parser = data.get("parser", "parse_tree")

    if not isinstance(source, str):
        return jsonify({"error": "Source code must be text."}), 400

    try:
        result = compile_source(source, parser)
        return jsonify(result)
    except Exception as exc:
        # During development, the message helps identify integration problems.
        return jsonify({
            "status": "internal_error",
            "error": str(exc)
        }), 500

if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
