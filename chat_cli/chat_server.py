import argparse
import socket
import threading

class ChatServer:
    def __init__(self, host, port):  # double underscores here
        self.host = host
        self.port = port
        self.server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.clients = []
        self.lock = threading.Lock()

    def start(self):
        self.server_sock.bind((self.host, self.port))
        self.server_sock.listen()
        print(f"[SERVER] Listening on {self.host}:{self.port}")
        while True:
            conn, addr = self.server_sock.accept()
            threading.Thread(target=self.handle_client, args=(conn,), daemon=True).start()

    def handle_client(self, conn):
        name = conn.recv(1024).decode().strip()
        with self.lock:
            self.clients.append((conn, name))
        self.broadcast(f"🔔 {name} joined the chat")
        while True:
            msg = conn.recv(1024).decode()
            if not msg or msg.strip() == "/quit":
                break
            self.broadcast(f"[{name}] {msg}")
        with self.lock:
            self.clients = [(c, n) for c, n in self.clients if c != conn]
        self.broadcast(f"👋 {name} left the chat")
        conn.close()

    def broadcast(self, message):
        with self.lock:
            for conn, _ in self.clients:
                try:
                    conn.sendall((message + "\n").encode())
                except:
                    pass

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Chat Server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5000)
    args = parser.parse_args()

    server = ChatServer(args.host, args.port)
    server.start()