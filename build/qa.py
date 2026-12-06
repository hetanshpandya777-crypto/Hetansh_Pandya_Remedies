"""Headless-Chrome QA: unlock with the passphrase, visit routes, screenshot, report console errors.
Usage: qa.py <base-url> <outdir> [width] [route ...]"""
import json, os, sys, time, subprocess, base64, urllib.request, tempfile
import websocket
sys.stdout.reconfigure(encoding="utf-8")
base, out = sys.argv[1], sys.argv[2]; width = int(sys.argv[3]) if len(sys.argv) > 3 else 1440
routes = sys.argv[4:] or ["/"]
os.makedirs(out, exist_ok=True)
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pw = open(os.path.join(REPO, "private", "passphrase.txt"), encoding="utf-8").read().strip()
prof = tempfile.mkdtemp(prefix="qa-chrome-")
port = 9333 + width % 100
chrome = subprocess.Popen([r"C:\Program Files\Google\Chrome\Application\chrome.exe", "--headless=new", f"--remote-debugging-port={port}",
                           f"--user-data-dir={prof}", "--no-first-run", "--hide-scrollbars", "--ignore-gpu-blocklist", "--enable-unsafe-swiftshader", *os.environ.get("QA_FLAGS", "").split(), f"--window-size={width},1000", "about:blank"])
for _ in range(50):
    try:
        tabs = json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json")); break
    except Exception: time.sleep(0.2)
ws_url = [t for t in tabs if t["type"] == "page"][0]["webSocketDebuggerUrl"]
ws = websocket.create_connection(ws_url, timeout=60); mid = [0]; errors = []
def call(method, **params):
    mid[0] += 1; ws.send(json.dumps({"id": mid[0], "method": method, "params": params}))
    while True:
        m = json.loads(ws.recv())
        if m.get("method") == "Runtime.exceptionThrown": errors.append(m["params"]["exceptionDetails"].get("exception", {}).get("description", "?")[:300])
        if m.get("method") == "Runtime.consoleAPICalled" and m["params"]["type"] in ("error", "warning"):
            errors.append("console: " + " ".join(str(a.get("value", a.get("description", ""))) for a in m["params"]["args"])[:300])
        if m.get("method") == "Log.entryAdded" and m["params"]["entry"]["level"] in ("error",): errors.append("log: " + m["params"]["entry"]["text"][:300])
        if m.get("id") == mid[0]: return m.get("result", {})
def ev(expr):
    r = call("Runtime.evaluate", expression=expr, awaitPromise=True, returnByValue=True)
    return r.get("result", {}).get("value")
call("Runtime.enable"); call("Log.enable"); call("Page.enable")
call("Emulation.setDeviceMetricsOverride", width=width, height=1000, deviceScaleFactor=1, mobile=width < 700)
call("Page.navigate", url=base); time.sleep(2.5)
if os.environ.get("QA_LOCK"):
    time.sleep(2); open(os.path.join(out, f"{width}_lock.png"), "wb").write(base64.b64decode(call("Page.captureScreenshot", format="png")["data"]))
ev(f"document.getElementById('pw').value={json.dumps(pw)}; document.getElementById('lockForm').requestSubmit(); 1")
for _ in range(80):
    if ev("!document.getElementById('app').hidden"): break
    time.sleep(0.25)
print("unlocked:", ev("!document.getElementById('app').hidden"), "| lock error:", ev("document.getElementById('lockErr').textContent"))
for i, r in enumerate(routes):
    ev(f"location.hash={json.dumps('#' + r)}; 1"); time.sleep(float(os.environ.get("QA_WAIT", "1.2")))
    if r.startswith("/search"): time.sleep(1.5)
    info = ev("JSON.stringify({h1:(document.querySelector('#view h1')||{}).textContent, len:document.getElementById('view').innerText.length, y:scrollY})")
    shot = call("Page.captureScreenshot", format="png", captureBeyondViewport=False)
    fn = os.path.join(out, f"{width}_{i:02d}.png"); open(fn, "wb").write(base64.b64decode(shot["data"]))
    print(f"{r:45s} {info}")
print("ERRORS:", errors if errors else "none")
ws.close(); chrome.terminate()
