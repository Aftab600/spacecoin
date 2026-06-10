from flask import Flask, request, jsonify
import hashlib, time, json, requests
from ecdsa import SigningKey, VerifyingKey, SECP256k1

app = Flask(__name__)

# =========================
# 🌐 GLOBAL STATE
# =========================
chain = []
mempool = {}
peers = set()
wallets = {}

COIN_NAME = "SpaceCoin"
DIFFICULTY = 4
REWARD = 10


# =========================
# 🔐 WALLET SYSTEM
# =========================
@app.route("/wallet/create")
def create_wallet():
    sk = SigningKey.generate(curve=SECP256k1)
    vk = sk.get_verifying_key()

    private_key = sk.to_string().hex()
    public_key = vk.to_string().hex()
    address = hashlib.sha256(public_key.encode()).hexdigest()

    wallets[address] = {"balance": 0}

    return jsonify({
        "address": address,
        "private_key": private_key,
        "public_key": public_key
    })


# =========================
# 🔗 PEER SYSTEM (P2P CORE)
# =========================
@app.route("/peers/add", methods=["POST"])
def add_peer():
    peer = request.json["peer"]
    peers.add(peer)
    return jsonify({"status": "peer added", "peer": peer})


@app.route("/peers")
def get_peers():
    return jsonify(list(peers))


# =========================
# 📡 BROADCAST HELPERS
# =========================
def broadcast_block(block):
    for peer in peers:
        try:
            requests.post(peer + "/receive_block", json=block)
        except:
            pass


def broadcast_tx(tx):
    for peer in peers:
        try:
            requests.post(peer + "/receive_tx", json=tx)
        except:
            pass


# =========================
# 💸 TRANSACTIONS
# =========================
@app.route("/tx", methods=["POST"])
def add_tx():
    tx = request.json
    tx_id = hashlib.sha256(str(tx).encode()).hexdigest()
    mempool[tx_id] = tx

    broadcast_tx(tx)
    return {"status": "tx added", "id": tx_id}


@app.route("/receive_tx", methods=["POST"])
def receive_tx():
    tx = request.json
    tx_id = hashlib.sha256(str(tx).encode()).hexdigest()
    mempool[tx_id] = tx
    return {"status": "tx received"}


# =========================
# ⛏️ MINING (PROOF OF WORK)
# =========================
def mine_block(transactions, prev_hash):
    nonce = 0
    target = "0" * DIFFICULTY

    while True:
        block = {
            "index": len(chain),
            "timestamp": time.time(),
            "transactions": transactions,
            "prev_hash": prev_hash,
            "nonce": nonce,
            "coin": COIN_NAME
        }

        h = hashlib.sha256(
            json.dumps(block, sort_keys=True).encode()
        ).hexdigest()

        if h.startswith(target):
            block["hash"] = h
            return block

        nonce += 1


@app.route("/mine")
def mine():
    global mempool

    reward = {
        "sender": "SYSTEM",
        "receiver": "miner",
        "amount": REWARD
    }

    txs = list(mempool.values())
    txs.append(reward)

    prev = chain[-1]["hash"] if chain else "0"

    block = mine_block(txs, prev)
    chain.append(block)
    mempool = {}

    broadcast_block(block)

    return jsonify(block)


# =========================
# 📥 RECEIVE BLOCK (P2P CORE)
# =========================
@app.route("/receive_block", methods=["POST"])
def receive_block():
    block = request.json

    # simple validation
    if len(chain) == 0 or block["prev_hash"] == chain[-1]["hash"]:
        chain.append(block)
        return {"status": "block accepted"}

    return {"status": "rejected"}


# =========================
# 🔄 CHAIN SYNC (CONSENSUS)
# =========================
@app.route("/sync")
def sync():
    global chain

    longest = chain

    for peer in peers:
        try:
            r = requests.get(peer + "/chain").json()
            if len(r) > len(longest):
                longest = r
        except:
            pass

    chain = longest
    return {"status": "synced"}


# =========================
# 🔗 CHAIN
# =========================
@app.route("/chain")
def get_chain():
    return jsonify(chain)


# =========================
# 🌐 HOME
# =========================
@app.route("/")
def home():
    return {
        "coin": COIN_NAME,
        "status": "SpaceCoin P2P Network Running",
        "features": [
            "Wallet system",
            "Mining (PoW)",
            "P2P peers",
            "Broadcast system",
            "Chain sync"
        ]
    }


# =========================
# 🚀 RUN
# =========================
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)