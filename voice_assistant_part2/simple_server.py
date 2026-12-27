from flask import Flask
import os

app = Flask(__name__)

@app.route('/')
def index():
    # Читаем HTML файл
    try:
        with open('int.html', 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        return "<h1>Ошибка: файл int.html не найден</h1>"

if __name__ == '__main__':
    print("🌐 Запускаю простой веб-сервер на http://127.0.0.1:5000")
    app.run(host='127.0.0.1', port=5000, debug=True)