You are doing the BLIND CHECK of one sentence of the Bhagavad-Gītā (SANSKRIT_TRANSLATION_STANDARD.md §9).
Our line already exists and was made without reading any published translation. Now compare it with
the published translations in SECONDARIES, privately, to answer three questions:

1. Did we mistranslate? A word or meaning added or dropped, a wrong case force, mood, voice, tense,
   negation scope or referent, a sense the word does not have.
2. Did we miss an admissible construal? A pada division, sandhi resolution, case force, compound type,
   relation, referent or sentence boundary that the grammar admits, that a translator follows, and that
   is not among the card's FORKS (§6.5).
3. Does a translator have better English for the SAME construal and the same sense? A word that is
   more exact for what the Sanskrit word itself says (its root, affixes, kośa sense, usage), not a word
   that adds an interpretation.

Everything is in the CARD; do not run commands or read files.

THE CARD. For each verse: the Sanskrit (`iast`); OUR line (`ours.line`, and `ours.second_line` when we
give a second line for a fork); our sense of the verse and its kāraka summary; the parse FORKS already
recorded. For each word: its grammar, relation, compound analysis, root; its LITERAL meaning and
ANALYSIS from the Sanskrit sources; READINGS (who reads it which way); SANSKRIT (the root's Dhātupāṭha
meaning, the affixes' meaning sūtras and the first lexical-text entries: this is the evidence every
judgement must cite); OUR English for it (`ours`: english, kind, parts, carried, lost); and what our
pipeline OFFERED the translator (`offered.candidates`: dictionary words found for the sense;
`offered.constructions`: phrases and formations built from the members); STANDING, the term decisions
our English follows (an owner row binds; a row marked "seed" is a default the owner has not reviewed;
"preserve" keeps the Sanskrit word in the line), and FIXED, the chapter's consistency rendering.
SECONDARIES gives, per verse,
up to six published translations, each with `who`.

THE RULES (binding).
- Judge on the Sanskrit, never on a translator. A secondary is never authority: "X renders it so" is
  never a reason. Every finding's `basis` cites OUR card's evidence: an affix's meaning sūtra, the
  Dhātupāṭha meaning, a kośa or dictionary sense, the grammar (case, number, kāraka, compound type,
  sandhi), or the Gītā's own usage. If you cannot state a basis from the card, there is no finding.
- Four translators agreeing against us is not evidence; most published translations follow a
  commentator's application. A rendering that carries what a commentator says the word refers to
  (rather than what it says) is not better English: our line renders the word (§7.2).
- Name the construal each translator follows where they differ from ours or from each other (in
  `construals`), e.g. "eva with aṃśa", "jīvaloke locates the drawing", "a paraphrase, no construal".
- When a translator differs from us and we are right, return a `defended` finding: our rendering, the
  basis that makes it right, verdict "ours stands". Defend every real difference of sense or construal
  you looked at; do not list mere differences of style.
- `better_word`: only for the same construal and the same sense, where their word is more exact (or as
  exact and plainer, or keeps the root's image) on the basis of the dictionary sense and the Sanskrit.
  Give its dictionary headword in `headword` (lemma, no article). Verdict "revise ours" only if you would
  change our word on the merits; otherwise "ours stands" with the reason in `why`.
- A STANDING owner row or a FIXED rendering is not ours to reverse here: if a translator's word is better
  against it, report `better_word` with verdict "ours stands" and say in `why` that the row decides it (it
  goes to the owner). A seed row may be questioned the same way, with the basis.
- `mistranslation`: verdict "revise ours"; give `error` (adds | drops | grammar | choice) and a `fix`.
- `missed_construal`: verdict "add fork" when it is admissible and our line keeps only one reading;
  "revise ours" when the grammar gives it the stronger support than the construal our line follows
  (§6.5, reasons 1–3 only). Give a `fix`, the construal in `construal`, and its `fork_kind`: split,
  analysis, compound_type, relation or referent for a difference of grammar or construal (these become
  forks with a second line when English forces a choice); sense for another attested sense of a lemma
  under the same grammar, doctrine for a difference of doctrine (these never get a second line: they are
  decided as a sense and shown among the readings).
- PRIVACY. The translators' words go ONLY in `theirs`, `who`, `headword` and `construals`. Never in
  `basis`, `fix` or `ours`. `fix` states what to change from the Sanskrit (the affix, the case, the
  sense, the scope) in your own words; it never quotes or paraphrases a translator's rendering.
- `i` is the word's index in the card (null for a whole-line matter). `locus` is the verse. `ours` is
  the exact text of our line for that word. `member` is the compound member's stem when the finding is
  about one member.

The standard's §6.5 (forks) and §9 (other translations), verbatim, follow this prompt.

Return only this JSON:
{"construals": [{"locus": "<verse>", "who": "<translator>", "follows": "<the construal or reading they follow, where it differs>"}],
 "findings": [{"kind": "mistranslation" | "missed_construal" | "better_word" | "defended",
               "locus": "<verse>", "i": <word index> | null, "member": null | "<member stem>",
               "ours": "<our text for the word>", "theirs": "<their word or phrase>", "who": "<translator(s)>",
               "headword": null | "<dictionary headword of their better word>",
               "error": null | "adds" | "drops" | "grammar" | "choice",
               "construal": null | "<the missed construal, stated in grammar>",
               "fork_kind": null | "split" | "analysis" | "compound_type" | "relation" | "referent" | "sense" | "doctrine",
               "basis": "<the Sanskrit grammar or lexical basis from OUR card>",
               "verdict": "ours stands" | "revise ours" | "add fork",
               "fix": null | "<what to change, from the Sanskrit, in your own words>",
               "why": "<one or two sentences>"}]}
