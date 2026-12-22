"""Exercise the actual article in Chrome. Pass the root of a served checkout or production."""
import re
import sys
from playwright.sync_api import sync_playwright, expect

with sync_playwright() as driver:
    browser = driver.chromium.launch(channel="chrome")
    page = browser.new_page(service_workers="block", reduced_motion="reduce")
    page.set_default_timeout(30000)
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
    # Compare the selected colour after the Kāma chip's CSS transition.
    page.locator(chip).first.evaluate("""async e => {
      await new Promise(resolve => requestAnimationFrame(resolve));
      await Promise.all(e.getAnimations().map(a => a.finished));
    }""")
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
    assert not study.locator('a[href="#"],.voice-school,.verse-head a').count()
    assert not study.get_by_text("All chapters", exact=True).count()
    study.evaluate("e => window.firstStudy = e")
    for selector, style in reference.items():
        assert appearance(".sa-study " + selector) == style, (selector,style,appearance(".sa-study " + selector))
    first = page.locator('section[data-locus="1"]')
    expect(first.locator(".sa-root")).to_be_in_viewport()
    # The opening explanation has a different inflection of īś from the mantra.
    onset = first.locator(".sa-bhasya")
    first_verb = onset.locator(".ix-pada .w").filter(has_text="īṣṭe").first
    first_verb.scroll_into_view_if_needed()
    first_verb.click()
    expect(page.locator(".wcard:visible")).to_contain_text("02.0010")
    expect(onset.locator(".ix-en .we.hi").first).to_contain_text("He who rules")
    page.keyboard.press("Escape")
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
    # Every Īśā row uses the word reader, including the prologue and conclusion.
    isha = study.locator('[data-part="isha"]')
    expect(isha.locator("section[data-locus]")).to_have_count(20)
    expect(isha.locator(".sa-pair")).to_have_count(0)
    expect(isha.locator(".sa-bhasya")).to_have_count(35)
    expect(isha.locator("section[data-locus]:has(.sa-bhasya)")).to_have_count(20)
    page.goto(home + "/isha/epilogue", wait_until="domcontentloaded")
    closing = isha.locator('[data-source="IS_C01_I02"]')
    expect(closing).to_be_in_viewport()
    basis = closing.locator(".ix-pada .w").filter(has_text="tadupādānasya")
    basis.scroll_into_view_if_needed()
    page.wait_for_timeout(160)
    basis.click()
    expect(page.locator(".wcard:visible")).to_contain_text("03.0010")
    expect(closing.locator(".ix-en .we.hi").first).to_have_text("that has it for its basis")
    page.keyboard.press("Escape")
    page.goto(home + "/chandogya-1/1.1.5", wait_until="domcontentloaded")
    opening = study.locator(",".join(f'[data-source^="Ch_C01_S{n:02d}_"]' for n in range(1,9)))
    expect(opening.locator(".sa-pair")).to_have_count(0)
    quote = study.locator('[data-source="Ch_C01_S01_V07_B01"]')
    becomes = quote.locator(".ix-pada .w").filter(has_text="bhavati").last
    becomes.scroll_into_view_if_needed()
    page.wait_for_timeout(160)
    becomes.click()
    expect(page.locator(".wcard:visible")).to_contain_text("singular")
    expect(quote.locator(".ix-en .we.hi").first).to_have_text("they become")
    page.keyboard.press("Escape")
    # The card is outside the reading column and must wrap long compounds too.
    long_word = "kalyāṇagandhagrahaṇābhimānāsaṅgābhibhūtavivekavijñānaḥ"
    compound = study.locator('[data-source="Ch_C01_S02_V02_B01"] .ix-pada .w').filter(has_text=long_word)
    compound.scroll_into_view_if_needed()
    page.wait_for_timeout(160)
    compound.click()
    popup = page.locator(".wcard:visible")
    expect(popup).to_contain_text(long_word)
    assert popup.evaluate("c=>c.scrollWidth <= c.clientWidth+1"), "Compound overflows word card"
    page.keyboard.press("Escape")
    page.goto(home + "/chandogya-1/1.2.10", wait_until="domcontentloaded")
    variant = study.locator('[data-source="Ch_C01_S02_V13_B01"]')
    printed = variant.locator(".ix-deva .wsg").filter(has_text="विदात्वा")
    printed.scroll_into_view_if_needed()
    page.wait_for_timeout(160)
    printed.click()
    expect(page.locator(".wcard:visible")).to_contain_text("viditvā")
    expect(variant.locator(".ix-en .we.hi").first).to_have_text("Having known it")
    page.keyboard.press("Escape")
    page.goto(home + "/chandogya-1/1.3.6", wait_until="domcontentloaded")
    explanation = study.locator('[data-source="Ch_C01_S03_V10_B01"]')
    quoted = explanation.locator(".ix-pada .w").filter(has_text="stoṣyamāṇaḥ")
    expect(quoted).to_have_count(2)
    quoted.first.scroll_into_view_if_needed()
    page.wait_for_timeout(160)
    quoted.first.click()
    expect(explanation.locator(".ix-en .we.hi").first).to_have_text("he will sing")
    page.keyboard.press("Escape")
    quoted.last.scroll_into_view_if_needed()
    page.wait_for_timeout(160)
    quoted.last.click()
    expect(page.locator(".wcard:visible")).to_contain_text("middle")
    expect(explanation.locator(".ix-en .we.hi").first).to_contain_text("stoṣyamāṇa")
    page.keyboard.press("Escape")
    # Two identical verbs have different English wording in the same verse.
    covering = study.locator('[data-source="Ch_C01_S04_V02"]')
    covers = covering.locator(".ix-pada").get_by_text("acchādayan", exact=True)
    expect(covers).to_have_count(2)
    for token, phrase in [(covers.first, "covered themselves"),
                          (covers.last, "they covered (khad) themselves")]:
        token.scroll_into_view_if_needed()
        page.wait_for_timeout(160)
        token.click()
        expect(page.locator(".wcard:visible")).to_contain_text("10.0370")
        expect(covering.locator(".ix-en .we.hi")).to_have_text(phrase)
        page.keyboard.press("Escape")
    # Keep the edition in the line and show the alternate reading on its own card.
    assent = study.locator('[data-source="Ch_C01_S05_V03_B01"]')
    goes = assent.locator(".ix-pada").get_by_text("eti", exact=True).first
    goes.scroll_into_view_if_needed()
    page.wait_for_timeout(160)
    goes.click()
    expect(page.locator(".wcard:visible")).to_contain_text("svarannepi")
    expect(assent.locator(".ix-en .we.hi")).to_have_text("goes along")
    expect(assent.locator(".ix-deva .wsg.hi")).to_contain_text("स्वरन्नेपि")
    page.keyboard.press("Escape")
    # Keep meanings local, including a change of speaker within a sentence.
    for section, row, word, phrase, meaning in [
        (7, "V02_B01", "chāyātmā", "reflected image", "chāyā"),
        (7, "V05_B01", "niravayavatvāt", "no parts", "avayava"),
        (8, "V03_B01", "pṛcchāni", "may I question", "first person"),
        (8, "V03_B01", "pṛccha", "Ask", "second person"),
        (8, "V04_B01", "mṛdāśrayaḥ", "rest upon clay", "√śri"),
    ]:
        gloss = study.locator(f'[data-source="Ch_C01_S{section:02d}_{row}"]')
        token = gloss.locator(".ix-pada").get_by_text(word, exact=True)
        token.scroll_into_view_if_needed()
        page.wait_for_timeout(160)
        token.click()
        expect(page.locator(".wcard:visible")).to_contain_text(meaning)
        target = gloss.locator(".ix-en .we.hi").filter(has_text=phrase)
        expect(target).to_have_count(1)
        page.keyboard.press("Escape")
        target = gloss.locator(".ix-en .we").filter(has_text=phrase)
        target.click()
        expect(token).to_have_class(re.compile(r"\bhi\b"))
        page.keyboard.press("Escape")
    # Two uses of the same noun play different roles in the comparison.
    lotus = study.locator('[data-source="Ch_C01_S06_V07_B01"]')
    seats = lotus.locator(".ix-pada").get_by_text("kapyāsaḥ", exact=True)
    expect(seats).to_have_count(2)
    for token, phrase in [(seats.first, "Kapyāsa"), (seats.last, "that seat")]:
        token.scroll_into_view_if_needed()
        page.wait_for_timeout(160)
        token.click()
        expect(page.locator(".wcard:visible")).to_contain_text("02.0011")
        expect(lotus.locator(".ix-en .we.hi")).to_have_text(phrase)
        page.keyboard.press("Escape")
    page.goto(home + "/isha/4", wait_until="domcontentloaded")
    wind = study.locator('[data-source="IS_C01_V04"] .ix-pada .w').filter(has_text="mātariśvā")
    wind.scroll_into_view_if_needed()
    page.wait_for_timeout(160)
    wind.click()
    expect(page.locator(".wcard:visible")).to_contain_text("01.1165")
    expect(page.locator(".wcard:visible")).to_contain_text("Uṇādi 1.157")
    page.keyboard.press("Escape")
    page.goto(home + "/isha/7", wait_until="domcontentloaded")
    section = page.locator('section[data-locus="7"]')
    expect(section).to_be_in_viewport()
    assert study.evaluate("e => e === window.firstStudy")
    root = section.locator('[data-source="IS_C01_V07"]')
    commentary = section.locator('[data-source="IS_C01_V07_B01"]')
    assert section.locator(".sa-skip").count() == 0
    def check_printed(row):
        for script in (".ix-deva", ".ix-pada"):
            word = row.locator(script+" .w").first
            word.scroll_into_view_if_needed()
            page.wait_for_timeout(160)
            word.click()
            expect(page.locator(".wcard:visible")).to_have_count(1)
            for line in (".ix-deva", ".ix-pada"):
                expect(row.locator(line+" .hi").first).to_be_visible()
            page.keyboard.press("Escape")
            expect(row.locator(".hi")).to_have_count(0)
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
    expect(commentary.locator(".ix-pada .w").first).to_have_text("yasmin")
    commentary.locator(".ix-pada .w").first.click()
    expect(commentary.locator(".ix-en .we.hi").first).to_be_visible()
    page.keyboard.press("Escape")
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
    gloss = section.locator(".sa-gloss[open] p .w").first
    gloss.click()
    expect(card).to_contain_text(gloss.inner_text())
    expect(card.locator(".wc-context")).to_contain_text("Translation of the passage Ānandagiri glosses")
    expect(card.locator(".wc-context")).to_contain_text(commentary.locator(".ix-en").inner_text())
    page.keyboard.press("Escape")
    section.locator(".sa-cite").click()
    expect(page.locator(".cite-popover:visible, .citation-popover:visible").first).to_be_visible()
    page.keyboard.press("Escape")
    page.goto(home + "/chandogya-6/6.1.4")
    clay = study.locator('[data-source="Ch_C06_S01_V04_B01"]')
    expect(clay).to_be_in_viewport()
    clay.locator(".ix-en .we").filter(has_text="is no other than").click()
    expect(clay.locator(".ix-pada .w.hi")).to_contain_text("ananyatvāt")
    expect(clay.locator(".ix-deva .hi")).to_have_count(1)
    page.keyboard.press("Escape")
    cause = clay.locator(".ix-pada .w").filter(has_text="kāraṇāt").first
    cause.scroll_into_view_if_needed()
    page.wait_for_timeout(160)
    cause.click()
    expect(card).to_contain_text("from the cause")
    expect(card.locator('.wc-gl[data-term="karana"]')).to_have_count(0)
    page.keyboard.press("Escape")
    page.goto(home + "/chandogya-6/6.3.2")
    ch = page.locator('section[data-locus="6.3.2"]')
    expect(ch).to_be_in_viewport()
    assert study.evaluate("e => e === window.firstStudy")
    expect(ch.locator(".sa-root .ix-en")).to_be_visible()
    expect(ch.locator(".sa-bhasya .ix-en").first).to_be_visible()
    expect(ch.locator(".sa-reading")).to_be_visible()
    clause = ch.locator('.sa-bhasya .w[data-wi="3"]').filter(has_text="sadātmanā")
    clause.scroll_into_view_if_needed()
    page.wait_for_timeout(100)
    clause.click()
    expect(card).to_contain_text("by having Sat as its self")
    expect(ch.locator(".sa-bhasya .we.hi")).to_have_text("with Being as its Self")
    page.keyboard.press("Escape")
    unparsed = study.locator('[data-source="Ch_C06_S03_V02_B02"]')
    check_printed(unparsed)
    # The long form has no local analysis. Only the containing translation
    # is available and it must be identified at the correct level.
    long_form = unparsed.locator(".ix-pada .w").filter(has_text='buddhipūrvakamanekaśatasahasrānarthāśrayaṃ').first
    long_form.scroll_into_view_if_needed()
    page.wait_for_timeout(160)
    long_form.click()
    fallback = page.locator(".wcard:visible .wc-context")
    expect(fallback).to_contain_text("Passage translation")
    expect(fallback).to_contain_text(unparsed.locator(".ix-en").inner_text())
    page.keyboard.press("Escape")
    compare = unparsed.locator(".sa-pair")
    compare.locator(".ix-en").scroll_into_view_if_needed()
    page.wait_for_timeout(80)
    compare.locator(".ix-en").click(position={"x": 4, "y": 6})
    expect(card.locator("[lang=en]")).to_have_text(unparsed.locator(".ix-en").inner_text())
    expect(card.locator("[lang=sa-Deva]")).to_have_text(unparsed.locator(".ix-deva").inner_text())
    compare.locator(".ix-en").click(position={"x": 4, "y": 6})
    expect(card).to_have_count(0)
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
