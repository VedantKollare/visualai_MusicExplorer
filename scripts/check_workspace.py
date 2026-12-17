"""Check the shared panel workspace, image-only hover tiles."""
import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from music_genome.dataset import load_manifest
from music_genome.settings import CACHE, ROOT

os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(ROOT / ".cache/ms-playwright"))


def main():
    from playwright.sync_api import TimeoutError, expect, sync_playwright
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8502")
    args = parser.parse_args()
    track = load_manifest()[-1]
    errors, checks = [], []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1720, "height": 1150})
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(args.url)
        page.get_by_role("tab", name="Querying / Exploring", exact=True).click(timeout=60000)
        expect(page.get_by_role("combobox", name="Representation", exact=True)).to_have_value("Spectrogram", timeout=60000)
        for label in ("Spectrogram", "Handcrafted", "Foundation models"):
            print(f"Checking {label} panel workspace…", flush=True)
            picker = page.get_by_role("combobox", name="Representation", exact=True)
            if picker.input_value() != label:
                picker.click()
                picker.fill(label)
                page.get_by_role("option", name=label, exact=True).click()
            # Wait for the selected module, rather than the previous module's grid.
            prefix = {"Spectrogram": "sp_", "Handcrafted": "hc_", "Foundation models": "ui_"}[label]
            expect(page.locator(f".st-key-{prefix}control_rail")).to_be_visible(timeout=60000)
            expect(page.locator('.st-key-sp_control_rail, .st-key-hc_control_rail, .st-key-ui_control_rail')).to_have_count(1, timeout=60000)
            expect(page.locator(".tile-area")).to_have_count(16, timeout=60000)
            expect(page.locator('[data-testid="stSidebar"]')).not_to_be_visible()
            # Traversal and independent panels stay usable in the workspace.
            old_grid = page.locator(".grid-image").first.get_attribute("src")
            page.locator("summary").filter(has_text="Grid layout").click()
            traversal = page.get_by_role("combobox", name="Grid traversal", exact=True)
            traversal.fill("Spiral outward")
            traversal.press("ArrowDown")
            traversal.press("Enter")
            expect(page.get_by_role("combobox", name="Grid traversal", exact=True)).to_have_value("Spiral outward")
            expect(page.locator(".grid-image").first).not_to_have_attribute("src", old_grid, timeout=60000)
            page.locator("summary").filter(has_text="Collection").click()
            expect(page.get_by_role("textbox", name="Filter metadata", exact=True)).to_be_visible()
            page.locator("summary").filter(has_text="Layout experiments").click()
            expect(page.get_by_role("checkbox", name="Show numbered scan path", exact=True)).to_be_visible()
            if label == "Spectrogram":
                tile = page.locator(".tile-area").first
                page.mouse.move(5, 5)
                expect(tile.locator(".tile-overlay-label")).to_have_css("opacity", "0")
                tile.hover()
                expect(tile.locator(".tile-overlay-label")).to_have_css("opacity", "1")
                tile.locator(".play").click()
                page.wait_for_function("window.__musicGenomePlayer.audio.currentTime > .25")
                page.get_by_role("combobox", name="Grid traversal", exact=True).focus()
                page.mouse.move(5, 5)
                expect(tile.locator(".tile-controls")).to_have_css("opacity", "0")
                tile.locator(".play").focus()
                expect(tile.locator(".tile-controls")).to_have_css("opacity", "1")
                page.keyboard.press("Enter")
                page.wait_for_function("window.__musicGenomePlayer.audio.paused")
                # Finish the selection rerun before typing into its replacement query input.
                detail = page.locator("summary").filter(has_text="Selected song spectrogram").locator("..")
                detail.locator("summary").click()
                expect(page.locator(".st-key-sp_selected_spectral_lens canvas")).to_be_visible(timeout=60000)
            # Collapse the picture while retaining the query player and matching state.
            if label == "Foundation models":
                page.get_by_text("Library song", exact=True).click()
            song = page.get_by_role("combobox", name="Choose a library song", exact=True)
            song.click()
            song.fill(track.track_id)
            try:
                song.press("ArrowDown")
                song.press("Enter")
            except TimeoutError:
                page.screenshot(path=str(CACHE / "workspace_failure.png"), full_page=True)
                print({"song_input": song.input_value(), "options": page.get_by_role("option").all_text_contents()[:5]}, flush=True)
                raise
            page.get_by_role("button", name="Find similar", exact=True).click()
            expect(page.locator(".query-preview")).to_have_attribute("data-track-id", track.track_id, timeout=60000)
            if label != "Foundation models":
                query_image = page.locator(".st-key-sp_spectral_lens canvas" if label == "Spectrogram" else '.st-key-hc_query_fingerprint [data-testid="stVegaLiteChart"]')
                expect(query_image).to_be_visible()
                page.get_by_text("Query reference", exact=True).click()
                expect(query_image).not_to_be_visible()
                expect(page.locator(".query-preview .play")).not_to_be_visible()
                page.get_by_text("Query reference", exact=True).click()
                expect(query_image).to_be_visible()
            page.get_by_text("Search & query", exact=True).click()
            expect(song).not_to_be_visible()
            expect(page.locator(".tile-area")).to_have_count(16)
            page.screenshot(path=str(ROOT / ".cache" / (label.lower().replace(" ", "_") + "_workspace.png")), full_page=True)
            checks.append({"view": label, "panels": True, "traversal": "Spiral outward",
                           "collapse_keeps_query": True})
        assert not errors, errors
        browser.close()
    report = {"checks": checks, "spectrogram_hover_and_keyboard": True, "page_errors": errors}
    (CACHE / "workspace_validation.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
