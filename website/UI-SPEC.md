# Source Join Desk — interface contract

Audience: Victor Zhong or a researcher checking whether source discovery is a useful next research task. First-screen job: explain the question, show the actual finding with uncertainty, and offer a useful saved example. No hiring/admissions promise or professor endorsement.

## Direction

A compact field instrument for tracing evidence across repositories. Cool paper, deep blue ink and cobalt links; Barlow Condensed for the main heading, IBM Plex Sans for body and controls, both self-hosted with retained OFL notices. This differs from the previous cream-and-serif desk. No gradients, floating blobs, neon glow, decorative badges or generic KPI-card grid.

Tokens: background #eef5f8, surface #ffffff, ink #122f42, muted #4c6371, action #2157a5, caution #a33d2a, light divider #b9cbd6. Dark counterpart #102330 with #e1edf4 text and #9bc4ff actions. Verify actual contrast. Body1rem, line-height1.6; headings fluid without text clipping;44px controls; max content74rem; spacing8/12/20/32/48/72px. Corners are small and functional; no repeated shadows.

Signature: an authored SVG evidence path connecting a query to actual saved card identities. Clicking Next adds one measured retrieval step, not a simulated internal trace. Pause/Reset and static step controls remain available. Motion has a finite end, transform/opacity only, stops offscreen and in hidden tabs, honors reduced motion. Card nodes are source documents, not arbitrary decoration. A nearby textual list conveys every result without relying on color or motion.

## Hierarchy

Opening: question, one-sentence measured outcome, primary delta/interval and a clearly labelled single example. Fill numbers only from validated amended results. State that the corrected run follows a reproducibility failure and is not an independent confirmation. CTA opens the source desk directly; study controls and long methods are disclosed.

Source desk: searchable saved questions with family/split filters; four policy buttons; budget1/3/5/10 segment controls; step/next/reset; retrieved-versus-attached source diagram and list. The attached bundle is an audit annotation, not something the retrieval algorithm knows. Distinguish missing, retrieved and outside-bundle sources with text, shapes and color. Show the actual fixed-corpus source URL and a bounded attributed excerpt. No claim that attached bundles are minimal, unique or entailed.

Application: select an evidence packet from the union of saved candidates, within budget; add a personal note; export source-bound JSON and readable Markdown. A CLI verifies identities/hash/schema and can replay the frozen retrieval route. Another CLI command handles a new local query against fetched frozen card text; that query has no gold-answer metric. No external provider, uploaded code execution or fabricated live-model output.

Results: metric/budget graph, family comparisons, wins/losses/ties and interval display plus equivalent accessible tables. The prominent result is the registered multi-card test set, not the easier all-question aggregate. Retain first failed run and correction link; no tuned-success language.

## State and robustness contract

Loading and failure messages near the desk with functional retry from initial or case-level failure; disable exports while evidence is unavailable. Abort/ignore stale requests. Keep search zero-results useful; preserve selected case when filtering unless user selects another. Personal selections must not change source labels or study statistics. Stale/malformed local state stays untouched; storage failure keeps session export available. Text inserted with textContent. Check all export fields and limits locally.

Use the complete existing portfolio editing toolbar/source dialog, scoped storage keys `source-join-desk:` and restore events. Source Apply/Back/Cancel and controls must survive DOM restoration. Provide code-copy controls, semantic landmarks/headings, skip link into a disclosed desk, keyboard focus styles, table regions, alt text and print styles.

## Verification

Every case projection and packet must match the frozen amended results. Native browser test desktop, tablet, phone, both themes, enlarged text, empty search, every main policy/budget control, source excerpt, exports, editor, keyboard, retry, delayed requests and storage faults. Save screenshots and an honest component matrix. Run automated axe and official mobile/desktop PSI once, retaining first results. Spoken-reader/OS-motion/full-formatting/manual contrast/usability gaps stay explicit unless actually tested. Publish only after science checks pass; then check exact-head CI, actual artifact digest, all hosted bytes, root/custom404 and native hosted interaction. Private outreach stays outside the public repo.
