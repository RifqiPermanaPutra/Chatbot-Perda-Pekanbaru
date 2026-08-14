"""Capture screenshot setelah rerun penuh (panel kanan ter-update)."""
from pathlib import Path
from playwright.sync_api import sync_playwright

OUT_DIR = Path(__file__).parent / "docs_images"
OUT_DIR.mkdir(exist_ok=True)
BASE_URL = "http://localhost:8501"


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        page.goto(BASE_URL, wait_until="networkidle")
        page.wait_for_timeout(2000)

        new_chat_btn = page.get_by_text("Percakapan Baru", exact=False).first
        try:
            new_chat_btn.click(timeout=5000)
            page.wait_for_timeout(2000)
        except Exception:
            pass

        textarea = page.locator('textarea[data-testid="stChatInputTextArea"]')
        textarea.click()
        textarea.fill("Berapa sanksi denda bagi orang yang merokok di Kawasan Tanpa Rokok?")
        textarea.press("Enter")

        # Tunggu lama sampai benar-benar idle (streaming + rerun selesai)
        page.wait_for_timeout(25000)

        page.screenshot(path=str(OUT_DIR / "03_jawaban_dengan_sitasi.png"), full_page=True)
        print("[OK] 03_jawaban_dengan_sitasi.png (updated)")

        try:
            msgs = page.locator('[data-testid="stChatMessage"]')
            n = msgs.count()
            print("chat message count:", n)
            last_assistant = msgs.nth(n - 1)
            last_assistant.screenshot(path=str(OUT_DIR / "04_closeup_jawaban.png"))
            print("[OK] 04_closeup_jawaban.png (updated)")
        except Exception as e:
            print("[SKIP]", e)

        page.screenshot(path=str(OUT_DIR / "05_panel_sumber.png"))
        print("[OK] 05_panel_sumber.png (updated)")

        browser.close()


if __name__ == "__main__":
    main()
