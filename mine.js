// 传日程截图 → 在浏览器里识别傍晚的忙碌时段（图片不会上传到任何地方）
const SLOT0 = 17.5, SLOTS = 7; // 17:30–21:00，每格半小时
let busy = null, busyWeek = "", courts = null;
fetch("courts.json", {cache: "no-store"}).then(r => r.ok ? r.json() : null).then(j => { courts = j; draw(); }).catch(() => {});
const hm = h => Math.floor(h) + ":" + (h % 1 ? "30" : "00");
function freeBlocks(id, d){
  if (!busy || iso(dateOf(0)) !== busyWeek) return "";
  const close = d > 4 ? 19 : 21; // ANU Sport 周末 19:00 关门
  const known = courts && courts.days[id]; // {"18:00": 剩余场数, ...}
  if (id < iso(new Date())) return "";
  const q = (h, m) => String(h).padStart(2, "0") + ":" + String(m).padStart(2, "0");
  const ok = i => { const t = SLOT0 + i / 2; const h = Math.floor(t), m = t % 1 * 60;
    return t < close && !busy[d][i] && (!known || (known[q(h, m)] > 0 && known[q(h, m + 15)] > 0)); };
  let html = "";
  for (let i = 0; i < SLOTS; i++){
    if (!ok(i)) continue;
    let j = i; while (j < SLOTS && ok(j)) j++;
    const a = SLOT0 + i/2, b = SLOT0 + j/2;
    if (j - i < 2) { i = j; continue; } // ANU 最少订 60 分钟
    html += `<div data-free="${id}|${a}|${b}" style="position:absolute;cursor:pointer;z-index:1;left:1px;right:1px;top:${(a-START)*PX}px;height:${(b-a)*PX-2}px;border:2px dashed var(--acc);border-radius:6px;background:color-mix(in srgb,var(--acc) 22%,transparent);font-size:11px;font-weight:700;display:flex;align-items:flex-end">${known ? "可订" : "你有空·场地未核实"}<br>${hm(a)}–${hm(b)}</div>`;
    i = j;
  }
  return html;
}
$("shot").onchange = ev => {
  const file = ev.target.files[0]; if (!file) return;
  const img = new Image();
  img.onload = () => {
    $("dlg").innerHTML = `<p id="step">第 1 步：点<b>周一列左边缘</b>和 <b>6pm 横线</b>的交点</p><canvas style="width:100%"></canvas><form method="dialog"><button class="tool">取消</button></form>`;
    const cv = $("dlg").querySelector("canvas"), g = cv.getContext("2d", {willReadFrequently: true});
    cv.width = img.width; cv.height = img.height; g.drawImage(img, 0, 0);
    const taps = [];
    cv.onclick = e => {
      const r = cv.getBoundingClientRect();
      taps.push([(e.clientX - r.left) * cv.width / r.width, (e.clientY - r.top) * cv.height / r.height]);
      if (taps.length < 2) return $("step").innerHTML = "第 2 步：点<b>周日列右边缘</b>和 <b>9pm 横线</b>的交点";
      const [[x1, y1], [x2, y2]] = taps, w = (x2 - x1) / 7, hour = (y2 - y1) / 3;
      if (w < 5 || hour < 5) { taps.length = 0; return $("step").textContent = "位置不对，请重新点左上那个交点"; }
      busy = Array.from({length: 7}, (_, d) => Array.from({length: SLOTS}, (_, i) => {
        const px = g.getImageData(x1 + (d + .2) * w, y1 + (SLOT0 + i/2 - 18 + .08) * hour, w * .6, hour * .42).data;
        let n = 0;
        for (let k = 0; k < px.length; k += 4) if (Math.max(px[k], px[k+1], px[k+2]) - Math.min(px[k], px[k+1], px[k+2]) > 40) n++;
        return n > px.length / 4 * .2; // 彩色占两成以上 = 有安排
      }));
      busyWeek = iso(dateOf(0)); single = false; $("dlg").close(); draw();
      const n = document.querySelectorAll("[data-free]").length;
      const empty = busy.flat().filter(x => !x).length === 0;
      $("dlg").innerHTML = `<p>${n ? "找到 <b>" + n + "</b> 段可订时间（绿色块）。" : empty ? "没识别到任何空闲：两个点可能点偏了，请重新上传。" : "这一周里，你的空闲时间和场地空位对不上。可以试试“下周”，切换后要重新上传。"}</p><form method="dialog"><button class="tool">知道了</button></form>`;
      $("dlg").showModal();
    };
    $("dlg").showModal();
  };
  img.src = URL.createObjectURL(file); ev.target.value = "";
};
// 点绿色空档 → 选开始时间 → 去 ANU Sport 订场
$("week").addEventListener("click", ev => {
  const x = ev.target.closest("[data-free]"); if (!x) return;
  const [id, a, b] = x.dataset.free.split("|");
  const times = Array.from({length: (b - a) * 2 - 1}, (_, i) => hm(+a + i/2));
  $("dlg").innerHTML = `<h3>${id}</h3><p>订 1 小时，想几点开始？</p><p class="sub">${courts && courts.days[id] ? "场地数据：" + courts.checked : "场地未核实"}</p><p>${times.map(s => `<button class="tool" data-t="${s}">${s}</button>`).join(" ")}</p><div id="go"></div><form method="dialog"><button class="tool">关闭</button></form>`;
  $("dlg").showModal();
});
$("dlg").addEventListener("click", ev => {
  const s = ev.target.dataset.t; if (!s) return;
  $("go").innerHTML = `<p>已选 <b>${s}</b>。到订场页后请选同一天、同一时间（需要登录）。</p><p><a href="https://portal.anu-sport.com.au/Booking/Book" target="_blank" rel="noopener">去 ANU Sport 订场 ↗</a></p>`;
});
