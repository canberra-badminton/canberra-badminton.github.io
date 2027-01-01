# 像顾客一样打开 ANU 公开的空位页，读取羽毛球场傍晚剩余数量，写进 courts.json
import datetime, json, pathlib
from zoneinfo import ZoneInfo
from playwright.sync_api import sync_playwright

# 按“第几列”对应日期（页面按钮里写的星期几和表头对不上，不能用）
READ = """() => {
  const heads = [...document.querySelectorAll('.timetable__header-item')].map(e => e.innerText.trim().replace(/\\s+/g, ' '));
  const rows = [...document.querySelectorAll('.facility__row')].filter(r => r.querySelector('.facility__side-time'))
    .map(r => [r.querySelector('.facility__side-time').innerText.trim(),
      [...r.querySelectorAll('.facility__list')].map(c => {
        const m = (c.querySelector('button')?.getAttribute('aria-label') || '').match(/(\\d+) spaces? left/);
        return m ? +m[1] : 0; })]);
  return {heads, rows};
}"""
now = datetime.datetime.now(ZoneInfo("Australia/Sydney"))

def to_date(text):  # "Fri 1 Jan" → 2027-01-01
    _, d, m = text.split()[:3]
    options = [datetime.datetime.strptime(f"{d} {m} {y}", "%d %b %Y").date() for y in (now.year - 1, now.year, now.year + 1)]
    return min(options, key=lambda x: abs((x - now.date()).days)).isoformat()

def parse(data, days):
    assert len(data["heads"]) == 7 and data["rows"], "页面结构变了"
    for time, counts in data["rows"]:
        t = datetime.datetime.strptime(time, "%I:%M %p").strftime("%H:%M")
        for head, n in zip(data["heads"], counts):
            days.setdefault(to_date(head), {})[t] = n

def main():
    days = {}
    with sync_playwright() as p:
        tab = p.chromium.launch().new_page(viewport={"width": 1400, "height": 1000}, timezone_id="Australia/Sydney")
        tab.goto("https://portal.anu-sport.com.au/ResourceAvailability", timeout=60000)
        tab.locator(".facility__btn", has_text="Badminton Courts").click(timeout=30000)
        tab.locator(".facility__btn-group", has_text="Evening").click()
        for week in range(2):  # 最多能提前 14 天订
            tab.wait_for_timeout(4000)
            parse(tab.evaluate(READ), days)
            if week == 0:
                try:
                    for _ in range(7):
                        tab.locator(".timetable__btn--right").first.click(timeout=8000)
                        tab.wait_for_timeout(1500)
                except Exception as e:
                    # 翻不了页就只保存第一周，同时打印页面上的箭头，方便排查
                    print("翻页失败：", str(e)[:600])
                    print(tab.evaluate("() => [...document.querySelectorAll('.timetable__btn')].map(b => b.outerHTML.slice(0, 200))"))
                    break
    pathlib.Path("courts.json").write_text(json.dumps({"checked": now.strftime("%Y-%m-%d %H:%M"), "days": days}))
    print("读到", len(days), "天")

if __name__ == "__main__":
    main()
