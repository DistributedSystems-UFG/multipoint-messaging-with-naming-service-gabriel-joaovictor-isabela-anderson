import socket
import pickle
from requests import get, post, delete
from constMP import *

class ChatServer:
    def __init__(self, num_peers=N):
        self.num_peers = num_peers
        self.ns_url = f"http://{NAME_SERVER_ADDR}:{NAME_SERVER_PORT}"
        self.server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_sock.bind(('0.0.0.0', 0))
        self.server_port = self.server_sock.getsockname()[1]
        self.server_sock.listen(10)

    def _get_public_ip(self):
        return get('https://api.ipify.org').content.decode('utf8')

    def start(self):
        # server se registra no Name Service
        ip = self._get_public_ip()
        post(f"{self.ns_url}/bind", json={"name": "ChatServer", "address": [ip, self.server_port]})
        post(f"{self.ns_url}/register", json={"name": "ChatServer", "type": "server"})
        
        print(f'[ChatServer] Listening on {ip}:{self.server_port}')
        
        try:
            self._main_loop()
        finally:
            delete(f"{self.ns_url}/unbind/ChatServer")

    def _main_loop(self):
        while True:
            n_msgs = int(input('\nNumber of messages each peer will send (0 = terminate) => '))
            
            # discover peers by REST
            r = get(f"{self.ns_url}/discover/peer_ctrl")
            peer_list = []
            if r.status_code == 200:
                peer_list = [tuple(p['address']) for p in r.json()]
            
            print(f'[ChatServer] Discovered {len(peer_list)} peers via Name Service.')

            for peer_id, addr in enumerate(peer_list):
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.connect(addr)
                sock.send(pickle.dumps((peer_id, n_msgs)))
                print(f"[ChatServer] {pickle.loads(sock.recv(512))}")
                sock.close()

            if n_msgs == 0:
                break

            logs = []
            received = 0
            while received < self.num_peers:
                (conn, _) = self.server_sock.accept()
                chunks = []
                while True:
                    chunk = conn.recv(65536)
                    if not chunk: break
                    chunks.append(chunk)
                conn.close()
                logs.append(pickle.loads(b''.join(chunks)))
                received += 1
                print(f'[ChatServer] Log received: {received}/{self.num_peers}')

if __name__ == '__main__':
    server = ChatServer()
    server.start()