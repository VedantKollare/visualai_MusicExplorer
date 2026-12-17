"""Check shared query progress, seeking, legend removal and zoomed typography."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect

ROOT=Path(__file__).resolve().parents[1]
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH',str(ROOT/'.cache/ms-playwright'))


def main():
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        page=browser.new_page(viewport={'width':1600,'height':1100})
        errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
        page.goto('http://127.0.0.1:8502')
        page.get_by_role('tab',name='Querying / Exploring',exact=True).click(timeout=90000)
        expect(page.locator('.st-key-sp_results_panel .grid-image')).to_be_visible(timeout=60000)
        field=page.get_by_role('combobox',name='Choose a library song',exact=True)
        field.click();field.fill('fma_000002')
        page.get_by_role('option').filter(has_text='fma_000002').click()
        old=page.locator('.grid-image').get_attribute('src')
        page.get_by_role('button',name='Find similar',exact=True).click()
        expect(page.locator('.grid-image')).not_to_have_attribute('src',old,timeout=60000)
        preview=page.locator('.query-preview')
        seek=preview.get_by_role('slider',name='Query playback position',exact=True)
        expect(seek).to_be_visible()
        preview.locator('.play').click()
        expect(seek).to_be_enabled(timeout=15000)
        page.wait_for_function('window.__musicGenomePlayer.audio.currentTime>.3')
        assert float(seek.input_value())>0
        seek.focus();seek.press('Home');seek.press('ArrowRight')
        page.wait_for_function('window.__musicGenomePlayer.audio.currentTime>=1')
        preview.locator('.play').click()
        page.wait_for_function('window.__musicGenomePlayer.audio.paused')
        preview.locator('.stop').click()
        expect(seek).to_have_value('0')
        lens=page.locator('.st-key-sp_spectral_lens')
        expect(lens.locator('.lens-readout')).to_have_text('')
        lens.locator('canvas').hover()
        expect(lens.locator('.lens-readout')).to_contain_text('frequency band')
        page.mouse.move(2,2)
        expect(lens.locator('.lens-readout')).to_have_text('')
        assert page.get_by_text('Low energy · ink / slate',exact=False).count()==0
        page.get_by_role('button',name='Full screen ordered collection',exact=True).click()
        shell=page.locator('.grid-shell.is-fullscreen:popover-open');rail=shell.locator('.grid-side')
        full_seek=rail.get_by_role('slider',name='Query playback position',exact=True)
        expect(full_seek).to_be_visible()
        rail.get_by_role('button',name='Play query',exact=True).click()
        page.wait_for_function('window.__musicGenomePlayer.audio.currentTime>.3')
        expect(full_seek).to_be_enabled()
        assert float(full_seek.input_value())>0
        full_seek.focus();full_seek.press('End')
        page.wait_for_function('window.__musicGenomePlayer.audio.currentTime>25')
        rail.get_by_role('button',name='Play query',exact=True).click()
        page.wait_for_function('window.__musicGenomePlayer.audio.currentTime<3')
        rail.get_by_role('button',name='Pause query',exact=True).click()
        label=shell.locator('.tile-overlay-label').first
        original=label.evaluate('e=>parseFloat(getComputedStyle(e).fontSize)')
        for _ in range(4):rail.get_by_role('button',name='Zoom in',exact=True).click()
        changed=label.evaluate('e=>parseFloat(getComputedStyle(e).fontSize)')
        assert .5*original < changed < .9*original,(original,changed)
        shell.locator('.tile-area').nth(5).hover()
        folder=ROOT/'.cache/reworked-ui';folder.mkdir(parents=True,exist_ok=True)
        page.screenshot(path=str(folder/'query_progress_zoom_text.png'))
        rail.get_by_role('button',name='Fit grid to screen',exact=True).click()
        assert label.evaluate('e=>parseFloat(getComputedStyle(e).fontSize)')==original
        shell.get_by_role('button',name='Full screen ordered collection',exact=True).click()
        assert not errors,errors
        assert page.get_by_test_id('stException').count()==0
        browser.close()
    print('Both query timelines, seeking, playback, stop/reset, legend removal and restrained zoom labels passed.')


if __name__=='__main__':
    main()
