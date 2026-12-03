# Roster Gaps: Citation-Mined Philosophical Authors

Read-only analysis run: 2026-06-16. Current roster was built from `data/manifest.json` plus each `data/thinkers/*.json` `name`, `name_iast`, and `alternate_names` field. I treated homonymous figures as distinct only where the corpus itself distinguishes them, e.g. Yoga-Patañjali versus the grammarian Mahābhāṣyakāra.

Method note: the primary signal is from `core_thesis`, `engaged_works[].summary`, `engaged_works[].ascription_notes`, `lineage_polemical[].note`, and `cross_engagements[].brief`. The primary-text signal is from `data/sources`. Several secondary "PDF" holdings in `parishishta/materials` are Git LFS pointer stubs in this checkout, so Potter / Dasgupta / Frauwallner / Nakamura / Radhakrishnan could not be skimmed locally beyond filenames. Usable secondary-text signal came mainly from Chakrabarti, Banerji, and Chaudhuri text holdings; uncertain bibliographic and availability claims were web-checked.

Availability legend: **FREE** = clean or public etext likely usable; **SCAN** = public/print scan but no clean etext found in this pass; **POINT** = text survives through Chinese/Tibetan/fragments/citation or a non-local canonical witness; **NONE** = no useful text witness found.

## HIGH Priority

| Candidate | Dates | School / field | Key work(s) | Pointed to by strongest local signal | Availability |
|---|---:|---|---|---|---|
| Pāṇini | c. 5th-4th c. BCE | Vyākaraṇa / philosophy of language | *Aṣṭādhyāyī* | `data/sources/sanskrit/grammar/patanjali_mahabhasya_gretil.txt` is structured around Pāṇini's sūtras; site docs repeatedly identify Pāṇinian analysis as the Sanskrit grammar standard | **FREE** (GRETIL / public etexts; not separately in roster) |
| Patañjali, Mahābhāṣyakāra (distinct from Yoga-Patañjali entry) | c. 2nd c. BCE | Vyākaraṇa / philosophy of language | *Mahābhāṣya* | on-disk primary source `data/sources/sanskrit/grammar/patanjali_mahabhasya_gretil.txt`; current roster's `patanjali` is Yoga-Sūtrakāra, not the grammarian | **FREE** (already on disk) |
| Ānandavardhana | c. 820-890 | Kashmir aesthetics / dhvani theory | *Dhvanyāloka* | Abhinavagupta's `engaged_works` identifies the *Locana* as a commentary on Ānandavardhana's *Dhvanyāloka* and treats it as foundational for dhvani theory | **FREE** (GRETIL etext reported; scans/translations available) |
| Mammaṭa Bhaṭṭa | c. 1050-1125 | Sanskrit poetics / rasa and language theory | *Kāvya-Prakāśa* | Rūpa Gosvāmī and Kavi-Karṇapūra entries cite Mammaṭa as the classical aesthetic baseline against which bhakti-rasa must be justified | **SCAN/FREE** (widely scanned; etext status to verify before acquisition) |
| Jayarāśi Bhaṭṭa | c. 770-840 | Radical skepticism / Cārvāka-adjacent | *Tattvopaplava-siṃha* | Cārvāka entry names Jayarāśi as a methodologically distinct skeptical treatise author; Chakrabarti index also points to Jayarāśi | **SCAN** (Baroda/Bauddha Bharati editions; no local etext) |
| Sucarita Miśra | c. 1000-1100 | Bhāṭṭa Mīmāṃsā | *Kāśikā* on Kumārila's *Ślokavārttika* | Kumārila entry calls Sucarita's *Kāśikā* one of the two principal sub-commentaries; `data/sources/sanskrit/mimamsa/sucaritamisra_sloka_varttika.txt` is on disk | **FREE** (already on disk) |
| Manorathanandin | c. 9th-10th c. | Buddhist pramāṇa | *Pramāṇavārttika-vṛtti* | Dharmakīrti entry's ascription notes name Manorathanandin among the principal *Pramāṇavārttika* commentators; Chakrabarti bibliography cites the Varanasi edition | **SCAN** |
| Prajñākaragupta | c. 750-810 | Buddhist pramāṇa / Yogācāra | *Pramāṇavārttikālaṅkāra*, *Sahopalambhaniyama-siddhi* | Dharmakīrti entry names him as a major commentator; Dharmapāla entry places him in the later sākāra / nirākāra debate-line | **SCAN/POINT** (Sanskrit manuscript/facsimile plus Tibetan) |
| Ratnākaraśānti | late 10th-mid 11th c. | Late Yogācāra-Madhyamaka / Vikramaśīla | *Vijñaptimātratāsiddhi*, *Madhyamakālaṃkāropadeśa*, *Sāratamā* | Dharmapāla and Sthiramati entries cite him as a later participant in the sākāra / nirākāra Yogācāra dispute; web check confirms a large attributed corpus | **POINT/SCAN** (many Tibetan witnesses; some Sanskrit/scans) |
| Harivarman | c. 250-350 | Abhidharma / Sautrāntika-Bahuśrutīya | *Tattvasiddhi-śāstra* / *Satyasiddhi-śāstra* | Secondary Sautrāntika check links Harivarman to Śrīlāta/Kumāralāta-line concerns; text is a major Abhidharma synthesis absent from roster | **POINT** (Chinese T1646; English translation scan) |
| Dharmatrāta | c. 2nd-4th c. (multiple namesakes) | Sarvāstivāda / Dārṣṭāntika Abhidharma | *Saṃyuktābhidharmasāra*; Udānavarga commentary traditions | Vasubandhu-Abhidharma entry cites Dharmatrāta's *bhāva-anyathātva* as one of the four classical Sarvāstivāda time theories; Yaśomitra OCR mentions Dharmatrāta repeatedly | **POINT** (Chinese/Tibetan; identity split needs care) |
| Śrīlāta | c. 4th c. | Sautrāntika / Dārṣṭāntika | *Sautrāntika-vibhāṣā* (reported/fragments) | `yasomitra_sphutartha_archive_ocr.txt` names Bhadanta Śrīlāta repeatedly; web check identifies him as a Sautrāntika master attacked by Saṅghabhadra | **POINT/NONE** (fragments and hostile reports; no clean text found) |

