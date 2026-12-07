"""Check the built explorer at a project subpath and phone width."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import os
import shutil
import tempfile
import threading
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

def main():
    with tempfile.TemporaryDirectory() as temporary:
        shutil.copytree(ROOT / 'dist', Path(temporary) / 'example-tool')
        server = ThreadingHTTPServer(('127.0.0.1', 0), partial(QuietHandler, directory=temporary))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_EXECUTABLE"))
                page = browser.new_page(viewport={'width': 390, 'height': 844})
                errors = []
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.route('https://**/*', lambda route: route.abort())
                tiles = []
                def fail_tile(route):
                    tiles.append(route.request.url)
                    route.abort()
                page.route('https://tile.openstreetmap.org/**', fail_tile)
                page.goto(f'http://127.0.0.1:{server.server_port}/example-tool/')
                assert page.locator('a[href="/rinkweather/"]').count() == 1
                page.wait_for_selector('.record', timeout=30000)
                assert 'matching record' in page.locator('#status').inner_text()
                assert page.locator('#query').bounding_box()['y'] < 844
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                assert not tiles
                page.set_viewport_size({'width': 320, 'height': 760})
                page.click('#map-toggle')
                page.wait_for_selector('.atlas-pin')
                page.wait_for_function("document.querySelector('#map-notice').textContent.includes('streets')")
                assert tiles and page.locator('.atlas-pin.grouped').count()
                first = page.locator('#results .record:has(.show-pin)').first
                name = first.locator('h3').inner_text()
                first.locator('.show-pin').click()
                assert page.locator('#map-selection h3').inner_text() == name
                assert 'mlat=' in page.locator('#map-selection a[href*="openstreetmap"]').get_attribute('href')
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                page.click('#map-fit')
                assert not page.locator('#map-selection h3').count()
                page.locator('.atlas-pin.grouped').first.click()
                page.click('#map-toggle')
                assert not page.locator('#map-panel').is_visible()
                page.set_viewport_size({'width': 390, 'height': 844})
                page.locator('#query').fill('<img src=x onerror=alert(1)>')
                page.wait_for_timeout(350)
                assert page.locator('#results img').count() == 0
                assert not page.locator('#map-tools').is_visible()
                assert '0 matching records' in page.locator('#status').inner_text()
                page.goto(f'http://127.0.0.1:{server.server_port}/example-tool/places/toronto-drop-in/')
                page.locator('#date').fill(page.locator('#date').get_attribute('min'))
                page.locator('#timing').select_option('all')
                page.locator('#kind').select_option('Swim')
                page.wait_for_selector('#sessions article')
                assert 'Toronto time' in page.locator('#status').inner_text()
                page.locator('#search').fill('impossible-facility-placeholder')
                assert '0 matching' in page.locator('#status').inner_text()
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                assert not errors, errors
                browser.close()
        finally:
            server.shutdown()
    print('Browser checks passed: default result, safe search and mobile layout')

if __name__ == '__main__':
    main()
