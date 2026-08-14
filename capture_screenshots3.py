"""Capture screenshot final - tunggu cukup lama sampai panel kanan & pills muncul."""
from pathlib import Path
from playwright.sync_api import sync_playwright

OUT_DIR = Path(__file__).parent / "docs_images"
BASE_URL = "http://localhost:8501"


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 1100})
        page.goto(BASE_URL, wait_until="networkidle")
        page.wait_for_timeout(2000)

        try:
            page.get_by_text("Percakapan Baru", exact=False).first.click(timeout=5000)
            page.wait_for_timeout(2000)
        except Exception:
            pass

        textarea = page.locator('textarea[data-testid="stChatInputTextArea"]')
        textarea.click()
        textarea.fill("Berapa sanksi denda bagi orang yang merokok di Kawasan Tanpa Rokok?")
        textarea.press("Enter")

        # Tunggu sampai chip sumber muncul (tanda proses selesai penuh)
        for i in range(90):
            page.wait_for_timeout(2000)
            if page.locator(".source-chip").count() > 0:
                print(f"  chip muncul pada t={2*(i+1)}s")
                break
        else:
            print("  [WARNING] chip tidak muncul dalam waktu tunggu maksimum")
        page.wait_for_timeout(2000)

        page.screenshot(path=str(OUT_DIR / "03_jawaban_dengan_sitasi.png"), full_page=True)
        print("[OK] 03_jawaban_dengan_sitasi.png")

        msgs = page.locator('[data-testid="stChatMessage"]')
        last_assistant = msgs.nth(msgs.count() - 1)
        last_assistant.screenshot(path=str(OUT_DIR / "04_closeup_jawaban.png"))
        print("[OK] 04_closeup_jawaban.png")

        page.screenshot(path=str(OUT_DIR / "05_panel_sumber.png"))
        print("[OK] 05_panel_sumber.png")

        browser.close()


if __name__ == "__main__":
    main()
