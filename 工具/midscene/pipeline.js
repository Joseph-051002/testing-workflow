// pipeline.js —— 一条命令串完：查配置 → (可选)对比版本 → 遍历 → 汇总
// 用法:
//   node pipeline.js <产品名>                              按产品配置的 Tab 跑遍历
//   node pipeline.js <产品名> --diff <旧拆包> <新拆包>       先对比版本，再跑遍历
//
// 产品配置在 products\<产品名>.yaml

const { spawnSync } = require('child_process');
const yaml = require('js-yaml');
const fs = require('fs');
const path = require('path');

const NAME = process.argv[2];
if (!NAME) { console.log('用法: node pipeline.js <产品名> [--diff <旧拆包> <新拆包>]'); process.exit(1); }

const CFG = path.join(__dirname, 'products', NAME + '.yaml');
if (!fs.existsSync(CFG)) {
  console.log('❌ 没有产品配置: products\\' + NAME + '.yaml');
  console.log('   建一个：package / app_name / tabs / blacklist');
  process.exit(1);
}
const cfg = yaml.load(fs.readFileSync(CFG, 'utf8'));
const tabs = (cfg.tabs || []).join(',');

console.log('═══════ pipeline: ' + (cfg.app_name || NAME) + ' ═══════');
console.log('包名: ' + cfg.package);
console.log('页面: ' + tabs);
console.log('');

const run = function (args) {
  const r = spawnSync(process.execPath, args, { stdio: 'inherit', maxBuffer: 200 * 1024 * 1024 });
  return r.status;
};

// ① 可选：版本对比
const di = process.argv.indexOf('--diff');
if (di > 0 && process.argv[di + 1] && process.argv[di + 2]) {
  console.log('【1/2】对比版本变更 …');
  run([path.join(__dirname, 'diff-unpack.js'), process.argv[di + 1], process.argv[di + 2]]);
  console.log('');
}

// ② 遍历
console.log('【2/2】遍历 ' + tabs + ' …');
const n = parseInt(cfg.max_per_page || '10', 10);
run([path.join(__dirname, 'crawl.js'), cfg.package, cfg.app_name || NAME, tabs, String(n)]);

console.log('');
console.log('═══════ 完成 ═══════');
console.log('报告在: _crawl\\' + (cfg.app_name || NAME) + '\\');
console.log('下一步（AI）: 读报告 → 崩溃/死按钮可自动记缺陷；数据/业务问题必须问人');