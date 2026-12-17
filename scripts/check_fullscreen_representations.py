"""Check query spectrograms and representation changes without leaving full screen."""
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
        page.get_by_role('button',name='Full screen ordered collection',exact=True).click()
        shell=page.locator('.grid-shell.is-fullscreen:popover-open')
        rail=shell.locator('.grid-side')
        expect(rail).to_be_visible()
        page.wait_for_function('document.fullscreenElement===document.documentElement')
        rail.get_by_role('combobox',name='Songs shown',exact=True).select_option('8')
        expect(shell.locator('.tile-area')).to_have_count(8,timeout=60000)
        field=rail.get_by_role('searchbox',name='Find a library song',exact=True)
        field.fill('Food')
        rail.locator('.grid-song-matches button').first.click()
        rail.get_by_role('button',name='Find similar',exact=True).click()
        expect(rail.locator('.grid-query-title')).to_have_text('Food',timeout=60000)
        lens=rail.locator('.spectral-lens')
        expect(lens.locator('canvas')).to_be_visible(timeout=60000)
        expect(lens.locator('.lens-top strong')).to_contain_text('STFT')
        rail.get_by_role('button',name='Play query',exact=True).click()
        page.wait_for_function('window.__musicGenomePlayer.audio.currentTime>.3')
        lens.locator('canvas').click(position={'x':90,'y':25})
        page.wait_for_function('window.__musicGenomePlayer.audio.currentTime>5')
        expect(lens.locator('.lens-top')).to_contain_text('Playing')
        rail.get_by_role('button',name='Enlarge spectrogram',exact=True).click()
        expect(rail.locator('.grid-query-lens')).to_have_class('grid-query-lens is-enlarged')
        assert lens.locator('canvas').bounding_box()['width']>500
        rail.get_by_role('button',name='Close enlarged preview',exact=True).click()
        rail.get_by_role('button',name='Pause query',exact=True).click()
        rail.get_by_role('combobox',name='Transform',exact=True).select_option('mel')
        expect(lens.locator('.lens-top strong')).to_contain_text('Mel',timeout=60000)
        rail.get_by_role('combobox',name='Descriptor',exact=True).select_option('pixels')
        expect(rail.get_by_role('combobox',name='Descriptor',exact=True)).to_be_enabled(timeout=60000)
        rail.get_by_role('combobox',name='Grid traversal',exact=True).select_option('Hilbert')
        expect(rail.get_by_role('combobox',name='Grid traversal',exact=True)).to_be_enabled(timeout=60000)

        # Family changes retain the same query and placement in the native fullscreen session.
        for family in ['Handcrafted','Foundation models','Spectrogram']:
            rail.get_by_role('combobox',name='Representation',exact=True).select_option(family)
            expect(rail.get_by_role('combobox',name='Representation',exact=True)).to_have_value(family,timeout=60000)
            expect(rail.get_by_role('combobox',name='Representation',exact=True)).to_be_enabled(timeout=60000)
            expect(rail.locator('.grid-query-title')).to_have_text('Food')
            expect(rail.get_by_role('combobox',name='Grid traversal',exact=True)).to_have_value('Hilbert')
            expect(shell.locator('.tile-area')).to_have_count(8,timeout=60000)
            assert page.evaluate('document.fullscreenElement===document.documentElement')
            if family=='Spectrogram':
                expect(lens.locator('canvas')).to_be_visible()
            else:
                expect(lens).to_have_count(0)
            if family=='Handcrafted':
                expect(rail.locator('.grid-fingerprint-group')).to_have_count(6)
                expect(rail.locator('.grid-fingerprint-band span')).to_have_count(115)
            expect(rail.locator('.grid-spectrum-note').first).to_contain_text('closer')
            if family=='Foundation models':
                rail.get_by_role('combobox',name='Embedding model',exact=True).select_option('MERT')
                expect(rail.get_by_role('combobox',name='Embedding model',exact=True)).to_be_enabled(timeout=60000)
                expect(rail.locator('.grid-query-title')).to_have_text('Food')
            print(family+': query and full screen retained.',flush=True)
        expect(rail.get_by_role('combobox',name='Transform',exact=True)).to_have_value('mel')
        expect(rail.get_by_role('combobox',name='Descriptor',exact=True)).to_have_value('pixels')
        folder=ROOT/'.cache/reworked-ui';folder.mkdir(parents=True,exist_ok=True)
        page.screenshot(path=str(folder/'fullscreen_query_spectrum.png'))
        shell.get_by_role('button',name='Full screen ordered collection',exact=True).click()
        page.wait_for_function('document.fullscreenElement===null')
        expect(page.get_by_role('combobox',name='Representation',exact=True)).to_have_value('Spectrogram')
        assert not errors,errors
        assert page.get_by_test_id('stException').count()==0
        browser.close()
    print('Query spectral preview, playback cursor, seeking, enlargement, descriptors and all representation switches passed.')


if __name__=='__main__':
    main()
