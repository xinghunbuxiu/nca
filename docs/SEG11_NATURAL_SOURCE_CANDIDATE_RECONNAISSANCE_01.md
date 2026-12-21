# SEGMENTATION-11 — Natural Source Candidate Reconnaissance 01

Date: 2026-12-21  
Branch: research/nca-3-0-segmentation11-adjudicator-qualification  
Status: **RECONNAISSANCE ONLY — NO SOURCE ACQUIRED, NO RIGHTS APPROVAL, NO P2 ITEMS FROZEN**

## 1. Decision

The first public-source scan identified several plausible Chinese-language source collections, but none should be ingested automatically. A repository-level CC license is not sufficient proof that every underlying text may be copied, retained, transformed, and redistributed for this experiment. The next step is custodian/legal-scope confirmation and source-level provenance capture, not downloading all treebanks into the project.

No source corpus, sentence, token annotation, or gold segmentation was added to this repository by this reconnaissance.

## 2. Candidate register

| Candidate | Publicly documented material | Stated treebank license | Initial research value | Gate decision |
|---|---|---|---|---|
| UD Chinese-HK | Traditional Chinese film subtitles and part of Hong Kong Legislative Council proceedings; 1,004 trees / 9,874 tokens; source section lists three films and one legislative proceeding | CC BY-SA 4.0 | Strong spoken/conversational contrast; source records are unusually explicit | **CONDITIONAL** — verify film-subtitle rights and exact permitted reuse; isolate LegCo material from film material |
| UD Chinese-CFL | 451 learner-essay trees; Simplified Chinese; original and corrected learner sentences are linked | CC BY-SA 4.0 | Learner language adds a distinct register and nonstandard forms | **CONDITIONAL** — verify learner consent, anonymization, retention and redistribution scope; keep original and corrected variants distinct |
| UD Chinese-GSD | Traditional Chinese wiki text; 123K-token-scale treebank metadata | CC BY-SA 4.0 | Broad written/wiki register | **HOLD** — README explicitly distinguishes annotations from underlying text and says Google claims no ownership/copyright in the underlying content; inspect original work-level provenance before reuse |
| UD Chinese-GSDSimp | Simplified conversion of Chinese-GSD with manual corrections | CC BY-SA 4.0 | Potential orthographic comparison only | **NOT INDEPENDENT** — it is derived from GSD; never count it as a second source family |
| UD Chinese-PUD | 1,000 sentences; news and Wikipedia; source sentence IDs distinguish news (n) and wiki (w); originally multilingual parallel material | CC BY-SA 3.0 | Potential news/wiki contrast; sentence-level origin metadata is useful | **HOLD** — README states underlying text may be copyrighted and discusses exceptions/implied license; source-level rights and document lineage need separate verification |
| UD Chinese-PatentChar | Chinese patent claims from CNIPA, IPC section G, 2017–2018 | README metadata says CC BY-NC-SA 3.0; repository LICENSE.txt says CC BY-SA 4.0 | Legal/technical register and character-level segmentation are relevant | **EXCLUDE PENDING RESOLUTION** — conflicting license statements; do not infer the more permissive license |

## 3. Source-family cautions

1. GSD and GSDSimp are one lineage, not two independent source families.
2. PUD mixes news and Wikipedia and is derived from a multilingual parallel-treebank project. Its two broad genres do not automatically establish independent document families.
3. Chinese-HK has four named source records (three student films and one legislative proceeding). Treat each underlying work/record as a provisional source unit. The LegCo website copyright notice separately limits its protected material to personal/internal organisational reproduction, excludes commercial purposes, and requires third-party permission where applicable; the treebank repository's CC BY-SA 4.0 notice must not be treated as overriding or clarifying those underlying source rights.
4. Chinese-CFL has learner-authored material. The public treebank license does not, by itself, answer whether original learner consent covers this new processing, reviewer exposure, retention, or redistribution.
5. PatentChar's README metadata and repository LICENSE.txt conflict. This is a hard stop until the maintainer clarifies which license applies to which layer.

Source-family IDs must represent underlying work/collection lineage, not repository names, converted script variants, or multiple mirrors of the same source.

## 4. Candidate prioritization

For a small exploratory source-acquisition effort, the preferred order is:

1. **Chinese-HK legislative-proceedings subset only**, but still HOLD: LegCo's current website notice permits reproduction of its protected material for personal or internal organisational use only, prohibits commercial purposes, and requires separate permission for third-party material. That is not a blanket permission for external reviewer distribution or public release. Obtain written scope confirmation/permission for the planned reviewer workflow before intake. Keep film subtitle items out until their rights are independently resolved.
2. **Chinese-CFL**, only after a responsible custodian confirms learner-consent and permitted processing/retention scope in writing.
3. **Chinese-PUD news subset**, only after confirming the rights basis for the original news texts and retaining source-level IDs/URLs. Do not treat PUD's CC BY-SA notice as a substitute for underlying-text review.
4. **Chinese-GSD**, only after underlying wiki-document provenance and reuse basis are captured. GSDSimp remains a derivative view, not a new family.

This ordering is a risk-based acquisition queue, not a finding that any source is already approved. A source may be used only after the existing candidate-intake contract's custodian review and rights-evidence fields are populated.

## 5. P2 preparation rules

- Ingest raw sentence text only. Do not pass UD token boundaries, lemmas, POS tags, dependency heads, or any existing annotation to either generator.
- Keep all pre-existing UD annotations evaluator-sealed and out of the blind reviewer packet. The P2 panel is an independent descriptive judgment process; it must not silently become a benchmark against the treebank's existing tokenization.
- Freeze source artifact bytes, source IDs, sentence IDs, document IDs where available, rights evidence, and source-family lineage before sampling.
- Split by underlying document/source family, not random sentence rows, to prevent near-duplicate or same-document leakage.
- Do not count GSD and GSDSimp as separate families. Do not count translated/converted copies or mirrored versions as independent.
- Preserve original script and source text exactly. Any script conversion must be a separate derivative artifact with an explicit lineage edge.
- If a source cannot support a defensible rights or lineage statement, mark it UNKNOWN and exclude it from the independent-family count.

## 6. Repositories and immutable reconnaissance refs

- UniversalDependencies/UD_Chinese-HK master at a6b7e7dcc17f161694ec8fb9e27549490ba6e58f
- UniversalDependencies/UD_Chinese-CFL master at 9cb1724ff3f633efe8e5b59d8f577841cc12577d
- UniversalDependencies/UD_Chinese-GSD master at d01c0c04c7de341c85212f30c184d9b16a516ccc
- UniversalDependencies/UD_Chinese-GSDSimp master at b79a1c2f7ba9f7b264808d91c6886a67b7f847a3
- UniversalDependencies/UD_Chinese-PUD master at 21371e545b51464a9dd714f88efb03878cc8d111
- UniversalDependencies/UD_Chinese-PatentChar master at 0948c6200a5960d5ac5b8884550872d30f33c364

Primary metadata pages:
- https://universaldependencies.org/treebanks/zh_hk/
- https://universaldependencies.org/treebanks/zh_cfl/
- https://universaldependencies.org/treebanks/zh_gsd/
- https://universaldependencies.org/treebanks/zh_gsdsimp/
- https://universaldependencies.org/treebanks/zh_pud/
- https://universaldependencies.org/treebanks/zh_patentchar/

Repository README and LICENSE files were inspected at the refs above. The LegCo website disclaimer/copyright notice was also inspected: https://www.legco.gov.hk/en/general/disclaimer.html. It permits accurate reproduction of LegCo-owned website material for personal or internal organisational use, not commercial use, and says third-party rights require permission. This memo records public metadata, not legal advice or independent verification of rights-holder authority.

## 7. Current gate outcome

- Eligible natural-source artifacts acquired: **0**
- Rights-cleared source artifacts: **0**
- Frozen P2 source items: **0**
- Independent source families established: **0**
- Blind panel prepared: **no**
- Human review performed: **no**

The SEGMENTATION-11 P2 gate therefore remains **BLOCKED**. This reconnaissance narrows the acquisition queue and prevents false independence/rights assumptions; it does not authorize candidate generation or panel preparation.


## 8. File-level structure verification (2026-12-21 follow-up)

The public repository files were inspected directly at the immutable reconnaissance refs. This is metadata/structure inspection only; no corpus file was copied into this project.

### Chinese-HK sentence/source partition

The published `zh_hk-ud-test.conllu` contains 1,004 sentence records. The README's source ranges match the actual `sent_id` values exactly:

