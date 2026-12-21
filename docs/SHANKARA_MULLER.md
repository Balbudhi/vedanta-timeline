# English text alongside the Chāndogya Upaniṣad

The [root translation file](../data/articles/passages/shankara-chandogya-root.json) pairs 629 verse IDs with the [Śṛṅgeri text used in the reader](SHANKARA_READING.md). It supplies a reading translation where the site has no separate word study. In particular, the English within a word study belongs to that study. The English of Śaṅkara's commentary and the interpretive essays have separate authorship.

## Edition and limits

F. Max Müller, trans., *The Upanishads, Part I*, Sacred Books of the East 1 (Oxford, Clarendon Press, 1879), “Khândogya-Upanishad,” I–VIII. This English edition is in the public domain. On 21 December 2026 we used the [Sacred Texts transcription, contents](https://sacred.plzhalp.us/hin/sbe01/index.htm) from [I.1](https://sacred.plzhalp.us/hin/sbe01/sbe01022.htm) to [VIII.15](https://sacred.plzhalp.us/hin/sbe01/sbe01175.htm). The first file numbers by chapter are 022, 035, 059, 078, 095, 119, 135 and 161. Add the section number minus one to the chapter's first number. The [Indike copy](https://indike.org/pramana/api/v1/nodes/in.veda.upanisad.mukhya.chandogya~en-muller/content?format=json) identifies this edition and its rights status. It shares the same transcription and served as an extraction check. It drops parts of 4.3 and 5.2 that the HTML retains.

This is a reading edition of the main text. It omits page furniture, chapter headings, footnote calls and the separate scholarly notes. Whitespace is joined across pages. Parentheses in the translation are Müller's. His glosses, historical spelling and occasional explanatory paraphrases are his own. The source transcription loses some typographic distinctions in romanized words. Sanskrit should be read from the paired witness. The alignment review checked the section sequence, row IDs, irregular breaks and disproportionate lengths. It did not collate the English against every printed page.

## Alignment decisions

The 154 section titles supplied the chapter and section coordinates. Comparing their English paragraph numbers with the root IDs exposed 19 sets of irregular numbers. The following adjustments use the Sanskrit clause boundaries.

- In 1.3 and 5.10 the first passage is unnumbered. In 2.1.3 a stray colon precedes the number.
- Divide 1.3.11 before “Lastly”, 3.11.5 before “But no one”, 4.8.3 before “He who knows”, 4.10.2 before “The student”, and 4.17.9 before the gloss beginning “viz.” In 4.17 the English puts “the man” before the break to complete the sentence.
- Join the first two English paragraphs at 2.23.1 and the last two at 4.15.5. In 5.2 join paragraphs 7–8 for verse 7 and read paragraph 9 at verse 8.
- In 4.10 the fires’ three claims about Brahman belong with verse 4. In 5.10 the journey from the months to the year begins verse 2. In 5.21 begin verse 2 with “If Apâna”.
- Separate the hungry children at 5.24.5, the concluding instruction at 6.15.3 and 6.16.3, the general wish at 8.2.10, the concluding promise at 8.5.4, the stanza at 8.6.6, the reply at 8.7.4 and the gods’ meditation at 8.12.6.
- At 2.13.1–2 and 5.8.1 Müller abbreviates the passage. At 2.8.2 the transcription gives *pra* for *prati*. At 5.23.2 the skin is missing from the sequence. Five separately attributed site translations follow the Sanskrit in these places.

Read “ear” for “car” at 1.2.5 and 3.18.2, “Wherever” for “Whereever” at 4.17.9 and “eater” for “cater” at 5.22.2. Punctuation repairs remove a duplicate comma at 1.3.7, stray stops at 4.1.5 and 5.2.5 and a duplicate stop at 5.19.2. The sentence boundary after “seed” at 5.8.2 and after “of Self” at 8.12.3 has a full stop.

SHA-256 of the paired JSON at intake was `c61f2f705c0cf78995dd698d1a7204b5435aa45c879cf426fcf9679ef20863fd`. The Indike comparison payload was `1d51dca557012846d15e1c57ae7c8be7c8b4bf31c8024eaf3c68992add9308a5`.
