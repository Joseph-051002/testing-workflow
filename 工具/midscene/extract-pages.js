// extract-pages.js —— 从 apktool 拆包产物里提取「页面路由清单」
// 用途：给 crawl.js 当"该覆盖哪些页面"的基准，用来算覆盖率
// 用法: node extract-pages.js <拆包目录> [输出json]

const fs = require('fs');
const path = require('path');

const DIR = process.argv[2];
const OUT = process.argv[3] || path.join(__dirname, 'pages_expected.json');

if (!DIR || !fs.existsSync(DIR)) {
  console.log('用法: node extract-pages.js <拆包目录> [输出json]');
  process.exit(1);
}

const TARGET = ['app-service.js', 'app-config-service.js'];
const routes = new Set();

(function walk(d, depth) {
  if (depth > 8) return;
  let entries = [];
  try { entries = fs.readdirSync(d, { withFileTypes: true }); } catch (e) { return; }
  for (const e of entries) {
    const full = path.join(d, e.name);
    if (e.isDirectory()) { walk(full, depth + 1); continue; }
    if (!TARGET.includes(e.name)) continue;
    let txt = '';
    try { txt = fs.readFileSync(full, 'utf8'); } catch (err) { continue; }
    const m = txt.match(/"pages\/[a-zA-Z0-9_\-/]+"/g) || [];
    m.forEach(function (s) {
      const r = s.slice(1, -1);
      if (/^pages\/[a-zA-Z0-9_\-/]+$/.test(r)) routes.add(r);
    });
    console.log('  扫过 ' + e.name + '  (' + Math.round(txt.length / 1024) + ' KB)  累计路由 ' + routes.size);
  }
})(DIR, 0);

const list = Array.from(routes).sort();
fs.writeFileSync(OUT, JSON.stringify(list, null, 2), 'utf8');

console.log('');
console.log('页面路由 ' + list.length + ' 个:');
list.forEach(function (r) { console.log('  ' + r); });
console.log('');
console.log('>>> 已写入: ' + OUT);