## MEDIUM Priority

| Candidate | Dates | School / field | Key work(s) | Pointed to by strongest local signal | Availability |
|---|---:|---|---|---|---|
| Mukula Bhaṭṭa | c. 9th-10th c. | Sanskrit semantics / poetics | *Abhidhā-vṛtta-mātṛkā* | Abhinavagupta entry says *Locana* defends dhvani against Mukula Bhaṭṭa and Mīmāṃsaka reductionists | **SCAN** |
| Bhaṭṭa Nāyaka | c. 9th-10th c. | Rasa theory / aesthetics | *Hṛdayadarpaṇa* (lost) | Abhinavagupta entry lists him among the prior rasa-sūtra interpreters refuted in *Abhinava-Bhāratī* | **POINT/NONE** |
| Bhaṭṭa Lollaṭa | c. 8th-9th c. | Rasa theory / aesthetics | commentary on *Nāṭya-Śāstra* rasa-sūtra (lost) | Abhinavagupta entry names and refutes his *utpatti-vāda* reading | **POINT/NONE** |
| Śaṅkuka | c. 9th c. | Rasa theory / aesthetics | commentary on *Nāṭya-Śāstra* rasa-sūtra (lost) | Abhinavagupta entry names and refutes his *anumiti-vāda* reading | **POINT/NONE** |
| Devendrabuddhi | c. 7th-8th c. | Buddhist pramāṇa | *Pramāṇavārttika-pañjikā* | Dharmakīrti and Dharmottara entries place him in the immediate post-Dharmakīrti commentary chain | **POINT/SCAN** |
| Śākyabuddhi | c. 8th c. | Buddhist pramāṇa | *Pramāṇavārttika-ṭīkā* | Dharmottara entry says Dharmottara succeeds Devendrabuddhi and Śākyabuddhi | **POINT** |
| Karṇakagomin | c. 8th-9th c. | Buddhist pramāṇa | *Pramāṇavārttika-svavṛtti-ṭīkā* | Not directly frequent in JSON, but web-check of the Dharmakīrti commentary chain marks him as a major missing commentator | **SCAN/POINT** |
| Vallabha Upādhyāya (Nyāya; not Vallabhācārya) | c. 12th c. | Nyāya | *Nyāya-līlāvatī* | Chakrabarti bibliography cites Vallabha's *Nyāya-līlāvatī* repeatedly in the chapter on non-existence and Nyāya realism | **SCAN** |
| Vardhamāna Upādhyāya | c. 14th c. | Navya-Nyāya | *Nyāya-līlāvatī-prakāśa*, *Tattva-cintāmaṇi-prakāśa* | Chakrabarti bibliography cites the *Nyāya-līlāvatī* with Vardhamāna's commentary | **SCAN** |
| Śivāditya Miśra | c. 11th-12th c. | Nyāya-Vaiśeṣika synthesis | *Saptapadārthī* | Secondary darśana signal: major Nyāya-Vaiśeṣika padārtha manual absent despite many roster entries relying on that ontology | **SCAN** |
| Viśvanātha Pañcānana | c. 17th c. | Navya-Nyāya pedagogy | *Bhāṣāpariccheda*, *Siddhānta-muktāvalī* | Secondary darśana signal: late Nyāya primer tradition absent; distinct from roster's Gauḍīya Viśvanātha Cakravartī | **SCAN/FREE** |
| Nadādūr Ammāḷ / Vātsya Varadaguru | c. 12th c. | Early Śrīvaiṣṇava Vedānta | *Tattva-sāra* | Uttamūr Vīrarāghavācārya entry says his commentaries recover Nadādūr Ammāḷ's *Tattva-Sāra* as a pre-Deśika source | **SCAN/POINT** |
| Xuanzang | 602-664 | Yogācāra / Faxiang synthesis | *Cheng Weishi Lun* (*Vijñapti-mātratā-siddhi-śāstra*) | Dharmapāla, Sthiramati, Asaṅga, and Saṅghabhadra entries repeatedly identify Xuanzang's translations/syntheses as the major witness for lost Indian positions | **FREE** (CBETA Chinese; treat as non-Indian synthesis, not merely translator) |
| Kumāralāta | c. 2nd-3rd c. | Dārṣṭāntika / Sautrāntika | *Kalpanāmaṇḍitikā* / *Dṛṣṭāntapaṅkti* | Secondary Sautrāntika check identifies him as the teacher-line behind Harivarman and Sautrāntika exempla method | **POINT** |

