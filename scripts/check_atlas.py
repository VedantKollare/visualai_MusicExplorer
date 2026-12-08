"""Check real Atlas point selection, media playback and lazy tabs in Chromium."""
import argparse
import io
import json
import os
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from music_genome.dataset import load_manifest
from music_genome.settings import CACHE, ROOT

os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(ROOT / ".cache/ms-playwright"))


def select_point(page, frame):
    """Click a rendered blue dot through Atlas's normal pointer overlay."""
    canvas = frame.locator("canvas").first
    canvas.scroll_into_view_if_needed()
    for _ in range(30):
        pixels = Image.open(io.BytesIO(canvas.screenshot())).convert("RGB")
        for y in range(pixels.height // 3, 2 * pixels.height // 3):
            xs = [x for x in range(pixels.width // 3, 2 * pixels.width // 3)
                  if pixels.getpixel((x, y))[2] > 80 and
                  pixels.getpixel((x, y))[2] > 2 * pixels.getpixel((x, y))[0]]
            if xs:
                box = canvas.bounding_box()
                page.mouse.click(box["x"] + xs[len(xs) // 2], box["y"] + y)
                return
        page.wait_for_timeout(500)
    raise AssertionError("Atlas did not render selectable points.")


def check_map(page, expect, method, lookup):
    print(f"Checking {method}…", flush=True)
    page.get_by_text(method, exact=True).click()
    expect(page.get_by_text(f"{len(lookup):,} songs · CLAP · {method}", exact=False)).to_be_visible(timeout=60000)
    component = page.locator('iframe[src*="embedding_atlas"]')
    expect(component).to_have_count(1, timeout=60000)
    frame = component.content_frame
    expect(frame.locator("canvas").first).to_be_visible(timeout=60000)
    select_point(page, frame)
    image = frame.locator('img[src*="/thumbnail/"]')
    expect(image).to_have_count(1, timeout=15000)
    expect(image).to_be_visible()
    track_id = image.get_attribute("src").rsplit("/", 1)[-1]
    assert track_id in lookup
    image.evaluate("img => img.decode()")
    assert image.evaluate("img => img.naturalWidth === 208 && img.naturalHeight === 208")
    audio = frame.locator("audio")
    expect(audio).to_have_count(1)
    assert audio.get_attribute("src").endswith("/audio/" + track_id)
    play = frame.get_by_role("button", name="Play", exact=True)
    expect(play).to_be_in_viewport()
    play.click()
    expect(frame.get_by_role("button", name="Pause", exact=True)).to_be_visible()
    audio.evaluate("audio => new Promise((resolve, reject) => { const start=Date.now(); const timer=setInterval(() => { if(audio.currentTime>.3) {clearInterval(timer); resolve(true);} else if(Date.now()-start>15000) {clearInterval(timer); reject(new Error('Audio clock did not advance'));} },100); })")
    frame.get_by_role("button", name="Pause", exact=True).click()
    assert audio.evaluate("audio => audio.paused && audio.currentTime > 0")
    paused = audio.evaluate("audio => audio.currentTime")
    page.wait_for_timeout(300)
    assert abs(audio.evaluate("audio => audio.currentTime") - paused) < .1
    play.click()
    page.wait_for_timeout(400)
    assert audio.evaluate("audio => !audio.paused && audio.currentTime") > paused
    if method == "UMAP":
        page.screenshot(path=str(ROOT / "docs/images/embedding_atlas.png"), full_page=True)
    return {"method": method, "track_id": track_id, "thumbnail": True, "play_pause_resume": True}


def main():
    from playwright.sync_api import expect, sync_playwright
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8502")
    args = parser.parse_args()
    lookup = {track.track_id: track for track in load_manifest()}
    errors, checks = [], []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True, args=[
            "--enable-unsafe-swiftshader", "--autoplay-policy=document-user-activation-required"])
        page = browser.new_page(viewport={"width": 1600, "height": 1400})
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(args.url, wait_until="domcontentloaded")
        expect(page.locator(".tile-area")).to_have_count(16, timeout=60000)
        page.locator(".tile-area .play").first.click()
        page.wait_for_function("window.__musicGenomePlayer.audio.currentTime > .2")
        for label, text in [("Handcrafted", "Handcrafted representations"), ("Spectrogram", "Spectrogram representations")]:
            page.get_by_role("tab", name=label, exact=True).click()
            expect(page.get_by_role("heading", name=text, exact=True)).to_be_visible()
            expect(page.locator(".tile-area")).to_have_count(0)
            expect(page.locator('iframe[src*="embedding_atlas"]')).to_have_count(0)
            page.wait_for_function("window.__musicGenomePlayer.audio.paused")
        checks.append("placeholder subtabs are lazy and stop hidden playback")
        page.get_by_role("tab", name="Embedding Atlas", exact=True).click()
        for method in ("UMAP", "t-SNE"):
            checks.append(check_map(page, expect, method, lookup))
        page.get_by_role("tab", name="Embedding EDA", exact=True).click()
        expect(page.get_by_text("Coming soon: embedding distributions", exact=False)).to_be_visible()
        expect(page.locator('iframe[src*="embedding_atlas"]')).to_have_count(0)
        page.get_by_role("tab", name="Querying / Exploring", exact=True).click()
        page.get_by_role("tab", name="Foundation models", exact=True).click()
        expect(page.locator(".tile-area")).to_have_count(16)
        assert not errors, errors
        browser.close()
    report = {"tracks": len(lookup), "checks": checks, "page_errors": errors}
    CACHE.mkdir(parents=True, exist_ok=True)
    (CACHE / "atlas_validation.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