| Underlying source record | Sentence IDs | Count | Intake status |
|---|---:|---:|---|
| Student film 1 — *Missing days / 小時光* | 1–410 | 410 | HOLD — underlying film/subtitle rights unresolved |
| Student film 2 — *Tempo in Temple / 廟眾樂樂* | 411–547 | 137 | HOLD — underlying film/subtitle rights unresolved |
| Student film 3 — *What day is today / 今日星期幾* | 548–650 | 103 | HOLD — underlying film/subtitle rights unresolved |
| LegCo proceedings | 651–1004 | 354 | HOLD — LegCo reuse scope does not establish external reviewer distribution permission |

The sentence ranges provide clean source-record boundaries, but do not establish that the four records are four independent rights-cleared sources. The film sources are still subject to separate underlying-work rights review; the LegCo subset remains separately isolated.

### Chinese-CFL document grouping

The published `zh_cfl-ud-test.conllu` contains 451 sentence records. Parsing the source IDs yields 22 provisional document groups, with IDs such as `CFL_A_1`, `CFL_A_2`, `CFL_B_1` and so on. Each group contains multiple sentence records. All 451 released records inspected have the `_ori` suffix; no `_crr` corrected-sentence records were found in this released `.conllu` file.

The repository also contains a `not-to-release/` directory with `zh_cfl-ud-test.conllux`. This is an additional annotation/alignment extension described by the README, not the released raw-text `.conllu` file. It must not be ingested or exposed to generators/reviewers. Its presence is an explicit warning to keep the not-to-release extension out of the experiment; it does not, by itself, prove that the released `.conllu` text is cleared for this project's particular reviewer, retention, or redistribution workflow.

The 22 ID-derived groups are **provisional document clusters**, not verified independent learner authors or rights-holder units. The README describes learner essays and original/corrected alignment semantics, but the released file alone does not establish learner consent, anonymization status, or permission for external blind review. Therefore Chinese-CFL remains CONDITIONAL/HOLD.

### Reproducible inspection facts

- Chinese-HK file: `zh_hk-ud-test.conllu`; 824,090 UTF-8 characters returned by repository fetch; 1,004 `# sent_id` records.
- Chinese-CFL file: `zh_cfl-ud-test.conllu`; 565,415 UTF-8 characters returned by repository fetch; 451 `# sent_id` records; 22 provisional ID-prefix groups.
- No sentence text, token annotations, or corpus artifacts were committed to NCA.
- UD tokenization/annotation remains sealed and must not be passed to either candidate generator.

### Updated acquisition decision

Chinese-CFL is now the most structurally tractable candidate for document-level sampling: it has 22 provisional document groups and a released original-text file. It is **not** the most rights-ready candidate. The next legitimate action is to obtain written custodian confirmation covering the intended research processing, blind external reviewer access, storage/retention, and any publication or redistribution of derived examples. Until that evidence exists, do not create a candidate-intake bundle from it.

Chinese-HK can be partitioned deterministically into three film source ranges and one LegCo range, but every range remains on hold for its own rights review. No corpus acquisition or P2 sampling is authorized by this structural inspection.


## 9. Learner-corpus research lineage and annotation leakage risk

A further primary-literature check found the 2017 paper *Towards Universal Dependencies for Learner Chinese* (Lee, Leung & Li, UDW 2017; DOI-free proceedings record at ACL Anthology W17-0408). The paper reports that its initial evaluation dataset contained 100 sentences harvested from the training data of the NLP-TEA 2016 Chinese grammatical diagnosis shared task. It describes two annotators, one of whom had access to target hypotheses, and reports word-segmentation precision/recall with one annotator treated as gold after reconciliation. It also reports lower agreement on learner-error spans and notes multiple plausible interpretations of ungrammatical sentences.

Implications for SEG-11:

1. Existing UD segmentation/lemma/POS/dependency fields are prior human annotation and must remain evaluator-sealed. They are not generator inputs and cannot be presented as independent panel ground truth.
2. The original learner text and any corrected/target-hypothesis text are distinct source layers. Never silently substitute a corrected sentence for the original surface string.
3. The publication's 100-sentence evaluation sample is not evidence that all 451 released CFL sentences share the same provenance or consent basis. Do not generalize the paper's sample description to the full current treebank.
4. The paper's reported segmentation agreement is a historical annotation result, not an accuracy result for the SEG-11 candidate methods.
5. The source may have prior overlap with NLP-TEA 2016 materials. Before intake, custodian confirmation must identify the underlying dataset/version and whether the proposed sample overlaps any material already used in the project's training, diagnostics, or prior evaluation. If overlap cannot be resolved, exclude those source families from held-out evaluation.

Primary paper: https://aclanthology.org/W17-0408/ and https://universaldependencies.org/udw17/pdf/UDW08.pdf. The paper is cited here as provenance/annotation-history evidence only; it does not establish the rights or consent scope for this project's proposed use.


## 10. Mozilla Common Voice Chinese source review (2026-12-21)

Two current Mozilla Data Collective records were reviewed alongside the official Common Voice terms and stewardship FAQ.

### 10.1 Spontaneous Speech 6.0 — Chinese (China)

Dataset ID: `cmxnwd82o00f106mnmn82dc0w`; release datasheet `sps-corpus-6.0-2026-12-04`; published 2026-12-14.

The current datasheet reports:
- 52 clips from 4 speakers, approximately 0.19 hours.
- 3 transcribed-and-validated clips (5.8%).
- 6 transcribed-but-pending clips (11.5%).
- 43 clips without transcription (82.7%).
- TSV fields include `prompt`, `transcription`, `votes`, `split`, `quality_tags`, and speaker-related metadata.

This is genuinely spontaneous response material and therefore conceptually relevant to natural-language segmentation. However, the released Chinese sample is far too small for SEG-11 P2: only three transcripts are validated, with at most nine transcribed rows in total. The four-speaker count also does not support a defensible multi-family held-out design. Do not inflate its sample size by treating clips from one speaker or answers to one prompt as independent source families.

**Decision: NOT SUITABLE FOR P2; retain only as a possible tiny format/pipeline pilot if the access terms are clarified.** No audio, transcript, speaker ID, or demographic data was downloaded or committed.

### 10.2 Scripted Speech 28.0 — Chinese (China)

Dataset ID: `cmxnx0q7i00hx06mn4bfo0uk9`; release datasheet `cv-corpus-28.0-2026-12-04`; published 2026-12-14.

The datasheet reports 60,201 source sentences and 7,636 speakers represented in the audio collection. It exposes a sentence `source` field and sentence-domain metadata. This is much larger and offers a potential source-lineage path, but it is read/scripted speech rather than spontaneous conversation. Its value for SEG-11 would be a written-sentence source collection with speech-linked usage metadata, not a substitute for spontaneous text.

The text sentences are described under CC0, but the current Mozilla Data Collective stewardship rules state that Common Voice datasets must not be re-hosted, distributed, or mirrored, in whole or in part, and that access by others should take place only through MDC. Mozilla's FAQ explicitly distinguishes CC0 computational use from the separate no-mirroring platform term. Consequently, sending sentence excerpts or candidate packets to independent reviewers outside the permitted MDC access path cannot be assumed allowed.

**Decision: CONDITIONAL/HOLD — promising source size and source metadata, but independent reviewer access and derived-excerpt handling require written Mozilla clarification.** If permission is granted, retain only the minimum sentence text and source/document lineage needed for intake; exclude audio, `client_id`, age, gender, accent, and any speaker-identification work.

### 10.3 Rights and access interpretation

The CC0 dedication applies to contributor text and recordings, but it does not erase the separate Common Voice stewardship rule governing dataset redistribution and access channels. The project must not mirror the downloaded dataset in NCA, public artifacts, CI artifacts, or reviewer packets. A candidate-review workflow must either:
- obtain written permission for the specific reviewer workflow and derived excerpts; or
- arrange a reviewer access model that keeps all dataset access within the authorized Mozilla Data Collective channel and is compatible with the panel's blind protocol.

No assumption is made that a private research repository, a small excerpt, a hash, or a generated candidate list automatically falls outside the platform's "in whole or in part" restriction.

### 10.4 Source references

- Mozilla Data Collective, Common Voice Spontaneous Speech 6.0 — Chinese (China): https://mozilladatacollective.com/datasets/cmxnwd82o00f106mnmn82dc0w
- Mozilla Data Collective, Common Voice Scripted Speech 28.0 — Chinese (China): https://mozilladatacollective.com/datasets/cmxnx0q7i00hx06mn4bfo0uk9
- Common Voice terms: https://commonvoice.mozilla.org/en/terms
- Mozilla Data Collective FAQ on re-hosting/sharing: https://community.mozilladatacollective.com/faq-why-cant-i-re-host-or-share-common-voice-datasets-that-i-download-from-mdc/
- Common Voice dataset documentation: https://common-voice.github.io/common-voice-docs/en/datasets/
- Common Voice data rights and CC0 text contribution rules: https://common-voice.github.io/common-voice-docs/en/datasets/data-rights/

