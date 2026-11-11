# The Gītā rulebook: how we understand, render, write and judge

*Draft, 2026-11-10, pending the owner's approval. This is the operative text: every model stage receives the
rules for that stage verbatim, and every review judges by them. It is distilled from the owner's
requirements, Sri Aurobindo's writings on language and translation, the [standard](SANSKRIT_TRANSLATION_STANDARD.md)
and [ENGLISH_CRAFT](gita_briefs/ENGLISH_CRAFT.md). Those two documents hold the reasons and the evidence;
this one holds the rules. Where they differ, this rulebook governs once approved. The whole draft awaits the owner's confirmation.
Amended 2026-11-11 to the owner's decisions of 2026-11-10 and 2026-11-11 and to the pipeline's design v2
([GITA_PIPELINE_SPEC](GITA_PIPELINE_SPEC.md)): U1, R1.3, R2, R6, R10, R11, the new R12, W1–W4 and J3.*

## 0. Position: the intentional use of words

The Bhagavad-Gītā is rendered word by word, on its own terms, as all our texts are. Its use of words is
intentional in every part, and everything in it means something. Seeing this takes a deep appreciation of
language. No published translation has done that, and it is why this one exists.

### 0.0 The position as the model receives it

This subsection, and only this subsection, is the position sent to every model call. The rest of §0 explains it
to people and gives examples. Examples are never sent, because an example answers a verse under test.

> The Bhagavad-Gītā is translated word by word, on its own terms. Its use of words is intentional in every part,
> and everything in it means something:
> - the sounds and their echoes;
> - the root each word is built on, and the image the root carries;
> - every affix, each of which carries a meaning;
> - the choice of a word over its synonyms, since each synonym names its object by a different property;
> - the names and epithets, which mean what they say;
> - the order of the words;
> - the levels of meaning a word holds at once.
>
> This is not allegory: allegory maps a text down to a significance and so collapses it. It is not commentary
> either. It is translation that preserves the meaning, and that requires understanding the meaning. A metaphor,
> a name or an image is more than information; the line carries it as it is, and the word's card describes what
> the word means and how it means it. Most words are translated by an English word that carries every live
> sense. Some are best carried by a formation made of real English words. Some come into English as Sanskrit,
> because English has no such concept or because its nearest word brings other ideas with it. No word is
> collapsed into a plainer one. Meaning is established from the Sanskrit in the tradition's order: grammar,
> then the meanings of roots and affixes, then the lexicons, then usage. The commentaries come last, as
> witnesses, and the translation holds every valid reading they advocate.

### 0.1 What is intentional

Each of the following is a choice, and each one means something.

**The sounds.** The phonemes and their patterns; the metre; one word's echo in another. *aśeṣataḥ* and
*avaśiṣyate* in 7.2 sound one root twice.

**The root.** A noun is built on an action. "Nouns come from verbs" is the Niruktakāras' teaching (Nirukta
1.12, with Śākaṭāyana). The root's action and its image live in every word built on it, and words of one
root across the text form a network the text means: √yuj in *yoga*, *yukta*, *yuñjan*.

**The affixes and the form.** Pāṇini introduces every affix *in a meaning*, so case, voice, mood, number,
participle and compound type each say something.

**The choice of word among synonyms.** Synonyms are not equivalents. A thing has many properties, and a
name names it by one of them. Yāska answers the objection that anything that travels would then be called a
horse: of the things that do the same action, some receive the name and others do not (*samānakarmaṇāṃ
nāmadheyapratilambham ekeṣāṃ naikeṣām*, Nirukta 1.14). The poet's choice of synonym is therefore the choice
of a property:
- *śaśin* names the moon by the hare it bears, not by its gladdening light (*candra*);
- *vibhāvasu* names fire by the radiance that is its wealth.

**The names.** A name means. *Pāṇḍu* is "the Pale, the White". *Arjuna* is "the White, the Bright". The
Amarakośa lists both among its words for white (1.5.342–343: *… dhavalo 'rjunaḥ | hariṇaḥ pāṇḍuraḥ
pāṇḍur…*). *Dhṛtarāṣṭra* is "he by whom the kingdom is held"; *Saṃjaya* is "the wholly victorious";
*Kuru* is from √kṛ, "the doers". The text sets the Pale One's sons against the sons of the one who holds the
kingdom.

