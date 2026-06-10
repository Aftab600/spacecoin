from flask import Flask, request, jsonify
import hashlib, time

app = Flask(__name__)

chain = []
mempool = []

COIN_NAME = "SpaceCoin"
REWARD = 10
DIFFICULTY = 4


def hash_block(block):
    return hashlib.sha256(str(block).encode()).hexdigest()


def create_block(transactions):
    block = {
        "index": len(chain),
        "timestamp": time.time(),
        "coin": COIN_NAME,
        "transactions": transactions,
        "previous_hash": chain[-1]["hash"] if chain else "0"
    }

    nonce = 0
    target = "0" * DIFFICULTY

    while True:
        block["nonce"] = nonce
        block_hash = hash_block(block)

        if block_hash.startswith(target):
            block["hash"] = block_hash
            return block

        nonce += 1


@app.route("/")
def home():
    return f"🚀 {COIN_NAME} Node Running"


@app.route("/chain")
def get_chain():
    return jsonify(chain)


@app.route("/tx", methods=["POST"])
def add_transaction():
    mempool.append(request.json)
    return {"status": "Transaction added to SpaceCoin mempool"}


@app.route("/mine")
def mine():
    reward_tx = {
        "from": "SYSTEM",
        "to": "miner",
        "amount": REWARD,
        "coin": COIN_NAME
    }

    mempool.append(reward_tx)

    block = create_block(mempool.copy())
    chain.append(block)
    mempool.clear()

    return {
        "message": "Block mined successfully",
        "coin": COIN_NAME,
        "block": block
    }


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)