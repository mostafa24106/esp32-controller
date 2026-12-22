// Optional laptop test: Node + Playwright, Chromium and Python 3 on PATH.
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const readline = require('readline');
const path = require('path');
(async () => {
  const host = spawn(process.env.PYTHON || 'python', ['-u',path.join(__dirname,'host_tests.py'),'--browser']);
  let browser;
  try {
    let port;
    for await (const line of readline.createInterface({input:host.stdout})) {
      if (line.startsWith('BROWSER_PORT ')) { port = Number(line.split(' ')[1]); break; }
    }
    if (!port) throw Error('Host did not start');
    browser = await chromium.launch({executablePath:process.env.CHROMIUM || undefined});
    const a=await browser.newPage({viewport:{width:375,height:720}});
    const b=await browser.newPage();
    const url='http://127.0.0.1:'+port;
    await Promise.all([a.goto(url),b.goto(url)]);
    await a.waitForFunction(()=>document.querySelector('#led').textContent==='off');
    await a.click('#on');
    await b.waitForFunction(()=>document.querySelector('#led').textContent==='on');
    await b.reload();
    await b.waitForFunction(()=>document.querySelector('#led').textContent==='on');
    await b.click('#off');
    await a.waitForFunction(()=>document.querySelector('#led').textContent==='off');
    await a.click('#measure');
    await a.waitForFunction(()=>document.querySelector('#results').textContent.includes('Mean'));
    await a.route('**/api/status', route=>route.abort());
    await a.waitForFunction(()=>document.querySelector('#connection').textContent.includes('Retrying'));
    await a.unroute('**/api/status');
    await a.waitForFunction(()=>document.querySelector('#connection').textContent==='Connected');
    console.log('PASS: two dashboards, ON/OFF, refresh, measurement, loss and recovery');
  } finally { if(browser) await browser.close(); host.kill(); }
})().catch(err=>{ console.error(err); process.exitCode=1; });