**The epithets and the order.** Which epithet a speaker uses at a given moment (kaunteya, pārtha, mahābāho,
paraṃtapa, bhārata) is a choice for that moment; commentators explain it, verse by verse. The order of the
words is a choice too.

**The levels of meaning.** One word can carry the plain sense, an inner (*adhyātma*) sense and a cosmic
sense at once. The tradition reads the text this way:
- Madhva says the Bhārata's meaning is threefold (*bhāratārthas tridhā proktaḥ*, Mahābhāratatātparyanirṇaya
  2.129–131).
- Abhinavagupta, on Gītā 1.1, reports the reading that the Kurus are the instruments (*kurūṇāṃ karaṇānām*)
  and that their field is the body. The meeting armies are the inner pairs: attachment and dispassion,
  anger and forbearance. Dhṛtarāṣṭra's people are intentions made of ignorance, the Pāṇḍavas are made of
  knowledge, and *pāṇḍuḥ śuddhaḥ*, Pāṇḍu is the pure.
- The Kaṭha Upaniṣad gives the chariot as the body, with the self as its rider (*ātmānaṃ rathinaṃ viddhi
  śarīraṃ ratham eva tu*, 1.3.3).
- Ānandavardhana reads the whole Mahābhārata as intending liberation (Dhvanyāloka 4).

### 0.2 Why this is the tradition's own view

- **Every word carries meaning (Yāska).** Kautsa held that the mantras are meaningless. Yāska answers that
  they are meaningful, since their words are the words of the language (*arthavantaḥ śabdasāmānyāt*). The
  derivation is always sought, with meaning as the guide (*arthanityaḥ parīkṣeta … na tv eva na nirbrūyāt*).
- **The words of a sacred text are meant (Jaimini).** Against the view that recited words are not meant,
  Jaimini holds that a mantra's sentence-meaning is meant like any other (*aviśiṣṭas tu vākyārthaḥ*,
  Mīmāṃsāsūtra 1.2.40). Even praise and blame have their purpose (1.2.7).
- **Word and meaning are bound (Patañjali).** Their relation is given, not made (*siddhe
  śabdārthasambandhe*). One word rightly known and rightly used grants what one desires (*ekaḥ śabdaḥ
  samyag jñātaḥ … suprayuktaḥ*).
- **Context fixes the sense (Bhartṛhari).** Word and meaning are one, and a word's sense is fixed by its
  context: association, opposition, topic, a neighbouring word, place, time, gender, accent (Vākyapadīya
  2.315–316).
- **Suggestion is meaning (Ānandavardhana and Mammaṭa).** A word means directly, by transfer and by
  suggestion, and suggestion is the soul of poetry. A word is taken figuratively only when its primary sense
  fails (*mukhyārthabādhe*, Kāvyaprakāśa 2).
- **How a word's meaning is learned (Nyāya).** In this order: grammar, the lexicon, usage, context, and
  explanation last. That is our order (U1).
- **Sri Aurobindo.** He sets the standard of understanding this work needs. He is not a source the
  translation cites.
  - "In the Veda there are no merely ornamental epithets. Every word is meant to tell" (CWSA 15:2117–2118).
  - The old word "carries within it the memory of its roots" (CWSA 15:1480).
  - The highest speech carries "infinitely more than the mere surface sense".
  - Double meanings are kept, and figures cannot be suppressed.
  - A system term is kept when English words "are not real equivalents".
  - A coinage is right when "properly formed and not ugly or unintelligible".

**Not allegory, not commentary.** An allegorical reading maps a text down to a significance and so
collapses it. We do not do that. Nor do we give a commentary or an explanation in place of the text. We
translate, preserving the meaning, and that requires understanding the meaning. A metaphor, a name, an image
is more than information that can be reduced to what it stands for. The line carries it as it is: "the sons
of the Pale One", "the hare-bearing moon". The word's card describes, with that same seriousness, what the
word means and how it means it.