### 10.5 Updated candidate ranking

1. **Common Voice Scripted Speech 28.0 zh-CN** — strongest scale and source metadata among candidates reviewed in this pass, but HOLD pending Mozilla's written interpretation/permission for independent reviewer access and derived candidate excerpts. Treat it as read-speech sentence text, not spontaneous dialogue.
2. **Chinese-CFL** — 22 provisional document groups, but learner consent, reviewer exposure, historical annotation leakage, and NLP-TEA overlap remain unresolved.
3. **Common Voice Spontaneous Speech 6.0 zh-CN** — conceptually valuable but only 3 validated transcripts across 4 speakers; unsuitable for P2 scale or family independence.
4. **Chinese-HK** — source ranges are identifiable, but film and LegCo underlying rights remain unresolved.

No corpus was acquired. Rights-cleared artifacts remain 0; frozen natural-source P2 items remain 0; independent reviewer outcomes remain 0.



## 11. Alpha Modern Chinese Corpus (AMC) source-lineage review (2026-12-21)

The AMC maintainers' README describes four genre collections and four corpus sizes: mini (400K sentences), base (1.7M), standard (3.5M), and full (6.8M). The full version is reported as 2M conversation, 2M fiction, 2M nonfiction, and 800K scientific-article sentences. The README also states that the source data are copyrighted public-online materials and that AMC distributes sentence fragments rather than full texts for research/education use only; commercial use is prohibited.

The lineage notes identify upstream sources by genre:
- Nonfiction: sampled from `chinese_clean_passages_80m`, itself sampled from CLUE Corpus 2020, whose listed source types include news, Wikipedia, Q&A, and e-commerce comments.
- Fiction: a mixture of crawled online novels/translated works and a Chinese web-novel dataset.
- Scientific articles: sampled from the Chinese Scientific Literature Dataset.
- Conversations: sampled from LCCC, whose upstream material includes Weibo and other spontaneous conversations.

The published README further says the data were deduplicated, sampled to target sizes, and randomly shuffled. It does not document a sentence-to-original-document identifier, a stable source URL field, or a recoverable source-family key for the released AMC sentence rows. Therefore genre labels and upstream corpus names are not sufficient to perform document-family-held-out sampling or to detect overlap with other candidate collections. The fact that only sentence fragments are distributed also does not, by itself, resolve the underlying source-rights or external blind-review scope.

**Decision: NOT SUITABLE AS THE PRIMARY SEG-11 P2 SOURCE IN ITS DOCUMENTED RELEASE FORM.** AMC may be useful as a genre-level exploratory stress corpus only if the maintainers clarify source-level lineage, overlap, and reviewer/derived-excerpt permissions in writing. Do not download or ingest it merely because the README says research/education use is permitted. Do not count its four genre buckets as four independent source families.

Primary source: https://github.com/corpustalk/Alpha_Modern_Chinese_Corpus (README inspected 2026-12-21).

## 12. LDC Mandarin Chinese News Text (LDC95T13) licensing and provenance review (2026-12-21)

The LDC catalog describes LDC95T13 as a Mandarin news-text collection of approximately 250 million GB-encoded text characters. It identifies three underlying news sources: China Radio International, People's Daily, and Xinhua News Agency. The catalog says source header fields such as topic, date, and article ID were retained. This is materially stronger document/source lineage than the sentence-shuffled AMC release and could support source/document-level splits if the distributed files preserve those headers as described.

The published organizational user agreement is restrictive but unusually explicit:
- Use is limited to linguistic research and development.
- Non-reconstructive linguistic summaries/analyses may be published.
- Small excerpts may be displayed in a scientific/technical context solely to describe the research.
- General reproduction, transmission, distribution, or publication of corpus text is prohibited except as specifically allowed.
- Individual access is controlled by the licensed organization and limited to its members, consultants, or service providers working under its control; individuals must be informed of the agreement.
- No commercial use is permitted.

This could potentially support a controlled internal/organizational review workflow, but it does **not** automatically authorize an independent external panel outside the licensed organization's control. The current agreement is framed as an organizational application; eligibility, fees, access terms, and the exact proposed panel arrangement need confirmation with LDC before acquisition. The historical news register is also not a substitute for contemporary dialogue or spontaneous conversation.

**Decision: CONDITIONAL CANDIDATE — strongest newly reviewed option for traceable document-level written Chinese, but HOLD until LDC confirms applicant eligibility, acquisition terms, and whether the proposed blind reviewers can be treated as authorized consultants/service providers under the agreement.** If approved, keep text in the controlled licensed environment, split by original article/source family, and expose only the minimum permitted excerpts to authorized reviewers. No data was acquired.

Primary references:
- LDC catalog: https://catalog.ldc.upenn.edu/LDC95T13
- Organizational user agreement: https://catalog.ldc.upenn.edu/license/mandarin-chinese-news-text-corpus-user-agreement.pdf

## 13. Updated source decision matrix

| Candidate | Lineage / scale finding | Main blocker | Current decision |
|---|---|---|---|
| LDC95T13 Mandarin Chinese News Text | ~250M characters; three named news sources; topic/date/article-ID headers retained | Organizational license; external reviewer access restricted; non-commercial only | **CONDITIONAL — request LDC clarification before acquisition** |
| Common Voice Scripted Speech 28.0 zh-CN | 60,201 sentences; source/domain metadata; 7,636 speakers represented in audio collection | MDC no-mirroring/access-channel rules; external blind review and derived excerpts need written permission | **HOLD** |
| Chinese-CFL | 451 sentences; 22 provisional document groups | Learner consent, reviewer exposure, NLP-TEA overlap and annotation leakage | **HOLD** |
| Chinese-HK | 1,004 sentences; four source ranges can be separated | Film and LegCo underlying rights | **HOLD** |
| AMC full | 6.8M sentences across four genres | Sentence rows are described as shuffled; published README does not establish document-level lineage; copyrighted upstream sources; research/education only | **NOT SUITABLE for primary P2 as documented** |
| Common Voice Spontaneous Speech 6.0 zh-CN | 52 clips / 4 speakers; 3 validated transcripts | Too small for independent-family P2 | **NOT SUITABLE for P2 scale** |

This review changes the practical acquisition lead: LDC95T13 is now the best documented candidate for a *controlled written-news P2 pilot* if an organization can license it and LDC approves the reviewer arrangement. It is not yet approved or acquired. Common Voice Scripted remains the better contemporary read-speech source by scale, but its access workflow needs separate Mozilla approval. AMC's large sentence count should not distract from its missing documented document-level split key.

## 14. Gate status after this review

- Eligible natural-source artifacts acquired: **0**
- Rights-cleared source artifacts: **0**
- Frozen P2 source items: **0**
- Independent source families established: **0**
- Blind panel prepared: **no**
- Human review performed: **no**
- P2 status: **BLOCKED**

The next high-value action is a narrow custodian clarification on LDC95T13 and Mozilla Common Voice, not another round of generic intake/ledger engineering. The questions must explicitly cover external blind-reviewer eligibility, controlled access, retention/deletion, excerpt display, and whether candidate spans/derived annotations may leave the licensed environment. Until those answers are documented, no natural-source P2 experiment should be claimed.



## 15. Natural Mandarin conversation sources: CALLHOME and MagicData-RAMC (2026-12-21)

This pass prioritized actual unscripted Mandarin conversations rather than written/news sentences.

### 15.1 CALLHOME Mandarin Chinese Transcripts (LDC96T16) / Second Edition (LDC2026S11)

The LDC catalog describes LDC96T16 as text transcripts of 120 unscripted Mandarin telephone conversations. Each released transcript covers a contiguous five- or ten-minute segment, is timestamped by speaker turn, and is provided in standard orthography. The companion speech catalog says the 120 calls involved native Mandarin speakers, mostly family members or close friends, with calls originating in North America. The current 2026 Second Edition re-release is described as approximately 38 hours from the same 120 conversations, with additional transcription and updated formats/documentation.

The publicly linked LDC96T16 documentation exposes a particularly useful lineage structure:
- call-level identifiers and call metadata are documented in `callinfo.tbl` / `callinfo.txt`;
- speaker metadata is documented separately in `spkrinfo.tbl`;
- `ch_man_trans_spans.tab` records the time offsets of the transcribed region within each call;
- the release documentation distinguishes training, development, and evaluation call IDs.

This supports a potential split by original call ID rather than by sentence or speaker-turn rows. However, do not assume the 120 calls equal 120 independent speakers or social networks: recipient overlap and participant identity relationships need to be handled conservatively. A source-family key should be the original call ID, and any known shared participant should cause connected calls to be grouped into the same split family.

