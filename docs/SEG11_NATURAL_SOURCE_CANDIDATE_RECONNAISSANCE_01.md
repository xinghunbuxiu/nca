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
