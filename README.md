# Source Join Desk

A source-retrieval study inspired by [LakeQuest](https://arxiv.org/abs/2607.12310v3). The browser tool shows the saved retrieval routes and exports evidence packets that you can verify locally.

[Open the desk](https://harsh23kashyap.github.io/source-join-desk/) · [Findings](FINDINGS.md) · [Corrected protocol](experiments/deterministic-v2/PROTOCOL.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)

Linked-card expansion recovered 267/365 held-out multi-card bundles at five documents, versus 261/365 for entity-first retrieval and 264/365 for lexical diversity. The primary difference is +1.64 percentage points, 95% source-group interval −0.23 to +3.62. It missed the registered criterion. Source-bundle recovery is not answer correctness, entailment or minimal evidence.

The experiment uses all 1,851 questions and 2,394 cards in five public raw AI/ML files, with a local source-connected split. It is not the official benchmark or a trained-agent reproduction. The paper, release manifest and raw snapshot differ; details are recorded in DATA_ADAPTATION.md.

## Use the saved evidence

Use Python 3.14.7 with NumPy 2.3.5. The pinned 38.6 MB raw archive is fetched by URL and checked before data extraction; no provider or model call is needed.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock.txt
.venv/bin/python scripts/fetch_inputs.py
.venv/bin/python website/check_release.py
.venv/bin/python website/check_projection.py
.venv/bin/python -m unittest discover -s tests
```

Run the corrected policy tests from their own directory so imports resolve to the corrected implementation:

```sh
(cd experiments/deterministic-v2 && ../../.venv/bin/python -m unittest discover -s tests)
```

From the repository root, assemble the existing checked browser projections and serve them:

```sh
.venv/bin/python -c 'import runpy; runpy.run_path("website/build.py")["release"]()'
python3 -m http.server 4408 --directory dist
```

## Check an exported packet or run a local query

The website replays saved routes and exports a personal selection from saved candidates. Verify its JSON packet, then optionally recompute the frozen route:

```sh
.venv/bin/python packet.py check source-join-packet.json --replay
```

A new question can be retrieved against the same frozen corpus:

```sh
.venv/bin/python packet.py query 'Which dataset does Statuo/Lyra-Gutenberg-12b-EXL2-8bpw reference?' --budget 3
```

That is a new local retrieval request without a source-bundle oracle or generated answer. Personal notes and manual selections never alter study labels or aggregate results. The website does not upload notes or execute supplied code.

## First failure and corrected run

The original run is preserved at the repository root. Its independent route validation and fresh replay failed because numerical ties could reorder across processes. See results/first-validation-failure.json. Do not present that first summary as validated evidence.

The technical amendment under experiments/deterministic-v2 fixes term accumulation and numerical tie keys. It was committed before recollection, with unchanged data, weights, budgets and criterion. The first result had already been inspected, so this is not independent confirmation. Its independent validator reconstructed all 7,404 routes and metrics; fresh replay matched all route identities, reasons and 74,040 scores exactly.

The producer and validators intentionally write reports exclusively. Directly rerunning them in a completed checkout refuses to overwrite retained evidence. Use an isolated copy for a new reconstruction/replay and move only the relevant report outside that copy first; preserve the original. The collection scripts are retained for provenance, not an instruction to overwrite either run.

The publication workflow verifies scientific byte seals, all browser projections and unit tests, then assembles the static website. It does not silently repeat the study. Automated accessibility and laboratory performance checks do not certify spoken screen-reader usability or human usability. Coverage gaps are recorded in delivery evidence.

The supplementary exact-identity release audit is retained as `data/release-compatibility-audit.json`. Its separate script, `scripts/audit_release.py`, uses the optional `requirements-audit.lock.txt` dependency (PyArrow 23.0.0). As with the scientific reports, rerun it in an isolated copy with the existing destination report moved outside that copy; it will not overwrite the retained result. The retrieval tool and website do not require PyArrow.