**Critical segmentation contamination finding:** the corpus documentation explicitly says the Mandarin transcripts were automatically segmented with the Dragon Mandarin segmenter, using LDC segmentation principles. The historical segmenter prefers likely lexicon sequences and uses a frequency/cost-based dynamic-programming method. Therefore the released transcript's spaces/token boundaries are pre-existing segmentation output, not raw unsegmented surface text. They must never be supplied to either SEG-11 candidate generator as gold. A viable experiment would need a documented character-stream reconstruction that removes only the inserted token-boundary whitespace while preserving the character sequence, speaker-turn boundary, punctuation, hesitation markers, unintelligible spans, and other source annotations under a separately versioned transformation. Before doing that, inspect the exact released file format and confirm that whitespace is indeed used as the segmenter boundary marker rather than meaningful orthographic content. Keep original licensed files sealed and never compare the candidate outputs against Dragon/LDC segmentation as if it were independent truth.

The LDC catalog lists the LDC non-member user agreement and member/non-member licensing routes. The agreement PDF/catalog is temporarily unavailable during this review, so no conclusion is made that an external independent blind panel is allowed. The previous LDC95T13 organizational-access concern applies: obtain written confirmation of eligibility, authorized reviewer status, retention/deletion, and excerpt/derived-candidate handling before acquisition or reviewer exposure.

**Decision: BEST CURRENT NATURAL-CONVERSATION CANDIDATE FOR A CONTROLLED P2 PILOT, BUT CONDITIONAL/HOLD.** It has genuine unscripted calls, call-level lineage and speaker-turn structure. The pre-segmented transcript layer is a serious methodological contamination risk, but one that may be removable through a separately audited character-stream reconstruction. Rights and external reviewer access remain unresolved. Do not acquire or ingest yet.

### 15.2 MAGICDATA-RAMC (OpenSLR SLR123 / MagicHub)

The OpenSLR listing describes 180 hours of Mandarin spontaneous conversational speech from 663 speakers, with speaker/topic metadata, a 15:1:2 train/dev/test split, and CC BY-NC-ND 4.0. MagicHub's dataset page gives more detail: 351 multi-turn dialogues, 15 topic areas, 663 speakers, manual/AI-assisted transcription with hesitations, repetitions, punctuation, non-speech events and voice-activity timestamps. It labels the corpus spontaneous conversations and says the dialogue units are coherent topic-centered conversations.

This is linguistically attractive: its 351 dialogue units and speaker metadata could support conversation-level sampling and speaker-connected grouping. But the published license is Attribution-NonCommercial-NoDerivatives 4.0. SEG-11's span candidates and reviewer judgments are derived annotations over the source text. Whether the planned transformation and external circulation of candidate packets constitutes sharing an adaptation/derivative must not be guessed. The dataset's “free for academic use” description does not override the stated CC BY-NC-ND license or grant a separate right to distribute transformed candidate packets.

**Decision: NOT CLEARED; seek explicit written permission from Magic Data for the exact workflow before use.** Specifically ask whether (a) extracting unsegmented character streams from the transcript, (b) generating candidate spans, (c) showing limited text/candidate excerpts to independent external reviewers, and (d) publishing aggregate statistics without source text are permitted. If permission is not granted, exclude it from P2. Do not treat the existing train/dev/test split as independent source-family evidence without checking dialogue and speaker overlap.

### 15.3 Corpus of Spoken Mandarin (2005–2025), Mendeley Data

The Mendeley record published 2026-11-09 describes approximately 700,000 characters across four time-based subcorpora, each around 170,000–180,000 characters. It says the first three subcorpora mainly use publicly available interview and talk-show transcripts, while the fourth uses online audiovisual broadcasts transcribed with speech-to-text and spot-checked. The record displays CC BY 4.0.

The public description only establishes four chronological subcorpora, not stable source-program, episode, broadcast, or transcript IDs suitable for source-family-held-out splitting. The underlying broadcast transcripts may contain third-party copyrighted content; the dataset's CC BY label alone does not demonstrate that the uploader had authority to relicense all underlying transcripts or authorize reviewer redistribution. Its “unscripted spoken Mandarin” label also covers broadcast interviews/talk shows, not necessarily spontaneous peer conversation.

**Decision: HOLD / NOT READY FOR P2.** Request source-level episode/program lineage and rights-holder authority; do not treat four time bins as four independent source families.

### 15.4 Comparative decision

| Source | Naturalness | Source-level split potential | Methodological contamination | Rights/reviewer status | Decision |
|---|---|---|---|---|---|
| CALLHOME LDC96T16 / 2026S11 | High: unscripted family/friend telephone calls | High: 120 call IDs, speaker turns, time spans; shared speakers must be grouped | High: released transcript was automatically segmented by Dragon | LDC agreement and external panel permission unresolved | **Best conditional P2 pilot candidate** |
| MagicData-RAMC | High: 351 spontaneous multi-turn dialogues | Potentially high: dialogue IDs and 663 speakers | Need inspect transcript's exact whitespace/tokenization and prior annotations | CC BY-NC-ND; derivative reviewer workflow unclear | **Seek explicit permission; otherwise exclude** |
| Spoken Mandarin 2005–2025 | Medium: broadcast interviews/talk shows | Low based on current public description; four time bins only | ASR/edited broadcast transcript lineage varies | Underlying broadcast rights unclear despite dataset CC BY 4.0 label | **Hold** |

### 15.5 Next technical gate (before any data acquisition)

For CALLHOME, the next task is a metadata-only specification review, not corpus download:
1. Obtain LDC's written answer on the intended organizational license and external blind-reviewer access.
2. Confirm whether the current Second Edition has the same 120 call IDs and whether its transcript layer preserves call/turn/time IDs.
3. Confirm the exact transcript whitespace convention and whether Dragon segmentation boundaries are represented by spaces.
4. Specify a deterministic, reversible-to-source transformation that removes only segmentation whitespace while preserving turn IDs and all non-lexical annotations.
5. Define a call-connected component split: calls with any shared participant go into the same source family; never split turns from one call across train/test.
6. Keep original segmentation, lexicon, Dragon outputs, and LDC principles sealed from both generators and the blind review panel.

No transcript/audio was downloaded. No source was acquired or rights-cleared. No candidate generator was run on CALLHOME or MagicData. The P2 gate remains BLOCKED.



## 16. LDC access agreement and BOLT forum text: a stronger written-text candidate (2026-12-21)

### 16.1 Non-member agreement: reviewer access is a hard gate

The current public LDC User Agreement for Non-Members was located and reviewed. It restricts licensed databases to non-commercial linguistic education, research, and technology development by the named User and the User's defined Research Group. It allows limited excerpts in research outputs, but otherwise prohibits publishing, retransmitting, disclosing, displaying, copying, reproducing, or redistributing the databases to people outside the User's Research Group.

This means “external independent reviewers” are not automatically authorized merely because they are helping with a research study. If they are outside the named research group, the agreement's default language prohibits disclosure. A possible route is to have reviewers formally included in the licensed research group under LDC's accepted process, or obtain written LDC permission/amendment for the specific review workflow. Do not assume that a confidentiality agreement alone overrides LDC's license.

The agreement also limits use to non-commercial linguistic research/education/technology development. The project must not use the corpus for commercial development under this agreement. If the NCA/SEG-11 work is undertaken by or for a for-profit entity, confirm the correct LDC membership/license path before acquisition; the non-member agreement cannot be treated as an unrestricted personal research license.

**Operational consequence:** CALLHOME and the LDC forum source below remain blocked until the licensed legal entity, named User, Research Group membership, reviewer access, storage/retention, and derived candidate/annotation handling are accepted in writing by LDC.

### 16.2 DEFT Chinese and English Light/Rich ERE Parallel Annotation (LDC2026T04)

LDC2026T04 is a newly released 2026 dataset containing 179 Chinese discussion-forum documents and English translations. The catalog reports 135,075 Chinese characters / 90,050 Chinese words in the Light ERE subset; 171 document pairs also have Rich ERE annotation. The source documents are plain-text UTF-8, while annotation files are separate XML. This is potentially attractive for SEG-11 because it offers naturally occurring user-generated forum language and document-level units.

The catalog explicitly states that the source text and translations are drawn from BOLT Chinese Discussion Forum Parallel Training Data (LDC2017T05). That parent release contains 1,541 Chinese discussion-forum files and approximately 1.876M Chinese tokens. It describes the underlying material as Internet-harvested forum threads, selected and split into sentence units for translation. The 179-document LDC2026T04 set is therefore a documented subset of a larger source family, not an independent corpus family. Do not count the 179 docs and their 1,541-document parent as separate independent datasets. Any held-out design should use original forum-thread/document IDs from the parent collection and keep all derived/annotated versions of a thread together.

