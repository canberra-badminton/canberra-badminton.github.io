# 自动检查各俱乐部页面有没有变动，结果写进 status.json
import datetime, hashlib, json, pathlib, re
from playwright.sync_api import sync_playwright
from zoneinfo import ZoneInfo

html = pathlib.Path("index.html").read_text(encoding="utf-8")
base = re.search(r'const A = "([^"]+)"', html).group(1)
clubs = re.findall(r'^\s*(\w+):\s*\["[^"]*", "[^"]*", (A\+)?"([^"]+)"', html, re.M)
clubs = [c for c in clubs if c[1] or c[2].startswith("http")]  # 排除场地列表
path = pathlib.Path("status.json")
old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
today = datetime.datetime.now(ZoneInfo("Australia/Sydney")).date().isoformat()
result, failed = old.get("clubs", {}), []
tickets = json.loads(pathlib.Path("admin.json").read_text(encoding="utf-8")).get("tickets", {})
WORDS = r"sold out|fully booked|cancell?ed|closed|recess|no session|resum|停场"
browser = sync_playwright().start().chromium.launch()
tab = browser.new_page()  # 像顾客一样用浏览器打开，只看不买

for key, prefix, url in clubs:
    try:
        link = tickets.get(key) or (base if prefix else "") + url
        res = tab.goto(link, timeout=45000)
        if not res or not res.ok:
            raise RuntimeError("打不开")
        tab.wait_for_timeout(4000)
        page = " ".join(tab.inner_text("body").split())
        digest = hashlib.sha256(page.encode()).hexdigest()
        info = result.setdefault(key, {})
        if info.get("hash") and info["hash"] != digest:
            info["changed"] = today
        info["hash"] = digest
        m = re.search(WORDS, page, re.I)
        info["hint"] = page[max(0, m.start() - 60):m.end() + 60] if m else ""
    except Exception as e:
        print(key, e)
        failed.append(key)

if not clubs or len(failed) == len(clubs):
    raise SystemExit("一个页面都没读到，保留原来的 status.json")
path.write_text(json.dumps({"checked": today, "failed": failed, "clubs": result}, ensure_ascii=False, indent=1), encoding="utf-8")
print("检查了", len(clubs), "个，失败", len(failed))
