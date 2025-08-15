#!/usr/bin/env python3
import argparse
import socket
import threading
import sys

ENCODING = "utf-8"

class ChatClient:
    def __init__(self, host: str, port: int, name: str):
        self.host = host
        self.port = port
        self.name = name.strip()[:32] or "Anonymous"
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.running = False

    def start(self):
        self.sock.connect((self.host, self.port))
        # Send our name as the first line
        self.sock.sendall((self.name + "\n").encode(ENCODING))
        self.running = True
        print(f"Connected to {self.host}:{self.port} as {self.name}. Type messages and press Enter. Type /quit to exit.")
        threading.Thread(target=self._recv_loop, daemon=True).start()
        self._send_loop()

    def _recv_loop(self):
        try:
            file = self.sock.makefile('r', encoding=ENCODING, newline='\n')
            for line in file:
                print(line.rstrip('\n'))
        except Exception as e:
            pass
        finally:
            self.running = False
            try:
                self.sock.close()
            except Exception:
                pass

    def _send_loop(self):
        try:
            while self.running:
                try:
                    text = input()
                except EOFError:
                    text = '/quit'
                if not text:
                    continue
                if text == '/quit':
                    self.sock.sendall((text + "\n").encode(ENCODING))
                    break
                self.sock.sendall((text + "\n").encode(ENCODING))
        finally:
            self.running = False
            try:
                self.sock.shutdown(socket.SHUT_RDWR)
            except Exception:
                pass
            try:
                self.sock.close()
            except Exception:
                pass
            print("Disconnected.")


def parse_args():
    p = argparse.ArgumentParser(description="Simple chat client")
    p.add_argument('--host', default='127.0.0.1', help='Server host (default: 127.0.0.1)')
    p.add_argument('--port', type=int, default=5555, help='Server port (default: 5555)')
    p.add_argument('--name', required=True, help='Your display name (max 32 chars)')
    return p.parse_args()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Chat Client")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--name", required=True, help="Your chat username")
    args = parser.parse_args()

    client = ChatClient(args.host, args.port, args.name)
    client.start()