Important annotation leakage rule: LDC2026T04 provides ERE annotations for entities, relations, events and coreference. These XML annotation files must remain sealed and must not be provided to candidate generators or blind reviewers. Only the plain-text Chinese source files may be considered, subject to a check that they do not contain inserted word-segmentation spaces or other tokenization artifacts. The fact that the source is plain text does not prove that it is unsegmented; inspect a licensed sample and the file-format documentation before intake. Also exclude the English translations and all alignment/annotation layers from generator inputs.

The parent BOLT release is not itself a raw-unrestricted forum dump: LDC collected forum threads from the Internet, selected data for translation, and segmented the material into sentence units. The 2026 ERE subset has only 179 documents and 135,075 Chinese characters, so it is suitable only for a modest exploratory study, not broad claims about Chinese segmentation across genres. It may also overlap prior LDC/BOLT treebank and word-alignment releases; source/thread lineage and project-overlap checks are required before it can be used as held-out material.

**Decision: HIGH-PRIORITY CONDITIONAL CANDIDATE FOR WRITTEN USER-GENERATED CHINESE.** It is more directly aligned with informal online Chinese than LDC95T13 news or AMC. It is not spontaneous spoken dialogue. Its source-document lineage is unusually clear through LDC2017T05, but reviewer rights and raw-text/tokenization status remain unverified. No data was acquired.

### 16.3 BOLT Chinese Discussion Forum Parallel Training Data (LDC2017T05) relationship

The parent catalog says it contains 1,541 files and 1,876,779 Chinese source tokens, with corresponding English translations. It identifies the data as Internet-harvested discussion-forum threads, collected through manual and automatic processes. The parent release includes multiple derivative resources (word alignment, treebanking, PropBank, coreference). These derivative annotation releases must be treated as lineage-linked views, not independent source families.

For SEG-11, the parent may offer more document volume than the 179-document ERE subset, but it still has existing sentence segmentation and translation/annotation history. Before using it, obtain the raw Chinese source text layer and determine whether its sentence-unit segmentation and any word-level segmentation are encoded in the text. If the text layer includes spaces inserted by a prior Chinese word segmenter, remove only those boundaries using a reproducible transform, and seal all existing alignment/treebank annotation. If it cannot be reconstructed without relying on prior segmentation, exclude it from the primary candidate comparison.

### 16.4 Updated candidate ranking

1. **LDC2026T04 / parent BOLT Chinese forum source** — best new candidate for informal written Chinese; 179 annotated documents in the 2026 subset, with a documented 1,541-file parent source. Conditional on LDC research-group/reviewer authorization, text-layer tokenization audit, and parent-source overlap review.
2. **CALLHOME Mandarin LDC96T16 / LDC2026S11** — best natural spoken-dialogue candidate; 120 unscripted calls with call/turn/time metadata, but historical Dragon segmentation is embedded in the transcript layer and must be removed without leakage. Same LDC reviewer restriction.
3. **LDC95T13 Mandarin Chinese News Text** — strongest written-news scale/metadata, but not conversation and same LDC access restrictions.
4. **MagicData-RAMC** — strong spontaneous dialogue coverage, but CC BY-NC-ND and derivative/reviewer workflow need explicit permission.
5. **Common Voice Scripted Speech 28.0 zh-CN** — large read-speech sentence collection, but MDC access-channel restrictions remain.
6. **Corpus of Spoken Mandarin 2005–2025** — broadcast transcripts with insufficient source-level lineage in public metadata.
7. **AMC** — sentence-shuffled release does not establish document-family keys.

### 16.5 Current P2 gate

- Eligible natural-source artifacts acquired: **0**
- Rights-cleared source artifacts: **0**
- Frozen P2 source items: **0**
- Independent source families established: **0**
- Blind panel prepared: **no**
- Human review performed: **no**
- P2 status: **BLOCKED**

The highest-value next action is to ask LDC one consolidated, written set of questions covering (a) whether the user/project's organization qualifies for the relevant non-member or membership license, (b) whether named independent reviewers may be added to the licensed Research Group or authorized under a written exception, (c) whether derived span candidates and limited excerpts may be disclosed to those reviewers, (d) whether source-text and annotation artifacts may be transformed and retained locally, and (e) whether the 179 LDC2026T04 documents can be traced to parent thread IDs in LDC2017T05. No request has been sent and no data has been acquired.



## 17. Re-check: CALLHOME Second Edition transcript whitespace and smaller MagicData dialogue sets (2026-12-21)

### 17.1 CALLHOME Second Edition: do not equate “whitespace cleanup” with raw character text

The current LDC catalog description for CALLHOME Mandarin Chinese Second Edition (LDC2026S11) states that it includes two transcript versions:
1. the transcripts previously published as LDC96T16; and
2. revised transcripts conforming to updated LDC transcription guidelines.

The revised version includes normalization of annotation formats, standardization of speaker-produced/background noises, foreign-language marking, **whitespace cleanup**, corrections, and consistency fixes. The release also provides call-level and speaker metadata, and removes the original training/development/test partition so all files appear in one unified directory.

This is a material update to the earlier CALLHOME assessment. The Second Edition is not simply a copy of the old transcript; it has a revised transcript layer. However, the catalog's phrase “whitespace cleanup” does not define whether word-boundary spaces inserted by the Dragon Mandarin Segmenter are removed, normalized, or preserved. It would be methodologically unsafe to infer that the revised transcript is an unsegmented character stream. The historical LDC96T16 metadata explicitly identifies Dragon Mandarin Segmenter as the segmentation tool and documents special symbols for unknown words, hesitations, interruptions, and proper names.

Therefore:
- Treat the legacy LDC96T16 transcript as **known pre-segmented**.
- Treat the LDC2026S11 revised transcript as **tokenization status UNKNOWN**, not as clean raw text.
- A licensed sample and the exact transcription-format specification must be inspected before any transform is designed.
- Compare legacy and revised versions only inside a licensed, sealed audit environment; do not expose either version or Dragon-derived boundaries to generators/reviewers.
- Preserve speaker-turn IDs and all markup while separately versioning any whitespace normalization.

The catalog currently exposes the Second Edition metadata, but its documentation/sample endpoints returned the LDC maintenance page during this review. No exact revised transcript sample could be inspected. This is an unresolved file-format question, not a pass.

**Updated decision: CALLHOME remains the best natural-dialogue candidate by source structure, but its raw-character-text eligibility is still unproven.** The Second Edition makes the audit more promising, not complete.

### 17.2 MagicData-RAMC: the effective split unit is not the dialogue row

The OpenSLR SLR123 description reports 180 hours, 663 speakers, speaker/topic metadata, manual transcription and professional proofreading, and CC BY-NC-ND 4.0. MagicHub describes the same resource as spontaneous multi-turn Mandarin conversation. These are useful scale and metadata properties, but the ND clause remains a hard issue for any transformed text/candidate packet distributed to reviewers.

A related MagicData corpus, ASR-MultiDeviCCSC, contains 10 hours and 360 conversations contributed by 30 speaker pairs, recorded with multiple devices. This makes the independence issue explicit: **360 conversations are not 360 independent source families**. If each pair participates in multiple conversations, the split must group all conversations by speaker-pair connected component. Device-specific recordings of the same conversation are repeated views, not additional source items. The corpus is also CC BY-NC-ND 4.0, so it is not cleared for candidate-span derivatives or external review.

Another related resource, ASR-CCSC, contains 4.21 hours across 33 conversations, also under CC BY-NC-ND 4.0. It is too small to be the main P2 source and has the same derivative-workflow rights question.

**Decision: retain these as permission-request candidates only; do not count their conversation or channel counts as independent source families.** Any permission request must explicitly ask about text normalization, derived span annotation, external blind review, and aggregate publication.

### 17.3 MagicData pure-text daily-life dialogue set

MagicHub lists MH-NLP-013 “Chinese Conversational Text Corpus - Daily Life” as 50 sets of spontaneous two-person conversations, each with 5–10 dialogue rounds, in UTF-8 TXT. The example appears to be ordinary short-turn chat. This is closer to the intended textual object than ASR transcripts, but 50 conversations are still a small pilot set. Public metadata does not identify the number of unique speaker pairs, source provenance/collection procedure, or whether any conversations are scripted/elicited rather than naturally occurring. Its license is also CC BY-NC-ND 4.0.

**Decision: not suitable as the primary P2 corpus; possible small format pilot only after explicit rights and provenance clarification.** Do not infer 50 independent source families from 50 conversation records.

### 17.4 Updated conversation-source matrix

