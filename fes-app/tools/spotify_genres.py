"""
Spotify Web API から「アーティストURL」と「ジャンル」を取得し、
../spotify-data.js を生成するスクリプト（1回だけ実行すればOK）。

準備:
 1) https://developer.spotify.com/dashboard で App を作成（無料）
 2) Client ID / Client Secret を控える
 3) PowerShell で:
      $env:SPOTIFY_CLIENT_ID="xxxx"
      $env:SPOTIFY_CLIENT_SECRET="yyyy"
      python tools\spotify_genres.py

出力:
 - spotify-data.js   … index.html が自動で読み込む（URLとジャンルを上書き）
 - spotify_report.txt … 「名前が完全一致しなかった」アーティスト。目視で確認してください
"""
import base64, json, os, re, sys, time, unicodedata, urllib.parse, urllib.request, urllib.error

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

CID = os.environ.get("SPOTIFY_CLIENT_ID") or (sys.argv[1] if len(sys.argv) > 1 else "")
SEC = os.environ.get("SPOTIFY_CLIENT_SECRET") or (sys.argv[2] if len(sys.argv) > 2 else "")
if not CID or not SEC:
    sys.exit("SPOTIFY_CLIENT_ID / SPOTIFY_CLIENT_SECRET を環境変数で指定してください")

# ---- index.html から出演者を読む ----
html = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
block = re.search(r"const SLOT_TEXT = \{(.*?)\n\};", html, re.S).group(1)
artists = {}  # 表示名 -> 検索名
for line in block.splitlines():
    m = re.match(r"^(\d)\|(\d\d:\d\d)\|(\d\d:\d\d)\|([^|]+)\|([^|]+)(?:\|(.*))?$", line.strip())
    if not m or m.group(5) == "FAMILY":
        continue
    name, q = m.group(4), (m.group(6) or "").strip()
    artists[name] = q or re.sub(r"\(.*?\)", "", name).strip()

# ---- 認証 ----
def token():
    req = urllib.request.Request(
        "https://accounts.spotify.com/api/token",
        data=b"grant_type=client_credentials",
        headers={"Authorization": "Basic " + base64.b64encode(f"{CID}:{SEC}".encode()).decode(),
                 "Content-Type": "application/x-www-form-urlencoded"})
    return json.load(urllib.request.urlopen(req, timeout=20))["access_token"]

TOK = token()

def api(url):
    for _ in range(5):
        try:
            req = urllib.request.Request(url, headers={"Authorization": "Bearer " + TOK})
            return json.load(urllib.request.urlopen(req, timeout=20))
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(int(e.headers.get("Retry-After", "3")) + 1)
                continue
            raise
    raise RuntimeError("retry exceeded")

def norm(s):
    s = unicodedata.normalize("NFKC", s).lower()
    return re.sub(r"[^0-9a-z\u3040-\u30ff\u4e00-\u9fff]", "", s)

# ---- ジャンル → アプリのカテゴリ ----
RULES = [
    ("HIPHOP",     ["hip hop", "rap", "trap", "drill", "grime"]),
    ("ELECTRONIC", ["techno", "house", "electro", "edm", "dance", "trance", "dubstep", "drum and bass",
                    "hyperpop", "digicore", "ambient", "idm", "electronic", "dj", "bass", "garage", "club"]),
    ("JAZZ",       ["jazz", "bossa", "fusion"]),
    ("INDIE",      ["indie", "bedroom", "dream pop", "shoegaze", "lo-fi", "slacker", "art pop", "chamber"]),
    ("ROCK",       ["rock", "metal", "punk", "grunge", "hardcore", "post-punk", "stoner"]),
    ("WORLD",      ["world", "latin", "afro", "reggae", "folk", "throat", "flamenco", "celtic", "cumbia"]),
    ("POP",        ["pop", "r&b", "soul", "cantopop", "mandopop", "k-pop", "singer-songwriter", "idol", "j-pop"]),
]
def categorize(genres):
    score = {}
    for g in genres:
        g = g.lower()
        for cat, kws in RULES:
            if any(k in g for k in kws):
                score[cat] = score.get(cat, 0) + 1
    if not score:
        return None
    order = [c for c, _ in RULES]
    return sorted(score, key=lambda c: (-score[c], order.index(c)))[0]

out, report = {}, []
for i, (name, q) in enumerate(artists.items(), 1):
    try:
        url = "https://api.spotify.com/v1/search?type=artist&limit=5&q=" + urllib.parse.quote(q)
        items = api(url).get("artists", {}).get("items", [])
    except Exception as e:
        print(f"[{i}/{len(artists)}] {name}: ERROR {e}")
        report.append(f"ERROR   {name} : {e}")
        continue
    exact = [a for a in items if norm(a["name"]) == norm(q)]
    pick = exact[0] if exact else None
    if pick:
        genres = pick.get("genres", [])  # 仕様変更で空の場合あり
        out[name] = {"url": pick["external_urls"]["spotify"], "genres": genres,
                     "cat": categorize(genres), "matched": pick["name"]}
        print(f"[{i}/{len(artists)}] OK   {name} -> {pick['name']} {genres[:3]}")
    else:
        cands = ", ".join(f'{a["name"]}({a["external_urls"]["spotify"]})' for a in items[:3]) or "候補なし"
        report.append(f"UNSURE  {name} (検索語 {q}) 候補: {cands}")
        print(f"[{i}/{len(artists)}] ??   {name} -> {cands}")
    time.sleep(0.2)

with open(os.path.join(ROOT, "spotify-data.js"), "w", encoding="utf-8") as f:
    f.write("window.SPOTIFY_DATA = " + json.dumps(out, ensure_ascii=False, indent=1) + ";\n")
with open(os.path.join(ROOT, "spotify_report.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(report))
print(f"\n完了: {len(out)}件一致 / {len(report)}件要確認 → spotify-data.js, spotify_report.txt")
