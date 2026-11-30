# Raw snapshot adaptation

`data/source-manifest.json` identifies the five exact raw AI/ML files. `scripts/prepare.py` extracts typed cards separately from question/source-bundle records. It deliberately discards answer and explained-answer fields and does not use QA related lists as graph edges.

The original release index has 4,539 identities, whereas the raw snapshot contains 2,394 unique typed cards; only266 typed identities overlap. This mismatch is an intake observation requiring independent confirmation. The experiment uses the complete raw-card corpus and complete1,851-question raw cohort, clearly separated from official benchmark claims. Missing-source handling is not repaired by choosing the indexed intersection. No pharmaceutical data is used.

The raw `cards` mapping is an attached source bundle. Its contents are not independently proven necessary/sufficient evidence. Complete-bundle recall is therefore a discovery diagnostic, not answer correctness, minimal evidence recall or verified grounding. The published question construction can include synthetic content.

Connected source identities determine the local development/test split. This local split is not the release's entity split and is never described as official. Exact prepared input hashes are sealed prospectively; rerunning preparation in an isolated checkout must reproduce them byte for byte.
