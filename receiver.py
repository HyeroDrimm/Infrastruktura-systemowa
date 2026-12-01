from flask import Flask, request
import json
import time
import redis

app = Flask(__name__)
r = redis.Redis(host="redis", decode_responses=True)


def log(text):
    text = time.strftime("%H:%M:%S ") + text
    print(text)


@app.route("/receive", methods=["POST"])
def receive():
    msg = request.json
    log("Got from firewall: " + msg["text"])
    r.rpush("received", json.dumps(msg))
    return {"msg": "OK"}


@app.route("/history")
def history():
    return [json.loads(m) for m in r.lrange("received", 0, -1)]


@app.route("/")
def page():
    return """
        <h1>Receiver</h1>
        <h3>Received messages</h3>
        <pre id="received">waiting for messages...</pre>

        <script>
            setInterval(async () => {
                const msgs = await (await fetch('/history')).json();
                document.getElementById('received').textContent = msgs.length
                    ? msgs.map(m => `${m.time}  ${m.text}`).join('\\n')
                    : 'waiting for messages...';
            }, 1000);
        </script>
    """


app.run(host="0.0.0.0", port=5002)
