// run-case.js —— 用例执行器
//
// 设计要点：把「机器能判的」和「只有人能判的」分开记录
//   - assert / query  → 机器执行，机器给结论
//   - expect          → 人的业务预期，机器只负责列出来供人核对
//   报告里两者并列显示，并有「人工判定」栏留给人填。
//
// 用法: node run-case.js <用例.yaml> [--stop-on-fail]

require('dotenv').config();
const yaml = require('js-yaml');
const { AndroidAgent, AndroidDevice, getConnectedDevices } = require('@midscene/android');
const { spawnSync } = require('child_process');
const fs = require('fs');
const path = require('path');

const CASE_FILE = process.argv[2];
const STOP_ON_FAIL = process.argv.indexOf('--stop-on-fail') >= 0;

if (!CASE_FILE || !fs.existsSync(CASE_FILE)) {
  console.log('用法: node run-case.js <用例.yaml> [--stop-on-fail]');
  process.exit(1);
}

const spec = yaml.load(fs.readFileSync(CASE_FILE, 'utf8'));
const OUT = path.join(__dirname, '_cases', spec.name);
const SHOTS = path.join(OUT, 'shots');
fs.mkdirSync(SHOTS, { recursive: true });

const sleep = function (ms) { return new Promise(function (r) { setTimeout(r, ms); }); };
const adb = function (args) { return spawnSync('adb', args, { maxBuffer: 120 * 1024 * 1024 }); };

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

