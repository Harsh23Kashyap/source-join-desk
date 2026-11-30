# Source discovery on the public LakeQuest raw snapshot

Card-link expansion recovered six more complete source bundles than entity-first retrieval on 365 held-out multi-card questions at five documents:267/365 versus 261/365, a difference of 1.64 percentage points. The paired source-group 95% interval is−0.23 to +3.62 points. The registered threshold of at least3 points with a positive lower bound was not met.

The stronger lexical-diversity control recovered264/365 bundles. Linked coverage's additional0.82 points over that control has an interval of−0.28 to +2.11 points. These results do not establish a reliable improvement. They are source-discovery measurements, not answer accuracy or verified grounding.

## What was actually run

The cohort contains all 1,851 question/source bundles and2,394 unique typed cards from five AI/ML files in the frozen participant-facing raw snapshot. Connected source components determine a local370-question development/1,481-question test split. All source identities touching a question stay in one split. The primary multi-card test subset has 365 questions across 271 source components. No policy parameter was fitted on development results.

Four fixed policies—BM25, exact-identity-first BM25, lexical diversity and linked coverage—produced7,404 retained routes, each with ten document positions. Prefix budgets1,3,5,10 were evaluated. All algorithms receive queries, card text and public identities; answer fields, explained-answer fields, attached bundles and QA related lists do not enter decisions. The link graph comes only from outgoing Hugging Face hyperlinks in frozen card text. Document slots are matched; CPU work and token cost are not claimed equal. No target-model calls or answer generation occurred.

| Policy | Complete multi-card test bundles at 5 | Rate |
|---|---:|---:|
| BM25 |237/365|64.93%|
| Entity first |261/365|71.51%|
| Lexical diversity |264/365|72.33%|
| Linked coverage |267/365|73.15%|

Linked coverage versus entity first:9 fixes,3 losses,353 ties. Versus lexical diversity:4 fixes,1loss,360 ties. The intervals use10,000 paired source-component bootstrap draws, carrying all questions within sampled components and computing a question-weighted ratio. Secondary results by family and budget are retained in the full summary without multiple-comparison significance claims.

The easier all-question test aggregate is 93.38% complete recovery for linked coverage and92.98% for entity first at five documents. It must not replace the registered multi-card primary result: single-card questions dominate that aggregate.

## First run failed reproducibility

The initial protocol and15 input files were frozen at ca33ae9 before ranking. All first routes were retained at 7eaf808 before analysis. Independent route reconstruction and fresh replay both found a changed BM25 order for question1d2b9da4e25e871a2efb578eef4917179748a5d70bf1c17c87b56c0b27a1f201. Unordered query-term accumulation plus unrounded keys could reorder numerical ties across processes. The first summary is retained but not promoted as validated evidence.

A technical amendment was committed at 52185b9 before its collection: lexical query-term accumulation,10-decimal BM25 ranking keys and12-decimal adaptive-utility keys, followed by lexical identity tie-breaking. The cohort, policy weights, candidate pools, budgets and criterion were unchanged. The original15 sealed inputs and first outputs remain intact. The corrected 17-input freeze and its complete first routes were retained at a9ac347 before analysis.

The correction follows an inspected first result, so it is not an independent confirmatory replication. Both primary point estimates happen to match; this does not erase the failed first replay.

## Independent checks and fresh replay

The amended validator reconstructs all cards, questions and source components from the raw ZIP using a separate traversal, then reconstructs every policy route and every reported held-out metric without importing the producer's retrieval/metrics code. All7,404 route identities and reasons match; numerical comparison tolerance is explicit. Counts, paired bootstrap and win/loss/tie totals also match.

Fresh replay recomputes every route using the frozen amended implementation in a new process. All74,040 numerical scores match bit for bit; identities and reasons are exact. Timing equality is neither expected nor claimed. Input and first-output hashes are checked before replay.

## A useful example and application

A held-out question asks for the license of the dataset used to fine-tune Statuo/Lyra-Gutenberg-12b-EXL2-8bpw. The frozen model card links to jondurbin/gutenberg-dpo-v0.1. Linked coverage retrieves that dataset at position 3; both entity-first and lexical diversity fail to recover the complete attached bundle within five positions. This is one of four selected-policy wins over lexical diversity, not a representative success rate or legal advice about the current live repositories.

The example was selected after results by the minimum SHA256(question_id) among test multi-card wins versus both controls. An earlier, broader illustration selection is retained separately. This presentation rule does not change study scoring.

`packet.py` exports source-bound personal evidence packets, rejects altered/stale/unknown fields, and replays their saved retrieval path locally. It also accepts a new local query against the same frozen cards, with no gold-bundle metric or answer-quality claim. Actual export/check/replay passed. A new query naming the model retrieved the model, an additional lexical result and the linked dataset within three slots. That is a working retrieval utility, not a downstream QA evaluation.

## Release scope and limits

This is a bounded adaptation of LakeQuest's source-discovery question, not a reproduction of its trained/agent baselines, official test, full corpus or fine-grained provenance metric. The public starter predictor is an explicit placeholder. The paper has 3,578 retained AI/ML questions, the release manifest declares5,177, and the raw snapshot has 1,851. The local split is not the official split. Official OpenDev download was unavailable after the site's automatic access check ended in a server error; no bypass, account or submission occurred.

Only 266 of the 4,539 indexed typed source identities appear in the raw 2394-card corpus under exact identity matching. This is an intake compatibility check, not semantic evidence recall or a claim about the hidden corpus. The experiment deliberately uses all raw questions/cards rather than silently selecting the indexed intersection.

Attached source bundles may include unnecessary cards or omit valid alternatives. Complete-bundle recovery neither verifies entailment nor proves that an answer can be generated. The experiment covers one AI/ML snapshot, not heterogeneous bank/drug reasoning, unknown constraints or general agent reliability. There is no measured professor response, human usability result or new-model performance claim.

The website will display source-linked bounded excerpts rather than republish full upstream card text. Raw inputs remain fetchable by pinned URL/hash. No DrugBank material or credentials are included. Manual accessibility and usability gaps must remain explicit in delivery evidence.

## Sources and records

- [LakeQuest paper, version 3](https://arxiv.org/abs/2607.12310v3), full24-page reading plus all 4 figures/18 tables.
- [Pinned participant artifact](https://github.com/michael0402/LakeQuest/tree/eee3d39878605261037719044293d8619a3e0b17).
- Original: PROTOCOL.md, results/freeze.json, results/routes.jsonl, results/first-validation-failure.json and results/summary.json.
- Corrected: experiments/deterministic-v2/PROTOCOL.md, results/freeze.json, results/routes.jsonl, results/summary.json, results/validation.json and results/reproduction.json under that directory.
