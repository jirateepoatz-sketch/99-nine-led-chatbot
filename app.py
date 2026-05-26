import csv
import json
import os
from datetime import datetime
from functools import wraps
from html import escape
from io import StringIO
from pathlib import Path
from urllib.parse import quote

from flask import (
    Flask,
    Response,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.environ.get("DATA_DIR", BASE_DIR / "data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)

FAQ_FILE = DATA_DIR / "faq.json"
CHAT_LOG_FILE = DATA_DIR / "chat_log.txt"

SEED_FAQ_FILE = BASE_DIR / "faq.json"


app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key-before-production")

ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "change-me-now")


def ensure_data_files():
    """Create required data files on first run."""
    if not FAQ_FILE.exists():
        if SEED_FAQ_FILE.exists():
            FAQ_FILE.write_text(SEED_FAQ_FILE.read_text(encoding="utf-8"), encoding="utf-8")
        else:
            FAQ_FILE.write_text("[]", encoding="utf-8")

    if not CHAT_LOG_FILE.exists():
        CHAT_LOG_FILE.write_text("", encoding="utf-8")


def load_faq():
    ensure_data_files()

    try:
        with FAQ_FILE.open("r", encoding="utf-8") as file:
            data = json.load(file)
            if isinstance(data, list):
                return data
    except (FileNotFoundError, json.JSONDecodeError):
        pass

    return []


def save_faq_list(faq_items):
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    with FAQ_FILE.open("w", encoding="utf-8") as file:
        json.dump(faq_items, file, ensure_ascii=False, indent=2)


def save_chat_log(user_message, bot_reply):
    ensure_data_files()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with CHAT_LOG_FILE.open("a", encoding="utf-8") as file:
        file.write(f"{now} | ลูกค้า: {user_message} | Bot: {bot_reply}\n")


def read_log_lines():
    ensure_data_files()

    try:
        with CHAT_LOG_FILE.open("r", encoding="utf-8") as file:
            return file.readlines()
    except FileNotFoundError:
        return []


def parse_log_line(line):
    line = line.strip()
    log_time = ""
    customer_message = ""
    bot_reply = ""

    if " | ลูกค้า: " in line and " | Bot: " in line:
        log_time = line.split(" | ลูกค้า: ")[0]
        customer_message = line.split(" | ลูกค้า: ")[1].split(" | Bot: ")[0]
        bot_reply = line.split(" | Bot: ")[1]
    else:
        customer_message = line

    return {
        "datetime": log_time,
        "customer_message": customer_message,
        "bot_reply": bot_reply,
        "raw": line,
    }


def get_dashboard_stats():
    log_lines = read_log_lines()
    today = datetime.now().strftime("%Y-%m-%d")
    current_faq = load_faq()

    unknown_chats = sum(1 for line in log_lines if "บอทยังไม่เข้าใจคำถามนี้" in line)
    today_chats = sum(1 for line in log_lines if line.startswith(today))

    return {
        "total_chats": len(log_lines),
        "unknown_chats": unknown_chats,
        "today_chats": today_chats,
        "total_faqs": len(current_faq),
    }


def chatbot(message):
    message = (message or "").strip()

    if message == "":
        return "กรุณาพิมพ์คำถามก่อนนะคะ"

    normalized_message = message.lower()

    for faq in load_faq():
        for keyword in faq.get("keywords", []):
            if keyword.lower() in normalized_message:
                return faq.get("answer", "")

    return "ขออภัยค่ะ บอทยังไม่เข้าใจคำถามนี้ กรุณาพิมพ์ว่า ราคา / ผลิต / ส่ง / กันน้ำ / ไฟบ้าน / รับประกัน / แอดมิน ค่ะ"


def admin_required(view_func):
    @wraps(view_func)
    def wrapper(*args, **kwargs):
        if session.get("is_admin") is True:
            return view_func(*args, **kwargs)

        return redirect(url_for("login", next=request.path))

    return wrapper


@app.context_processor
def inject_globals():
    return {
        "brand_name": "99 Nine LED Lightbox",
        "admin_logged_in": session.get("is_admin") is True,
    }


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    message = data.get("message", "")
    reply = chatbot(message)

    save_chat_log(message, reply)

    return jsonify({"reply": reply})


@app.route("/login", methods=["GET", "POST"])
def login():
    next_url = request.args.get("next") or url_for("admin_dashboard")

    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")

        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session["is_admin"] = True
            flash("เข้าสู่ระบบหลังบ้านเรียบร้อยแล้ว", "success")
            return redirect(next_url)

        flash("Username หรือ Password ไม่ถูกต้อง", "error")

    return render_template("login.html", next_url=next_url)


@app.route("/logout")
def logout():
    session.clear()
    flash("ออกจากระบบเรียบร้อยแล้ว", "success")
    return redirect(url_for("home"))


@app.route("/admin")
@admin_required
def admin_dashboard():
    stats = get_dashboard_stats()
    return render_template("admin.html", stats=stats)


@app.route("/logs")
@admin_required
def view_logs():
    log_lines = read_log_lines()
    logs = [parse_log_line(line) for line in reversed(log_lines)]
    return render_template("logs.html", logs=logs)


@app.route("/export-logs")
@admin_required
def export_logs():
    log_lines = read_log_lines()

    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["datetime", "customer_message", "bot_reply"])

    for line in log_lines:
        parsed = parse_log_line(line)
        writer.writerow([parsed["datetime"], parsed["customer_message"], parsed["bot_reply"]])

    csv_data = "\ufeff" + output.getvalue()
    output.close()

    return Response(
        csv_data,
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=chat_logs.csv"},
    )


