"""Check every aligned word and its reverse links on a served checkout or live site.

Use real click events on mounted nodes, including those outside the viewport.
test_shankara_reader.py separately exercises pointer hit testing and layout.
"""
import json
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

DATA = Path(__file__).resolve().parents[1] / "data/articles/passages"


def passages(name):
    return json.loads((DATA / (name + ".json")).read_text())["passages"]


def expected_studies():
    studies = {}
    for name in ("isha", "ch6", "words-7", "words-8", "studies", "frames"):
        for record in passages("shankara-" + name):
            if record.get("wordStudy"):
                # The aligned clause inside the longer 6.3.2 commentary.
                ref = record["wordStudy"]["id"]
                record = dict(record, words=next(p["words"] for p in passages("medhananda")
                                                 if p["id"] == ref))
            if record.get("words"):
                key = record["id"]
                assert key not in studies, key
                studies[key] = record
    return studies


CHECK = r"""(row, expected) => {
    const words = [...row.querySelectorAll('.ix-pada .w:not([data-wi^="p"])')];
    const groups = [...row.querySelectorAll('.ix-deva .wsg, .ix-en .we')];
    const card = () => document.querySelector('#reader-word:not([hidden])');
    const ids = el => el.dataset.wi.split(/\s+/);
    if (words.length !== expected.length) return 'word count: ' + words.length;
    for (const [i, el] of words.entries()) {
        const [word, gloss, locus, note] = expected[i];
        const fail = why => i + ' ' + word + ': ' + why;
        if (el.textContent !== word || el.dataset.wi !== String(i)) return fail('order');
        el.click();
        const overlay = card();
        if (!overlay || overlay.getAttribute('aria-label') !== word) return fail('card');
        if (overlay.querySelector('.wc-mean')?.textContent !== gloss) return fail('gloss');
        if (locus && !overlay.textContent.includes('Dhātupāṭha ' + locus)) return fail('root');
        if (note && !overlay.textContent.includes(note)) return fail('note');
        if (!el.matches('.hi') || !row.querySelector('.ix-deva .hi') ||
            !row.querySelector('.ix-en .hi')) return fail('missing highlight');
        if (groups.some(g => ids(g).includes(String(i)) !== g.matches('.hi'))) {
            return fail('wrong highlight');
        }
    }
    words.at(-1).click();
    for (const group of groups) {
        const keys = ids(group);
        group.click();
        const active = words.filter(el => el.matches('.hi'));
        if (active.length !== keys.length || active.some(el => !keys.includes(el.dataset.wi))) {
            return 'reverse selection: ' + keys;
        }
        const overlay = card();
        if (!overlay) return 'reverse card: ' + keys;
        const selector = keys.length > 1 ? '.wc-group-entry .wc-word' : '.wc-top .wc-word';
        const names = [...overlay.querySelectorAll(selector)].map(el => el.textContent);
        if (names.length !== active.length || active.some((el,i) => el.textContent !== names[i])) {
            return 'reverse words: ' + names;
        }
    }
    groups.at(-1).click();
    return words.length;
}"""


def check(page, origin):
    expected = expected_studies()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(origin.rstrip("/") + "/?r=1#/article/shankara-aurobindo/isha/prologue", wait_until="domcontentloaded")
    root = page.locator(".sa-study")
    root.locator(".ix-pada .w").first.wait_for(timeout=30000)
    # A newly mounted source of aligned records must also be in this check.
    live = root.locator('.ix-pada .w:not([data-wi^="p"])').evaluate_all(
        'nodes => [...new Set(nodes.map(n => n.closest("[data-source]").dataset.source))]'
    )
    assert set(live) == set(expected), set(live) ^ set(expected)
    total = rendered = 0
    for key, record in expected.items():
        assert re.fullmatch(r"[A-Za-z0-9_]+", key), key
        row = root.locator(f'[data-source="{key}"] .ix[data-wscope]')
        data = [[w["iast"], w["gloss"], w.get("dhatupatha", {}).get("locus"), w.get("note")]
                for w in record["words"]]
        # A split commentary such as 6.3.2 repeats the verse as context.
        # It has independent handlers each time it appears.
        instances = row.all()
        assert instances, key
        for index, instance in enumerate(instances):
            result = instance.evaluate(CHECK, data)
            assert result == len(data), (key, index, result)
            rendered += result
        total += len(data)
    assert not errors, errors
    print(f"Checked {total} aligned cards in {len(expected)} rows ({rendered} occurrences), both directions.", flush=True)


if __name__ == "__main__":
    with sync_playwright() as driver:
        browser = driver.chromium.launch(channel="chrome")
        tab = browser.new_page(service_workers="block", reduced_motion="reduce")
        try:
            check(tab, sys.argv[1])
        finally:
            tab.close()
            browser.close()
