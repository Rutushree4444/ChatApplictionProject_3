import os
import sqlite3
from flask import Flask, render_template, request, url_for
from flask_socketio import SocketIO, emit

# Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
template_dir = os.path.join(BASE_DIR, 'templates')
DB_FILE = os.path.join(BASE_DIR, 'chat.db')

# Flask app
app = Flask(__name__, template_folder=template_dir)
app.config['SECRET_KEY'] = 'secret'
socketio = SocketIO(app)

users = {}
MAX_HISTORY = 50


# --- Database Setup ---
def init_db():
    conn = sqlite3.connect("chat.db")
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            message TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

init_db()


def save_message(username, message):
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("INSERT INTO messages (username, message) VALUES (?, ?)", (username, message))
    conn.commit()
    conn.close()


def get_chat_history(limit=MAX_HISTORY):
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("""
        SELECT username, message, timestamp
        FROM messages
        ORDER BY id DESC
        LIMIT ?
    """, (limit,))
    rows = cur.fetchall()
    conn.close()
    return [{"name": r[0], "text": r[1], "time": r[2], "type": "chat"} for r in reversed(rows)]

# Load all messages from DB
def load_messages():
    con = sqlite3.connect(DB_FILE)
    cur = con.cursor()
    cur.execute("SELECT text FROM messages ORDER BY id ASC")
    rows = cur.fetchall()
    con.close()
    return [row[0] for row in rows]

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        msg = request.form.get("message")
        if msg.strip():
            con = sqlite3.connect(DB_FILE)
            cur = con.cursor()
            cur.execute("INSERT INTO messages (text) VALUES (?)", (msg,))
            con.commit()
            con.close()
        return redirect(url_for("index"))

    messages = load_messages()
    return render_template("chat.html", messages=messages)

@app.route("/chat", methods=["GET", "POST"])
def chat():
    if request.method == "POST":
        message = request.form.get("message")
        if message:
            # Save message to database
            con = sqlite3.connect("chat.db")
            cur = con.cursor()
            cur.execute("INSERT INTO messages (text) VALUES (?)", (message,))
            con.commit()
            con.close()

    # Fetch all messages
    con = sqlite3.connect("chat.db")
    cur = con.cursor()
    cur.execute("SELECT text FROM messages ORDER BY id ASC")
    messages = [row[0] for row in cur.fetchall()]
    con.close()

    return render_template("chat.html", messages=messages)

# --- SocketIO Events ---
@socketio.on('join')
def handle_join(username):
    users[request.sid] = username

    # Send chat history to new user
    for msg in get_chat_history():
        emit('message', msg, to=request.sid)

    # Announce join
    join_msg = {'name': 'SYSTEM', 'text': f'{username} joined the chat', 'type': 'system'}
    emit('message', join_msg, broadcast=True)
    save_message('SYSTEM', f'{username} joined the chat')


@socketio.on('message')
def handle_message(msg):
    username = users.get(request.sid, 'Anonymous')
    message_data = {'name': username, 'text': msg, 'type': 'chat'}

    # Save & broadcast
    save_message(username, msg)
    emit('message', message_data, broadcast=True)


@socketio.on('disconnect')
def handle_disconnect():
    username = users.pop(request.sid, 'Anonymous')
    leave_msg = {'name': 'SYSTEM', 'text': f'{username} left the chat', 'type': 'system'}

    save_message('SYSTEM', f'{username} left the chat')
    emit('message', leave_msg, broadcast=True)


if __name__ == '__main__':
    socketio.run(app, host='0.0.0.0', port=5000, debug=True)