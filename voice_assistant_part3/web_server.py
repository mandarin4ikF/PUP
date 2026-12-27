from flask import Flask, render_template_string, jsonify
from flask_socketio import SocketIO, emit
import threading
import time
import os
import sys

app = Flask(__name__)
app.config['SECRET_KEY'] = 'jarvis_secret_key'
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# Глобальное состояние JARVIS
current_state = {
    'status': 'IDLE',
    'message': 'Ready to help'
}

@app.route('/')
def index():
    # Читаем HTML файл и возвращаем его
    with open('int.html', 'r', encoding='utf-8') as f:
        html_content = f.read()
    return html_content

@app.route('/api/state')
def get_state():
    return jsonify(current_state)

@socketio.on('connect')
def handle_connect():
    print('🌐 Клиент подключился к WebSocket')
    emit('state_update', current_state)

@socketio.on('disconnect')
def handle_disconnect():
    print('🌐 Клиент отключился от WebSocket')

def update_state(status, message='', **kwargs):
    """Обновляет состояние JARVIS и отправляет его всем клиентам"""
    global current_state
    
    # Мапинг состояний для лучшего отображения
    status_mapping = {
        'IDLE': 'ГОТОВ',
        'WAKE_WORD_LISTENING': 'ОЖИДАНИЕ WAKE WORD',
        'LISTENING': 'СЛУШАЮ',
        'THINKING': 'ДУМАЮ', 
        'EMOTION_ANALYZING': 'АНАЛИЗ ЭМОЦИЙ',
        'SPEAKING': 'ОТВЕЧАЮ',
        'ERROR': 'ОШИБКА',
        'LOADING': 'ЗАГРУЗКА'
    }
    
    current_state = {
        'status': status,
        'message': message or status_mapping.get(status, status)
    }
    
    # Добавляем дополнительные параметры
    for key, value in kwargs.items():
        current_state[key] = value
    
    # Отправляем обновление всем подключенным клиентам
    socketio.emit('state_update', current_state)
    print(f"🔄 Состояние обновлено: {status}")
    
    # Логируем дополнительные параметры
    if kwargs:
        extra_info = ', '.join([f"{k}={v}" for k, v in kwargs.items()])
        print(f"   📊 Доп. инфо: {extra_info}")

def start_web_server():
    """Запускает веб-сервер в отдельном потоке"""
    print("🌐 Запускаю веб-сервер на http://127.0.0.1:5000")
    try:
        socketio.run(app, host='127.0.0.1', port=5000, debug=False, allow_unsafe_werkzeug=True)
    except Exception as e:
        print(f"❌ Ошибка запуска веб-сервера: {e}")

if __name__ == '__main__':
    start_web_server()