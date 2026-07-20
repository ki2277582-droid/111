// 把根目录的纯前端资源同步到 www/（Capacitor 的 webDir）。
// 根目录是源（供 PWA / npx serve 用），www/ 是 Capacitor 打包输入。
const fs = require('fs');
const path = require('path');

const ROOT = __dirname;
const WWW = path.join(ROOT, 'www');
const FILES = [
  'index.html',
  'manifest.json',
  'service-worker.js',
  'icon-192.png',
  'icon-512.png',
  'rag.js',
  'transformers.web.js',
  'ort-web.min.js',
  'ort-wasm-simd-threaded.jsep.mjs',
  'ort-wasm-simd-threaded.jsep.wasm',
];

fs.mkdirSync(WWW, { recursive: true });
for (const f of FILES) {
  const src = path.join(ROOT, f);
  if (!fs.existsSync(src)) { console.warn('跳过(不存在):', f); continue; }
  fs.copyFileSync(src, path.join(WWW, f));
  console.log('copied', f);
}
console.log('www/ 同步完成');
