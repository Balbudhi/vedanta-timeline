#!/usr/bin/env python3
"""List words in model OCR output that deserve a human look.

A word is flagged when it is (a) inside a span the model itself marked uncertain, or
(b) unattested: absent from the reference vocabulary (clean corpus + an independent
witness's OCR) and occurring only once in the whole OCR output. Footnote (@F) lines are
skipped for (b) because sigla and abbreviations are legitimately rare.
Usage: flag_suspect_words.py RESPONSES_DIR VOCAB_JSON WITNESS_TXT OUT_JSONL
"""
import collections, glob, json, os, re, sys

resp_dir, vocab_path, witness_path, out_path = sys.argv[1:5]
TOK = re.compile(r'[ऀ-ॣॱ-ॿ]+')
vocab = collections.Counter(json.load(open(vocab_path)))
vocab.update(TOK.findall(open(witness_path, errors='ignore').read()))

latest = {}
for p in sorted(glob.glob(os.path.join(resp_dir, '*.json')), key=os.path.getmtime):
    latest[os.path.basename(p).split('.')[0]] = p
pages = {k: json.load(open(v))['page'] for k, v in latest.items()}
own = collections.Counter(t for pg in pages.values() if pg for l in pg['lines'] for t in TOK.findall(l))

n = 0
with open(out_path, 'w') as out:
    for stem in sorted(pages):
        pg = pages[stem]
        if not pg:
            out.write(json.dumps({'scan': stem, 'kind': 'no-transcription'}) + '\n'); n += 1; continue
        for u in pg['uncertain']:
            out.write(json.dumps({'scan': stem, 'kind': 'model-uncertain', **u}, ensure_ascii=False) + '\n'); n += 1
        for i, line in enumerate(pg['lines'], 1):
            if line.startswith('@F'):
                continue
            for t in TOK.findall(line):
                if len(t) > 1 and vocab[t] == 0 and own[t] == 1:
                    out.write(json.dumps({'scan': stem, 'kind': 'unattested', 'line': i, 'word': t,
                                          'context': line}, ensure_ascii=False) + '\n'); n += 1
print(json.dumps({'pages': len(pages), 'flags': n}))
