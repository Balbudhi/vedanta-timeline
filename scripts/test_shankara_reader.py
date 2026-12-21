"""Exercise the actual article in Chrome. Pass the root of a served checkout or production."""
import sys
from playwright.sync_api import sync_playwright, expect

with sync_playwright() as driver:
    browser = driver.chromium.launch(channel="chrome")
    page = browser.new_page(service_workers="block", reduced_motion="reduce")
    page.set_default_timeout(12000)
    home = sys.argv[1].rstrip("/") + "/?r=1#/article/shankara-aurobindo"
    # The real Kāma reader is the control. Check computed geometry and colour
    # so a parallel set of big chips cannot pass by reusing class names.
    def appearance(selector):
        return page.locator(selector).filter(visible=True).first.evaluate("""e => {
          const css = getComputedStyle(e);
          return ['fontSize','lineHeight','fontWeight','fontFamily','color','backgroundColor',
                  'borderLeftColor','borderLeftWidth','padding','borderRadius','boxShadow']
                 .map(prop => css[prop]);
        }""")
    page.goto(home.replace("shankara-aurobindo","gita-kama"))
    chip = ".voicebar .vchip"
    page.locator(chip).first.click()
    page.mouse.move(0,0)
    page.wait_for_timeout(200)
    reference = {s: appearance(s) for s in (chip, ".voice-who-link", ".verse-locus",
          ".verse .ix-deva.verse-deva", ".verse .ix-pada", ".verse .ix-en")}
    page.goto(home)
    page.locator(".sa-study .voicebar").wait_for()
    study = page.locator(".sa-study")
    expect(study).to_have_count(1)
    expect(study.locator(".voicebar")).to_have_count(1)
    expect(study.locator(".verse[data-locus]")).to_have_count(230)
    expect(study.locator(".sa-reading")).to_have_count(230)
    expect(study.locator("[data-part]")).to_have_count(9)
    assert not study.locator(".sa-options,.sa-help,.sa-skip").count()
    assert not study.get_by_text("All chapters", exact=True).count()
    study.evaluate("e => window.firstStudy = e")
    for selector, style in reference.items():
        assert appearance(".sa-study " + selector) == style, (selector,style,appearance(".sa-study " + selector))
    first = page.locator('section[data-locus="1"]')
    expect(first.locator(".sa-root")).to_be_in_viewport()
    page.locator(".sa-study .vchip").first.click()
    expect(first.locator(".sa-bhasya").first).to_be_hidden()
    page.locator(".sa-study .vchip").first.click()
    expect(first.locator(".sa-bhasya").first).to_be_visible()
    page.locator(".sa-toc > summary").click()
    intro = study.locator(".sa-toc > p").first
    assert intro.evaluate("""p=>parseFloat(getComputedStyle(p).fontSize)>=20 &&
        parseFloat(getComputedStyle(p).lineHeight)>=32"""), "Small desktop article type"
    page.locator('.sa-toc nav a[href$="/prologue"]').click()
    expect(page.locator('section[data-locus="prologue"]')).to_be_in_viewport()
    page.goto(home + "/isha/7", wait_until="domcontentloaded")
    section = page.locator('section[data-locus="7"]')
    expect(section).to_be_in_viewport()
    assert study.evaluate("e => e === window.firstStudy")
    root = section.locator('[data-source="IS_C01_V07"]')
    commentary = section.locator('[data-source="IS_C01_V07_B01"]')
    assert section.locator(".sa-skip").count() == 0
    assert root.locator(".ix-en").count() == 1, "Missing translation of the Upaniṣad"
    assert commentary.locator(".ix-en").count() == 1, "Missing translation of the commentary"
    assert section.evaluate("""s => [...s.querySelectorAll('.sa-root,.sa-bhasya,.sa-reading')]
        .map(e=>e.classList.contains('sa-root')?'root':e.classList.contains('sa-reading')?'essay':'commentary')
        .join(',')""") == "root,commentary,commentary,essay"
    card = page.locator(".wcard:visible")
    pada = root.locator(".w").first
    pada.hover()
    expect(card).to_have_count(0)
    pada.click()
    expect(card).to_have_count(1)
    expect(root.locator(".we.hi").first).to_be_visible()
    pada.click()
    expect(card).to_have_count(0)
    root.locator(".we").first.press("Enter")
    expect(card).to_have_count(1)
    expect(root.locator(".w.hi").first).to_be_visible()
    page.keyboard.press("Escape")
    expect(card).to_have_count(0)
    root.locator(".wsg").first.press("Space")
    expect(card).to_have_count(1)
    page.locator("#dpArticleBody").evaluate("e=>e.scrollTop+=40")
    expect(card).to_have_count(0)
    assert section.bounding_box()["x"] < page.viewport_size["width"] and page.url.endswith("/isha/7")
    compare = commentary.locator(".sa-pair")
    compare.locator(".ix-en").scroll_into_view_if_needed()
    page.wait_for_timeout(80)
    compare.locator(".ix-en").click(position={"x": 4, "y": 6})
    expect(card.locator("[lang=en]")).to_have_text(commentary.locator(".ix-en").inner_text())
    expect(card.locator("[lang=sa-Deva]")).to_have_text(commentary.locator(".ix-deva").inner_text())
    compare.locator(".ix-en").click(position={"x": 4, "y": 6})
    expect(card).to_have_count(0)
    section.locator(".sa-long summary").click()
    expect(section.locator(".sa-long p").first).to_be_visible()
    page.locator(".sa-toc > summary").click()
    english = page.get_by_role("checkbox", name="English only")
    english.check()
    expect(root.locator(".ix-deva")).to_be_hidden()
    expect(root.locator(".ix-en")).to_be_visible()
    expect(commentary.locator(".ix-en")).to_be_visible()
    expect(section.locator(".sa-reading")).to_be_visible()
    english.uncheck()
    expect(root.locator(".ix-deva")).to_be_visible()
    section.locator(".sa-gloss summary").first.click()
    expect(section.locator(".sa-gloss[open] [lang=sa]").first).to_be_visible()
    section.locator(".sa-cite").click()
    expect(page.locator(".cite-popover:visible, .citation-popover:visible").first).to_be_visible()
    page.keyboard.press("Escape")
    page.goto(home + "/chandogya-6/6.3.2")
    ch = page.locator('section[data-locus="6.3.2"]')
    expect(ch).to_be_in_viewport()
    assert study.evaluate("e => e === window.firstStudy")
    expect(ch.locator(".sa-root .ix-en")).to_be_visible()
    expect(ch.locator(".sa-bhasya .ix-en").first).to_be_visible()
    expect(ch.locator(".sa-reading")).to_be_visible()
    clause = ch.locator(".sa-bhasya .w").filter(has_text="sadātmanā")
    clause.scroll_into_view_if_needed()
    page.wait_for_timeout(100)
    clause.click()
    expect(card).to_contain_text("by having Sat as its self")
    expect(ch.locator(".sa-bhasya .we.hi")).to_have_text("with Being as its Self")
    page.keyboard.press("Escape")
    for theme in ("light", "dark"):
        page.emulate_media(color_scheme=theme)
        page.reload(wait_until="domcontentloaded")
        ch.wait_for()
        for width in (390, 768, 1280, 1920):
            page.set_viewport_size({"width": width, "height": 850})
            page.reload(wait_until="domcontentloaded")
            ch.wait_for()
            page.wait_for_timeout(330)
            pane = page.locator("#dpArticleBody")
            assert abs(ch.bounding_box()["y"] - pane.bounding_box()["y"]) < 14, (theme,width)
            assert ch.evaluate("s=>[s,s.closest('article'),document.documentElement].every(e=>e.scrollWidth<=e.clientWidth+1)"), (theme,width)
    browser.close()
    print("Śaṅkara study interaction and layout checks passed")
