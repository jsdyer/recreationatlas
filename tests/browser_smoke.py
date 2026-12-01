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
                page.goto(f'http://127.0.0.1:{server.server_port}/example-tool/')
                page.wait_for_selector('.record', timeout=30000)
                assert 'matching record' in page.locator('#status').inner_text()
                assert page.locator('#query').bounding_box()['y'] < 844
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                page.locator('#query').fill('<img src=x onerror=alert(1)>')
                page.wait_for_timeout(350)
                assert page.locator('img').count() == 0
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