## LOW / Watchlist

| Candidate | Dates | School / field | Key work(s) | Pointed to by strongest local signal | Availability |
|---|---:|---|---|---|---|
| Ghoṣaka | c. 2nd-3rd c. | Sarvāstivāda Abhidharma | *Abhidharmāmṛta* attribution; time-theory fragments | Vasubandhu-Abhidharma entry cites Ghoṣaka's *lakṣaṇa-anyathātva*; Yaśomitra OCR has index hits | **POINT** |
| Buddhadeva | c. 2nd-3rd c. | Sarvāstivāda Abhidharma | doctrinal fragments in *Mahāvibhāṣā* / Kośa tradition | Vasubandhu-Abhidharma entry names Buddhadeva's *anyathā-anyathātva* as one of the four time theories | **POINT/NONE** |
| Guṇamati | c. 5th-6th c. | Yogācāra / Abhidharma commentary | reported commentarial works; uncertain extant corpus | Yaśomitra OCR repeatedly names Guṇamati with Vasumitra in Abhidharma exegesis | **POINT/NONE** |
| Devaśarman | uncertain, early Abhidharma | Sarvāstivāda Abhidharma | *Vijñānakāya* attribution | Yaśomitra OCR associates Devaśarman with the *Vijñānakāya* | **POINT** |
| Skandhila | uncertain, early Abhidharma | Abhidharma / Sautrāntika-adjacent | *Abhidharmāvatāra-śāstra* attribution | Secondary Sautrāntika check lists him among affiliated Abhidharma authors; weak local signal | **POINT** |
| Mokṣākaragupta | c. 11th-12th c. | Late Buddhist pramāṇa | *Tarkabhāṣā* | Major late Buddhist logic primer absent; not strongly mined from current JSON prose, so keep below line | **SCAN/POINT** |
| Śaṅkaranandana | c. 9th-10th c. | Buddhist pramāṇa | *Prajñālaṅkārakārikā*, *Sarvajñasiddhi* works, *Pramāṇavārttikānusāra* | Web-check of Buddhist pramāṇa source lists marks him as a missing Kashmirian "second Dharmakīrti"; weak local signal | **POINT/SCAN** |
| Ravigupta | c. 8th-9th c. | Buddhist pramāṇa | *Pramāṇavārttika-vṛtti* | Web-check of Dharmakīrti commentary list; weak local signal | **POINT/NONE** |

## Excluded / Not Counted

- Already in roster despite frequent gap-like appearances: Kamalaśīla, Sthiramati, Vasumitra, Yaśomitra, Nāgeśa Bhaṭṭa, Keśava Miśra, Āpadeva, Laugākṣi Bhāskara, Haribhadra, Hemacandra, Ratnakīrti, Jñānaśrīmitra, Śrīharṣa, Praśastapāda, Udayana, Uddyotakara, Vātsyāyana, Jayanta Bhaṭṭa.
- Different-person safeguards: Vallabha Upādhyāya is not Vallabhācārya; Viśvanātha Pañcānana is not Viśvanātha Cakravartī; Mahābhāṣya-Patañjali is not automatically the Yoga-Sūtra Patañjali already in the roster.
- Excluded as schools, not authors: Sautrāntika, Dārṣṭāntika, Vātsīputrīya, Prābhākara, Bhāṭṭa, Vivaraṇa-line, Bhāmatī-line, Tenkalai, Vaḍakalai.
- Excluded as deities / mythic or theological referents: Kṛṣṇa, Nārāyaṇa, Śiva, Brahman, Saṅkarṣaṇa, Pradyumna, Aniruddha as vyūha figures.
- Excluded as modern academics or editors rather than original philosophical authors: Potter, Dasgupta, Frauwallner, Nakamura, Radhakrishnan, Stcherbatsky, Ingalls, Franco, Balcerowicz, McCrea, Westerhoff, Chakrabarti where acting as secondary scholarship.
- Excluded as too textually thin for this pass: anonymous Cārvāka/Bārhaspatya fragments, "Bhadanta" where not identifiable, Vātsīputra as eponym, and generic doxographic opponents without an attributable treatise.

## Count Summary

- High-priority missing authors: 12
- Medium-priority missing authors: 14
- Low/watchlist missing authors: 8
- Total non-roster candidates retained: 34