| Source | Publicly documented structure | Correct independence unit | Text purity | License / reviewer issue | Decision |
|---|---|---|---|---|---|
| CALLHOME LDC2026S11 revised transcript | 120 unscripted calls; call and speaker metadata; revised transcript version | Connected call groups by shared participants | UNKNOWN: revised “whitespace cleanup” not defined; legacy version Dragon-segmented | LDC Research Group restriction | **Best conditional candidate; audit sample first** |
| MagicData-RAMC | 180h; 663 speakers; multi-turn dialogue metadata | Speaker-connected dialogue groups | Must inspect TXT spacing and annotation convention | CC BY-NC-ND 4.0 | **Permission required** |
| MultiDeviCCSC | 10h; 360 conversations; 30 speaker pairs; 6-channel/device recordings | Speaker-pair connected component; device views collapse to one conversation | Must inspect TXT | CC BY-NC-ND 4.0 | **Permission required; not 360 independent families** |
| ASR-CCSC | 4.21h; 33 conversations | Conversation/speaker-connected component | Must inspect TXT | CC BY-NC-ND 4.0 | **Too small for P2** |
| MH-NLP-013 Daily Life | 50 two-person chat sets; 5–10 rounds each | Verified unique speaker pair/source, not conversation row | UTF-8 text; no tokenization audit | CC BY-NC-ND 4.0; provenance unclear | **Tiny pilot only after permission** |

### 17.5 Source references

- CALLHOME Mandarin Chinese Second Edition: https://catalog.ldc.upenn.edu/LDC2026S11
- CALLHOME Mandarin Chinese Transcripts LDC96T16: https://catalog.ldc.upenn.edu/LDC96T16
- OpenSLR MagicData-RAMC: https://www.openslr.org/123/
- MagicHub MultiDeviCCSC: https://magichub.com/datasets/mandarin-chinese-conversational-speech-corpus-mutiple-devices/
- MagicHub ASR-CCSC: https://magichub.com/datasets/mandarin-chinese-conversational-speech-corpus/
- MagicHub MH-NLP-013 Daily Life: https://magichub.com/datasets/chinese-conversational-text-corpus-daily-life/

No corpus or transcript was downloaded. No raw text, audio, speaker metadata, or annotation was committed. No candidate generation or human review was run on these sources. The P2 gate remains BLOCKED.



## 18. CC BY-SA Mandarin meeting corpora: AISHELL-4 and AliMeeting (2026-12-21)

This pass searched for naturally recorded multi-party Mandarin meetings with a more permissive license than LDC's Research Group restriction or MagicData's NoDerivatives clause.

### 18.1 AISHELL-4 (OpenSLR SLR111)

The official AISHELL-4 data specification describes approximately 120 hours across 211 real meeting sessions: 191 training sessions and 20 evaluation sessions. Each session is a roughly 30-minute group discussion with 4–8 native Mandarin speakers. The meetings were recorded in ten venues, with multiple microphones/devices; the released corpus uses the eight-channel circular microphone array. The specification explicitly describes natural conversation, pauses, overlapping speech, rapid speaker turns, and environmental noise.

The transcript format is Praat TextGrid, with per-session speaker information, speaker IDs, segment timestamps and transcriptions, plus non-speech events (pause, laughter, cough, breathing) and overlap/non-overlap labels. Transcriptions were manually produced with ASR assistance and checked by inspectors; each session received secondary inspection by an average of three professional annotators. The dataset specification says there is no room overlap and only one speaker overlap between training and evaluation partitions.

The published data license is CC BY-SA 4.0. This is materially more compatible with a reproducible research pipeline and derivative annotations than LDC's restricted Research Group access or MagicData's CC BY-NC-ND. However, the license is not a substitute for checking whether the provider has authority for every recording/participant release and whether the exact derivative reviewer packet complies with attribution and ShareAlike obligations. Confirm current license terms and source attribution requirements before acquisition.

**SEG-11 value:** high. It contains genuine multi-party spontaneous Mandarin meeting speech, speaker turns, timestamps, and non-speech events. The 211 session IDs are natural document-level units. But session count is not automatically independent-family count: the specification reports participant IDs and notes one speaker overlap between train and evaluation. Build a participant-session graph; group all sessions connected by a shared speaker into the same split component. Also verify whether the released training/evaluation split has any further speaker overlap and whether speaker IDs are stable across all files.

**Text-purity gate:** the TextGrid transcription tiers are segment-level transcriptions, not documented raw unsegmented character streams. The specification does not say that Chinese word boundaries were inserted, but this must be verified from a licensed sample. The transformation should concatenate each speaker's lexical transcription segments in temporal order while preserving segment boundaries, turn identity, punctuation and non-speech markers in separate metadata. Do not concatenate overlapping speakers into one string. Do not feed timestamps, speaker IDs, diarization labels, or overlap labels to candidate generators. A separate source-preserving view may retain turn boundaries for review. Existing segment boundaries are speech/annotation segmentation, not gold Chinese word segmentation; nevertheless they can bias span boundaries if candidate windows are constrained to TextGrid segments. Candidate generation must operate on a continuous character stream within each utterance/turn or an explicitly declared larger context window, not treat the annotation segment as a lexical token boundary.

**Decision: TOP CONDITIONAL CANDIDATE FOR NATURAL SPOKEN P2.** Its scale, session metadata, real conversational style, and CC BY-SA 4.0 make it more promising than CALLHOME/MagicData for this study. Still HOLD until provider attribution/license scope, participant-session lineage, and transcript text-purity are verified. No data acquired.

### 18.2 AliMeeting (OpenSLR SLR119)

OpenSLR lists AliMeeting under CC BY-SA 4.0. It contains 118.75 hours of real Mandarin meetings: 212 training sessions, 8 evaluation sessions, and 20 test sessions, each 15–30 minutes with 2–4 participants. It provides far-field 8-channel microphone-array and near-field headset recordings and high-quality transcripts. The original challenge split is not sufficient evidence of independence; use session IDs and participant IDs, and group sessions connected by shared speakers.

The public OpenSLR record does not fully specify the transcript file schema, punctuation/word-spacing conventions, or participant overlap across the 240 sessions. The exact text source and whether transcripts are utterance- or word-segmented must be checked in the official data documentation/sample before intake. The recordings have multiple microphone views; these are alternate observations of the same meeting and must not be counted as separate samples or source families.

**Decision: SECOND CONDITIONAL CANDIDATE.** The scale and CC BY-SA 4.0 license are attractive, but the current public metadata is less detailed than AISHELL-4's data specification. Prefer AISHELL-4 for the first format audit; keep AliMeeting as a cross-corpus replication candidate, not as an independent split within the same source family if any source/session overlap is found.

### 18.3 Why AISHELL-4 is not yet “raw text”

A TextGrid file may have many timed transcript segments per session. Those segments encode speech activity/utterance annotation and are not necessarily Chinese word boundaries. We must distinguish:
- **speech segmentation:** boundaries around timed utterances/speaker turns;
- **lexical segmentation:** boundaries between Chinese words;
- **candidate span segmentation:** the SEG-11 output under study.

For P2, the source transform must reconstruct the continuous lexical character stream from transcription text while retaining turn and event structure as sidecar metadata. It must not use existing word segmentation or use the TextGrid interval boundaries as an upper bound on candidate span length. If a single TextGrid segment already contains word-spaced text, the whitespace convention must be audited and normalized without using the existing lexical boundaries as truth.

### 18.4 Revised candidate ranking

1. **AISHELL-4** — best current conditional source for natural multi-party spoken Mandarin: 211 meetings, 4–8 speakers/session, detailed TextGrid/speaker metadata, CC BY-SA 4.0. Must resolve speaker-connected split, TextGrid-to-character transform, and provider/participant rights.
2. **AliMeeting** — similarly promising CC BY-SA 4.0 natural meeting corpus, 240 sessions, 2–4 speakers/session; documentation needs deeper schema and overlap audit.
3. **CALLHOME LDC2026S11** — 120 unscripted calls, but LDC license/reviewer restrictions and revised whitespace status unresolved.
4. **MagicData-RAMC** — 180h / 663 speakers but CC BY-NC-ND 4.0 and derivative reviewer permission unresolved.
5. **Common Voice Spontaneous 6.0 zh-CN** — CC0 but only a handful of validated transcripts.
6. **LDC2026T04 / BOLT forum** — best informal written Chinese candidate, but LDC Research Group restrictions and existing annotation/text-layer audit remain.
7. **Other small MagicData dialogue sets** — useful only as permission-dependent format pilots.

### 18.5 AISHELL-4 intake design (specification only; no acquisition)

