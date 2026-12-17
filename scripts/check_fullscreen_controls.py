"""Check the shared full-screen rail and state synchronization in all explorers."""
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
        for label,prefix in [('Spectrogram','sp'),('Handcrafted','hc'),('Foundation models','ui')]:
            choice=page.get_by_role('combobox',name='Representation',exact=True)
            if choice.input_value()!=label:
                choice.click();choice.fill(label);page.get_by_role('option',name=label,exact=True).click()
            expect(page.locator(f'.st-key-{prefix}_results_panel .grid-image')).to_be_visible(timeout=60000)
            expect(page.locator('.grid-shell')).to_have_count(1,timeout=60000)
            page.get_by_role('button',name='Full screen ordered collection',exact=True).click()
            shell=page.locator('.grid-shell.is-fullscreen');rail=shell.locator('.grid-side')
            expect(rail).to_be_visible()
            assert rail.bounding_box()['x'] < shell.locator('.grid-viewport').bounding_box()['x']
            traversal=rail.get_by_role('combobox',name='Grid traversal',exact=True)
            traversal.select_option('Hilbert')
            expect(traversal).to_be_enabled(timeout=60000)
            expect(traversal).to_have_value('Hilbert')
            count=rail.get_by_role('combobox',name='Songs shown',exact=True)
            count.select_option('8')
            expect(count).to_be_enabled(timeout=60000)
            expect(shell.locator('.tile-area')).to_have_count(8,timeout=60000)
            # Search and query through the representation's existing retrieval function.
            song=rail.get_by_role('searchbox',name='Find a library song',exact=True)
            song.fill('Food')
            rail.locator('.grid-song-matches button').first.click()
            chosen=song.input_value().split(' — ')[0]
            rail.get_by_role('button',name='Find similar',exact=True).click()
            expect(rail.locator('.grid-query-title')).to_have_text(chosen,timeout=60000)
            expect(rail.get_by_role('button',name='Play query',exact=True)).to_be_visible()
            rail.get_by_role('button',name='Play query',exact=True).click()
            page.wait_for_function('window.__musicGenomePlayer.track?.context==="query" && window.__musicGenomePlayer.audio.currentTime>.2')
            rail.get_by_role('button',name='Pause query',exact=True).click()
            page.wait_for_function('window.__musicGenomePlayer.audio.paused')
            rail.get_by_role('button',name='Clear query',exact=True).click()
            expect(rail.locator('.grid-query-title')).to_have_text('Browsing the library',timeout=60000)
            field=rail.get_by_role('searchbox',name='Filter metadata',exact=True)
            field.fill('AWOL');rail.get_by_role('button',name='Apply filter',exact=True).click()
            expect(field).to_be_enabled(timeout=60000)
            expect(field).to_have_value('AWOL')
            assert shell.evaluate('e=>e.scrollHeight<=e.clientHeight && e.scrollWidth<=e.clientWidth')
            folder=ROOT/'.cache/reworked-ui';folder.mkdir(parents=True,exist_ok=True)
            page.screenshot(path=str(folder/(prefix+'_fullscreen_controls.png')))
            shell.get_by_role('button',name='Full screen ordered collection',exact=True).click()
            page.locator('summary').filter(has_text='Grid layout').click()
            expect(page.get_by_role('combobox',name='Grid traversal',exact=True)).to_have_value('Hilbert')
            print(label+': full-screen query, playback, layout, filters and synchronized exit passed.',flush=True)
        assert not errors,errors
        assert page.get_by_test_id('stException').count()==0
        browser.close()


if __name__=='__main__':
    main()