@app.route("/unknown")
@admin_required
def unknown_logs():
    unknown_lines = []

    for line in read_log_lines():
        if "บอทยังไม่เข้าใจคำถามนี้" in line:
            parsed = parse_log_line(line)
            parsed["question_url"] = quote(parsed["customer_message"])
            unknown_lines.append(parsed)

    unknown_lines = list(reversed(unknown_lines))

    return render_template("unknown.html", unknown_lines=unknown_lines)


@app.route("/clear-unknown", methods=["POST"])
@admin_required
def clear_unknown_logs():
    kept_lines = []

    for line in read_log_lines():
        if "บอทยังไม่เข้าใจคำถามนี้" not in line:
            kept_lines.append(line)

    with CHAT_LOG_FILE.open("w", encoding="utf-8") as file:
        file.writelines(kept_lines)

    flash("เคลียร์ Unknown Questions เรียบร้อยแล้ว", "success")
    return redirect(url_for("unknown_logs"))


@app.route("/add-faq")
@admin_required
def add_faq_page():
    prefill_keyword = request.args.get("keyword", "")
    return render_template("add_faq.html", prefill_keyword=prefill_keyword)


@app.route("/save-faq", methods=["POST"])
@admin_required
def save_faq():
    data = request.get_json(silent=True) or {}

    keywords_text = data.get("keywords", "")
    answer = data.get("answer", "")

    keywords = [keyword.strip() for keyword in keywords_text.split(",") if keyword.strip()]

    if len(keywords) == 0 or answer.strip() == "":
        return jsonify({"success": False, "message": "กรุณากรอก Keywords และ Answer ให้ครบ"})

    current_faq = load_faq()
    current_faq.append({"keywords": keywords, "answer": answer.strip()})
    save_faq_list(current_faq)

    return jsonify({"success": True, "message": "บันทึก FAQ ใหม่เรียบร้อยแล้ว"})


@app.route("/faqs")
@admin_required
def view_faqs():
    current_faq = load_faq()
    search_query = request.args.get("q", "").strip()
    filtered_faqs = []

    for index, faq in enumerate(current_faq):
        keywords = ", ".join(faq.get("keywords", []))
        answer = faq.get("answer", "")

        if search_query:
            search_text = (keywords + " " + answer).lower()
            if search_query.lower() not in search_text:
                continue

        filtered_faqs.append(
            {
                "index": index,
                "number": index + 1,
                "keywords": keywords,
                "answer": answer,
            }
        )

    return render_template("faqs.html", faqs=filtered_faqs, search_query=search_query)


@app.route("/edit-faq/<int:index>", methods=["GET", "POST"])
@admin_required
def edit_faq(index):
    current_faq = load_faq()

    if index < 0 or index >= len(current_faq):
        flash("ไม่พบ FAQ ที่ต้องการแก้ไข", "error")
        return redirect(url_for("view_faqs"))

    if request.method == "POST":
        keywords_text = request.form.get("keywords", "")
        answer = request.form.get("answer", "")
        keywords = [keyword.strip() for keyword in keywords_text.split(",") if keyword.strip()]

        if len(keywords) == 0 or answer.strip() == "":
            flash("กรุณากรอก Keywords และ Answer ให้ครบ", "error")
            return redirect(url_for("edit_faq", index=index))

        current_faq[index] = {"keywords": keywords, "answer": answer.strip()}
        save_faq_list(current_faq)

        flash("แก้ไข FAQ เรียบร้อยแล้ว", "success")
        return redirect(url_for("view_faqs"))

    faq = current_faq[index]
    return render_template(
        "edit_faq.html",
        index=index,
        keywords_text=", ".join(faq.get("keywords", [])),
        answer=faq.get("answer", ""),
    )


@app.route("/delete-faq/<int:index>", methods=["POST"])
@admin_required
def delete_faq(index):
    current_faq = load_faq()

    if 0 <= index < len(current_faq):
        current_faq.pop(index)
        save_faq_list(current_faq)
        flash("ลบ FAQ เรียบร้อยแล้ว", "success")
    else:
        flash("ไม่พบ FAQ ที่ต้องการลบ", "error")

    return redirect(url_for("view_faqs"))


@app.route("/healthz")
def healthz():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    ensure_data_files()
    app.run(debug=True)
