from flask import Flask, render_template, request, jsonify
import checker.dispatcher as dispatcher

app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/check", methods=["POST"])
def check_citations():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "请求体必须为 JSON"}), 400

    text = data.get("text", "").strip()
    fmt = data.get("format", "auto")

    if not text:
        return jsonify({"error": "请输入引用文本"}), 400
    if len(text) > 50000:
        return jsonify({"error": "文本过长，请限制在 50000 字符以内"}), 400
    if fmt not in ("auto", "Vancouver", "APA7", "IEEE", "Nature"):
        return jsonify({"error": f"不支持的格式参数：{fmt}"}), 400

    result = dispatcher.check(text, fmt)
    return jsonify(result)


if __name__ == "__main__":
    print("SCI 引用格式检查工具已启动 → http://localhost:5000")
    app.run(debug=True, port=5000)
