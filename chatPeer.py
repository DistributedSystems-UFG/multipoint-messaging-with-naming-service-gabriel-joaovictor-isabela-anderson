import socket
import threading
import random
import time
import pickle
import uuid
from requests import get, post, delete
from constMP import *
from messageGenerator import get_username, generate_message

class ChatMsgHandler(threading.Thread):
    def __init__(self, sock, peer):
        threading.Thread.__init__(self)
        self.sock = sock
        self.peer = peer
        self.daemon = True

    def run(self):
        print('[Handler] Waiting for handshakes...')
        log_list = []

        while self.peer.handshake_count < self.peer.num_peers:
            msgPack, _ = self.sock.recvfrom(4096)
            msg = pickle.loads(msgPack)
            if msg[0] == 'READY':
                self.peer.handshake_count += 1
                print(f'[Handler] Handshake from {msg[1]} ({self.peer.handshake_count}/{self.peer.num_peers})')

        print('[Handler] All handshakes received. Listening for chat messages...')
        stop_count = 0
        while True:
            msgPack, _ = self.sock.recvfrom(4096)
            msg = pickle.loads(msgPack)

            if len(msg) == 2 and msg[0] == 'READY':
                continue

            peer_id, seq, username, text = msg

            if peer_id == -1:
                stop_count += 1
                if stop_count == self.peer.num_peers:
                    break
            else:
                timestamp = time.strftime('%H:%M:%S')
                print(f'[{timestamp}] <{username}> (msg #{seq}): {text}')
                log_list.append(msg)

        print('[Handler] Looking up ChatServer address...')
        ns_url = f"http://{NAME_SERVER_ADDR}:{NAME_SERVER_PORT}"
        r = get(f"{ns_url}/lookup/ChatServer")
        if r.status_code == 200:
            srv_ip, srv_port = r.json()['address']
            client_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            client_sock.connect((srv_ip, srv_port))
            client_sock.send(pickle.dumps(log_list))
            client_sock.close()
            print('[Handler] Log sent to ChatServer.')
        else:
            print('[Handler] ChatServer not found!')

        self.peer.handshake_count = 0

class ChatPeer:
    def __init__(self, num_peers=N):
        self.num_peers = num_peers
        self.handshake_count = 0
        self.peers = [] # armazena apenas IPs/Portas
        self.myself = None
        self.username = None
        self.ns_url = f"http://{NAME_SERVER_ADDR}:{NAME_SERVER_PORT}"
        
        # gera nome unico para este peer
        self.peer_name = f"Peer_{uuid.uuid4().hex[:6]}"

        self.send_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.recv_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.recv_socket.bind(('0.0.0.0', 0))
        self.udp_port = self.recv_socket.getsockname()[1]

        self.ctrl_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.ctrl_sock.bind(('0.0.0.0', 0))
        self.tcp_port = self.ctrl_sock.getsockname()[1]
        self.ctrl_sock.listen(1)

    def _get_public_ip(self):
        ip = get('https://api.ipify.org').content.decode('utf8')
        return ip

    def _register_with_name_service(self):
        ip = self._get_public_ip()
        
        # 1. BIND (O Peer precisa expor sua porta TCP para o ChatServer acordá-lo, 
        # mas na comunicação Peer-Peer usará a UDP. Vamos registrar a TCP no address 
        # principal para o Server, mas na vida real, você poderia registrar objetos complexos).
        # Para simplificar e manter a lógica da PP1.2, vamos registrar a porta TCP e 
        # criar um nome derivado para a UDP.
        
        # Registra interface TCP (para controle)
        post(f"{self.ns_url}/bind", json={"name": f"{self.peer_name}_TCP", "address": [ip, self.tcp_port]})
        post(f"{self.ns_url}/register", json={"name": f"{self.peer_name}_TCP", "type": "peer_ctrl"})

        # Registra interface UDP (para chat)
        post(f"{self.ns_url}/bind", json={"name": f"{self.peer_name}_UDP", "address": [ip, self.udp_port]})
        post(f"{self.ns_url}/register", json={"name": f"{self.peer_name}_UDP", "type": "peer_chat"})
        
        print(f'[ChatPeer] Registered {self.peer_name} with NameService.')

    def _discover_peers(self):
        r = get(f"{self.ns_url}/discover/peer_chat")
        if r.status_code == 200:
            self.peers = [tuple(p['address']) for p in r.json()]
            print(f'[ChatPeer] Discovered {len(self.peers)} chat peers.')

    def _wait_for_start(self):
        (conn, _) = self.ctrl_sock.accept()
        data = conn.recv(1024)
        msg = pickle.loads(data)
        self.myself = msg[0]
        n_msgs = msg[1]
        self.username = get_username(self.myself)
        conn.send(pickle.dumps(f'{self.peer_name} ready.'))
        conn.close()
        return n_msgs

    def _multicast(self, payload):
        msgPack = pickle.dumps(payload)
        for addr in self.peers:
            self.send_socket.sendto(msgPack, addr)

    def start(self):
        self._register_with_name_service()
        try:
            while True:
                print(f'[ChatPeer] {self.peer_name} listening on TCP {self.tcp_port} (Control) and UDP {self.udp_port} (Chat)')
                n_msgs = self._wait_for_start()

                if n_msgs == 0:
                    break

                handler = ChatMsgHandler(self.recv_socket, self)
                handler.start()

                self._discover_peers()

                self._multicast(('READY', self.myself))

                while self.handshake_count < self.num_peers:
                    time.sleep(0.01)

                for seq in range(n_msgs):
                    time.sleep(random.randrange(10, 150) / 1000)
                    text = generate_message()
                    self._multicast((self.myself, seq, self.username, text))

                self._multicast((-1, -1, '', ''))
                handler.join()
        finally:
            delete(f"{self.ns_url}/unbind/{self.peer_name}_TCP")
            delete(f"{self.ns_url}/unbind/{self.peer_name}_UDP")
            print('[ChatPeer] Terminated and unbound.')

if __name__ == '__main__':
    peer = ChatPeer()
    peer.start()