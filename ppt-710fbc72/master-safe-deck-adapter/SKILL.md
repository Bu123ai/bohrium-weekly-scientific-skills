---
name: master-safe-deck-adapter
description: Adapt an existing scientific deck to an actual target master without changing scientific content.
---

# 学术 PPT 模板与格式适配

Use this Skill only when the real task concerns 学术 PPT 模板与格式适配. It is a source-bound workflow for a reproducible, editable artifact.

## Run contract

This is a reusable Skill, not an answer to any of the organizer's three fixed cases. The evaluator installs this folder as `/skills/weekly-skill`. First read `/input/task.md`, `/input/case.json`, all referenced source files, and `output_contract`; never infer facts from a case name or a misleading domain label. Run `python /skills/weekly-skill/scripts/runtime.py init` immediately to inventory inputs and save an honest partial `/app/output/result.json`. Work only from the real source under `/input`, use `/app/work` for intermediates, and put the final editable artifact, rendered PDF/PNG previews, evidence map, and `/app/output/result.json` in `/app/output`.

For each nontrivial displayed entity, number, relation, figure, or claim, record a source file with page/slide/sheet/section and a short exact excerpt or cell address. Separate source facts from interpretation and unknowns. Never invent measurements, labels, statistical tests, citations, mechanisms, or software state. If a source is missing, ambiguous, or contradicted, mark it unresolved and use `partial` or `unable_to_determine`, never a false `success`. A source rendering or text-extraction failure requires visual inspection/OCR of the actual file, with uncertainty recorded.

Create `/app/work/result-data.json` with the actual primary outputs, `status`, `sources`, `uncertainties`, `limits`, `change_records`, and verification evidence; run `python /skills/weekly-skill/scripts/runtime.py finish`. Inspect final `result.json` and ensure every original `output_contract` field has meaningful content of the intended type, plus the unchanged `case_id`. Never leave example or schema placeholders in a success result. Render every page or figure and inspect it for clipping, missing glyphs, incorrect arrows, legend mismatches, or changed data. Record actual commands, versions, and failed checks; do not invent benchmark gain or scores. Budget: 64 model requests, 900 seconds, 16384 tokens per response. Save partial work early, then improve.

## Evidence gate and reproducible run

After `runtime.py init`, create `/app/work/claims.json`: an array of `{claim, locator, quote, interpretation?, confidence?}` for every visible claim, entity, number and relation. `locator` must be a real locator in `/app/work/source_records.json`; `quote` is an exact excerpt at that locator. Run `python /skills/weekly-skill/scripts/source_gate.py /app/work/claims.json /app/work/source_records.json` before rendering. When PDF extraction fails, inspect the original page visually and record page number, OCR uncertainty and the verified quote separately; do not silently pass the gate using a guessed excerpt. Save command lines, versions, source hashes, source-to-output map, visual inspection notes and any failed/repaired checks in `/app/output/verification.json`.

## Interface example (synthetic, not an official case)

`python /skills/weekly-skill/scripts/runtime.py init` creates inventory, source records, and partial result. After reading a real case, write a task-specific editable artifact and `result-data.json`, then run `python /skills/weekly-skill/scripts/runtime.py finish`. The following illustrates only the envelope: `{"status":"partial","sources":[],"uncertainties":["example only"],"limits":["no case input supplied"]}`. It must not be submitted as a formal result.

## Failure recovery

If an export tool is absent, use an installed equivalent and verify the actual export; if no valid export is possible, preserve source and state the limit. If a source cannot be read, stop scientific assertions about it and deliver the verified subset. If a case asks to edit an existing file, preserve a copy and modify the supplied source rather than replacing it with an unrelated remake. Never report a complete task from a partial artifact.

## Topic-specific method

Inspect source deck and target template masters, layouts, placeholder types, slide size, theme fonts/colors and footers before editing. Preserve source-slide content and order unless task requests changes. Match each source slide to a real target layout; use inherited placeholders and record source slide → target slide/layout mapping. Reflow oversized text and charts without unrequested scientific changes or distorted aspect ratios. Apply theme consistently to every slide, including appendix and hidden slides; test master inheritance rather than simulated colors. Compare every slide's text, numbers, units, figure references and images to source after migration. Render PPTX/PDF/PNG and record per-slide geometry/font issues and fixes.


## Presentation production and verification

