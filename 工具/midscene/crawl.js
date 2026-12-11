// crawl.js —— 自动遍历：把指定页面的按钮挨个点一遍，记录每一步的结果
//
// 它替你做的：点、截图、判断"点了有没有反应"、监控崩溃
// 它不替你做：判断"这个反应对不对"
//
// 用法: node crawl.js <包名> <App名> [页面列表] [每页最多点几个]
// 例:   node crawl.js <包名> <产品名> "汇率换算,我的" 8
// 续跑: node crawl.js <包名> <产品名> "汇率换算,我的" 8 --resume   （跳过上次已点过的）

require('dotenv').config();
const { AndroidAgent, AndroidDevice, getConnectedDevices } = require('@midscene/android');
const { spawnSync } = require('child_process');
const crypto = require('crypto');
const os = require('os');
const fs = require('fs');
const path = require('path');

const PKG = process.argv[2];
const APP_NAME = process.argv[3] || PKG;
const PAGES = (process.argv[4] || '').split(',').map(function (s) { return s.trim(); }).filter(Boolean);
const MAX_PER_PAGE = parseInt(process.argv[5] || '8', 10);
// 第 6 个参数：拆包得出的「该覆盖的页面清单」json 文件（可选）
const EXPECT_FILE = process.argv[6] || '';
let expectedRoutes = [];
if (EXPECT_FILE && fs.existsSync(EXPECT_FILE)) {
  try {
    expectedRoutes = JSON.parse(fs.readFileSync(EXPECT_FILE, 'utf8'));
    if (!Array.isArray(expectedRoutes)) expectedRoutes = [];
  } catch (e) {}
}

if (!PKG || !PAGES.length) { console.log('用法: node crawl.js <包名> <App名> [页面列表] [每页最多点几个]'); process.exit(1); }

// ⛔ 危险动作黑名单 —— 命中就跳过，绝不点
const BLACKLIST = ['支付', '付款', '购买', '充值', '订阅', '续费', '删除', '清空', '重置',
                   '退出', '注销', '解绑', '卸载', '立即下单', '去支付', '确认支付', '开通会员', '恢复默认'];
const isDanger = function (n) { return BLACKLIST.some(function (b) { return String(n).indexOf(b) >= 0; }); };

const OUT = path.join(__dirname, '_crawl', APP_NAME);
const SHOTS = path.join(OUT, 'shots');
fs.mkdirSync(SHOTS, { recursive: true });

const sleep = function (ms) { return new Promise(function (r) { setTimeout(r, ms); }); };
const adb = function (args) { return spawnSync('adb', args, { maxBuffer: 150 * 1024 * 1024 }); };

