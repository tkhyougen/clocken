"""Chrome を DevTools Protocol で操作して PWA / オフラインを検証する（開発用）"""
import json, subprocess, time, urllib.request, tempfile, sys, os
import websocket
sys.stdout.reconfigure(encoding="utf-8")

C = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
PORT = 9333
URL = "http://127.0.0.1:8765/index.html"
prof = tempfile.mkdtemp()
proc = subprocess.Popen([C, "--headless=new", "--disable-gpu", f"--remote-debugging-port={PORT}",
                         f"--user-data-dir={prof}", "--remote-allow-origins=*", "--window-size=480,900", "about:blank"],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(3)
tabs = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json"))
ws = websocket.create_connection([t for t in tabs if t["type"] == "page"][0]["webSocketDebuggerUrl"], timeout=30)
_id = 0
errors = []

def send(method, **params):
    global _id
    _id += 1
    ws.send(json.dumps({"id": _id, "method": method, "params": params}))
    while True:
        m = json.loads(ws.recv())
        if m.get("method") == "Runtime.exceptionThrown":
            errors.append(m["params"]["exceptionDetails"].get("exception", {}).get("description", "?")[:200])
        if m.get("id") == _id:
            return m.get("result", {})

def js(expr, await_=False):
    r = send("Runtime.evaluate", expression=expr, returnByValue=True, awaitPromise=await_)
    if "exceptionDetails" in r:
        return "EXC: " + str(r["exceptionDetails"].get("exception", {}).get("description", ""))[:200]
    return r.get("result", {}).get("value")

def goto(url, wait=2.5):
    send("Page.navigate", url=url)
    time.sleep(wait)

send("Page.enable"); send("Runtime.enable"); send("Network.enable")
def shot(name):
    r = send("Page.captureScreenshot", format="png")
    import base64
    open(os.path.join(os.path.dirname(__file__), name), "wb").write(base64.b64decode(r["data"]))

try:
    # ---- 1. 初回ロード + SW 登録 ----
    goto(URL, 4)
    print("SW登録:", js("navigator.serviceWorker.getRegistration().then(r=>!!r)", True))
    time.sleep(2)
    print("SW状態:", js("navigator.serviceWorker.ready.then(r=>r.active&&r.active.state)", True))
    print("キャッシュ件数:", js("caches.keys().then(async ks=>{const c=await caches.open(ks[0]);return ks[0]+':'+(await c.keys()).length})", True))
    print("manifest:", js("fetch('manifest.webmanifest').then(r=>r.json()).then(j=>j.short_name+'/'+j.icons.length+'icons')", True))
    print("Leaflet(同梱)読込:", js("typeof L!=='undefined'&&L.version"))

    # ---- 2. 再読み込みしてSWが制御していること ----
    goto(URL, 3)
    print("SW制御中:", js("!!navigator.serviceWorker.controller"))

    # ---- 3. オフライン ----
    send("Network.emulateNetworkConditions", offline=True, latency=0, downloadThroughput=0, uploadThroughput=0)
    goto(URL + "?at=2026-12-05T19:30", 3)
    print("[offline] タイトル:", js("document.title"))
    print("[offline] アクト数:", js("document.querySelectorAll('.act').length"))
    print("[offline] オフライン帯:", js("document.getElementById('netBar').classList.contains('show')"))
    goto(URL + "?at=2026-12-05T19:30&tab=map", 3)
    print("[offline] 地図画像:", js("(()=>{const i=document.querySelector('#map img.leaflet-image-layer');return i?i.complete&&i.naturalWidth:null})()"))
    print("[offline] 地図ピン数:", js("document.querySelectorAll('#map .pin').length"))
    shot("shot_offline_map.png")

    # ---- 4. 為替/天気のオフライン動作 ----
    goto(URL + "?tab=fx", 3)
    print("[offline] 為替表示:", js("document.getElementById('fxRate').innerText"))
    print("JSエラー:", errors[:5])
finally:
    try: ws.close()
    except Exception: pass
    proc.terminate()
