from flask import Flask, request, jsonify
from constMP import NAME_SERVER_PORT

app = Flask(__name__)

# nome -> {'address': (ip, port), 'type': str}
registry = {}

@app.route('/bind', methods=['POST'])
def bind():
    data = request.json
    name = data.get('name')
    address = data.get('address') # [ip, port]
    if not name or not address:
        return jsonify({"status": "erro", "msg": "Faltam parâmetros"}), 400
    
    existing_type = registry.get(name, {}).get('type')
    registry[name] = {"address": tuple(address), "type": existing_type}
    print(f"[NameService] BIND: {name} -> {address}")
    return jsonify({"status": "ok"})

@app.route('/lookup/<name>', methods=['GET'])
def lookup(name):
    if name in registry:
        return jsonify({"address": registry[name]['address']})
    return jsonify({"status": "erro", "msg": "Nome não encontrado"}), 404

@app.route('/unbind/<name>', methods=['DELETE'])
def unbind(name):
    if name in registry:
        del registry[name]
        print(f"[NameService] UNBIND: {name}")
        return jsonify({"status": "ok"})
    return jsonify({"status": "erro", "msg": "Nome não encontrado"}), 404

@app.route('/register', methods=['POST'])
def register_type():
    data = request.json
    name = data.get('name')
    tipo = data.get('type')
    
    if name not in registry:
        return jsonify({"status": "erro", "msg": "Nome não registrado (faça bind primeiro)"}), 404
    
    registry[name]['type'] = tipo
    print(f"[NameService] REGISTER: {name} é do tipo '{tipo}'")
    return jsonify({"status": "ok"})

@app.route('/discover/<tipo>', methods=['GET'])
def discover(tipo):
    result = []
    for name, info in registry.items():
        if info.get('type') == tipo:
            result.append({"name": name, "address": info['address']})
    print(f"[NameService] DISCOVER: Tipo '{tipo}' encontrou {len(result)} instâncias")
    return jsonify(result)

if __name__ == '__main__':
    print(f"[NameService] Rodando na porta {NAME_SERVER_PORT}...")
    app.run(host='0.0.0.0', port=NAME_SERVER_PORT)