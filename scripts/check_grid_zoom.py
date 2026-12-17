"""Check full-screen zoom, panning, fit and tile playback in the shared grid."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH', str(ROOT / '.cache/ms-playwright'))


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={'width':1500, 'height':950})
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto('http://127.0.0.1:8502')
        page.get_by_role('tab', name='Querying / Exploring', exact=True).click(timeout=90000)
        expect(page.locator('.st-key-sp_results_panel .grid-image')).to_be_visible(timeout=60000)
        expect(page.locator('.tile-area')).to_have_count(16, timeout=60000)
        expect(page.get_by_role('button', name='Zoom in', exact=True)).not_to_be_visible()
        expand = page.get_by_role('button', name='Full screen ordered collection', exact=True)
        expand.click()
        shell = page.locator('.grid-shell.is-fullscreen')
        expect(shell).to_be_visible()
        viewport = shell.locator('.grid-viewport')
        slider = page.get_by_role('slider', name='Grid zoom level', exact=True)
        expect(slider).to_have_value('1')
        assert shell.evaluate('e => e.scrollHeight <= e.clientHeight && e.scrollWidth <= e.clientWidth')

        # Zoom tools change magnification, preserving the configured order.
        page.get_by_role('button', name='Zoom in', exact=True).click()
        expect(slider).to_have_value('1.25')
        viewport.focus()
        viewport.press('+')
        expect(slider).to_have_value('1.5')
        viewport.press('+')
        viewport.press('+')
        expect(slider).to_have_value('2')
        box = viewport.bounding_box()
        x, y = box['x']+box['width']/2+35, box['y']+box['height']/2+35
        page.mouse.move(x, y)
        page.mouse.down()
        page.mouse.move(x+90, y+70, steps=8)
        page.mouse.up()
        assert viewport.evaluate('e => e.gridView.x > 40 && e.gridView.y > 40'), viewport.evaluate('e=>({view:e.gridView,w:e.clientWidth,h:e.clientHeight,grid:e.querySelector(".music-grid").offsetWidth})')
        assert page.evaluate('window.__musicGenomePlayer.track === null'), 'Panning selected a song'

        # Tile playback must still work after a drag, without resetting zoom.
        page.locator('.tile-select').nth(5).click()
        expect(page.locator('.st-key-sp_selected_spectral_lens')).to_be_attached(timeout=60000)
        page.wait_for_function('window.__musicGenomePlayer.audio.currentTime > .2')
        expect(slider).to_have_value('2')
        page.locator('.tile-area[data-playing="true"] .play').click()
        page.wait_for_function('window.__musicGenomePlayer.audio.paused')
        page.mouse.move(x, y)
        page.mouse.wheel(0, -120)
        expect(slider).not_to_have_value('2')
        folder = ROOT / '.cache/reworked-ui'
        folder.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(folder / 'zoomed_grid.png'))

        # Fit and exit restore the original no-scroll view.
        page.get_by_role('button', name='Fit grid to screen', exact=True).click()
        expect(slider).to_have_value('1')
        assert viewport.evaluate('e => e.gridView.x === 0 && e.gridView.y === 0')
        slider.focus()
        slider.press('End')
        expect(slider).to_have_value('4')
        slider.press('Home')
        expect(slider).to_have_value('1')
        expand.click()
        expect(shell).to_have_count(0)
        expect(slider).not_to_be_visible()
        expand.click()
        expect(slider).to_have_value('1')
        expand.click()
        assert not errors, errors
        assert page.get_by_test_id('stException').count() == 0
        browser.close()
    print('Zoom controls, keyboard/wheel zoom, drag without selection, playback, fit and exit passed.')


if __name__ == '__main__':
    main()
