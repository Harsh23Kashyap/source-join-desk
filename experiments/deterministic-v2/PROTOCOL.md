# Technical amendment: deterministic source-discovery run

This amendment follows the first run's independent validation and fresh-replay failure on question1d2b9da4e25e871a2efb578eef4917179748a5d70bf1c17c87b56c0b27a1f201 under BM25. The original15 inputs, first routes and preliminary summary remain unchanged. Their primary estimate was inspected before this amendment, so this second run is a technical correction on already-seen data, not an independent confirmatory replication.

Only numerical ordering changes: accumulate query terms in lexical order; round BM25 ranking keys to10 decimal places and adaptive utility ranking keys to12 decimal places before identity tie-breaking. Retain full numerical scores in saved traces and check them separately. Budgets, source cohort/splits, weights, candidate pools, metrics, hypothesis and improvement threshold remain unchanged. No outcome-based parameter search, cohort filtering or candidate replacement is allowed. This amended protocol, implementation and checker must be committed before the second run starts. The first run is not promoted to validated evidence.

# Prospective source-discovery study

Status: written before retrieval scoring. Source/schema inspection and authored fixtures have occurred; no natural query has been ranked by a study policy yet.

## Question and relationship to LakeQuest

Does a card-link expansion action improve recovery of a released multi-card source bundle over exact-identity-first BM25 at an equal returned-document budget? LakeQuest motivates the distinction between discovering evidence and answering from evidence. This is an AI/ML source-discovery adaptation using its participant-facing raw snapshot, not the paper's trained/agent baselines, official development/test benchmark, fine-grained provenance metric, or answer-quality result.

The official starter predictor is a placeholder. The raw participant snapshot, paper counts and manifest counts differ, and the index/raw-card exact-identity mismatch was observed before this protocol. The official Codabench page failed at its automatic access-check endpoint with a server-side error; no bypass, account or submission occurred. The pinned raw archive remains directly public. All 1,851 raw questions are retained. We do not filter to the small intersection with the unrelated declared corpus index.

## Inputs and separation

Pin michael0402/LakeQuest at eee3d39878605261037719044293d8619a3e0b17, archive SHA256 a796ab7b03c83c4c569e2826704862d1207043e2e2e34134a94fbe499fdca4a8. Extract only the five AI/ML JSONL files. All 2,394 unique typed model/dataset cards form the retrieval corpus. Card identity and card text may enter indexing. Question, answer, explained-answer, qa_id, related lists and source-bundle annotations cannot enter indexing, link construction or retrieval policy decisions. `cards` dictionary keys identify source-bundle members; only its card text is a document. No raw answer or explained-answer is retained in derived inputs.

A source bundle is the set of cards attached to the raw question, not a verified minimal or unique evidence set. Recovery may undercount valid alternate evidence and overcount cards unnecessary for answering. No textual entailment or downstream answer improvement is inferred.

Union every source identity that co-occurs in a question bundle. All questions touching the same connected source component stay together. Hash the sorted typed source identities in each component; first eight hash hex digits modulo five equal to zero is development, otherwise test. This gives 370 development and 1,481 test questions; 1,708 source components, largest 22 cards. The source corpus is available to unsupervised indexing for both splits; no gold bundle crosses splits. No parameter fitting is planned. Results for development are retained but do not select policies or weights.

## Fixed policies

All policies use the same corpus and query and return distinct card identities. BM25 uses lowercased alphanumeric tokens from identity plus complete card text, k1=1.2 and b=.75, positive Robertson IDF, and unique query terms. Identity ties use lexical typed identity order.

1. **BM25:** top documents by score.
2. **Entity first:** prioritize known full owner/repository identities mentioned in the query with identifier boundaries, then BM25. When a bare identity occurs in both namespaces, both remain eligible.
3. **Lexical diversity:** same explicit identities, then initial BM25 until at least two documents; sequentially select from global top100 by normalized BM25 + .25 newly covered query-term fraction − .15 maximum query-projected term Jaccard with a selected document.
4. **Linked coverage:** identical to lexical diversity, but add selected-card outgoing public Hugging Face hyperlinks to the candidate pool, and add .15 utility for a candidate linked from a selected card. Only exact full repository links resolving within the frozen corpus count. Related lists supplied by QA construction and incoming gold paths are forbidden. No traversal through live websites.

At most ten documents are returned. Report prefix budgets1,3,5,10. The comparison controls document slots, not an assertion that CPU work, network calls or token consumption are equal. All methods run locally with no provider/model calls. Record serial per-query/per-policy wall times as descriptive measurements only; fixed method order and shared caches prevent causal runtime claims. No generation is performed.

## Primary and controls

Primary: linked coverage minus entity-first **complete source-bundle recovery at five documents**, on all held-out questions whose attached bundle has more than one card. Retain every eligible question, including failures and bundles exceeding budget. Registered useful-improvement criterion: at least3percentage points and paired95% interval lower bound strictly above zero.

A stronger matched lexical-diversity comparison is required and reported separately. Also report complete bundle recovery, macro source recall and source precision at all budgets, both overall and by each of the five source families. No correction-adjusted significance claim across secondary tables. Do not call the technique effective if it loses to the stronger control or misses the criterion. Do not tune/retry after seeing outcomes.

Use a paired source-component bootstrap: sample held-out eligible components with replacement, carrying all their questions and paired outcomes; form a question-weighted ratio in each draw.10,000 draws, NumPy RandomState1702, percentile2.5/97.5. Component grouping spans families. State denominators, wins/losses/ties and component counts.

## Collection, checks and publication

Before scoring, commit protocol, preparation, retrieval, metrics, runner/analyzer, fixture tests and SHA manifest. Verify runtime versions and all input hashes before execution. Retain every route at ten documents and descriptive times in an exclusive JSONL. Flush each question; do not silently overwrite/restart/resume. Any interruption is a preserved partial first collection and requires an explicit continuation record.

After terminal collection, seal route and completion-marker bytes before analysis. Independently reconstruct corpus/bundles/split and every saved route decision from pinned raw input; check metrics, component bootstrap and all denominators without calling the producer's retrieval/metric functions. Freshly reproduce all routes and compare identities, reasons and numerical scores; timing equality is not expected. Keep initial failures/reports.

Application: a source-join desk replays measured routes, distinguishes attached gold bundles from retrieved documents, and exports a checked evidence packet for local replay. User notes and manual subsets are personal reviews, not new scientific results. Opening examples are chosen by a recorded deterministic post-run illustration rule. No hidden data, credentials or DrugBank content enters the release. Raw Hugging Face card text remains in a pinned fetchable upstream archive rather than being republished in full; display bounded attributed excerpts and source links. Preserve manual accessibility/usability coverage gaps.
