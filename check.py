# 自动检查各俱乐部页面有没有变动，结果写进 status.json
import datetime, hashlib, json, pathlib, re, urllib.request
from zoneinfo import ZoneInfo

html = pathlib.Path("index.html").read_text(encoding="utf-8")
base = re.search(r'const A = "([^"]+)"', html).group(1)
clubs = re.findall(r'^\s*(\w+):\s*\["[^"]*", "[^"]*", (A\+)?"([^"]+)"', html, re.M)
clubs = [c for c in clubs if c[1] or c[2].startswith("http")]  # 排除场地列表
path = pathlib.Path("status.json")
old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
today = datetime.datetime.now(ZoneInfo("Australia/Sydney")).date().isoformat()
result, failed = old.get("clubs", {}), []

for key, prefix, url in clubs:
    try:
        req = urllib.request.Request((base if prefix else "") + url, headers={"User-Agent": "Mozilla/5.0"})
        page = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")
        page = re.sub(r"(?s)<(script|style|noscript)\b.*?</\1>|<[^>]+>", " ", page)
        digest = hashlib.sha256(" ".join(page.split()).encode()).hexdigest()
        info = result.setdefault(key, {})
        if info.get("hash") and info["hash"] != digest:
            info["changed"] = today
        info["hash"] = digest
    except Exception as e:
        print(key, e)
        failed.append(key)

if not clubs or len(failed) == len(clubs):
    raise SystemExit("一个页面都没读到，保留原来的 status.json")
path.write_text(json.dumps({"checked": today, "failed": failed, "clubs": result}, ensure_ascii=False, indent=1), encoding="utf-8")
print("检查了", len(clubs), "个，失败", len(failed))
