import os
import time
import random
import threading
import sqlite3
import jwt
import datetime
import psycopg2
from flask import Flask, request, jsonify
from faker import Faker
from functools import wraps

# --- КОНФІГУРАЦІЯ ---
app = Flask(__name__)
app.config['SECRET_KEY'] = 'super-secret-key-change-me' # Ключ для підпису токенів

# Налаштування PostgreSQL
PG_HOST = os.environ.get('DB_HOST', 'db')
PG_DB = os.environ.get('POSTGRES_DB', 'monitoring_db')
PG_USER = os.environ.get('POSTGRES_USER', 'myuser')
PG_PASS = os.environ.get('POSTGRES_PASSWORD', 'mypassword')

# Глобальна змінна для керування генератором
GENERATOR_ACTIVE = False
fake = Faker()

# --- 1. РОБОТА З SQLITE (АВТОРИЗАЦІЯ) ---
def init_sqlite():
    """Створює локальну базу для користувачів"""
    conn = sqlite3.connect('auth.db')
    c = conn.cursor()
    # Таблиця користувачів
    c.execute('''CREATE TABLE IF NOT EXISTS users 
                 (username TEXT PRIMARY KEY, password TEXT)''')
    # Створимо дефолтного адміна, якщо немає
    c.execute("SELECT * FROM users WHERE username='admin'")
    if not c.fetchone():
        c.execute("INSERT INTO users VALUES ('admin', 'admin123')")
        print("🔐 Created default user: admin / admin123")
    conn.commit()
    conn.close()

# --- 2. ГЕНЕРАТОР ДАНИХ (POSTGRES) ---
def get_pg_connection():
    try:
        return psycopg2.connect(host=PG_HOST, database=PG_DB, user=PG_USER, password=PG_PASS)
    except:
        return None

def generator_loop():
    """Фоновий процес, який пише дані в PostgreSQL, якщо GENERATOR_ACTIVE = True"""
    print("🚀 Generator thread started")
    while True:
        if GENERATOR_ACTIVE:
            conn = get_pg_connection()
            if conn:
                try:
                    cur = conn.cursor()
                    # Створюємо таблицю, якщо треба
                    cur.execute("""
                        CREATE TABLE IF NOT EXISTS users (
                            id SERIAL PRIMARY KEY,
                            name VARCHAR(100), email VARCHAR(100), job VARCHAR(100)
                        );
                    """)
                    
                    # Логіка навантаження
                    if random.random() < 0.7:
                        cur.execute("INSERT INTO users (name, email, job) VALUES (%s, %s, %s)",
                                   (fake.name(), fake.email(), fake.job()))
                    else:
                        cur.execute("SELECT count(*) FROM users")
                    
                    conn.commit()
                    cur.close()
                    conn.close()
                    # Штучна затримка
                    time.sleep(random.uniform(0.1, 0.3)) 
                except Exception as e:
                    print(f"DB Error: {e}")
            else:
                print("Waiting for DB connection...")
                time.sleep(2)
        else:
            # Якщо генератор вимкнено, спимо довше, щоб не вантажити CPU
            time.sleep(1)

# --- 3. ДЕКОРАТОР АВТОРИЗАЦІЇ ---
def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        # Очікуємо заголовок: "Authorization: Bearer <token>"
        if 'Authorization' in request.headers:
            auth_header = request.headers['Authorization']
            if auth_header.startswith('Bearer '):
                token = auth_header.split(" ")[1]
        
        if not token:
            return jsonify({'message': 'Token is missing!'}), 401
        
        try:
            jwt.decode(token, app.config['SECRET_KEY'], algorithms=["HS256"])
        except:
            return jsonify({'message': 'Token is invalid!'}), 401
        
        return f(*args, **kwargs)
    return decorated

# --- 4. API МАРШРУТИ ---

@app.route('/login', methods=['POST'])
def login():
    """Вхід у систему. Повертає JWT токен."""
    auth = request.json
    if not auth or not auth.get('username') or not auth.get('password'):
        return jsonify({'message': 'Login required'}), 401
    
    conn = sqlite3.connect('auth.db')
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE username=? AND password=?", 
              (auth['username'], auth['password']))
    user = c.fetchone()
    conn.close()

    if user:
        token = jwt.encode({
            'user': auth['username'],
            'exp': datetime.datetime.utcnow() + datetime.timedelta(minutes=30)
        }, app.config['SECRET_KEY'], algorithm="HS256")
        return jsonify({'token': token})
    
    return jsonify({'message': 'Wrong credentials'}), 401

@app.route('/status', methods=['GET'])
def status():
    """Публічний маршрут для перевірки статусу"""
    return jsonify({'generator_active': GENERATOR_ACTIVE})

@app.route('/control', methods=['POST'])
@token_required
def control():
    """Захищений маршрут. Вмикає/Вимикає генератор."""
    global GENERATOR_ACTIVE
    data = request.json
    action = data.get('action') # "start" або "stop"
    
    if action == 'start':
        GENERATOR_ACTIVE = True
        return jsonify({'message': 'Generator STARTED'})
    elif action == 'stop':
        GENERATOR_ACTIVE = False
        return jsonify({'message': 'Generator STOPPED'})
    
    return jsonify({'message': 'Invalid action. Use "start" or "stop"'}), 400

# --- ЗАПУСК ---
if __name__ == '__main__':
    # Ініціалізація SQLite
    init_sqlite()
    
    # Запуск генератора в окремому потоці
    t = threading.Thread(target=generator_loop)
    t.daemon = True
    t.start()
    
    # Запуск Flask сервера
    # host='0.0.0.0' обов'язково для Docker
    app.run(host='0.0.0.0', port=5000)