### 0.3 What follows for the work

1. **Understand before rendering.** A word is understood whole: its sound, root, affixes, the property it
   names, its senses in the lexicon, its usage, and how each tradition reads it. A definition is one
   witness, not the understanding. The understanding is written once, as the word's study (U10), and
   travels with the word.
2. **Carry in the line every meaning that is live in the place.** A name or epithet is never collapsed: it is
   kept, formed, or rendered by what it says where that carries the whole ("the sons of the Pale One", "the
   hare-bearing moon"; R11). A root the
   text repeats is repeated in English. A level of meaning the text holds at once is held by a word that
   holds it, not by an explanation (R7).
3. **Translate most words; never collapse one.**
   - Most words are translated, when an English word carries every live sense.
   - Some are formed from real English.
   - Some come into English as Sanskrit, because English has no such concept, or because its nearest word
     carries other ideas.
4. **What the line cannot hold, the card holds.** That covers the full derivation, every level of meaning,
   and every reading with its witnesses. The cards, pop-ups and write-ups of every Sanskrit term are part of
   the translation, and they are held to the same standard (§6).
5. **Every reading must be grounded.** It needs a source: the language itself (derivation, kośa, usage) or a
   named reader in the tradition. Nothing is generated from free association. The tradition already reads
   the text this deeply, and our work is to find and carry what it finds.

## 1. Understanding the Sanskrit (rules U)

*Examples in «guillemets» are for people only. Code strips them from every rule it sends to a model,
because they come from verses under test.*


- **U1. Order.** Establish the text in this order:
  1. grammar;
  2. morpheme meanings;
  3. the lexical texts;
  4. usage;
  5. the commentaries.

  Each layer is answered before the next is used, and the commentaries are read only after the line exists
  (see W1). A later stage may change an earlier answer only with a reason drawn from the source it shows.
- **U2. Grammar.**
  - Undo the sandhi and identify each word's form.
  - Give its derivation: root and affixes, with the sūtras that introduce them and the sūtras that state
    their meaning.
  - Construe the sentence: who does what to whom, and how each word relates to the others.
  - The sentence decides among the forms the grammar allows. Particles (eva, ca, api, hi, tu, vā) attach
    where they stand unless the grammar says otherwise.
- **U3. Morpheme meanings.**
  - The root's meaning comes from the Dhātupāṭha entry of *that* root, not of a homonym, with the
    Dhātuvṛttis' explanation.
  - Each affix's and each case's meaning comes from the sūtra that states it.
  - A participle, absolutive, gerundive or voice carries its own meaning, which the English must keep (for
    example śatṛ by 3.2.126: "while" or "by"; the gerundive: "to be known", "worth knowing").
- **U4. Lexical texts.**
  - Take every sense the kośas, the Nirukta and Nighaṇṭu, and the Śabdakalpadruma and Vācaspatya give for
    the word as a headword, together with its traditional derivations (nirvacana).
  - Never take a meaning from a Sanskrit–English dictionary.
- **U5. Usage.** Where a sense is in doubt, test it against the Gītā and the Mahābhārata (above all the
  Mokṣadharma and the Anugītā), and against the Upaniṣads the Gītā echoes. Rare words, names, disputed
  words and fixed pairs «(jñāna-vijñāna)» are always tested.
- **U6. Every sense active here.** List every sense that is active in this place, not one. A word that
  means several things at once keeps all of them:
  - a name that is also a meaning «(śaśin: the moon, and the hare-bearer)»;
  - a word that says two things «(puṇya gandha: pure fragrance, and merit)»;
  - a term of the text's own system.
- **U7. Your own knowledge.** You know Sanskrit; use that knowledge. Each sense names the source that gives
  it. Where your reading goes beyond every source, say so.
- **U8. Commentaries are witnesses, read last.** They are read only after our reading is committed. For
  every reading a commentator advocates, decide which it is:
  - **held:** our line already admits it;
  - **valid and dropped:** the grammar and the texts allow it, so our line must admit it too (ours is a
    superset);
  - **doctrinal application:** it stays out of the line, with the reason recorded.

  A commentator's doctrine never enters the line.
- **U9. Forks.** Where the grammar admits two construals that change the English, keep both. Do it in one
  line if English can hold both; otherwise add a second line. A difference of doctrine is not a fork.

- **U10. The word's study.** For every word that is not trivial, write its study once:
  - its form and what the form means;
  - its senses with their sources;
  - its usage;
  - how each tradition understands it.

  Then write what the word *is*, in plain words. The study enters the library and travels with the word.
  The line is made from this understanding, not from a gloss.

## 2. Rendering each word (rules R)

**R1. Order of means.** Take the first of these that carries every active sense without adding anything:
1. The exact English word, in the grammatical form the Sanskrit has.
2. An uncommon but real word (archaic, rare, literary). It must be in the big dictionary, exact in this
   sense, and not padding. It must not be chosen for its rarity, and no common word may be equally exact.
   ("If it is in the big dictionary, that is sufficient"; "a slight inexactness is better than a laborious
   pedantry.")
3. A short, very good phrase: two or three real words; adjective + "of" + noun; the absolute construction;
   the Saxon genitive. A phrase adds no noun or other content word the Sanskrit lacks «("in my true nature"
   for tattvataḥ adds "my" and "nature")»; an adverb or a construction that carries the word's own form comes
   first. A clause that explains the word is a gloss, not a rendering.
4. A formation of real English words: privative (un-, -less), abstract (-ness, -ings), agent (-er),
   possessive (N-bearing, N-marked, N-rich), or a transparent compound. It must be properly formed on a
   productive pattern, not ugly, intelligible in the line on first hearing, one thing and not two, and add
   nothing. Examples that pass: unbewildered, uncleavable«, becomings, hare-bearing moon, radiance-rich fire».
5. The Sanskrit kept, in IAST.

- **R2. Translate, form, or bring the Sanskrit into English.**
  - **Translate.** Most words are translated, when an English word or a short, very good phrase carries
    every active sense.
  - **Form.** When none does, form an English word that does (R1.4). Names and epithets are never collapsed:
    each is kept, formed, or rendered by its meaning only where that rendering carries the whole (R11).
  - **Bring the Sanskrit into English.** Do this when the concept does not exist in English, or when the
    nearest English word carries other ideas with it ("soul" for ātman brings a theology, "duty" for dharma
    drops most of dharma). The text's own system terms are the usual case (manas, buddhi, prakṛti, guṇa,
    yoga, dharma, kāma, krodha).
  - **Never leave a word in Sanskrit only because it is hard.** That is a fault, as is collapsing it.

- **R3. Never collapse.** Never render a richer word by a plainer one. Two Sanskrit words may share an English
  word only if neither loses anything by it.
- **R4. One rendering per (lemma, sense).** Use the library's rendering, or the same English in another
  grammatical form. Change it only with a recorded reason: a different sense here.
- **R5. Modern grammar.** Use "you", not "thou", and no -eth or -est verb endings. Archaic content words are
  allowed under R1.2; archaic grammar is not. The original is plain, concentrated speech.
- **R6. What a reader hears.** Check each word's senses in the dictionary, above all the first one listed for
  the part of speech the line uses (code supplies it, R12). Reject a word whose current sense takes over on
  first hearing «(the noun "stay" is first heard as a visit, not a prop)», unless the line makes the intended
  sense plain. Where a word or phrase has more than one current sense, the line decides which is heard «("take
  to heart" is first "take seriously", and also "grieve over")».
- **R7. No etymology, gloss or exegesis in the line.**
  - Put no derivation the context does not activate «("Manu's human descendants" for manuṣya)».
  - Use no parentheses.
  - Give no explanation of a term in the line.

  The card explains; the line renders.
- **R8. No hybrids.** Never join a Sanskrit and an English element ("self-Maya", "Deva-nature").
- **R9. Figures and echoes.** Keep the original's figures, its name-meanings, and its repeated roots where
  English allows «("without remainder … remains" for aśeṣataḥ … avaśiṣyate)», even where every published
  translation drops them.
- **R10. Grammar carried.** Keep each feature in the English:
  - case force;
  - number;
  - person;
  - tense and mood (an optative is "should" or "may"; an imperative is a command);
  - voice (a passive stays passive);
  - participles and absolutives: the English form that carries the Sanskrit relation (time, means, manner,
    condition, sequence) in English's own constructions, never a calque «("one having known which")»;
  - comparatives with what they are compared to;
  - negation with its scope (under negation a universal is "any");
  - every particle.

  Supply a function word only where English needs it, and never a content word.

- **R11. Names and epithets.** A name or epithet is never collapsed: not to the thing it names «("moon" for
  śaśāṅka, "fire" for pāvaka)», and not to a bare derivation that loses the name. For each name, one of:
  - keep the Sanskrit;
  - form a word of real English that holds the name and its meaning together (R1.4);
  - render it by its meaning, only where that rendering carries the whole of what the name says. For a name
    whose derivation is all it says, the owner judged such a rendering acceptable (owner decision,
    2026-11-10) «("the sons of the Pale One" for the sons of Pāṇḍu)».

  A vocative epithet follows the same rule «("O son of Kuntī", "O mighty-armed")». The choice is a library row
  per name; an owner row binds. The card gives the derivation, the kośa entry and the readings.

- **R12. The English dictionary.** It is indispensable, and it is used as a translator uses one (spec §5):
  - Before the line, state what you are looking for in each word: the senses, the English form the Sanskrit
    requires (participle, gerundive, agent noun, passive, comparative …), the root image, the register, and the
    words, formations and phrases you have in mind.
  - Code answers by key with the exact entries: senses with their order and ids, register, etymology and PIE
    root, the attested inflection, frequency, stress. For a Sanskrit root it gives the English family of the same
    Indo-European root where one is attested. A cognate is a fact you may use when its current sense carries the
    image (R6); it is never a reason by itself.
  - Choose, and cite the dictionary sense you rely on. A formation or a kept Sanskrit word lists the English
    candidates checked and the sense each lacks, each looked up.
  - The dictionary is never searched by a description of the sense, and it supplies no lists of neighbouring
    words. An empty result means "not found", not "no such word".

## 3. Writing the line (rules L)

- **L1.** The line is lossless: every word of the verse has its place, and everything in the line comes from
  a word of the verse.
- **L2.** It parses on first hearing: put the grammatical head where a listener needs it.
- **L3.** End-weight: each clause ends on a stressed word that carries its news, not on stacked prepositional
  phrases.
- **L4.** At most two "of"-phrases in a row; use the Saxon genitive where the relation is possession or
  source.
- **L5.** Keep the Sanskrit's figures of sound and order where English allows: anaphora, chiasmus, litany,
  repeated roots.
- **L6.** Disperse sound: no sibilant clusters, no colliding consonants.
- **L7.** One register per line.
- **L8.** Of two exact versions, take the shorter, unless the longer keeps a feature the shorter drops. Make
  it compact with English constructions, never by dropping words.
- **L9.** Sense rules sound. A cadence bought by changing a form, mood or word is a fault.
- **L10.** The passage reads as one movement, continuous with the passages before it.

## 4. The workflow (rules W)

**W1.** A passage (consecutive verses read together) goes through the stages below in order. Stages 1–4 are
answered in order, section by section, within one understanding call, each section citing only its own layer's
evidence; this stands pending the pre-registered ablation (spec §8.2), which returns them to separate calls if
they do better that way. Stage 5 is one writer thread. The commentaries come strictly after the line exists:
nothing derived from a commentary reaches any earlier stage, the grammar included. Each answer is committed and
saved before the next stage's material is built. Each verse gets one line; a second line only for a construal
fork the line cannot hold (U9).

| Stage | The model sees | The model commits |
|---|---|---|
| 1–4 Understand (one call) | The passage; the settled grammar, one line per word, with the residual forks; for each root and affix the Dhātupāṭha entry, the Dhātuvṛtti lines and the meaning sūtra with the Kāśikā; each word's record from the kośas, Nirukta/Nighaṇṭu and SKD/VCP with the traditional derivations; usage sheets for the words that need them; the verse's metre, word order and sound repeats. No English and no commentary | In order: construal and fork choices with their warrant; each word's meaning from its parts; the senses the texts admit; the senses active here, settled by usage; each citing its source |
| 5 English | The understanding; the settled grammar; the verse's form facts; owner rows and library precedents; then the dictionary entries for the words it named (R12) | First, what it seeks in each word; then the lines, with a decision per word citing the dictionary sense relied on; then its answer to each code finding |
| 6 Commentaries | The lines and the understanding; per word, the commentary material code selects (construals, vigrahas, disputes, short synonyms) | Each reading marked held, valid but not held, or doctrinal (with its reason); no English |

- **W2.** A valid reading not held goes back to the writer, who adds it to the line or to a second line. Code
  checks that every change after stage 6 is tied to a reading it adds.
- **W3. Code checks every line:**
  - every word placed;
  - library rows followed or deviations reasoned;
  - kept words printed in their own IAST;
  - English words looked up, every cited dictionary sense existing, and formations built from attested parts;
  - every formation or kept word listing the candidates checked (R12);
  - verb forms carried.
- **W4.** A fresh reviewer, who has not seen the writer's reasons, judges the passage by J. The writer
  answers each finding once, accepting or rejecting it with a reason, and code re-checks the changed lines.
  An edit that removes something recorded on purpose (a root image, an echo, a cited sense, a reading) must
  name it. Findings still open are reported with both sides and block promotion to the book library; no
  stage waits on the owner.
- **W5.** New decisions enter the library with their place and reason. The owner's changes to a row are
  re-rendered everywhere by code, and the changed lines are reviewed.
- **W6.** After the chapter is done, the published translations are read last, privately. The check looks for
  a loss, a missed construal, or a better word that passes these rules. A published majority is never
  evidence against our word.

## 5. Judging (rubric J)

| Severity | What it covers |
|---|---|
| **S1** | A wrong form, construal or sense; a word or grammatical feature dropped; a rich word collapsed (R3); a valid reading excluded (U8); content added that no word supplies; a commentator's doctrine in the line |
| **S2** | Sanskrit kept where English carries the whole (R2); a gloss, clause or etymology in place of a rendering (R7); a word misheard on first hearing (R6); a hybrid (R8); a lost figure or echo (R9); a line that does not parse on first hearing (L2); a broken library row (R4) |
| **S3** | Taste: a better word or rhythm exists |

- **J1.** Each finding names the word, the rule, what is wrong, and a concrete edit.
- **J2.** Each verse is also scored, from 1 to 5, for fidelity (U, R10) and for English (R, L).
- **J3.** A line is accepted with no S1 and no S2 left open; each one still open is reported with both sides
  (W4).
- **J4.** In an experiment, versions are compared blind, by two independent judges.

## 6. The word's study and its card: pop-ups and write-ups (rules C)

- **C1.** Every Sanskrit word in the Gītā has a card, and every Sanskrit term used or relevant in it has a
  glossary entry, the pop-up the reader opens. Both are part of the translation.
- **C2.** A card or entry gives, in this order:
  - what the word says, in plain English;
  - its form: root and affixes, with what each means;
  - the property it names, and its traditional derivation (*nirvacana*), with its source;
  - its senses in the lexicon;
  - its use in the Gītā and the epic;
  - its levels of meaning, each with the reader who holds it: grammarian, Yāska, commentator, darśana;
  - why our English is what it is.
- **C3.** Every statement has a source. Readings are attributed, never asserted as ours, and never
  generated.
- **C4.** Every existing glossary entry that concerns a Gītā term is rewritten to this standard. That
  includes the tradition's own derivation where the entry now gives only Indo-European etymology (*agni*:
  Yāska's *agraṇīḥ*). The missing entries are written.
- **C5.** The card never restates the line, and the line never depends on the card. The card shows the
  reader the depth the line was made from.
