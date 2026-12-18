"""Record a real Streamlit library-song query as a small README GIF.

Run the main Streamlit app first, then: python scripts/record_spectrogram_demo.py
Requires requirements-dev.txt and `python -m playwright install chromium`.
"""

import io
import os
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from music_genome.settings import ROOT

os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(ROOT / ".cache/ms-playwright"))


def main():
    from playwright.sync_api import expect, sync_playwright

    frames, durations = [], []

    def capture(page, duration=1500):
        frames.append(
            Image.open(io.BytesIO(page.screenshot())).convert("RGB").resize((1000, 833))
        )
        durations.append(duration)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(
            viewport={"width": 1440, "height": 1200}, device_scale_factor=1
        )
        page.goto("http://127.0.0.1:8502", wait_until="domcontentloaded")
        page.get_by_role("tab", name="Querying / Exploring", exact=True).click(
            timeout=60000
        )
        expect(page.locator(".tile-area")).to_have_count(16, timeout=60000)
        print("Explorer loaded", flush=True)
        capture(page)
        song = page.get_by_role("combobox", name="Choose a library song", exact=True)
        song.fill("fma_000002")
        expect(page.get_by_role("option").first).to_be_visible()
        capture(page, 1000)
        page.get_by_role("option").filter(has_text="fma_000002").click()
        capture(page, 1200)
        page.get_by_role("button", name="Find similar", exact=True).click()
        expect(page.locator(".tile-area").first).not_to_have_attribute(
            "data-track-id", "fma_000002", timeout=60000
        )
        expect(page.locator(".st-key-sp_query_spectrogram")).to_be_visible(
            timeout=30000
        )
        page.locator('[data-testid="stMain"]').evaluate("e => e.scrollTop = 240")
        expect(page.locator(".st-key-sp_query_spectrogram")).to_be_visible()
        capture(page, 2600)
        page.locator(".tile-area").nth(1).hover()
        capture(page, 1800)
        browser.close()
    target = ROOT / "docs/images/spectrogram_query.gif"
    frames[0].save(
        target,
        save_all=True,
        append_images=frames[1:],
        duration=durations,
        loop=0,
        optimize=True,
    )
    print(f"{target}: {target.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
