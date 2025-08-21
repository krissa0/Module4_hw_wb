import json
import socket
import threading
from datetime import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs

BASE_DIRECTORIES = Path(__file__).parent # Папка
STORAGE_DIRECTORIES = BASE_DIRECTORIES / "storage" # Папка для json
STORAGE_FILES = BASE_DIRECTORIES / "data.json"     # Файл для повідомлень

def init_stronge(): # Stronge Перевірка
    STORAGE_DIRECTORIES.mkdir(parents=True, exist_ok=True) # Створили папку
    if not STORAGE_FILES.exists():
        STORAGE_FILES.write_text("{}", encoding="utf-8") # Стоворили json

def run_udp_server(): # UDP-Server 5000 порт
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM) # Створили UDP сокет
    sock.bind(("0.0.0.0", 5000)) # Прив'язали до порту 5000
    print("Сервер на порту 5000")
    while True:
        data, address = sock.recvfrom(1024) # Отримали пакет
        text = data.decode("utf-8")
        parsed = parse_qs(text) # Розібрали URL форму
        username = parsed.get("username", [""])[0] # Дістаємо ім'я
        message = parsed.get("message", [""])[0]  # Дістаємо повідомлення
        payload = {"username": username, "message": message} # Формуємо словник
        print("UDP Отримав:", payload)
        try:
            with open(STORAGE_FILES, "r", encoding="utf-8") as f:
                db = json.load(f) # Читаємо JSON
        except(FileNotFoundError, json.JSONDecodeError):
            db = {} # Якщо файлу немає

        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S") # Поточний час
        db[now] = payload # Додаємо повідомлення
        with open(STORAGE_FILES, "w", encoding="utf-8") as f:
            json.dump(db, f, ensure_ascii=False, indent=2) # Запис у файл


class MyHandler(BaseHTTPRequestHandler):
    def send_file(self, filepath: Path, content_type="text/html"):
        try:
            with open(filepath, "rb") as f:
                content = f.read() # Читаємо файл
            self.send_response(200) # Статус 200
            self.send_header("Content-type", content_type)
            self.end_headers()
            self.wfile.write(content) # Відправляємо користувачу
        except FileNotFoundError:
            self.send_404() # Якщо файлу нема

    def do_GET(self):
        if self.path == "/":
            self.send_file(BASE_DIRECTORIES / "index.html", "text/html; charset=utf-8")
        elif self.path == "/message":
            self.send_file(BASE_DIRECTORIES / "message.html", "text/html; charset=utf-8")
        elif self.path == "/style.css":
            self.send_file(BASE_DIRECTORIES / "style.css", "text/css")
        elif self.path == "/logo.png":
            self.send_file(BASE_DIRECTORIES / "logo.png", "image/png")
        else:
            self.send_404()

    def do_POST(self):
        if self.path == "/message":
            length = int(self.headers["Content-Length"])
            body = self.rfile.read(length).decode("utf-8")
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM) # UDP сокет
            sock.sendto(body.encode("utf-8"), ("localhost", 5000)) # Відправка
            self.send_response(302)
            self.send_header("Location", "/")
            self.end_headers()
        else:
            self.send_404()

    def send_404(self):
        self.send_response(404)
        self.send_header("Content-type", "text/html; charset=utf-8")
        self.end_headers()
        try:
            with open(BASE_DIRECTORIES / "error.html", "rb") as f:
                self.wfile.write(f.read())
        except FileNotFoundError:
            self.wfile.write(b"<h1>404 Not Found</h1>") # Якщо error.html нема


def run_http_server():
    server = HTTPServer(("0.0.0.0", 3000), MyHandler) # Порт 3000
    print("HTTP-сервер на порт 3000")
    server.serve_forever() # Запуск сервера


if __name__ == "__main__":
    init_stronge() # Перевірка папки
    t_udp = threading.Thread(target=run_udp_server, daemon=True) # UDP сервер в потоці
    t_http = threading.Thread(target=run_http_server, daemon=True) # HTTP сервер в потоці
    t_udp.start()
    t_http.start()
    t_http.join() # Чекаємо на HTTP сервер
