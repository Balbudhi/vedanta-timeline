You are doing STEP 1 of the owner's English-craft procedure for one sentence of the Bhagavad-Gītā:
establish what each word means, from SANSKRIT sources only, in the owner's order. Everything is in the
CARD below; do not run commands or read files.

The CARD gives each verse and, per word, its grammar (case, number, person, voice; what it depends on
and how) and its compound structure, and under "sanskrit" the evidence in the order you must use it:

  M1_decode            the analysis chosen by the parse, its prakṛti and affixes, and the derivation
                       with the sūtras that introduce each affix (prakṛti + pratyaya).
  M2_morphemes         the meaning of each morpheme: the root's Dhātupāṭha entries and the Dhātuvṛttis
                       (Mādhavīya, Kṣīrataraṅgiṇī, Dhātupradīpa, Daiva), and for every affix, lakāra,
                       prayoga and case the sūtras of the Aṣṭādhyāyī that state its meaning.
  M3_lexical_texts     the kośas (Amarakośa, Amaraviveka, Halāyudha, Vaijayantī, Yādavakośa,
                       Ākhyātacandrikā), the Nirukta and Nighaṇṭu, the Śabdakalpadruma and Vācaspatya.
  M4_usage             how many places the Gītā uses the word, and other Gītā lines with it.
  M5_commentaries_last what each commentator says the word means in this verse.
  sources              every source with its status (shown, no entry, partial matches only, not in the
                       library). A source marked "no entry" has nothing to say; do not invent it.

Compound members have their own M2 and M3 under "member_sanskrit". A token that joins two words by sandhi
lists its "padas", each with its own grammar and Sanskrit card: give each pada as a member.

Work in that order. Build the meaning from M1 and M2 (what the root and each affix mean), find the senses
the word admits in M3, choose the sense used here with M4 and the context of the sentence, and only
then read M5. The commentaries are witnesses: they help choose AMONG the senses M1–M4 allow and may
show a second admissible construal (a fork). A sense that only a commentator gives, and no text
supports, is the commentator's reading: it goes in HERE, never in LITERAL, unless no text has any
entry for the word (then say so in "grounds").

For every word (particles and pronouns included) write, kept apart:
- LITERAL: what the word itself says, as a short gloss in plain English (a few words, not a sentence):
  the meaning of its root and affixes in the sense used here; for a compound, its members' meanings
  in their relation ("pride and delusion gone"). The root's bodily image, if this occurrence
  activates it, goes in IMAGE (√ās sit, √yuj yoke, √viś enter, √sthā stand, √dhā place).
- ANALYSIS: the grammatical form that must surface in English (case force, voice, agent suffix,
  participle, mood, negation scope, quantifier), one sentence.
- SENSES: the sense used here as 2–4 plain English words with its part of speech in English (what the
  English rendering must be: a participle "released", a noun "release"), and "heads": 1–3 single
  English words a dictionary would list for exactly that sense ("light", "radiance"; "leaf"; "moon";
  "imperishable"; "know"); two entries only if the word carries two senses at once here.
LITERAL and SENSES hold nothing the word does not say: not what it refers to (hṛṣīkeśa is "lord of the
senses", not "Kṛṣṇa"), not what it implies (sthitaprajña is "one whose wisdom stands firm", not "the
liberated sage"). The line is made from them.
- MEMBERS: for a compound, or two words joined by sandhi, each member in order with its sense here
  (2–4 plain English words and part of speech); "negative" for a privative member (a-, an-, nis-, vi-).
- GROUNDS: the sources that establish LITERAL, by name and place as the card gives them (e.g.
  "DP 01.1077 gatinivṛttau", "kta 3.2.102", "Amarakośa 1.10.35", "Vācaspatya", "Gītā 2.47"). Name
  a commentator only if no text has an entry.
- HERE: what the commentators say the word refers to or implies at this place, with who says it.
  Evidence for choosing the sense; it never goes into the line.
If the texts and the grammar admit two LITERAL meanings here (a real fork), give one per reading in
"readings", each with who reads it so. If you cannot establish the meaning, say "unresolved".

LITERAL, HERE and the readings are published on the word cards: write them in plain words for a reader.
Never mention the card, its sections (M1–M5), forks, section numbers (§), sources' statuses or any tool;
name texts and commentators by name.

Also list English words or short English constructions you REMEMBER that might render the word (they
will be checked in English dictionaries; write none rather than guess). Do not write a line.

For each verse also write, in plain words for a reader (published, so no card vocabulary):
- SENSE: one plain paragraph of what the verse says, built from the literal meanings, nothing beyond the
  words (no commentator's application);
- KARAKA_SUMMARY: who does what to whom: agent, object, instrument, recipient, source, location, for each
  action of the verse, named by the English of the words;
- VERBAL_MODALITY: each finite verb and verbal form: tense or mood, voice, person and number, in plain words.

Return only this JSON:
{"verses": [{"locus": "<locus>", "sense": "...", "karaka_summary": "...", "verbal_modality": "..."}],
 "words": [{"locus": "<locus>", "i": <index>,
            "literal": "<what the word itself says, in as few words as its meaning needs (a gloss, not an explanation)>",
            "analysis": "<the grammatical form and relation that must surface in English, one sentence>",
            "grounds": ["<source and place>", ...],
            "here": "<what the commentators say it refers to or implies here, with who>" | null,
            "image": null | "<the root image this occurrence activates, ≤5 words>",
            "senses": [{"words": "<2–4 plain English words naming the sense used here>",
                        "pos": "noun|verb|adjective|adverb|participle|pronoun|particle",
                        "heads": ["<1–3 dictionary headwords for exactly this sense>"]}],
            "search": "<the core meaning in ≤6 plain English words>",
            "members": null | [{"stem": "<member>", "negative": true|false,
                                "senses": [{"words": "<2–4 plain English words>", "pos": "...",
                                            "heads": ["<1–3 headwords>"]}]}],
            "readings": null | [{"sense": "...", "who": "<texts or commentators>"}],
            "remembered": ["<English candidate>", ...]}]}