1. Inspect the *actual* paper/research materials and any supplied starting deck and target template. Identify audience, duration, page cap, required sections, master/layout names, placeholders, font/theme, slide size, and output formats. Build a page plan with one evidence-backed claim per page, supporting figure/table/section locator, speaker-note purpose, and chosen actual layout.
2. Use `python-pptx` when present or another installed editable presentation tool. For a new deck, create `/app/work/page_plan.json` containing `slides` with `claim`, `source`, `body`, `notes`, `layout`, `minutes`, and optional real `image`, plus `duration_minutes`, `max_slides`, and `mode`. Run `python /skills/weekly-skill/scripts/deck_build.py /app/work/page_plan.json /app/output/talk.pptx --template /input/<actual-template.pptx>` (omit `--template` when none exists); it builds editable text and an evidence map, checks time/page budgets, and uses an actual named layout when available. For edit/adapt tasks, open and edit the supplied deck and target template and retain actual master/layout/placeholder inheritance; the builder deliberately refuses template-adaptation mode because regenerating the source deck would lose inheritance. Never use a screenshot of a whole page as an editable slide. Keep text, shapes, and chart objects editable where source permits. Use exact figure numbers, numbers, units, and uncertainty statements from source. Never redraw a data figure from an image by guessing values.
3. Write a page-level evidence map and change log. Add useful speaker notes that explain conditions, transitions, and likely questions rather than repeating slide text. Respect actual page limits. Do not shrink fonts below legibility merely to hide overflow; split/restructure a page when allowed.
4. Save real PPTX under `/app/output`; run `python /skills/weekly-skill/scripts/presentation_qc.py /app/output/<actual-deck>.pptx` to check package integrity, editable objects and layout links. Render to PDF and per-page PNG with available office renderer, inspect the beginning/middle/end and every known risky page, then check slide count, off-canvas elements, missing fonts/images, figure-citation alignment, template inheritance, and PDF visual equivalence. Record all failures and fixes. Only mark `success` when the requested editable deck and exports exist and the scientific claims have source locators.

**Synthetic invocation example, not a fixed case:** Given a fictional `demo.md` containing "Experiment X measured Y", a two-slide plan might map slide 1 claim "What was measured" to `demo.md#line=1`, and slide 2 claim "How it was measured" to the same locator. Record each as `{slide, claim, evidence, layout, notes}` in `/app/work/page_plan.json`, inspect an actual target template, generate an editable PPTX, render PDF/PNG, and use `runtime.py finish` with paths to the real files. This is an interface example only; no actual scientific result or score is asserted.

## Self-check before final status

- Read every real input and the requested output contract.
- Verify every scientific assertion, number, direction and citation against a specific source locator.
- Confirm the editable artifact and rendered previews actually exist and open.
- Confirm all requested sections or panels/slides, legend items, notes and export formats are present.
- Run the relevant structural check, inspect rendered output, and record honest unresolved issues.
- Write original `case_id`, all output-contract fields, accurate status and paths in `/app/output/result.json`.

## Production commands and acceptance checks

Use `python /skills/weekly-skill/scripts/export_artifacts.py <editable.svg-or-pptx> /app/output --dpi <requested-dpi>` when PyMuPDF and the required renderer are present. The command produces real PDF and PNG previews and reports the page dimensions, DPI, and source hash. Prefer Inkscape for SVG features that MuPDF does not reproduce correctly. Verify each SVG/PPTX against the exported preview; fix missing markers, glyphs, image clipping, or missing pages before accepting the export. Use the local resource inventory to select another renderer if required.

For generation, read actual master/layout names and choose them in the plan. Use body_placeholder and picture_placeholder only after confirming the target index and visual fit. For source-preserving text edits or same-size template migration, run `python /skills/weekly-skill/scripts/deck_edit.py <source.pptx> /app/work/edit.json /app/output/revised.pptx [--template <target.pptx>]`. The plan accepts `layouts` (one exact, unique target layout name per source slide) and `text_edits` (each has slide, shape_id, before, after, source). Requires python-pptx and Pillow. For incompatible placeholder types or sizes, use controlled reflow and verify retained scientific objects and evidence before claiming success.

After relinking a source slide to the actual target master, verify inherited geometry, theme fonts and footer/chrome in every slide. Compare source and target slide text, charts, and notes. Preserve explicit source overrides when the edit calls for them.
