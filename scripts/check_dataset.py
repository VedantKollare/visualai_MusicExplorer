"""Check Dataset navigation, useful composition plots and cached acoustic EDA in Chromium."""
import argparse
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH', str(ROOT / '.cache/ms-playwright'))


def main():
    from playwright.sync_api import sync_playwright, expect
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url', default='http://127.0.0.1:8502')
    args = parser.parse_args()
    images = ROOT / '.cache/dataset-validation'
    images.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={'width': 1600, 'height': 1200})
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto(args.url)
        expect(page.get_by_role('tab', name='Dataset', exact=True)).to_have_attribute('aria-selected', 'true', timeout=60000)
        expect(page.get_by_role('heading', name='Dataset EDA', exact=True)).to_be_visible(timeout=60000)
        charts = page.locator('[data-testid="stVegaLiteChart"]')
        expect(charts).to_have_count(15, timeout=60000)
        assert page.locator('summary').filter(has_text='Genre balance').count() == 0
        # Both useful composition panels have eight independently labelled bars.
        composition = page.locator('details').filter(has=page.locator('summary').get_by_text('Does song balance hide artist imbalance?', exact=True))
        expect(composition.locator('[data-testid="stVegaLiteChart"]')).to_have_count(2)
        expect(composition.get_by_text('Source', exact=True)).to_have_count(0)
        composition.screenshot(path=str(images / 'composition.png'))
        # New annotation analyses reveal creator overlap and secondary-tag structure.
        for name in ['How often do artists span primary genres?', 'What do secondary genre tags reveal?']:
            section = page.locator('details').filter(has=page.locator('summary').get_by_text(name, exact=True))
            section.locator('summary').click()
            expect(section.locator('[data-testid="stVegaLiteChart"]')).to_be_visible()
        acoustic = page.locator('details').filter(has=page.locator('summary').get_by_text('How do acoustic properties vary within and across genres?', exact=True))
        expect(acoustic.locator('[data-testid="stVegaLiteChart"]').first).to_be_visible()
        for chart in acoustic.locator('[data-testid="stVegaLiteChart"]').all()[:6]:
            assert chart.bounding_box()['height'] > 200
        acoustic.screenshot(path=str(images / 'acoustics.png'))
        page.get_by_text('Inspect the joint acoustic distributions', exact=True).click()
        x = page.get_by_role('combobox', name='Horizontal attribute', exact=True)
        x.fill('Brightness')
        x.press('ArrowDown')
        x.press('Enter')
        expect(x).to_have_value('Brightness (Hz)')
        scatter = acoustic.locator('[data-testid="stVegaLiteChart"]').last
        expect(scatter.locator('svg').get_by_text('Brightness (Hz)', exact=True)).to_be_visible(timeout=30000)
        y = page.get_by_role('combobox', name='Vertical attribute', exact=True)
        y.fill('Dynamic range')
        y.press('ArrowDown')
        y.press('Enter')
        expect(y).to_have_value('Dynamic range (dB)')
        expect(scatter.locator('svg').get_by_text('Dynamic range (dB)', exact=True)).to_be_visible(timeout=30000)
        assert page.locator('[data-testid="stException"]').count() == 0
        assert not errors, errors
        print('Dataset: composition, creator overlap, secondary tags, six acoustic summaries and scatter controls passed.')
        browser.close()


if __name__ == '__main__':
    main()
