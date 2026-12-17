"""Check the slate rail, fitted comparison panels and shared playback controls."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH', str(ROOT / '.cache/ms-playwright'))


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={'width': 1720, 'height': 1100})
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto('http://127.0.0.1:8502')
        page.get_by_role('tab', name='Querying / Exploring', exact=True).click(timeout=90000)
        expect(page.locator('.grid-image')).to_be_visible(timeout=60000)
        rail_color = page.locator('.st-key-sp_control_rail').evaluate('e=>getComputedStyle(e).backgroundImage')
        assert '27, 43, 50' in rail_color and '22, 36, 43' in rail_color, rail_color
        page.get_by_role('button', name='Full screen ordered collection', exact=True).click()
        shell = page.locator('.grid-shell.is-fullscreen:popover-open')
        rail = shell.locator('.grid-side')
        rail.get_by_role('combobox', name='Grid view', exact=True).select_option('compare')
        expect(shell.locator('.grid-panel')).to_have_count(2, timeout=60000)
        expect(rail.get_by_role('combobox', name='Grid view', exact=True)).to_be_enabled(timeout=60000)
        rail.get_by_role('combobox', name='Second traversal', exact=True).select_option('Zigzag')
        expect(shell.locator('.grid-panel-label').last).to_have_text('Zigzag', timeout=60000)

        # Query once; both traversals must keep exactly the same IDs and scores.
        search = rail.get_by_role('searchbox', name='Find a library song', exact=True)
        search.fill('Food')
        rail.locator('.grid-song-matches button').first.click()
        rail.get_by_role('button', name='Find similar', exact=True).click()
        expect(rail.locator('.grid-query-title')).to_have_text('Food', timeout=60000)
        expect(rail.get_by_role('button', name='Play query', exact=True)).to_be_visible(timeout=60000)
        for family in ['Spectrogram', 'Handcrafted', 'Foundation models']:
            representation = rail.get_by_role('combobox', name='Representation', exact=True)
            if representation.input_value() != family:
                representation.select_option(family)
                expect(rail.get_by_role('combobox', name='Representation', exact=True)).to_have_value(family, timeout=60000)
                expect(rail.get_by_role('combobox', name='Representation', exact=True)).to_be_enabled(timeout=60000)
            expect(shell.locator('.grid-panel')).to_have_count(2, timeout=60000)
            panels = shell.locator('.grid-panel')
            rows = [panels.nth(i).locator('.tile-area').evaluate_all(
                'nodes=>nodes.map(n=>[n.dataset.trackId,n.querySelector(".tile-score")?.textContent])') for i in range(2)]
            assert rows[0] == rows[1] and rows[0], rows
            left, right = [panels.nth(i).bounding_box() for i in range(2)]
            assert left['x'] + left['width'] <= right['x'] + 1
            assert abs(left['y'] - right['y']) < 2
            assert shell.evaluate('e=>e.scrollHeight<=e.clientHeight && e.scrollWidth<=e.clientWidth')
            for pane in panels.locator('.grid-viewport').all():
                bounds, image = pane.bounding_box(), pane.locator('.grid-image').bounding_box()
                assert image['width'] > 100 and image['height'] > 100
                assert image['width'] <= bounds['width'] + 1 and image['height'] <= bounds['height'] + 1
            print(family + ': matching songs/scores and two fitted panels passed.', flush=True)

        # Either panel drives the same audio clock and linked zoom.
        tile = shell.locator('.grid-panel').last.locator('.tile-area').first
        tile.hover()
        tile.locator('.play').click()
        page.wait_for_function('window.__musicGenomePlayer.audio.currentTime>.2')
        expect(tile.locator('.play')).to_have_text('Pause')
        tile.locator('.play').click()
        right_view = shell.locator('.grid-viewport').last
        right_view.hover()
        page.mouse.wheel(0, -180)
        expect(rail.locator('.grid-zoom output')).not_to_have_text('100%')
        transforms = shell.locator('.music-grid').evaluate_all('nodes=>nodes.map(n=>n.style.transform)')
        assert len(set(transforms)) == 1, transforms
        rail.get_by_role('button', name='Fit grid to screen', exact=True).click()
        expect(rail.locator('.grid-zoom output')).to_have_text('100%')
        folder = ROOT / '.cache/reworked-ui'
        folder.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(folder / 'fullscreen_comparison.png'))
        rail.get_by_role('combobox', name='Grid view', exact=True).select_option('single')
        expect(shell.locator('.grid-panel')).to_have_count(1, timeout=60000)
        shell.get_by_role('button', name='Full screen ordered collection', exact=True).click()
        expect(page.locator('.grid-shell.is-fullscreen')).to_have_count(0)
        # Entering from the second normal-view canvas also retains both panels.
        page.get_by_role('button', name='Full screen ordered collection', exact=True).click()
        rail.get_by_role('combobox', name='Grid view', exact=True).select_option('compare')
        expect(shell.locator('.grid-panel')).to_have_count(2, timeout=60000)
        shell.get_by_role('button', name='Full screen ordered collection', exact=True).click()
        expect(page.locator('.grid-shell')).to_have_count(2, timeout=60000)
        page.get_by_role('button', name='Full screen ordered collection', exact=True).last.click()
        expect(shell.locator('.grid-panel')).to_have_count(2, timeout=60000)
        rail.get_by_role('combobox', name='Grid view', exact=True).select_option('single')
        expect(shell.locator('.grid-panel')).to_have_count(1, timeout=60000)
        shell.get_by_role('button', name='Full screen ordered collection', exact=True).click()
        expect(page.locator('.grid-shell.is-fullscreen')).to_have_count(0)
        assert not errors, errors
        assert page.get_by_test_id('stException').count() == 0
        browser.close()
        print('Shared playback, linked zoom, fit, entry from either canvas, single-grid return and exit passed.')


if __name__ == '__main__':
    main()
