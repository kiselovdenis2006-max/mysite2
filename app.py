
import os
import hmac
from pathlib import Path
from datetime import datetime, timezone

from flask import Flask, request, render_template_string, Response

app = Flask(__name__)

LOG_FILE = Path("visits.log")

USER = os.environ.get("ADMIN_USER", "admin")
PASSWORD = os.environ.get("ADMIN_PASS", "")

PAGE = """
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Главная</title>
    <style>
        body {
            background: #111;
            color: white;
            font-family: Arial;
            text-align: center;
            padding: 100px 20px;
        }
        h1 { font-size: 35px; }
        p { color: #aaa; }
    </style>
</head>
<body>
    <h1>Добро пожаловать!</h1>
    <p>Спасибо, что посетили наш сайт.</p>
</body>
</html>
"""

ADMIN = """
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Админ-панель</title>
    <style>
        body {
            font-family: monospace;
            background: #111;
            color: #ddd;
            padding: 20px;
        }
        h1 { color: white; }
        pre {
            white-space: pre-wrap;
            overflow-wrap: anywhere;
            border-bottom: 1px solid #333;
            padding: 12px 0;
        }
    </style>
</head>
<body>
    <h1>Панель администратора</h1>
    <p>Всего посещений: {{ count }}</p>

    {% for line in lines %}
        <pre>{{ line }}</pre>
    {% endfor %}
</body>
</html>
"""


from werkzeug.middleware.proxy_fix import ProxyFix

app.wsgi_app = ProxyFix(
    app.wsgi_app,
    x_for=1,
    x_proto=1
)

def client_ip():
    return request.remote_addr or "unknown"


@app.route("/")
def index():
    timestamp = datetime.now(timezone.utc).isoformat()

    ip = client_ip()
    ua = request.headers.get("User-Agent", "unknown")
    ref = request.headers.get("Referer", "direct")

    ua = ua.replace("\n", " ").replace("\r", " ")
    ref = ref.replace("\n", " ").replace("\r", " ")

    log_line = (
        f"{timestamp} | ip={ip} | "
        f"ua={ua} | ref={ref}\n"
    )

    with LOG_FILE.open("a", encoding="utf-8") as file:
        file.write(log_line)

    return render_template_string(PAGE)


@app.route("/admin")
def admin():
    if not PASSWORD:
        return Response("Администратор не настроен", 503)

    auth = request.authorization

    authorized = (
        auth is not None
        and hmac.compare_digest(auth.username or "", USER)
        and hmac.compare_digest(auth.password or "", PASSWORD)
    )

    if not authorized:
        return Response(
            "Нужен пароль",
            401,
            {"WWW-Authenticate": 'Basic realm="Admin Panel"'}
        )

    lines = []

    if LOG_FILE.exists():
        with LOG_FILE.open("r", encoding="utf-8") as file:
            lines = file.read().splitlines()[::-1]

    return render_template_string(
        ADMIN,
        lines=lines,
        count=len(lines)
    )


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=False
    )