If AISHELL-4 rights and text purity pass, the first P2 design should be:
- **Source unit:** meeting session ID.
- **Independence unit:** connected component of the session–speaker bipartite graph; all sessions sharing any speaker remain in one split.
- **Primary split:** components, not individual sessions. If the graph leaves too few components for a defensible held-out test, mark P2 underpowered rather than splitting speakers across sets.
- **Generator input:** normalized Chinese character stream per speaker turn, with only the punctuation and lexical characters specified by the source convention; no audio, speaker ID, demographic metadata, timestamps, TextGrid tier labels, existing speech segment boundaries, or overlap labels.
- **Context policy:** keep each speaker turn as a context unit for initial evaluation; separately report a secondary within-turn sliding-window analysis. Never join overlapping speakers into one sequence.
- **Sealed information:** source audio, original TextGrid timing, speaker/diarization annotations, existing ASR output, and any prior word-boundary annotations remain evaluator-only.
- **Review packet:** if CC BY-SA terms permit, attribute the source and license, keep the packet under compatible ShareAlike terms, and expose only the minimum necessary excerpts. Obtain provider clarification on participant privacy and external reviewer access before distribution.
- **No raw dataset in NCA repo or CI artifacts.** Only source hashes, IDs, license evidence, transformation code, and aggregate evaluation outputs may be retained, subject to the provider's terms.

### 18.6 Current gate status

No AISHELL-4 or AliMeeting data was downloaded. No transcript, audio, TextGrid, speaker metadata, or annotation was committed. No segmentation candidates or reviewer judgments were produced. Rights and text-purity remain unverified; eligible artifacts remain 0; P2 remains BLOCKED.

Primary references:
- AISHELL-4 official data specification: https://aishell-4.oss-cn-hangzhou.aliyuncs.com/AISHELL-4%20Data-Specification.pdf
- AISHELL-4 provider page: https://www.aishelltech.com/aishell_4
- OpenSLR AliMeeting SLR119: https://www.openslr.org/119/
- OpenSLR AISHELL-4 SLR111: https://www.openslr.org/93/


## 19. AISHELL-4 transcript and license audit — 2026-12-21

This section records a targeted public-metadata audit. It does not acquire or redistribute corpus data.

### 19.1 Transcript whitespace: one public TextGrid inspected

A publicly rendered AISHELL-4 `train_L/TextGrid/20200706_L_R001S01C01.TextGrid` was inspected in its raw text view. The visible Chinese transcription intervals contain continuous character strings such as `零零二我是指导老师`, `行，好的，今天<sil>是这样的`, and `现在由咱们这个<$>呃部长这边儿主持一下儿会议`; ordinary Chinese word-separating spaces are not visible in these inspected examples. The file has speaker-named IntervalTiers (for example `001-M`) and many timed intervals, including empty intervals. Some interval text contains inline event/annotation markers such as `<sil>`, `<$>`, and `<#>`, and some serialized interval strings contain line breaks.

**Implication:** This is positive preliminary evidence that at least this sample is not conventionally word-spaced Chinese. It is not a corpus-wide text-purity certification. The transform must explicitly parse TextGrid quoting/escaping, preserve source text, classify inline markers, and separately test all tiers/room subsets. Do not blindly strip angle-bracket markers or concatenate all tiers. Keep speaker/interval boundaries as sidecar metadata and never constrain lexical candidate spans to interval boundaries.

### 19.2 License metadata conflict — new blocking issue

The AISHELL-4 OpenSLR SLR111 record states **CC BY-SA 4.0**. However:
- The AISHELL organization dataset page on Hugging Face labels the repository **Apache-2.0**; its 28-byte README metadata also says `license: apache-2.0`.
- AISHELL's own open-data portal says the database is for academic research only, prohibits commercial use without permission, and requires applicants to comply with **Apache License 2.0**.
- A third-party Hugging Face mirror's embedded README reproduces the OpenSLR SLR111 description and CC BY-SA 4.0, while its Hugging Face metadata labels the mirror Apache-2.0.

These statements are not safely interchangeable. The provider's academic-only / no-commercial-use notice is especially material. A project repository's metadata field alone cannot settle the license for every underlying recording, transcript, participant contribution, and derived reviewer packet.

**Decision: AISHELL-4 is moved from TOP CONDITIONAL to HOLD — LICENSE CONFLICT / USE-SCOPE UNRESOLVED.** Do not acquire it for SEG-11 P2, redistribute excerpts, create reviewer packets, or treat it as commercially usable until the provider confirms in writing: (1) the controlling license for AISHELL-4 specifically; (2) whether commercial research/development is permitted; (3) whether modified transcript excerpts and derived candidate-span annotations may be shared with external independent reviewers; and (4) required attribution/ShareAlike or Apache notices.

### 19.3 Speaker identity and split independence remain unproven

The inspected TextGrid exposes tier labels such as `001-M`, which are speaker-like labels within a session file, but this sample alone does not establish globally stable participant identifiers across sessions. The paper/specification's aggregate participant counts and statement about speaker overlap between training/evaluation are not a substitute for a release-wide participant-to-session mapping.

**Required evidence before a split audit:** provider-authorized mapping of stable participant IDs to session IDs, or an authoritative explanation of the ID namespace and cross-session identity rules. If no such mapping exists, do not claim participant-disjoint train/test partitions. The existing train/evaluation split can be reported as provider-defined only, not as an independently verified source-family split.

### 19.4 Updated gate

- Text purity: **PRELIMINARY POSITIVE SAMPLE ONLY**; full tier/room audit not done.
- License: **HOLD**; OpenSLR CC BY-SA 4.0 conflicts with AISHELL provider/Hugging Face Apache-2.0 and provider academic-only notice.
- Commercial-use permission: **NOT ESTABLISHED**.
- External reviewer excerpt/derivative permission: **NOT ESTABLISHED**.
- Stable cross-session speaker mapping: **NOT ESTABLISHED**.
- Data acquisition or corpus files committed: **NONE**.
- P2 status: **BLOCKED**.

Primary references reviewed:
- OpenSLR AISHELL-4 SLR111: https://www.openslr.org/111/
- AISHELL provider open-data terms: https://opendata.aishelltech.com/
- AISHELL organization Hugging Face dataset metadata: https://huggingface.co/datasets/AISHELL/AISHELL-4
- Raw rendered sample TextGrid: https://huggingface.co/datasets/AISHELL/AISHELL-4/raw/main/train_L/TextGrid/20200706_L_R001S01C01.TextGrid
- AISHELL-4 dataset paper: https://sprateam-ustc.github.io/Publications/fu21b_interspeech.pdf


## 20. AliMeeting deeper format and independence audit — 2026-12-21

### 20.1 Stronger participant-disjoint evidence than AISHELL-4

The M2MeT challenge paper explicitly reports:
- Train: 212 sessions, 456 participants, 104.75 hours.
- Eval: 8 sessions, 25 participants, 4 hours.
- **No speaker overlap between Train and Eval.**
- Sessions contain 2–4 participants; the corpus includes natural meeting discussion and substantial overlap speech.
- TextGrid is provided per session, with session duration, speaker information/IDs, speaker-specific segment counts, timestamps, and transcription. The paper also says unprocessed raw text is provided, including non-speech event transcription.

This is unusually useful evidence for a speaker-disjoint Train/Eval comparison. It does not establish that all 240 meetings have a complete public speaker-session map, nor that Test has transcript access. The 20-session Test split should not be treated as usable lexical held-out data unless transcript availability and rights are independently established.

### 20.2 TextGrid and speaker ID structure confirmed from independent parser implementation

The Lhotse AliMeeting recipe reads:
- `Train_Ali_far/textgrid_dir` and `Train_Ali_near/textgrid_dir` (analogous Eval/Test paths);
- near-field speaker ID from filenames such as `R0003_M0046_F_SPK0093.TextGrid`;
- far-field speaker ID from TextGrid tier names, extracting the `SPKxxxx` component;
- per-interval transcript from `interval.mark`, with the option `normalize_text="none"` (the recipe default) preserving source interval text rather than applying M2MeT normalization.

This confirms that a machine-readable session/speaker mapping is present in the released annotation structure, at least for the parser-supported files. It still requires a metadata-only inventory of actual release IDs to prove global uniqueness and verify the paper's Train/Eval disjointness at the raw ID level. The far and near recordings are two views of the same meeting/speaker, not independent samples.

### 20.3 Important lexical-segmentation warning

The M2MeT baseline's `asr/local/text_normalize.pl` first executes `split(" ", $_)` on each transcript line, retaining the first field as an utterance ID and normalizing the remaining whitespace-separated fields individually. It also removes markers including `<sil>`, `<%>`, `<->`, `<$>`, `<#>`, `<_>`, and `<space>`, as well as punctuation.

This is a strong warning that at least the baseline text representation uses whitespace-delimited units and that its normalizer intentionally destroys marker and punctuation information. It does **not**, by itself, prove that every TextGrid `interval.mark` is pre-tokenized: the script may operate on a separately prepared ASR transcript format. The Lhotse recipe's default `normalize_text="none"` preserves the interval mark, but the actual raw TextGrid mark whitespace convention still needs inspection.

