from flask import Flask, request
import json
import time
import redis
import requests

app = Flask(__name__)
r = redis.Redis(host="redis", decode_responses=True)
FIREWALL = "http://firewall:5001"


def log(text):
    text = time.strftime("%H:%M:%S ") + text
    print(text)


@app.route("/send", methods=["POST"])
def send():
    text = request.json.get("text", "").strip()
    if not text:
        return {"error": "empty message"}, 400

    msg = {"time": time.strftime("%H:%M:%S"), "text": text}
    log("Sending to firewall: " + text)
    try:
        res = requests.post(FIREWALL + "/filter", json=msg, timeout=5).json()
        msg["status"] = "delivered" if res.get("delivered") else "firewall ok, receiver down"
    except Exception:
        log("Firewall not answering")
        msg["status"] = "firewall down"

    r.rpush("sent", json.dumps(msg))
    return msg


@app.route("/history")
def history():
    return [json.loads(m) for m in r.lrange("sent", 0, -1)]


@app.route("/")
def page():
    return """
        <h1>Sender</h1>
        <form id="form">
            <input id="text" size="60" placeholder="type a message" autofocus>
            <button>Send</button>
        </form>

        <h3>Sent messages</h3>
        <pre id="sent">nothing yet</pre>

        <script>
            document.getElementById('form').onsubmit = async (e) => {
                e.preventDefault();
                const input = document.getElementById('text');
                if (!input.value.trim()) return;
                await fetch('/send', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({text: input.value})
                });
                input.value = '';
                refresh();
            };

            async function refresh() {
                const msgs = await (await fetch('/history')).json();
                document.getElementById('sent').textContent = msgs.length
                    ? msgs.map(m => `${m.time}  ${m.text}   [${m.status}]`).join('\\n')
                    : 'nothing yet';
            }

            refresh();
            setInterval(refresh, 1000);
        </script>
    """


app.run(host="0.0.0.0", port=5000)
