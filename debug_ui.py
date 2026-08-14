from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1440, "height": 1000})
    console_msgs = []
    page.on("console", lambda m: console_msgs.append(f"[{m.type}] {m.text}"))
    page.goto("http://localhost:8501", wait_until="networkidle")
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

    for i in range(20):
        page.wait_for_timeout(2000)
        chips = page.locator(".source-chip").count()
        right_panel_text = ""
        try:
            right_panel_text = page.locator("text=Belum Ada Dokumen").count()
        except Exception:
            pass
        msgs = page.locator('[data-testid="stChatMessage"]').count()
        print(f"t={2*(i+1)}s chips={chips} empty_panel_visible={right_panel_text} chat_msgs={msgs}")

    print("\n--- console errors/warnings ---")
    for m in console_msgs[-30:]:
        print(m)

    browser.close()
