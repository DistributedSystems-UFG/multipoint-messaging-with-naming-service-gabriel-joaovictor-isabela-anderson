import random

# Simulated usernames, one per peer index
USERNAMES = [
    'Alice', 'Bob', 'Carol', 'Dave', 'Eve',
    'Frank', 'Grace', 'Heidi', 'Ivan', 'Judy',
]

# Pool of realistic-ish chat messages
_MESSAGES = [
    "Alguém viu o e-mail do professor?",
    "Boa tarde a todos!",
    "Quando é a próxima aula?",
    "Já entregaram a PP 1.1?",
    "Esse delay de Oregon tá bravo demais.",
    "Quem vai na monitoria amanhã?",
    "Minha instância EC2 travou de novo...",
    "Alguém tem o link do Classroom?",
    "Consegui rodar com 5 peers, zero erros na LAN.",
    "Na WAN foi outra história kk",
    "Bora fazer uma call agora?",
    "Qual porta vocês usaram pro UDP?",
    "O handshake tá funcionando aqui.",
    "Tô com problema no pickle, alguém já viu isso?",
    "Latência entre Virginia e Oregon é ~65ms.",
    "Já terminei a refatoração OO.",
    "Precisamos de mais testes WAN.",
    "O comparisonServer crashou com 200 msgs.",
    "Vamos usar Lamport timestamps na próxima etapa?",
    "Ordenação causal parece mais simples de implementar.",
    "Alguém testou com 10 peers?",
    "O buffer de recebimento era pequeno demais.",
    "Saudações do Oregon!",
    "Mensagens chegando fora de ordem aqui.",
    "Isso é exatamente o problema que queremos mostrar!",
    "Reunião às 19h hoje?",
    "Confirmado, estarei lá.",
    "Não posso, tenho outra aula.",
    "Alguém pode gravar a reunião?",
    "Vai no Google Meet ou no Discord?",
]


def get_username(peer_id: int) -> str:
    """Return a display name for a given peer index."""
    if peer_id < len(USERNAMES):
        return USERNAMES[peer_id]
    return f'Peer{peer_id}'


def generate_message() -> str:
    """Return a random chat message."""
    return random.choice(_MESSAGES)