(async function () {
  const devices = await getConnectedDevices();
  if (!devices || !devices.length) throw new Error('没有设备，先 adb devices');
  const device = new AndroidDevice(devices[0].udid);
  await device.connect();
  const agent = new AndroidAgent(device, { aiContexts: { aiAct: spec.context || '' } });

  adb(['logcat', '-c']);
  console.log('用例: ' + spec.name + '   共 ' + spec.steps.length + ' 步');
  console.log('');

  const results = [];
  let n = 0, stopped = false;

  for (let i = 0; i < spec.steps.length; i++) {
    const step = spec.steps[i];
    n++;
    const no = String(n).padStart(2, '0');
    const key = Object.keys(step).find(function (k) { return k !== 'expect' && k !== 'save'; });
    const value = step[key];
    const expect = step.expect || '';
    const t0 = Date.now();
    let status = 'OK', detail = '';

    try {
      if (key === 'launch') {
        adb(['shell', 'monkey', '-p', String(value), '-c', 'android.intent.category.LAUNCHER', '1']);
        await sleep(6000);
        detail = '已启动 ' + value;
      } else if (key === 'tap') {
        await agent.aiTap(String(value)); detail = '已点击';
      } else if (key === 'act') {
        await agent.aiAct(String(value)); detail = '已执行';
      } else if (key === 'wait') {
        await agent.aiWaitFor(String(value), { timeout: 20000 }); detail = '条件已满足';
      } else if (key === 'assert') {
        await agent.aiAssert(String(value)); detail = '断言成立';
      } else if (key === 'query') {
        const r = await agent.aiQuery(String(value));
        detail = JSON.stringify(r);
        if (step.save) fs.writeFileSync(path.join(OUT, step.save + '.json'), JSON.stringify(r, null, 2), 'utf8');
      } else if (key === 'sleep') {
        await sleep(Number(value) || 1000); detail = '等待 ' + value + 'ms';
      } else {
        status = 'SKIP'; detail = '未知步骤类型: ' + key;
      }
    } catch (e) {
      status = 'FAIL'; detail = e.message;
    }

    const ms = Date.now() - t0;
    const shot = screenshot('step-' + no + '-' + key);
    const mark = status === 'OK' ? '✅' : (status === 'SKIP' ? '⏭' : '❌');
    console.log('  ' + mark + ' [' + no + '/' + spec.steps.length + '] ' + key + ': ' + String(value).slice(0, 40) +
                '   ' + ms + 'ms' + (status === 'FAIL' ? '   → ' + detail : ''));

    results.push({ no: no, key: key, value: String(value), expect: expect, status: status, detail: detail, ms: ms, shot: shot });

    if (status === 'FAIL' && STOP_ON_FAIL) { stopped = true; break; }
  }

  // ── 崩溃采集 ──
  const crash = (adb(['logcat', '-d', '-b', 'crash']).stdout || '').toString('utf8');
  const errs = (adb(['logcat', '-d', '-s', 'AndroidRuntime:E']).stdout || '').toString('utf8');
  const crashHits = (crash + '\n' + errs).split(/\r?\n/).filter(function (l) { return /FATAL|AndroidRuntime|Exception/i.test(l); });

  // ── 报告 ──
  const ok = results.filter(function (r) { return r.status === 'OK'; }).length;
  const fail = results.filter(function (r) { return r.status === 'FAIL'; }).length;
  const L = [];
  const P = function (s) { L.push(s); };

  P('# 用例执行报告：' + spec.name);
  P('');
  P('| 项 | 值 |');
  P('|---|---|');
  P('| 用例文件 | `' + path.basename(CASE_FILE) + '` |');
  P('| 设备 | ' + devices[0].udid + ' |');
  P('| 执行时间 | ' + new Date().toLocaleString() + ' |');
  P('| **机器执行结果** | **' + ok + ' 步成功 / ' + fail + ' 步失败**' + (stopped ? '（遇错中止）' : '') + ' |');
  P('| 崩溃/异常 | ' + (crashHits.length ? '⚠️ ' + crashHits.length + ' 条，见文末' : '✅ 无') + ' |');
  P('| **人工判定** | ⬜ 待判定 |');
  P('');
  P('> ⚠️ **"机器执行成功" ≠ "业务正确"**。机器只证明"步骤跑完了"，对不对要你判。');
  P('');

  P('## 一、汇总表');
  P('');
  P('| 步 | 动作 | 机器执行 | 截图 | **人工判定** |');
  P('|---|---|---|---|---|');
  results.forEach(function (r) {
    const mark = r.status === 'OK' ? '✅ 成功' : (r.status === 'SKIP' ? '⏭ 跳过' : '❌ 失败');
    P('| ' + r.no + ' | `' + r.key + '` ' + r.value.slice(0, 34).replace(/\|/g, '\\|') + ' | ' + mark +
      ' | ' + (r.shot ? '[看](' + r.shot + ')' : '—') + ' | ⬜通过 / ⬜失败 / ⬜存疑 |');
  });
  P('');

  P('## 二、逐步明细（含你的预期，供核对）');
  P('');
  results.forEach(function (r) {
    P('### 步骤 ' + r.no + ' — `' + r.key + '`');
    P('');
    P('- **动作**：' + r.value);
    if (r.expect) P('- **你的预期**：' + r.expect);
    P('- **机器执行**：' + (r.status === 'OK' ? '✅ 成功' : (r.status === 'SKIP' ? '⏭ 跳过' : '❌ 失败')) +
      '　（' + r.ms + 'ms）');
    if (r.status === 'FAIL') P('- **失败原因**：' + r.detail);
    else if (r.key === 'query') P('- **取到的数据**：`' + r.detail + '`');
    if (r.shot) P('- **截图**：`' + r.shot + '`');
    P('- **人工判定**：⬜ 通过　⬜ 失败　⬜ 存疑　　备注：____________');
    P('');
  });

  if (crashHits.length) {
    P('## 三、运行期异常');
    P('');
    P('```');
    crashHits.slice(0, 25).forEach(function (l) { P(l.trim()); });
    P('```');
    P('');
  }

  P('## 四、交付前检查');
  P('');
  P('- [ ] 每步的「人工判定」都填了');
  P('- [ ] 失败的步骤已确认是真 bug 还是识别失误');
  P('- [ ] 缺陷已登记并定级');
  P('- [ ] 报告结论与截图证据一致（**没有"说了没测"的内容**）');

  const rf = path.join(OUT, spec.name + '_执行报告.md');
  fs.writeFileSync(rf, L.join('\n'), 'utf8');
  console.log('');
  console.log('机器执行: ' + ok + ' 成功 / ' + fail + ' 失败' + (crashHits.length ? '，异常 ' + crashHits.length + ' 条' : '，无异常'));
  console.log('>>> 报告: ' + rf);
})()
  .then(function () { process.exit(0); })
  .catch(function (e) { console.log('ERR: ' + e.message); process.exit(1); });