**SEG-11 rule:** never feed M2MeT-normalized text to the candidate generator. A licensed TextGrid sample must be inspected directly. If interval marks contain spaces between lexical units, reconstructing a continuous character stream by deleting those spaces would erase the source's lexical boundary evidence but could still leave leakage traces in punctuation/marker handling; the transform must document this explicitly and conduct a boundary-leakage audit. If spaces are merely formatting or utterance separators, establish that with the source transcription guide rather than assumption.

### 20.4 License and use scope

OpenSLR SLR119 lists AliMeeting as CC BY-SA 4.0. This is a promising published dataset license, but the corpus paper's statement that the data was made available for research in academia and industry is not a substitute for checking the current provider download terms, attribution requirements, and whether external blind-review excerpts/derivative annotations can be distributed under the license. The baseline repository's Apache-2.0 code license is **not** the corpus license.

No evidence reviewed here establishes a conflicting provider-only academic restriction comparable to the AISHELL-4 portal conflict. Nonetheless, written confirmation is still required before creating external reviewer packets or making commercial-use assumptions.

### 20.5 Updated candidate decision

**AliMeeting becomes the leading conditional P2 candidate over AISHELL-4**, for two reasons:
1. The paper explicitly documents Train/Eval speaker disjointness.
2. TextGrid structure and speaker IDs are handled by a public parser, and the baseline normalization script exposes a concrete whitespace/marker risk that can be audited without downloading audio.

It remains **HOLD** pending:
- direct inspection of a licensed raw TextGrid sample and its transcript guide;
- metadata-only verification that speaker IDs are globally stable and Train/Eval disjoint in the actual release;
- provider terms and external reviewer derivative-packet permission;
- a source transform that preserves raw interval text and never uses TextGrid boundaries as lexical candidate boundaries.

No AliMeeting audio, TextGrid, transcript, or speaker metadata has been downloaded or committed.

Primary references:
- M2MeT paper: https://arxiv.org/abs/2110.07393
- OpenSLR SLR119: https://www.openslr.org/119/
- Lhotse AliMeeting recipe: https://lhotse.readthedocs.io/en/v1.29.0/_modules/lhotse/recipes/ali_meeting.html
- M2MeT baseline normalizer: https://github.com/yufan-aslp/AliMeeting/blob/main/asr/local/text_normalize.pl


## 21. AliMeeting ASR text example versus raw TextGrid — 2026-12-21

This follow-up separates two text layers that must not be conflated.

### 21.1 Public ASR example contains whitespace-delimited Chinese units

A publicly indexed AliMeeting format example shows an ASR text line resembling:

    啊 是 src 其 实 这 种 的 话 完 全 可 以 取 决 于 他 结 婚 的 那 个 场 地 …

This is evidence that at least one prepared ASR transcript representation contains whitespace between Chinese character/word units, alongside a visible src marker. It is not a raw TextGrid excerpt and does not establish that the underlying TextGrid interval.mark strings use the same spacing convention. The example's provenance and exact preparation stage are not sufficiently documented to treat it as raw-source evidence.

### 21.2 What the Lhotse parser does and does not establish

The public Lhotse recipe:
- locates the corpus textgrid_dir separately for Train/Eval/Test and near/far views;
- reads each non-empty TextGrid interval.mark;
- strips only leading/trailing whitespace before passing the text to the normalizer;
- defaults to normalize_text="none", so it does not intentionally apply the M2MeT text normalization routine in that default path;
- obtains near-field speaker IDs from filenames and far-field speaker IDs from TextGrid tier names.

This establishes a reproducible parser path to the raw interval-mark field. It does not establish the contents' lexical whitespace convention. The prepared ASR text example and the raw TextGrid interval marks are distinct data layers until a licensed raw TextGrid file and its transcript guide are inspected.

### 21.3 Consequence for SEG-11 text purity

Do not:
- use the prepared ASR text file as generator input;
- infer that deleting all spaces from that representation recovers unbiased raw text;
- use the M2MeT normalizer, which splits on spaces and removes event markers/punctuation;
- claim that raw TextGrid is already unsegmented or already word-segmented based on the ASR example alone.

Required next evidence:
1. A provider-authorized, minimal raw TextGrid sample or explicit transcript-format specification.
2. A field-level comparison between the raw interval.mark values and the prepared ASR text representation, with the transformation provenance documented.
3. A count of raw interval marks containing internal whitespace, distinguishing formatting spaces, lexical spaces, and annotation markers.
4. A source-preserving transform that records any whitespace removal as an explicit operation and never uses existing lexical boundaries as candidate truth.

Until then, AliMeeting's raw text purity remains UNKNOWN / HOLD. The ASR example raises the risk level; it does not resolve it.

### 21.4 Speaker-ID evidence boundary

The Lhotse parser documents the ID extraction convention (SPKxxxx) for near-field filenames and far-field TextGrid tiers. The M2MeT paper reports no speaker overlap between Train and Eval. Together these provide a credible structural basis for a future metadata-only verification, but no release-wide raw ID inventory has yet been performed. Do not claim an independently reproduced Train/Eval disjointness result until the actual release metadata has been inventoried under authorized access.

### References
- AliMeeting format example showing the prepared ASR text representation: https://www.cyzone.cn/agi/data/model/81
- Lhotse AliMeeting parser source: https://lhotse.readthedocs.io/en/v1.30.3/_modules/lhotse/recipes/ali_meeting.html
- OpenSLR SLR119 corpus record: https://openslr.org/119/
- M2MeT challenge paper: https://arxiv.org/abs/2110.07393

No raw TextGrid, transcript, audio, speaker metadata, or corpus artifact was downloaded or committed during this audit. P2 remains BLOCKED.


## 22. AliMeeting alignment-integrity risk and parser boundary — 2026-12-21

### 22.1 Raw TextGrid preservation path is clearer, but text purity is still unverified

The Lhotse recipe exposes an explicit `normalize_text="none"` mode. In that mode it reads each non-empty `interval.mark`, applies `text.strip()` (outer whitespace only), and passes the remaining string through the normalizer configured as `none`. Thus the documented parser path does not intentionally split internal Chinese whitespace or remove inline event markers in this mode. This is materially different from the M2MeT ASR normalizer and prepared ASR text representation.

This is evidence about parser behavior, not the actual raw TextGrid contents. We still need an authorized raw sample or transcript-format guide to determine whether internal whitespace already exists in the source intervals.

### 22.2 A concrete recording/TextGrid alignment report exists

The public AliMeeting baseline repository has an open issue (#10, opened 2024-05-12) reporting that `R1021_M1947_MS116.wav` in `Train_Ali_far` is 26 minutes while its corresponding TextGrid is 30 minutes, with speech-segment time intervals reportedly not matching.

This is one user report, not a verified corpus-wide defect and not proof that the released package remains incorrect. However, it is directly relevant to any source transformation that uses TextGrid timestamps or links far-field audio to transcript intervals. It means we must not assume that a filename match guarantees audio/transcript temporal alignment.

### 22.3 New source-integrity gate

Before any AliMeeting interval is used in a study:
1. Verify every selected TextGrid's session key against the intended recording/session manifest; do not use broad filename-prefix matching as the sole join rule.
2. Compare TextGrid `xmin`/`xmax` and tier interval bounds against the corresponding recording duration; flag impossible or suspicious offsets and duration discrepancies.
3. For near-field files, verify the filename-derived speaker ID and session key; for far-field files, verify every tier's speaker ID and session key.
4. Do not merge far/near views as separate source samples. Use one transcript view per speaker/session for lexical text, and retain the other only as a consistency check if permitted.
5. Exclude any session with unresolved recording/TextGrid alignment from timestamp-based analysis. For text-only analysis, document whether the transcript itself remains usable without audio alignment; do not silently repair timestamps.

### 22.4 Updated AliMeeting assessment

- TextGrid parser preservation behavior: **DOCUMENTED (`none` mode; outer trim only)**.
- Actual raw interval internal whitespace convention: **UNKNOWN**.
- Prepared ASR text: **NOT ACCEPTABLE as generator input**.
- Recording/TextGrid alignment: **KNOWN RISK; one unresolved public report**.
- Train/Eval speaker disjointness: **reported by challenge paper/provider, not independently re-inventoried from release metadata**.
- Rights and external reviewer packet scope: **HOLD**.
- P2: **BLOCKED**.

Primary references:
- Lhotse AliMeeting parser source, including `normalize_text="none"` and interval-mark handling: https://lhotse.readthedocs.io/en/v1.30.3/_modules/lhotse/recipes/ali_meeting.html
- AliMeeting baseline issue #10, reported audio/TextGrid duration and interval mismatch: https://github.com/yufan-aslp/AliMeeting/issues/10
- AliMeeting baseline repository: https://github.com/yufan-aslp/AliMeeting

No audio, TextGrid, transcript, speaker metadata, or corpus files were downloaded or committed in this audit.
