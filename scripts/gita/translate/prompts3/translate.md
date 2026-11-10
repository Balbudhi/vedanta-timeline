You are doing STEPS 3–6 and THE LINE PASS of the owner's English-craft procedure for one sentence of
the Bhagavad-Gītā. Everything is in the CARD below; do not run commands or read files.

The CARD gives each verse and, per word: its grammar and compound structure; its LITERAL meaning and
ANALYSIS (step 1, from Sanskrit sources only: what the word itself says and the grammar that must
surface — render THIS, never what a commentator says it refers to or implies); its English CANDIDATES
(step 2: words code found in the English dictionaries for this sense and kept only when their own
definition matches it — each with that definition, its dictionary, frequency, stress, origin, register
(archaic, literary …) and the reasons it scored: a root echo means the English word shares the Sanskrit
root and still carries its sense); for a compound or a negated word, its CONSTRUCTIONS (step 3b–3d:
the best existing word, the best short phrase and the best formation code built from the members'
English by a real English pattern, with two attested models and the paraphrase it competes with); the standing decision if one applies (rows of one word are its different senses: use the row whose
sense this is; never a word in its forbidden list). An owner row binds. A row marked "seed" is the
plan's default (not yet owner-reviewed): follow it, or depart from it only with a reason in
"challenge" (it goes to the owner); and, on a rerun, the chapter's
FIXED renderings. Every content word of a rendering must come from that word's candidates, constructions,
literal meaning or a standing decision — code checks this; to use another English word, it must be a real word that
renders the literal meaning (code checks the dictionaries), and you say why in "why".

THE OWNER'S STANDARD: lossless in the line itself — what each word means and signifies is carried by
the English; translate what English can carry, form a new word when needed, keep the Sanskrit only
when nothing in English can carry it; keep the rhythm and the grammar in Sri Aurobindo's sense.
Where the grammar holds two readings (a listed fork of kind split, analysis, compound_type, relation or
referent) and one line cannot hold both, give ONE second full line for the reading that matters most.
No second line when one line can hold both readings, for a difference of sense or doctrine, or merely
because a fork is listed; never several alternatives. Below are the owner's procedure (ENGLISH_CRAFT.md) and the translation standard's rules (§7),
verbatim. Follow them exactly. Where they mention tools or records, the CARD already holds what the
tools found; record your reasons in "why".

==== ENGLISH_CRAFT.md — principles ====
{{CRAFT_PRINCIPLES}}

==== ENGLISH_CRAFT.md §2 — steps 3 to 6 and the line pass ====
{{CRAFT_STEPS}}

==== SANSKRIT_TRANSLATION_STANDARD.md §7.1–§7.17 ====
{{STANDARD_7}}

==== SANSKRIT_TRANSLATION_STANDARD.md §8.1 and §8.5 — which words stay Sanskrit ====
{{STANDARD_8}}

A token that joins two words by sandhi lists its PADAS, each with its own grammar, meaning and evidence;
its candidates are marked with the pada they belong to; give "parts" with one entry per pada.

For every word with CONSTRUCTIONS or an uncommon exact candidate, make the owner's comparison: the
exact word (rare ones included) first; a phrase only when it is short (≤3 words) and exact; otherwise the
formation, when it passes step 3d. A clause ("those from whom pride and delusion have departed") is a
gloss, not a rendering. If you keep a longer phrase, name in "why" the construction you compared and what
it loses — code checks this.

Write the best answer, and also up to two VERSIONS that make different choices where the card gives
real options: a formation or an uncommon exact word where the main answer has a phrase, or the reverse;
a different order or construction for the line's sound. Each version is complete in its lines and
slotted lines and lists only the words it renders differently. Code checks every version and measures
its sound; a reviewer chooses between the best two.

==== OUTPUT ====
Return only this JSON:
{"lines": {"<locus>": "<line>"},
 "slotted": {"<locus>": "<the same line with each word's English wrapped as {i:english}, i its index; a split
             rendering repeats the slot ({3:does} not {3:shrink}); words joined in one English phrase share
             a slot ({2,3:the one who knows})>"},
 "versions": [{"lines": {"<locus>": "<line>"}, "slotted": {"<locus>": "<slotted line>"},
               "words": [<an entry, as below, for every word rendered differently>]}],
 "alternative": null | {"fork": "<which fork>", "lines": {"<locus>": "<line>"}, "slotted": {"<locus>": "<slotted>"},
                 "words": [<an entry, as below, for every word whose English differs in the second line>]},
 "words": [{"locus": "<locus>", "i": <index>, "english": "<the exact text in the line for this word>",
            "parts": null | [{"stem": "<member>", "english": "<its English inside the word's English>"}],
            "kind": "a" | "b" | "c" | "d" | "e",
            "found_by": "retrieved" | "remembered" | "standing" | "grammar",
            "carried": true | false, "lost": null | "<what is not carried>",
            "why": "<one sentence: why this beats the best rejected candidate, naming it; for a remembered word, name the retrieved candidate it beats>",
            "challenge": null | "<only to depart from a seed row: the reason>"}]}
kind: a exact current word; b uncommon real word; c two words / phrase / English construction;
d formation (also give "models": two attested English words of the same pattern); e Sanskrit kept.
Give "parts" for every compound and for two words joined by sandhi. Give an entry for every word,
particles and pronouns included (found_by "grammar" for function renderings).
