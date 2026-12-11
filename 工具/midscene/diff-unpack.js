// diff-unpack.js —— 对比两个版本的拆包产物，自动找出变更点 + 建议测哪些
// 用法: node diff-unpack.js <旧拆包目录> <新拆包目录>
// 例:   node diff-unpack.js "<产品名>\拆包分析\v145" "<产品名>\拆包分析\v147"

const fs = require('fs'), path = require('path'), crypto = require('crypto');
const OLD = process.argv[2], NEW = process.argv[3];
if (!OLD || !NEW) { console.log('用法: node diff-unpack.js <旧拆包目录> <新拆包目录>'); process.exit(1); }
if (!fs.existsSync(OLD) || !fs.existsSync(NEW)) { console.log('目录不存在'); process.exit(1); }

const IGNORE = /\.(png|jpg|jpeg|gif|webp|ttf|otf|so|dex|arsc)$/i;   // 资源/二进制，不逐字节比

function scan(root) {
  const out = {};
  (function walk(d) {
    let es = []; try { es = fs.readdirSync(d, { withFileTypes: true }); } catch (e) { return; }
    for (const e of es) {
      const full = path.join(d, e.name);
      if (e.isDirectory()) { walk(full); continue; }
      const rel = path.relative(root, full).replace(/\\/g, '/');
      try {
        const st = fs.statSync(full);
        if (IGNORE.test(rel)) { out[rel] = { size: st.size, hash: 'BIN' }; continue; }
        out[rel] = { size: st.size, hash: crypto.createHash('md5').update(fs.readFileSync(full)).digest('hex').slice(0, 12) };
      } catch (err) {}
    }
  })(root);
  return out;
}

function routes(root) {
  const set = new Set(), targets = ['app-service.js', 'app-config-service.js'];
  (function walk(d) {
    let es = []; try { es = fs.readdirSync(d, { withFileTypes: true }); } catch (e) { return; }
    for (const e of es) {
      const full = path.join(d, e.name);
      if (e.isDirectory()) { walk(full); continue; }
      if (targets.indexOf(e.name) < 0) continue;
      let t = ''; try { t = fs.readFileSync(full, 'utf8'); } catch (err) { continue; }
      (t.match(/"pages\/[a-zA-Z0-9_\-/]+"/g) || []).forEach(function (s) { set.add(s.slice(1, -1)); });
    }
  })(root);
  return set;
}

const a = scan(OLD), b = scan(NEW);
const ka = Object.keys(a), kb = Object.keys(b);
const added = kb.filter(function (k) { return !a[k]; });
const removed = ka.filter(function (k) { return !b[k]; });
const changed = kb.filter(function (k) { return a[k] && a[k].hash !== b[k].hash; });

const ra = routes(OLD), rb = routes(NEW);
const newRoutes = Array.from(rb).filter(function (r) { return !ra.has(r); });
const goneRoutes = Array.from(ra).filter(function (r) { return !rb.has(r); });
const keptRoutes = Array.from(rb).filter(function (r) { return ra.has(r); });

const L = [];
const P = function (s) { console.log(s); L.push(s); };

P('# 拆包版本对比');
P('');
P('| | |');
P('|---|---|');
P('| 旧版本 | `' + OLD + '` |');
P('| 新版本 | `' + NEW + '` |');
P('| 时间 | ' + new Date().toLocaleString() + ' |');
P('');
P('## 一、页面变化（最重要）');
P('');
if (newRoutes.length) { P('### 🆕 新增页面（必测）'); P(''); newRoutes.forEach(function (r) { P('- `' + r + '`'); }); P(''); }
if (goneRoutes.length) { P('### ❌ 删除页面'); P(''); goneRoutes.forEach(function (r) { P('- `' + r + '`'); }); P(''); }
P('保留页面 ' + keptRoutes.length + ' 个：' + (keptRoutes.length ? keptRoutes.map(function (r) { return '`' + r.replace('pages/', '') + '`'; }).join('、') : '无'));
P('');
if (!newRoutes.length && !goneRoutes.length) P('**页面路由无变化** → 本轮可能是纯逻辑修复。');
P('');

P('## 二、文件变化');
P('');
P('| | 数量 |');
P('|---|---|');
P('| 🆕 新增文件 | ' + added.length + ' |');
P('| ✏️ 修改文件 | ' + changed.length + ' |');
P('| ❌ 删除文件 | ' + removed.length + ' |');
P('');

// 只看关键文件：业务 js / 页面配置 / manifest；CSS 等打包产物统一变化，噪音大，折叠
const KEY = /(app-service\.js|app-config-service\.js|manifest\.json|pages\.json|\.vue)$/i;
const keyChanged = changed.filter(function (f) { return KEY.test(f); });
const noisy = changed.length - keyChanged.length;
if (keyChanged.length) {
  P('### 修改的代码/配置文件（' + keyChanged.length + ' 个，最多列 25 个）');
  P('');
  keyChanged.slice(0, 25).forEach(function (f) {
    P('- `' + f + '`  ' + a[f].size + ' → ' + b[f].size + ' 字节');
  });
  if (keyChanged.length > 25) P('- …还有 ' + (keyChanged.length - 25) + ' 个');
  P('');
}
if (noisy > 0) {
  P('> 另有 ' + noisy + ' 个文件变化（CSS/资源等，多为打包统一差异）+ **已折叠**，不影响判断。');
  P('');
}
if (added.length) {
  P('### 新增文件（最多 15 个）');
  P('');
  added.slice(0, 15).forEach(function (f) { P('- `' + f + '`'); });
  if (added.length > 15) P('- …还有 ' + (added.length - 15) + ' 个');
  P('');
}

P('## 三、建议怎么测');
P('');
if (newRoutes.length) {
  P('1. **新增页面优先测**：' + newRoutes.map(function (r) { return '`' + r + '`'; }).join('、'));
  P('   → 这些页面没有历史用例，建议先跑巡检：');
  P('');
  P('```powershell');
  P('& "node" inspect.js <包名> <App名> "<对应页面的Tab名>"');
  P('```');
  P('');
}
P('2. **对应模块回归**：改动集中在这几类文件 →');
const buckets = {};
keyChanged.concat(added).forEach(function (f) {
  const m = f.match(/(apps\/[^/]+\/www\/)?(pages|components|static|uni_modules)\//);
  const key = m ? m[2] : '(其他)';
  buckets[key] = (buckets[key] || 0) + 1;
});
Object.keys(buckets).sort(function (x, y) { return buckets[y] - buckets[x]; }).forEach(function (k) {
  P('   - `' + k + '` 相关：' + buckets[k] + ' 个文件');
});
P('');
P('3. **全局回归**：用遍历跑一遍主要页面');
P('');
P('```powershell');
P('& "node" crawl.js <包名> <App名> "首页,我的" 10');
P('```');
P('');
P('> ⚠️ 本报告只列**变更**，不判断**影响范围**——哪些变更真的影响功能，需要你结合开发说明确认。');

fs.writeFileSync(path.join(__dirname, '_version_diff_report.md'), L.join('\n'), 'utf8');
console.log('');
console.log('页面: 新增 ' + newRoutes.length + ' / 删除 ' + goneRoutes.length + ' / 保留 ' + keptRoutes.length);
console.log('文件: 新增 ' + added.length + ' / 修改 ' + changed.length + ' / 删除 ' + removed.length);
console.log('>>> 报告: ' + path.join(__dirname, '_version_diff_report.md'));