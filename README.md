# MPComm Chat - PP 1.3: Serviço de Nomes e Descoberta Dinâmica

**Disciplina:** Sistemas Distribuidos
**Professor:** Fabio Moreira Costa
**Tarefa em Grupo:** Serviço de Nomes (PP 1.3)
**Integrantes:** Gabriel Ferreira, Joao Victor Braga, Anderson Rigonatto, Isabela Teixeira

---

## 1. Requisitos da Atividade (O que foi pedido)

O objetivo desta atividade foi evoluir a aplicação de chat distribuído da etapa anterior (PP 1.2), eliminando a necessidade de qualquer configuração estática de endereços (IP e porta) nos processos do sistema (peers e servidores). Conforme as especificações do enunciado, o projeto cumpre as seguintes diretrizes:

1. **Serviço de Nomes Simples:** Implementação de um serviço centralizado, sem hierarquia e sem replicação de dados.
2. **Zero Configuração Estática:** O único endereço permitido no arquivo de configuração (`constMP.py`) é o do próprio Serviço de Nomes. Todos os outros processos descobrem-se dinamicamente.
3. **Acúmulo de Função (Serviço de Diretório):** O Serviço de Nomes substitui o antigo Group Manager e passa a gerenciar também os endereços dos peers, aceitando consultas baseadas em atributos (neste caso, filtrando pelo tipo de processo, como "peer_chat" ou "peer_ctrl").
4. **Interface Obrigatória:** A interface do Serviço de Nomes implementa estritamente as 5 operações solicitadas:
   * `bind(nome, endereço)`: Cria um registro nome-endereço e retorna o status (ok ou erro).
   * `lookup(nome)`: Retorna o endereço associado ao nome (ou erro 404 caso não exista).
   * `unbind(nome)`: Remove um nome e seu registro associado do sistema.
   * `register(nome, tipo)`: Associa um tipo a um nome já registrado anteriormente via bind (retorna erro se o nome não existir).
   * `discover(tipo)`: Retorna uma lista com todos os processos (nome e endereço) correspondentes ao tipo indicado.

---

## 2. Abordagem de Implementação e Middleware

Para dar suporte às operações solicitadas, o grupo optou pelo middleware **RESTful**, utilizando a biblioteca **Flask** no servidor de nomes e a biblioteca **requests** nos clientes (peers e chatServer). 

A eliminação de portas estáticas foi resolvida delegando a alocação de portas ao Sistema Operacional. Ao fazer o bind utilizando `sock.bind(('0.0.0.0', 0))`, o SO atribui uma porta efêmera livre automaticamente. Em seguida, o processo obtém essa porta gerada e realiza as chamadas HTTP `/bind` e `/register` no Serviço de Nomes para publicar sua localização na rede.

---

## 3. Mapeamento da Interface no Middleware REST

As 5 operações da atividade foram mapeadas no arquivo `nameService.py` através das seguintes rotas HTTP:

* **bind(nome, endereço)**
  * Rota: `POST /bind`
  * JSON enviado: `{"name": "Nome_do_Processo", "address": [IP, Porta]}`
  * Comportamento: Armazena o par nome-endereço em um dicionário interno.

* **lookup(nome)**
  * Rota: `GET /lookup/<name>`
  * Comportamento: Busca o nome no dicionário e retorna o endereço `[IP, Porta]`.

* **unbind(nome)**
  * Rota: `DELETE /unbind/<name>`
  * Comportamento: Remove a chave do dicionário, limpando o registro de forma graciosa.

* **register(nome, tipo)**
  * Rota: `POST /register`
  * JSON enviado: `{"name": "Nome_do_Processo", "type": "tipo_do_processo"}`
  * Comportamento: Valida se o nome já existe no dicionário e associa o atributo de tipo a ele.

* **discover(tipo)**
  * Rota: `GET /discover/<tipo>`
  * Comportamento: Varre o dicionário e retorna uma lista contendo nome e endereço de todas as instâncias que possuem o tipo correspondente.

---

## 4. Estrutura de Arquivos do Projeto

* `constMP.py`: Contém exclusivamente o IP e a porta do Serviço de Nomes, além da constante N de peers. Nenhum outro IP de máquina ou porta de chat é fixado aqui.
* `nameService.py`: Código do servidor Flask que gerencia o ciclo de vida dos registros nome-endereço-tipo na memória.
* `chatPeer.py`: Executável do peer. Inicializa sockets dinâmicos, registra suas duas interfaces no NameService (TCP para controle pelo servidor e UDP para o chat P2P) e gerencia o envio de multicast.
* `chatServer.py`: Processo coordenador. Utiliza a rota de descoberta do NameService para obter a lista de peers ativos, envia o sinal de início via TCP e recebe os logs para consolidação da ordem das mensagens.
* `messageGenerator.py`: Módulo utilitário para geração de strings de chat e usernames aleatórios.

---

## 5. Instruções de Configuração e Execução

### 1. Configuração do Endereço Único
Abra o arquivo `constMP.py` e insira apenas o IP da máquina onde o Serviço de Nomes será executado:
    
    NAME_SERVER_ADDR = 'IP_DA_MAQUINA_CENTRAL'
    NAME_SERVER_PORT = 5000         
    N = 5 

### 2. Instalação das Dependências
Instale os pacotes necessários para o middleware HTTP:
    
    pip install requests flask

### 3. Ordem de Inicialização do Sistema

**Passo 1: Iniciar o Serviço de Nomes (na máquina central)**
    
    python3 nameService.py
    
O terminal exibirá as mensagens de inicialização do Flask na porta 5000.

**Passo 2: Iniciar os Peers (nas máquinas distribuídas - LAN ou WAN)**
    
    python3 chatPeer.py
    
Cada peer gerará um UUID único (ex: `Peer_afaf04`), obterá suas portas dinâmicas do SO, efetuará o `bind` e o `register` no NameService e aguardará em modo de escuta.

**Passo 3: Iniciar o Coordenador (na máquina central)**
    
    python3 chatServer.py
    
O servidor consultará o NameService via `/discover/peer_ctrl`, localizará os N peers ativos, estabelecerá conexão TCP individual com cada um para acordá-los e iniciará as rodadas de teste do chat.

Ao digitar `0` no terminal do `chatServer.py`, o comando de encerramento se propaga e os peers executam o bloco `finally`, disparando a requisição de `unbind` para remover seus respectivos nomes do Serviço de Nomes antes de fechar.

---

## 6. Resultados em Ambiente WAN (Validado via AWS EC2)

O sistema foi testado e validado utilizando instâncias EC2 distribuídas geograficamente entre as regiões da AWS de North Virginia (us-east-1) e Oregon (us-west-2). 

Os logs obtidos comprovam que:
* A resolução de nomes funcionou perfeitamente na nuvem, permitindo que processos em Oregon localizassem o NameService e os demais peers em Virginia sem tabelas de IPs estáticas.
* A troca de mensagens via UDP multicast evidenciou o problema clássico de inversão de ordem em redes de longa distância devido à latência física observada (~65ms entre as duas regiões), validando o cenário de testes para as próximas etapas de implementação de relógios lógicos.