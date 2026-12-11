// inspect.js —— App 巡检脚本
//
// 它替你做掉：「启动 → 定性 → 处理弹窗 → 逐页采集 → 收异常 → 出报告」
// 它不替你做：「判断对错」「定级」—— 那部分留给人
//
// 用法:
//   node inspect.js <包名> <App名> [页面列表(逗号分隔)]
// 例:
//   node inspect.js <包名> <产品名> "首页,汇率换算,AI助手,我的"
//
// 注意：定性必须在【启动目标 App 之后】做，否则抓到的是上一个 App 的控件树。

require('dotenv').config();
const { AndroidAgent, AndroidDevice, getConnectedDevices } = require('@midscene/android');
const { spawnSync } = require('child_process');
const os = require('os');
const fs = require('fs');
const path = require('path');

const PKG = process.argv[2];
const APP_NAME = process.argv[3] || PKG;
const PAGES = (process.argv[4] || '').split(',').map(function (s) { return s.trim(); }).filter(Boolean);

if (!PKG) { console.log('用法: node inspect.js <包名> <App名> [页面列表]'); process.exit(1); }

const OUT = path.join(__dirname, '_inspect', APP_NAME);
const SHOTS = path.join(OUT, 'shots');
fs.mkdirSync(SHOTS, { recursive: true });

const sleep = function (ms) { return new Promise(function (r) { setTimeout(r, ms); }); };
const adb = function (args) { return spawnSync('adb', args, { maxBuffer: 120 * 1024 * 1024 }); };
const adbText = function (args) { const r = adb(args); return r.stdout ? r.stdout.toString('utf8') : ''; };

