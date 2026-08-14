"""
Capture Screenshots - Chatbot Perda Kota Pekanbaru
===================================================
Script sekali-pakai untuk mengambil screenshot NYATA dari aplikasi yang sedang
berjalan (localhost:8501), untuk dilampirkan pada laporan Bab IV.
Menggunakan Playwright (headless Chromium).
"""

import time
from pathlib import Path
from playwright.sync_api import sync_playwright

OUT_DIR = Path(__file__).parent / "docs_images"
OUT_DIR.mkdir(exist_ok=True)
BASE_URL = "http://localhost:8501"


def wait_streamlit_idle(page, timeout=60):
    """Tunggu hingga tidak ada elemen 'running' status di Streamlit."""
    page.wait_for_timeout(1500)
    for _ in range(timeout):
        running = page.locator('[data-testid="stStatusWidget"]').count()
        if running == 0:
            break
        page.wait_for_timeout(1000)


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        page.goto(BASE_URL, wait_until="networkidle")
        wait_streamlit_idle(page)
        page.wait_for_timeout(2000)

        # 1. Landing / welcome screen
        page.screenshot(path=str(OUT_DIR / "01_landing.png"))
        print("[OK] 01_landing.png")

        # 2. Mulai percakapan baru (agar bersih dari riwayat lama)
        new_chat_btn = page.get_by_text("Percakapan Baru", exact=False).first
        try:
            new_chat_btn.click(timeout=5000)
            page.wait_for_timeout(2000)
        except Exception:
            pass

        # 3. Kirim pertanyaan uji -> tangkap alur retrieval + jawaban
        textarea = page.locator('textarea[data-testid="stChatInputTextArea"]')
        textarea.click()
        textarea.fill("Berapa sanksi denda bagi orang yang merokok di Kawasan Tanpa Rokok?")
        textarea.press("Enter")

        # Tangkap saat typing indicator muncul (retrieval berlangsung)
        page.wait_for_timeout(2500)
        page.screenshot(path=str(OUT_DIR / "02_retrieval_in_progress.png"))
        print("[OK] 02_retrieval_in_progress.png")

        # Tunggu jawaban lengkap (streaming selesai + rerun)
        for _ in range(40):
            page.wait_for_timeout(1500)
            content = page.locator('[data-testid="stChatMessageContent"]').all_inner_texts()
            if len(content) >= 2 and len(content[-1]) > 200:
                break
        page.wait_for_timeout(3000)

        # 4. Screenshot jawaban lengkap + panel sumber dokumen
        page.screenshot(path=str(OUT_DIR / "03_jawaban_dengan_sitasi.png"), full_page=True)
        print("[OK] 03_jawaban_dengan_sitasi.png")

        # 5. Close-up: bubble jawaban assistant saja
        try:
            msgs = page.locator('[data-testid="stChatMessage"]')
            last_assistant = msgs.nth(msgs.count() - 1)
            last_assistant.screenshot(path=str(OUT_DIR / "04_closeup_jawaban.png"))
            print("[OK] 04_closeup_jawaban.png")
        except Exception as e:
            print("[SKIP] closeup jawaban:", e)

        # 6. Close-up: panel kanan (Sumber Dokumen)
        try:
            cols = page.locator('[data-testid="stVerticalBlockBorderWrapper"]')
            if cols.count() > 0:
                # ambil screenshot region kolom kanan secara keseluruhan
                right_panel = page.locator("text=Sumber Dokumen").first
                right_panel.scroll_into_view_if_needed()
                page.wait_for_timeout(500)
        except Exception:
            pass
        page.screenshot(path=str(OUT_DIR / "05_panel_sumber.png"))
        print("[OK] 05_panel_sumber.png")

        # 7. Sidebar riwayat close-up
        try:
            sidebar = page.locator('[data-testid="stSidebar"]')
            sidebar.screenshot(path=str(OUT_DIR / "06_sidebar.png"))
            print("[OK] 06_sidebar.png")
        except Exception as e:
            print("[SKIP] sidebar:", e)

        browser.close()
        print("\nSelesai. Semua screenshot tersimpan di:", OUT_DIR)


if __name__ == "__main__":
    main()
