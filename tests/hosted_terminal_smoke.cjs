// Run against a static server with playwright-core installed in .ui-deps.
const { chromium } = require('../.ui-deps/node_modules/playwright-core');
const assert = require('node:assert/strict');

(async () => {
  const browser = await chromium.launch({
    executablePath: process.env.CHROME_PATH || 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    headless: true
  });
  try {
    const page = await browser.newPage();
    page.setDefaultTimeout(15000);
    page.on('pageerror', error => console.error('Page error:', error.message));
    page.on('console', msg => { if (msg.type() === 'error') console.error('Browser:', msg.text()); });
    page.on('requestfailed', req => console.error('Request failed:', req.url(), req.failure()?.errorText));
    await page.goto(process.env.TEST_URL || 'http://127.0.0.1:8799/?workspace=browser');
    console.log('Page loaded');
    await page.locator('#btn-open-demo').click();
    console.log('Demo opened');
    await page.locator('#btn-terminal-start').click();
    console.log('Terminal opened');
    const input = page.locator('.terminal-pane.active .xterm-helper-textarea');
    await page.locator('.terminal-pane.active .xterm').click();
    await input.focus();
    await page.keyboard.type('python -c "print(6 * 7)"');
    await page.keyboard.press('Enter');
    console.log('Python command submitted');
    try {
      await page.waitForFunction(() => document.querySelector('.terminal-pane.active .xterm-rows')?.textContent.includes('42'),
        null, { timeout: 25000 });
    } catch (error) {
      console.error('Terminal output:', await page.locator('.terminal-pane.active').innerText());
      throw error;
    }
    await page.keyboard.type('python -c "open(\'terminal_test.txt\', \'w\').write(\'saved\')"');
    await page.keyboard.press('Enter');
    await page.waitForFunction(() => document.querySelector('.terminal-pane.active .xterm-rows')?.textContent.includes('[Saved'),
      null, { timeout: 30000 });
    const file = await page.evaluate(() => HostedWorkspace.readFile('terminal_test.txt'));
    assert.equal(file.content, 'saved');
    console.log('Hosted Python execution and workspace save passed.');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