function safeName(s) {
  var v = String(s).replace(/[\\/:*?"<>|\s]+/g, '_').replace(/_+/g, '_').replace(/^_|_$/g, '').slice(0, 60);
  return v === '' ? 'item' : v;
}
function screenshot(name) {
  const r = adb(['exec-out', 'screencap', '-p']);
  if (r.status === 0 && r.stdout && r.stdout.length > 2000) {
    var _n = safeName(name);
    fs.writeFileSync(path.join(SHOTS, _n + '.png'), r.stdout);
    return 'shots/' + _n + '.png';
  }
  return null;
}

function dumpUI() {
  adb(['shell', 'uiautomator', 'dump', '/sdcard/_ui.xml']);
  const tmp = path.join(os.tmpdir(), '_ui.xml');
  adb(['pull', '/sdcard/_ui.xml', tmp]);
  try { return fs.readFileSync(tmp, 'utf8'); } catch (e) { return null; }
}

function classify(xml) {
  if (!xml) return null;
  var num = function (re) { return (xml.match(re) || []).length; };
  var texts = (xml.match(/text="([^"]*)"/g) || []).map(function (s) { return s.slice(6, -1); }).filter(Boolean);
  var pkg = (xml.match(/package="([^"]+)"/) || [])[1] || '';
  return {
    nodes: num(/<node /g), clickable: num(/clickable="true"/g),
    webview: num(/android\.webkit\.WebView/g), textview: num(/android\.widget\.TextView/g),
    texts: texts, uniqTexts: new Set(texts).size, pkg: pkg,
  };
}

function verdictOf(c) {
  if (!c) return '（控件树抓取失败）';
  if (c.clickable > 20) return '**原生控件为主** → Appium 基本够用，不必上视觉';
  if (c.uniqTexts > 20) return '**WebView 内容为主**（uni-app 典型）→ 断言用 Appium 读文字，点击用 Midscene';
  return '既无文字也无 clickable → 自绘/Canvas，走 airtest 或 Midscene';
}

(async function () {
  const devices = await getConnectedDevices();
  if (!devices || !devices.length) throw new Error('没有设备，先 adb devices');
  const device = new AndroidDevice(devices[0].udid);
  await device.connect();
  const agent = new AndroidAgent(device, {
    aiContexts: {
      aiAct: APP_NAME + ' 是中文 App' + (PAGES.length ? '，底部导航有 ' + PAGES.join('、') : '') +
             '。若弹出隐私协议，点"同意并接受"，再点"同意并继续"。',
    },
  });

  const L = [];
  const P = function (s) { console.log(s); L.push(s); };

  P('# ' + APP_NAME + ' 巡检报告');
  P('');
  P('| 项 | 值 |');
  P('|---|---|');
  P('| 包名 | `' + PKG + '` |');
  P('| 设备 | ' + devices[0].udid + ' |');
  P('| 时间 | ' + new Date().toLocaleString() + ' |');
  P('');

  // ── 1. 启动（必须先做，否则定性抓到的是上一个 App）──
  P('## 1. 启动与首屏');
  P('');
  adb(['logcat', '-c']);
  adb(['shell', 'monkey', '-p', PKG, '-c', 'android.intent.category.LAUNCHER', '1']);
  await sleep(7000);
  P('- ✅ 已启动 `' + PKG + '`');
  try {
    await agent.aiAct('如果出现任何隐私协议 / 权限 / 更新弹窗，点击同意类按钮关掉它');
    P('- ✅ 首屏弹窗已处理');
  } catch (e) { P('- ⚠️ 弹窗处理跳过: ' + e.message); }
  const s0 = screenshot('00_首屏');
  if (s0) P('- 截图: `' + s0 + '`');

  // ── 2. 定性（此时控件树属于目标 App）──
  P('');
  P('## 2. 控件树定性（决定后续用哪个工具）');
  P('');
  const c = classify(dumpUI());
  if (c) {
    P('| 指标 | 值 |');
    P('|---|---|');
    P('| 当前 App 包名 | `' + c.pkg + '` ' + (c.pkg === PKG ? '✅ 与目标一致' : '⚠️ 与目标不一致！') + ' |');
    P('| 节点总数 | ' + c.nodes + ' |');
    P('| **可点击节点** | **' + c.clickable + '** |');
    P('| WebView | ' + c.webview + ' |');
    P('| TextView | ' + c.textview + ' |');
    P('| 可读文字（去重） | ' + c.uniqTexts + ' 条 |');
    P('');
    P('**判定**：' + verdictOf(c));
    P('');
    P('<details><summary>控件树里能读到的文字（前 40 条，Appium 可用来断言）</summary>');
    P('');
    P('```');
    c.texts.slice(0, 40).forEach(function (t) { P('[ ' + t + ' ]'); });
    P('```');
    P('</details>');
  } else { P('- ⚠️ 控件树抓取失败'); }

  try {
    const home = await agent.aiQuery('string[], 列出当前页面所有可点击元素的名称');
    P('');
    P('- 首屏可点击元素（视觉识别）: ' + JSON.stringify(home));
  } catch (e) { P('- ⚠️ 首屏元素提取失败: ' + e.message); }

  // ── 3. 逐页巡视 ──
  if (PAGES.length) {
    P('');
    P('## 3. 分页巡视');
    for (let i = 0; i < PAGES.length; i++) {
      const pg = PAGES[i];
      P('');
      P('### 3.' + (i + 1) + ' 「' + pg + '」');
      try {
        await agent.aiTap('底部导航栏的"' + pg + '"标签');
        await sleep(2500);
        const els = await agent.aiQuery('string[], 列出当前页面所有可点击元素的名称');
        P('- 视觉识别到的可点击元素: ' + JSON.stringify(els));
        const d = classify(dumpUI());
        if (d) P('- 控件树: 节点 ' + d.nodes + ' / clickable ' + d.clickable + ' / 可读文字(去重) ' + d.uniqTexts + ' 条');
      } catch (e) { P('- ⚠️ 巡视失败: ' + e.message); }
      const s = screenshot(String(i + 1).padStart(2, '0') + '_' + pg);
      if (s) P('- 截图: `' + s + '`');
    }
  }

  // ── 4. 运行期异常 ──
  P('');
  P('## 4. 运行期异常（logcat）');
  P('');
  const crash = adbText(['logcat', '-d', '-b', 'crash']);
  const errs = adbText(['logcat', '-d', '-s', 'AndroidRuntime:E']);
  const hits = (crash + '\n' + errs).split(/\r?\n/).filter(function (l) { return /FATAL|AndroidRuntime|Exception/i.test(l); });
  if (hits.length) {
    P('发现 ' + hits.length + ' 条可疑行（**需人工确认是否真崩溃**）：');
    P('');
    P('```');
    hits.slice(0, 25).forEach(function (l) { P(l.trim()); });
    P('```');
  } else { P('- ✅ 未发现崩溃 / 未捕获异常'); }

  // ── 5. 交接给人 ──
  P('');
  P('## 5. 需要人工判断的部分');
  P('');
  P('| 你要做的 | 看哪里 |');
  P('|---|---|');
  P('| 页面显示是否正常 | `shots/` 里的截图 |');
  P('| 功能是否齐全 | 上面各页的元素列表 |');
  P('| 有没有真 bug | 截图 + 元素 + **你的业务预期** |');
  P('| 缺陷定级 L1~L5 | 你自己定 |');
  P('');
  P('> 本报告只做**采集**，不做**判定** —— 脚本不知道"什么是对的"。');

  fs.writeFileSync(path.join(OUT, APP_NAME + '_巡检报告.md'), L.join('\n'), 'utf8');
  console.log('');
  console.log('>>> 报告: ' + path.join(OUT, APP_NAME + '_巡检报告.md'));
  console.log('>>> 截图: ' + SHOTS);
})()
  .then(function () { process.exit(0); })
  .catch(function (e) { console.log('ERR: ' + e.message); process.exit(1); });