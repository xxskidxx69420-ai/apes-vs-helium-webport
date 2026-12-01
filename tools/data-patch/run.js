// Test harness: serves the repo checkout from an in-process localhost server
// (closed when the script ends) and drives the game in headless Chromium.
// usage: node run.js <query> <waitMs> <out.png> "x,y,waitMs,shot.png;key,KeyR,ms,shot.png;..."
//        env DATA=<file to serve instead of Build/webglboii.data.unityweb>
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path'), http = require('http');
const ROOT = '/home/user/apes-vs-helium-webport';
const types = { html: 'text/html', js: 'application/javascript', json: 'application/json', wasm: 'application/wasm', css: 'text/css', png: 'image/png' };
(async () => {
  const [,, query = '', waitMs = '60000', out = 'shot.png', steps = ''] = process.argv;
  const srv = http.createServer((req, res) => {
    const u = decodeURIComponent(req.url.split('?')[0]).slice(1) || 'index.html';
    let f = path.join(ROOT, u);
    if (process.env.DATA && u === 'Build/webglboii.data.unityweb') f = process.env.DATA;
    if (!f.startsWith(ROOT) && f !== process.env.DATA || !fs.existsSync(f)) { res.writeHead(404); return res.end(); }
    res.writeHead(200, { 'Content-Type': types[f.split('.').pop()] || 'application/octet-stream' });
    fs.createReadStream(f).pipe(res);
  });
  await new Promise(r => srv.listen(0, '127.0.0.1', r));
  const port = srv.address().port;
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 1280, height: 720 } });
  const logs = [];
  p.on('console', m => logs.push(m.text()));
  p.on('pageerror', e => logs.push('PAGEERR ' + e.message));
  const shot = async f => { for (let i = 0; i < 3; i++) { try { await p.screenshot({ path: f, timeout: 45000 }); return; } catch (e) { console.log('shot retry', f); } } };
  try {
    await p.goto(`http://127.0.0.1:${port}/index.html${query}`);
    await p.waitForTimeout(+waitMs);
    await shot(out);
    for (const s of steps.split(';').filter(Boolean)) {
      const [x, y, w, name] = s.split(',');
      if (x === 'key') await p.keyboard.press(y);
      else if (x === 'hold') { await p.keyboard.down(y); await p.waitForTimeout(1500); await p.keyboard.up(y); }
      else if (x === 'move') { const [dx, dy] = y.split(':'); await p.mouse.move(640 + +dx, 360 + +dy, { steps: 10 }); }
      else if (x === 'drag') { const [dx, dy] = y.split(':'); for (let i = 0; i < 20; i++) { await p.mouse.move(640 + dx * (i % 2), 360 + dy * (i % 2)); await p.waitForTimeout(30); } }
      else if (x === 'cdp') { const [dx, dy] = y.split(':'); const c = await p.context().newCDPSession(p); for (let i = 0; i < 15; i++) { await c.send('Input.dispatchMouseEvent', { type: 'mouseMoved', x: 640 + (+dx) * ((i % 2) ? 1 : 0), y: 360 + (+dy) * ((i % 2) ? 1 : 0) }); await p.waitForTimeout(40); } }
      else await p.mouse.click(+x, +y);
      await p.waitForTimeout(+w);
      if (name) await shot(name);
    }
  } catch (e) { console.log('RUNERR', e.message.split('\n')[0]); }
  console.log(logs.filter(l => !/AudioContext|Underline|Filename|^\s*$/.test(l)).slice(-12).join('\n'));
  await b.close(); srv.close();
})();
