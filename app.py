from flask import Flask, request, jsonify
import hashlib, time, json
from ecdsa import SigningKey, VerifyingKey, SECP256k1

app = Flask(__name__)

# =========================
# 🌐 STORAGE
# =========================
chain = []
mempool = {}
wallets = {}

COIN_NAME = "SpaceCoin"
DIFFICULTY = 4
REWARD = 10


# =========================
# 🔐 WALLET SYSTEM
# =========================
@app.route("/wallet/create", methods=["GET"])
def create_wallet():
    sk = SigningKey.generate(curve=SECP256k1)
    vk = sk.get_verifying_key()

    private_key = sk.to_string().hex()
    public_key = vk.to_string().hex()
    address = hashlib.sha256(public_key.encode()).hexdigest()

    wallets[address] = {
        "private_key": private_key,
        "public_key": public_key,
        "balance": 0
    }

    return jsonify({
        "address": address,
        "private_key": private_key,
        "public_key": public_key
    })


# =========================
# ✍️ SIGN TRANSACTION
# =========================
def verify_signature(pub_key_hex, message, signature_hex):
    try:
        vk = VerifyingKey.from_string(
            bytes.fromhex(pub_key_hex),
            curve=SECP256k1
        )
        return vk.verify(bytes.fromhex(signature_hex), message.encode())
    except:
        return False


# =========================
# 💸 CREATE TRANSACTION
# =========================
@app.route("/tx", methods=["POST"])
def create_tx():
    data = request.json

    sender = data["sender"]
    receiver = data["receiver"]
    amount = data["amount"]
    signature = data["signature"]
    public_key = data["public_key"]

    message = f"{sender}->{receiver}:{amount}"

    if not verify_signature(public_key, message, signature):
        return jsonify({"error": "Invalid signature"}), 400

    tx_id = hashlib.sha256(message.encode()).hexdigest()

    mempool[tx_id] = {
        "sender": sender,
        "receiver": receiver,
        "amount": amount,
        "signature": signature
    }

    return jsonify({"status": "Transaction added", "tx_id": tx_id})


# =========================
# ⛏️ PROOF OF WORK MINING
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

        block_hash = hashlib.sha256(
            json.dumps(block, sort_keys=True).encode()
        ).hexdigest()

        if block_hash.startswith(target):
            block["hash"] = block_hash
            return block

        nonce += 1


@app.route("/mine", methods=["GET"])
def mine():
    global mempool

    reward_tx = {
        "sender": "SYSTEM",
        "receiver": "miner",
        "amount": REWARD
    }

    transactions = list(mempool.values())
    transactions.append(reward_tx)

    prev_hash = chain[-1]["hash"] if chain else "0"

    block = mine_block(transactions, prev_hash)
    chain.append(block)

    mempool = {}

    return jsonify({
        "message": "Block mined",
        "block": block
    })


# =========================
# 🔗 BLOCKCHAIN
# =========================
@app.route("/chain", methods=["GET"])
def get_chain():
    return jsonify(chain)


@app.route("/")
def home():
    return {
        "coin": COIN_NAME,
        "status": "SpaceCoin Full Node Running",
        "features": [
            "Wallet creation",
            "Signed transactions",
            "Mempool",
            "Proof of Work mining",
            "Blockchain storage"
        ]
    }


# =========================
# 🚀 RUN (Render uses gunicorn)
# =========================
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)