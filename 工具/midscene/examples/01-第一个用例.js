// Offline prerequisite check; no target app is started and no model request is sent.
const { spawnSync } = require('child_process');
const nodeVersion = process.version;
const adb = spawnSync('adb', ['devices'], { encoding: 'utf8', timeout: 10000 });
if (adb.error || adb.status !== 0) {
  console.error('adb 不可用；请先安装 Android Platform Tools。');
  process.exit(2);
}
const devices = adb.stdout.split(/\r?\n/).slice(1).filter(line => /\tdevice$/.test(line));
console.log(`Node: ${nodeVersion}; 已连接设备: ${devices.length}`);
const vars = ['MIDSCENE_MODEL_BASE_URL', 'MIDSCENE_MODEL_API_KEY', 'MIDSCENE_MODEL_NAME', 'MIDSCENE_MODEL_FAMILY'];
const missing = vars.filter(name => !process.env[name]);
if (missing.length) {
  console.error(`模型配置未完成: ${missing.join(', ')}`);
  process.exit(2);
}
if (!devices.length) {
  console.error('没有处于 device 状态的 Android 设备。');
  process.exit(2);
}
console.log('环境前置检查通过；尚未验证模型调用和目标 App。');
