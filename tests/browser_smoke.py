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
                page.click('#clear-search')
                page.select_option('#facility', 'Park')
                assert 'type=Park' in page.locator('#share').get_attribute('href')
                assert page.locator('#results .record').count()
                assert set(page.locator('#results .record dd:first-of-type').all_text_contents()) == {'Park'}
                page.click('#clear-search')
                page.fill('#query','park')
                page.wait_for_function("document.querySelector('#share').href.includes('q=park')")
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
                # Switch in place. A Canadian search survives a US search/map visit.
                tilecount = len(tiles)
                page.click('#us-link')
                page.wait_for_selector('#us-results .record')
                assert len(tiles) == tilecount
                assert page.locator('#us-query').bounding_box()['y'] < 844
                assert not page.locator('#canada').is_visible()
                page.locator('#us-query').fill('Yosemite')
                page.wait_for_function("document.querySelector('#us-share').hash.includes('Yosemite')")
                assert page.locator('#us-results .record').count() >= 1
                page.select_option('#us-type', 'Campground')
                assert 'camping/campgrounds/' in page.locator('#us-results .record a').first.get_attribute('href')
                page.set_viewport_size({'width': 320, 'height': 760})
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                site = page.locator('#us-results .record:has(.show-pin)').first
                first_site = site.locator('h3').inner_text()
                site.locator('.show-pin').click()
                page.wait_for_selector('#us-map-selection h3')
                assert page.locator('#us-map-selection h3').inner_text() == first_site
                assert page.locator('#us-street-map .atlas-pin').count()
                page.locator('#us-map-selection button').first.click()
                assert first_site in page.locator('#us-origin').inner_text()
                page.select_option('#us-radius', '50')
                assert 'mi straight line' in page.locator('#us-results .record').first.inner_text()
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                page.click('#us-map-toggle')
                page.click('#us-reset')
                page.select_option('#us-state', 'WA')
                page.check('#us-reserve')
                link = page.locator('#us-share').get_attribute('href')
                page.click('#ca-link')
                assert page.locator('#query').input_value() == '<img src=x onerror=alert(1)>'
                page.click('#us-link')
                assert page.locator('#us-state').input_value() == 'WA'
                page.goto(link)
                page.reload()
                page.wait_for_selector('#us-results .record')
                assert page.locator('#us-state').input_value() == 'WA' and page.locator('#us-reserve').is_checked()
                page.locator('#us-query').fill('<img src=x onerror=alert(1)>')
                page.wait_for_function("document.querySelector('#us-status').textContent.includes('No matches')")
                assert not page.locator('#us-results img').count()
                page.set_viewport_size({'width': 390, 'height': 844})
                page.goto(f'http://127.0.0.1:{server.server_port}/example-tool/places/toronto-drop-in/')
                page.locator('#date').fill(page.locator('#date').get_attribute('min'))
                page.locator('#timing').select_option('all')
                page.locator('#kind').select_option('Swim')
                page.wait_for_selector('#sessions article')
                assert 'Toronto time' in page.locator('#status').inner_text()
                page.locator('#search').fill('impossible-facility-placeholder')
                assert '0 matching' in page.locator('#status').inner_text()
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                for width in (320, 1180):
                    page.set_viewport_size({'width':width,'height':820})
                    page.goto(f'http://127.0.0.1:{server.server_port}/example-tool/prices/#history')
                    page.wait_for_selector('#csv[href^="../data/prices/history/"]')
                    assert page.locator('#headline').inner_text() == 'Ice fees by year'
                    page.click('[data-kind="ice"]')
                    page.wait_for_selector('#csv[href^="../data/prices/ice/"]')
                    page.wait_for_selector('#price-results article')
                    assert page.locator('#price-results article').count()>0
                    page.click('button:text("Split 15 ways")')
                    assert '15 players' in page.locator('#headline').inner_text()
                    page.fill('#search','imaginary-nonexistent-town')
                    assert 'No matches' in page.locator('#summary').inner_text()
                    page.click('button:text("Reset")')
                    for kind in ('ski','clay','ice','history','rentals','snowshoes'):
                        page.click(f'[data-kind="{kind}"]')
                        page.wait_for_selector(f'#csv[href^="../data/prices/{kind}/"]')
                        page.wait_for_selector('#price-results article')
                        assert page.locator('#csv').get_attribute('href').startswith('../data/prices/'+kind+'/')
                        if kind in ('history','rentals','snowshoes'):
                            # Use the fixed first edition for repeatable examples after future refreshes.
                            page.select_option('#edition','0')
                            page.wait_for_selector(f'#csv[href^="../data/prices/{kind}/2026-12-29"]')
                        if kind=='ski':
                            page.select_option('#edition','5')
                            page.wait_for_selector('#csv[href*="94824e8f5600"]')
                            page.select_option('#baseline','0')
                            page.wait_for_selector('#previous[href*="2026-12-27"]')
                            page.click('button:text("RED Mountain")')
                            info = page.locator('#price-results').inner_text()
                            assert '$109.10 to $198.00' in info and 'correction' in info
                            assert 'No earlier match' in info and 'lower in this edition' not in info
                            assert 'omits RED Mountain' in page.locator('#scope').inner_text()
                            page.click('button:text("Whistler")')
                            info = page.locator('#price-results').inner_text()
                            assert '$218.00 to $367.00' in info and 'No earlier match' in info
                            assert page.locator('#price-results a[href$="#whistler"]').count()==1
                            page.click('button:text("RED Mountain")')
                            page.select_option('#edition','0')
                            page.wait_for_selector('#csv[href*="2026-12-27"]')
                            assert 'No matches' in page.locator('#summary').inner_text()
                            assert 'omits RED Mountain' in page.locator('#scope').inner_text()
                        elif kind=='history':
                            page.click('button:text("Oakville")')
                            assert page.locator('.proposed').count()
                            page.click('button:text("Kamloops")')
                            assert '2030-01-01' in page.locator('.years').inner_text()
                            assert 'Posted · future' in page.locator('.years').inner_text()
                            assert page.locator('#baseline').is_hidden()
                            page.click('button:text("Split 15 ways")')
                            assert '÷ 15' in page.locator('.cost').first.inner_text()
                            page.select_option('#rate','adult_nonprime')
                            assert page.locator('.years').count()
                        elif kind=='rentals':
                            page.click('button:text("Shames")')
                            page.select_option('#rate','child_set_day_posted_cad')
                            assert '$0.00' in page.locator('.value').first.inner_text()
                            assert '12 and under' in page.locator('#price-results').inner_text()
                        elif kind=='snowshoes':
                            page.click('button:text("Halifax")')
                            page.select_option('#rate','free')
                            assert 'Free' in page.locator('#price-results').inner_text()
                            assert page.locator('#order').is_hidden()
                            assert not page.locator('.value').count()
                            page.select_option('#edition','2')
                            page.wait_for_selector('#csv[href*="626acda1c1e6"]')
                            page.select_option('#rate','skis')
                            page.click('button:text("Ottawa")')
                            assert 'Ottawa Outdoor Gear Library' in page.locator('#price-results').inner_text()
                            page.select_option('#rate','all')
                            page.click('button:text("Niagara Falls")')
                            assert 'Niagara Falls Public Library' in page.locator('#price-results').inner_text()
                        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                assert not errors, errors
                browser.close()
        finally:
            server.shutdown()
    print('Browser checks passed: Canadian and US searches, nearby results, shared links, map, schedules and mobile layout')

if __name__ == '__main__':
    main()
