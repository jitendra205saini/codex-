import os
import tempfile
from pathlib import Path

from flask import Flask, abort, render_template, request, send_file
from werkzeug.utils import secure_filename
from pdf2docx import Converter

ALLOWED_EXTENSIONS = {"pdf"}
MAX_CONTENT_LENGTH = 25 * 1024 * 1024

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route("/", methods=["GET"])
def index():
    return render_template("index.html", max_size_mb=MAX_CONTENT_LENGTH // (1024 * 1024))


@app.route("/convert", methods=["POST"])
def convert():
    if "file" not in request.files:
        abort(400, "No file part in request.")

    uploaded = request.files["file"]
    if uploaded.filename == "":
        abort(400, "No file selected.")

    if not allowed_file(uploaded.filename):
        abort(400, "Only PDF files are supported.")

    filename = secure_filename(uploaded.filename)
    base_name = Path(filename).stem

    with tempfile.TemporaryDirectory() as temp_dir:
        input_path = Path(temp_dir) / filename
        output_path = Path(temp_dir) / f"{base_name}.docx"
        uploaded.save(input_path)

        converter = Converter(str(input_path))
        try:
            converter.convert(str(output_path), start=0, end=None)
        finally:
            converter.close()

        if not output_path.exists():
            abort(500, "Conversion failed. Please try another file.")

        return send_file(
            output_path,
            as_attachment=True,
            download_name=f"{base_name}.docx",
            mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )


@app.errorhandler(413)
def request_entity_too_large(error):
    return render_template("error.html", message="File is too large."), 413


@app.errorhandler(400)
def bad_request(error):
    return render_template("error.html", message=str(error)), 400


@app.errorhandler(500)
def server_error(error):
    return render_template("error.html", message="Server error during conversion."), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
