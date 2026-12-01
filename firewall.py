from flask import Flask, request
import json
import os
import re
import time
import redis
import requests

app = Flask(__name__)
r = redis.Redis(host="redis", decode_responses=True)
RECEIVER = "http://receiver:5002"

# words to block, can be changed in docker-compose.yml
BANNED = [w.strip().lower() for w in os.environ.get("BANNED_WORDS", "").split(",") if w.strip()]


def log(text):
    text = time.strftime("%H:%M:%S ") + text
    print(text)


def censor(text):
    """Replace whole banned words with asterisks, return new text and list of replaced words."""
    replaced = []

    def hide(match):
        replaced.append(match.group(0))
        return "*" * len(match.group(0))

    # \b makes sure only whole words match, so "class" is not hit by "ass"
    for word in BANNED:
        text = re.sub(r"\b" + re.escape(word) + r"\b", hide, text, flags=re.IGNORECASE)
    return text, replaced


@app.route("/filter", methods=["POST"])
def filter_msg():
    msg = request.json
    clean, replaced = censor(msg["text"])
    log(f"Got: {msg['text']!r} -> {clean!r} (replaced: {replaced})")

    out = {"time": msg["time"], "text": clean}
    try:
        requests.post(RECEIVER + "/receive", json=out, timeout=5)
        delivered = True
    except Exception:
        log("Receiver not answering")
        delivered = False

    # save everything that went through, with info what was replaced
    r.rpush("firewall", json.dumps({
        "time": msg["time"],
        "original": msg["text"],
        "filtered": clean,
        "replaced": replaced,
        "delivered": delivered,
    }))
    return {"delivered": delivered, "replaced": replaced}


@app.route("/history")
def history():
    return [json.loads(m) for m in r.lrange("firewall", 0, -1)]


@app.route("/")
def page():
    return """
        <h1>Firewall</h1>
        <p>Banned words: <b id="banned"></b></p>
        <h3>Filtered messages</h3>
        <pre id="log">nothing yet</pre>

        <script>
            document.getElementById('banned').textContent = %s.join(', ') || '(none)';

            setInterval(async () => {
                const msgs = await (await fetch('/history')).json();
                document.getElementById('log').textContent = msgs.length
                    ? msgs.map(m => `${m.time}  ${m.original}\\n          -> ${m.filtered}\\n          replaced: ${m.replaced.join(', ') || '-'}`).join('\\n\\n')
                    : 'nothing yet';
            }, 1000);
        </script>
    """ % json.dumps(BANNED)


app.run(host="0.0.0.0", port=5001)