// 截屏 + 算 hash。hash 变化 = 界面变了。免费，且比问模型可靠。
function snap() {
  const r = adb(['exec-out', 'screencap', '-p']);
  if (r.status !== 0 || !r.stdout || r.stdout.length < 2000) return { hash: null, buf: null };
  return { hash: crypto.createHash('md5').update(r.stdout).digest('hex'), buf: r.stdout };
}
// 文件名净化：元素名里可能有 / \ : * ? " < > | 等，直接当文件名会崩（MiMo 实测踩到）
function safeName(s) {
  var v = String(s).replace(/[\\/:*?"<>|\s]+/g, '_').replace(/_+/g, '_').replace(/^_|_$/g, '').slice(0, 60);
  return v === '' ? 'item' : v;
}
function saveShot(name, buf) {
  if (!buf) return null;
  var n = safeName(name);
  fs.writeFileSync(path.join(SHOTS, n + '.png'), buf);
  return 'shots/' + n + '.png';
}
function pressBack(n) { for (let i = 0; i < (n || 1); i++) adb(['shell', 'input', 'keyevent', '4']); }

// 从控件树里取底部导航的坐标（免费，不用调模型）
// 返回 { '首页': {x,y}, '汇率换算': {x,y}, ... }
function getNavPoints() {
  adb(['shell', 'uiautomator', 'dump', '/sdcard/_nav.xml']);
  const tmp = path.join(os.tmpdir(), '_nav.xml');
  adb(['pull', '/sdcard/_nav.xml', tmp]);
  let xml = '';
  try { xml = fs.readFileSync(tmp, 'utf8'); } catch (e) { return {}; }
  const out = {};
  const re = /<node[^>]*>/g;
  let m;
  while ((m = re.exec(xml))) {
    const tag = m[0];
    const id = (tag.match(/resource-id="([^"]*)"/) || [])[1] || '';
    if (!/tab/i.test(id)) continue;                       // uni-app 的 tab 节点 id 含 tabIV / tabTV
    const text = (tag.match(/text="([^"]*)"/) || [])[1] || '';
    const b = tag.match(/bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"/);
    if (!text || !b) continue;
    out[text] = {
      x: Math.round((+b[1] + +b[3]) / 2),
      y: Math.round((+b[2] + +b[4]) / 2),
    };
  }
  return out;
}

// ★ 核心优化：dump 一次控件树，同时拿到「页面路由」和「文字→坐标索引」
//   索引建好后，点击元素可以直接查坐标，不用调模型（8 秒 → 0.1 秒）
let textIndex = {};

function refreshPageInfo() {
  adb(['shell', 'uiautomator', 'dump', '/sdcard/_rt.xml']);
  const tmp = path.join(os.tmpdir(), '_rt.xml');
  adb(['pull', '/sdcard/_rt.xml', tmp]);
  let xml = '';
  try { xml = fs.readFileSync(tmp, 'utf8'); } catch (e) { textIndex = {}; return null; }

  const m = xml.match(/text="(pages\/[^"]+)"/);
  const route = m ? m[1].replace(/\[\d+\]$/, '') : null;

  const idx = {};
  const re = /<node[^>]*>/g;
  let n;
  while ((n = re.exec(xml))) {
    const tag = n[0];
    const txt = (((tag.match(/text="([^"]*)"/) || [])[1]) ||
                 ((tag.match(/content-desc="([^"]*)"/) || [])[1]) || '').trim();
    if (!txt) continue;
    const b = tag.match(/bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"/);
    if (!b) continue;
    const w = +b[3] - +b[1], h = +b[4] - +b[2];
    if (w <= 0 || h <= 0) continue;
    idx[txt] = { x: Math.round((+b[1] + +b[3]) / 2), y: Math.round((+b[2] + +b[4]) / 2), w: w, h: h };
  }
  textIndex = idx;
  return { route: route, count: Object.keys(idx).length };
}

// 在索引里查这个描述对应的元素；查不到返回 null（那就得调模型）
function lookupText(desc) {
  const d = String(desc).trim();
  if (textIndex[d]) return textIndex[d];
  const q = d.match(/[""「」'']([^""「」'']+)[""「」'']/);       // 描述里引号包住的词
  if (q && textIndex[q[1]]) return textIndex[q[1]];
  // ★ 分词匹配：元素名常是 "港币 HKD" 这种合成串，而控件树里是分开的节点
  const parts = d.split(/[\s,，、·\/|]+/).filter(function (s) { return s.length >= 2; });
  for (let i = 0; i < parts.length; i++) {
    if (textIndex[parts[i]]) return textIndex[parts[i]];
  }
  // 最后才用包含匹配（最宽松，容易误中，放最后）
  for (const k in textIndex) {
    if (k.length >= 2 && (k.indexOf(d) >= 0 || d.indexOf(k) >= 0)) return textIndex[k];
  }
  return null;
}

// 恢复：直接点导航坐标。不按返回键 —— 返回键有副作用（会真退出页面）
function tapTab(page, navPoints) {
  const p = navPoints[page];
  if (!p) return false;
  adb(['shell', 'input', 'tap', String(p.x), String(p.y)]);
  return true;
}

(async function () {
  const devices = await getConnectedDevices();
  if (!devices || !devices.length) throw new Error('没有设备，先 adb devices');
  const device = new AndroidDevice(devices[0].udid);
  await device.connect();
  const agent = new AndroidAgent(device, {
    aiContexts: {
      aiAct: APP_NAME + ' 是中文 App，底部导航有 ' + PAGES.join('、') +
             '。若弹出隐私协议，点"同意并接受"，再点"同意并继续"。',
    },
  });

  const L = [];
  const P = function (s) { console.log(s); L.push(s); };

  P('# ' + APP_NAME + ' 自动遍历报告');
  P('');
  P('| 项 | 值 |');
  P('|---|---|');
  P('| 包名 | `' + PKG + '` |');
  P('| 设备 | ' + devices[0].udid + ' |');
  P('| 开始时间 | ' + new Date().toLocaleString() + ' |');
  P('| 遍历页面 | ' + PAGES.join(' / ') + ' |');
  P('| 每页最多点 | ' + MAX_PER_PAGE + ' 个 |');
  P('| 黑名单（不点） | ' + BLACKLIST.join('、') + ' |');
  P('');

  adb(['logcat', '-c']);

  // 启动 + 关弹窗
  adb(['shell', 'monkey', '-p', PKG, '-c', 'android.intent.category.LAUNCHER', '1']);
  await sleep(7000);
  P('## 0. 启动');
  P('- ✅ 已启动');
  try { await agent.aiAct('关掉可能出现的隐私协议/权限/更新弹窗，点同意类按钮'); P('- ✅ 弹窗已处理'); }
  catch (e) { P('- ⚠️ 弹窗处理跳过: ' + e.message); }

  const allResults = [];
  const visitedRoutes = new Set();   // 实际到达过的页面路由
  const stats = { text: 0, vision: 0 };   // 控件树命中 vs 模型调用

  // ★ 断点续跑：每点完一个元素就落盘，挂了可以用 --resume 接着跑
  const CKPT = path.join(OUT, '.checkpoint.json');
  let doneMap = {};
  const RESUME = process.argv.indexOf('--resume') >= 0;
  if (RESUME && fs.existsSync(CKPT)) {
    try { doneMap = JSON.parse(fs.readFileSync(CKPT, 'utf8')); } catch (e) { doneMap = {}; }
    const n = Object.keys(doneMap).reduce(function (a, k) { return a + doneMap[k].length; }, 0);
    P('- ♻️ 检测到断点，已完成 ' + n + ' 个元素，将跳过');
  }
  const saveCkpt = function () { try { fs.writeFileSync(CKPT, JSON.stringify(doneMap, null, 2), 'utf8'); } catch (e) {} };

  // 先抓一次底部导航坐标（后面恢复页面靠它，不再按返回键）
  const navPoints = getNavPoints();
  P('');
  P('- 底部导航坐标（自动从控件树取得）: ' + JSON.stringify(navPoints));

  for (let pi = 0; pi < PAGES.length; pi++) {
    const page = PAGES[pi];
    P('');
    P('## ' + (pi + 1) + '. 页面「' + page + '」');

    // 切到该页面
    try {
      await agent.aiTap('底部导航栏的"' + page + '"标签');
      await sleep(2500);
    } catch (e) { P('- ⚠️ 无法切到该页面: ' + e.message); continue; }

    { const info = refreshPageInfo(); if (info && info.route) visitedRoutes.add(info.route);
      if (info) P('- 控件树文字索引: ' + info.count + ' 条'); }
    const base = snap();
    const baseHash = base.hash;
    if (base.buf) saveShot('p' + (pi + 1) + '_' + page + '_00_原始', base.buf);
    P('');
    P('- 原始界面截图: `shots/p' + (pi + 1) + '_' + page + '_00_原始.png`');

    // 列出可点元素
    let els = [];
    try { els = await agent.aiQuery('string[], 列出当前页面上所有可以点击的元素名称。必须包括每一个按钮、图标、输入框、列表条目、卡片，尽量列全，不要遗漏'); }
    catch (e) { P('  (元素识别出错: ' + e.message + ')'); }
    // 列表/卡片里的每一项也是可点的，单独再问一次（视觉模型默认只报"主要按钮"，会漏掉列表项）
    try {
      const items = await agent.aiQuery('string[], 列出当前页面列表或卡片中每一个条目的名称，例如每一个货币的名称、每一条记录的名称');
      if (Array.isArray(items) && items.length) {
        P('- 列表条目识别到 ' + items.length + ' 项');
        els = els.concat(items);
      }
    } catch (e) {}
    if (!Array.isArray(els)) els = [];
    els = els.slice(0, MAX_PER_PAGE);

    const navNames = ['首页', '汇率换算', 'AI助手', '我的', '首页按钮', '汇率换算标签'];
    const targets = els.filter(function (e) { return !navNames.some(function (n) { return String(e).indexOf(n) >= 0; }); });

    P('- 识别到可点击元素 ' + els.length + ' 个，其中本页内元素 ' + targets.length + ' 个（底部导航已排除）');
    P('');

    const rows = [];
    for (let i = 0; i < targets.length; i++) {
      const el = targets[i];
      const no = String(i + 1).padStart(2, '0');

      if (isDanger(el)) {
        P('  ⏭ [跳过] ' + el + '  （命中黑名单）');
        rows.push({ el: el, status: 'SKIP', note: '黑名单', shot: null });
        continue;
      }

      if (RESUME && doneMap[page] && doneMap[page].indexOf(String(el)) >= 0) {
        P('  ⏭ [跳过] ' + el + '  （断点：上次已点过）');
        rows.push({ el: el, status: 'SKIP', note: '断点跳过', shot: null });
        continue;
      }

      const before = snap();
      let err = '';
      let via = 'vision';
      const hit = lookupText(String(el));
      if (hit) {
        // 控件树能定位 —— 直接点坐标，免费且准确
        adb(['shell', 'input', 'tap', String(hit.x), String(hit.y)]);
        via = 'text';
        stats.text++;
      } else {
        try { await agent.aiTap(String(el)); stats.vision++; } catch (e) { err = e.message; }
      }
      await sleep(2000);
      const after = snap();

      let status, note = '';
      if (err) { status = 'FAIL'; note = '操作失败: ' + err; }
      else if (after.hash && before.hash && after.hash === before.hash) { status = 'NO_EFFECT'; note = '⚠️ 点击后界面无变化'; }
      else { status = 'CHANGED'; note = '界面发生了变化'; }

      const shot = saveShot('p' + (pi + 1) + '_' + page + '_' + no + '_' + String(el).slice(0, 12), after.buf);
      rows.push({ el: el, status: status, note: note, shot: shot });

      doneMap[page] = doneMap[page] || [];
      doneMap[page].push(String(el));
      saveCkpt();

      const mark = status === 'CHANGED' ? '✅' : (status === 'NO_EFFECT' ? '⚠️' : (status === 'FAIL' ? '❌' : '⏭'));
      P('  ' + mark + ' [' + no + '/' + targets.length + '] ' + el + '  →  ' + (note || status) + '   [' + (via === 'text' ? '控件树坐标·免费' : '模型定位') + ']');

      // 界面变了 —— 记录新出现的页面路由
      if (status === 'CHANGED') { const info = refreshPageInfo(); if (info && info.route) visitedRoutes.add(info.route); }

      // 恢复：用「点导航坐标」把页面拉回来，不按返回键
      if (status === 'CHANGED') {
        let restored = false;
        if (tapTab(page, navPoints)) {
          await sleep(1500);
          const back = snap();
          restored = !!(baseHash && back.hash === baseHash);
        }
        if (!restored) {                 // 坐标系回不来（可能进了深层页），才退而求其次按一次返回
          pressBack(1);
          await sleep(1500);
          tapTab(page, navPoints);
          await sleep(1500);
        }
      }
    }
    allResults.push({ page: page, rows: rows });

    // 收尾：回到该页
    try { await agent.aiTap('底部导航栏的"' + page + '"标签'); await sleep(1500); } catch (e) {}
  }

  // 崩溃采集
  const crashTxt = (adb(['logcat', '-d', '-b', 'crash']).stdout || '').toString('utf8') +
                   (adb(['logcat', '-d', '-s', 'AndroidRuntime:E']).stdout || '').toString('utf8');
  const crashHits = crashTxt.split(/\r?\n/).filter(function (l) { return /FATAL|AndroidRuntime|Exception/i.test(l); });

  // 汇总
  const flat = allResults.reduce(function (a, p) { return a.concat(p.rows); }, []);
  const changed = flat.filter(function (r) { return r.status === 'CHANGED'; });
  const noEffect = flat.filter(function (r) { return r.status === 'NO_EFFECT'; });
  const failed = flat.filter(function (r) { return r.status === 'FAIL'; });
  const skipped = flat.filter(function (r) { return r.status === 'SKIP'; });

  P('');
  P('## 汇总');
  P('');
  P('| 结果 | 数量 |');
  P('|---|---|');
  P('| ✅ 点击后有变化 | ' + changed.length + ' |');
  P('| ⚠️ **点了没反应** | **' + noEffect.length + '** |');
  P('| ❌ 操作失败 | ' + failed.length + ' |');
  P('| ⏭ 黑名单跳过 | ' + skipped.length + ' |');
  P('| 崩溃/异常 | ' + crashHits.length + ' |');
  P('| **控件树定位（免费快）** | ' + stats.text + ' 次 |');
  P('| 模型定位（8 秒/次） | ' + stats.vision + ' 次 |');
  P('');

  // 覆盖率（对比拆包清单）
  if (expectedRoutes.length) {
    const visited = Array.from(visitedRoutes);
    const hit = expectedRoutes.filter(function (r) { return visited.indexOf(r) >= 0; });
    const miss = expectedRoutes.filter(function (r) { return visited.indexOf(r) < 0; });
    P('## 覆盖率（对比拆包清单）');
    P('');
    P('| 项 | 值 |');
    P('|---|---|');
    P('| 拆包得到的页面总数 | ' + expectedRoutes.length + ' |');
    P('| 本次实际到达 | ' + hit.length + ' |');
    P('| **覆盖率** | **' + Math.round(hit.length / expectedRoutes.length * 100) + '%** |');
    P('');
    if (miss.length) {
      P('### ⚠️ 未覆盖的页面（测试盲区）');
      P('');
      miss.forEach(function (r) { P('- `' + r + '`'); });
      P('');
      P('> 这些页面**导航栏到不了**，需要通过点击某个入口才能进入。请人工确认是否要补测。');
      P('');
    } else {
      P('- ✅ 拆包清单里的页面全部到达过');
      P('');
    }
    P('### 本次实际到达的页面路由');
    P('');
    visited.forEach(function (r) { P('- `' + r + '`'); });
    P('');
  }

  P('## 明细');
  P('');
  allResults.forEach(function (pg) {
    P('### ' + pg.page);
    P('');
    P('| # | 元素 | 点击后 | 截图 | 人工判定 |');
    P('|---|---|---|---|---|');
    pg.rows.forEach(function (r, i) {
      const s = r.status === 'CHANGED' ? '✅ 有变化' : (r.status === 'NO_EFFECT' ? '⚠️ **无反应**' : (r.status === 'FAIL' ? '❌ 失败' : '⏭ 跳过'));
      P('| ' + (i + 1) + ' | ' + String(r.el).replace(/\|/g, '\\|') + ' | ' + s + ' | ' +
        (r.shot ? '[看](' + r.shot + ')' : '—') + ' | ' + (r.skipped ? '' : '⬜正常 / ⬜有问题') + ' |');
    });
    P('');
  });

  if (noEffect.length) {
    P('## ⚠️ 点了没反应的元素（重点看这些）');
    P('');
    noEffect.forEach(function (r) { P('- **' + r.el + '**'); });
    P('');
    P('> 但注意：**"没反应"不一定是 bug** —— 可能是该元素本来就不响应、或需要前置条件。');
    P('> 请对照截图人工确认。');
    P('');
  }

  if (crashHits.length) {
    P('## ❌ 运行期异常');
    P('');
    P('```');
    crashHits.slice(0, 30).forEach(function (l) { P(l.trim()); });
    P('```');
    P('');
  }

  P('## 交付前检查');
  P('');
  P('- [ ] "点了没反应"的元素逐个看过截图');
  P('- [ ] 确认哪些是真 bug、哪些是正常表现');
  P('- [ ] 崩溃栈已确认可复现');
  P('- [ ] **报告里没有"说了没测"的内容**');

  fs.writeFileSync(path.join(OUT, APP_NAME + '_遍历报告.md'), L.join('\n'), 'utf8');
  console.log('');
  console.log('点击 ' + flat.length + ' 个元素：' + changed.length + ' 有变化 / ' + noEffect.length + ' 无反应 / ' +
              failed.length + ' 失败 / ' + skipped.length + ' 跳过' + (crashHits.length ? '，异常 ' + crashHits.length + ' 条' : '，无异常'));
  console.log('>>> 报告: ' + path.join(OUT, APP_NAME + '_遍历报告.md'));
})()
  .then(function () { process.exit(0); })
  .catch(function (e) { console.log('ERR: ' + e.message); process.exit(1); });