"""Check the mounted study, deep links, word controls and return from author entries."""
import sys
from playwright.sync_api import sync_playwright, expect

base = sys.argv[1].rstrip("/") + "/?r=1#/article/shankara-aurobindo"
with sync_playwright() as driver:
    browser = driver.chromium.launch(channel="chrome")
    page = browser.new_page(service_workers="block", reduced_motion="reduce")
    page.set_default_timeout(25000)
    page.goto(base + "/chandogya-6/6.3.2", wait_until="domcontentloaded")
    study = page.locator(".sa-study")
    passage = study.locator('[data-locus="6.3.2"]')
    expect(passage).to_be_in_viewport(timeout=25000)
    pane = page.locator("#dpArticleBody")
    card = page.locator(".wcard:visible")
    # Every Sanskrit letter must belong to a live token, including notes and colophons.
    assert study.evaluate(r"""a => {
      const rows = a.querySelectorAll('[data-source]');
      if (new Set([...rows].map(e=>e.dataset.source)).size !== 1624 ||
          a.querySelectorAll('.sa-rubric').length !== 317 ||
          a.querySelectorAll('.sa-gloss p').length !== 3407) return false;
      for (const row of rows) if (!row.querySelector('.ix-deva') || !row.querySelector('.ix-pada')) return false;
      // Require each reviewed IAST word to be reachable in both other lines.
      for (const block of a.querySelectorAll(".ix[data-wscope]:not(.sa-pair)")) {
        const keys = selector => new Set([...block.querySelectorAll(selector)]
          .flatMap(el => el.dataset.wi.trim().split(/\s+/)));
        const words = keys(".ix-pada [data-wi]");
        if (!words.size) return false;
        for (const selector of [".ix-en [data-wi]", ".ix-deva [data-wi]"]) {
          const other = keys(selector);
          if (other.size !== words.size || [...words].some(k => !other.has(k))) return false;
        }
      }
      for (const line of a.querySelectorAll('.ix-deva, .ix-pada, .sa-gloss p')) {
        const scan = document.createTreeWalker(line, NodeFilter.SHOW_TEXT);
        while (scan.nextNode()) {
          const t = scan.currentNode;
          if (/\p{L}/u.test(t.data) && !t.parentElement.closest('.w[data-wi],.wsg[data-wi]')) return false;
        }
      }
      return true;
    }""")
    def activate(token):
        token.scroll_into_view_if_needed()
        page.wait_for_timeout(140)
        token.press("Enter")
        expect(card).to_have_count(1)
    linked = passage.locator(".sa-bhasya .ix-pada .w:not([data-wi^=p])").filter(has_text="sadātmanā").first
    activate(linked)
    expect(card.locator("button:focus")).to_have_count(1)
    page.keyboard.press("Escape")
    expect(card).to_have_count(0)
    expect(linked).to_be_focused()
    printed = study.locator('[data-source="Ch_C06_S03_V02_B02"] .ix-pada .w').filter(has_text="buddhipūrvakamanekaśatasahasrānarthāśrayaṃ").first
    activate(printed)
    expect(card).to_contain_text("buddhipūrvakamanekaśatasahasrānarthāśrayaṃ")
    expect(card.locator(".wc-gl")).to_have_count(0)
    page.keyboard.press("Tab")
    expect(card).to_have_count(0)
    header = study.locator(".sa-rubric").first
    activate(header.locator(".ix-pada .w").first)
    expect(header.locator(".ix-en .we.hi").first).to_be_visible()
    page.keyboard.press("Escape")
    page.goto(base + "/isha/7")
    verse = study.locator('[data-locus="7"]')
    expect(verse).to_be_in_viewport()
    verse.locator(".sa-long summary").click()
    gloss = verse.locator(".sa-gloss").first
    gloss.locator("summary").click()
    for trigger, who in [(verse.locator(".voice-who-link").first, "sankara"),
                         (gloss.locator('[data-thinker-link="anandagiri"]'), "anandagiri")]:
        trigger.evaluate("e=>e.scrollIntoView({block:'center'})")
        before = pane.evaluate("e=>e.scrollTop")
        trigger.click()
        for attempt in range(2):
            expect(page).to_have_url(base.split("#")[0] + "#/thinker/" + who)
            expect(page.locator("#detailContent")).to_be_visible()
            page.go_back()
            expect(trigger).to_be_focused(timeout=15000)
            expect(trigger).to_be_in_viewport()
            expect(verse.locator(".sa-long[open], .sa-gloss[open]")).to_have_count(2)
            page.wait_for_timeout(400)  # allow pending font/width observers to run
            assert abs(pane.evaluate("e=>e.scrollTop") - before) <= 1
            if not attempt:
                page.go_forward()
    browser.close()
    print("Śaṅkara word coverage, keyboard and navigation checks passed")
