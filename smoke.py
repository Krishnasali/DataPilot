"""Exercise the compiled UI against the real API in CI."""
import time
from pathlib import Path
from urllib.request import urlopen

from playwright.sync_api import sync_playwright

url = 'http://127.0.0.1:8000'
for _ in range(60):
    try:
        with urlopen(url + '/api/config', timeout=1) as response:
            break
    except OSError:
        time.sleep(1)
Path('screenshots').mkdir(exist_ok=True)
with sync_playwright() as browserkit:
    browser = browserkit.chromium.launch(channel='chrome', headless=True)
    for name, width in [('desktop', 1440), ('mobile', 390)]:
        page = browser.new_page(viewport={'width': width, 'height': 960})
        page.on('pageerror', lambda error: print(error))
        page.goto(url)
        page.locator('tbody tr').first.wait_for()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.screenshot(path=f'screenshots/{name}.png', full_page=True)
        page.get_by_text('Dark mode').click()
        with page.expect_response('**/api/analyze') as submitted:
            page.locator('#run').click()
        assert submitted.value.ok, submitted.value.text()
        page.locator('#demo:enabled').wait_for()
        assert not page.locator('[role="alert"]').count()
        with page.expect_download() as exported:
            page.get_by_text('JSON', exact=False).first.click()
        assert exported.value.suggested_filename.endswith('.json')
        page.close()
    browser.close()
