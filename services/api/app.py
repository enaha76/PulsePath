from flask import Flask, jsonify
import time
import random

app = Flask(__name__)

SERVICE_NAME = "api"
BASE_LATENCY = 30  # ms


@app.route("/health")
def health():
    latency = BASE_LATENCY + random.uniform(-3, 10)
    time.sleep(latency / 1000)
    return jsonify({
        "service": SERVICE_NAME,
        "status": "healthy",
        "latency_ms": round(latency, 2),
    })


@app.route("/")
def index():
    return jsonify({"service": SERVICE_NAME, "message": "API gateway simulator"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
