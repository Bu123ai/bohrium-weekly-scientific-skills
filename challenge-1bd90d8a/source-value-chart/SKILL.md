---
name: source-value-chart
description: Produce editable research charts whose plotted values and legends can be traced to input data.
---

# 科研数据图表生成与编辑

Use this Skill only when the real task concerns 科研数据图表生成与编辑. It is a source-bound workflow for a reproducible, editable artifact.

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

Prioritize a bijective source-row/column to plotted-series mapping. Inspect original CSV/XLSX tables, units, missing values, and any supplied figure. Write a mapping table listing data file, sheet, row/column, plotted glyph ID, transformation, and unit. Do not calculate p-values or change statistical methods. For every bar/point/line/error bar, verify coordinate or height against the original values and declare the error-bar meaning. Check axis scale, category order, legend colors, sample size, significant marks, and Chinese/English font fallback. If editing an existing graph, retain its editable origin and document data-preserving changes. Export actual SVG/PDF/PNG as requested and visually compare to input data.


## Figure production and verification

1. Build `/app/work/figure_spec.json` from *actual* source material: canvas/target format; stable IDs for every entity and edge; displayed labels; relation type and direction; group/compartment; legend item; visual encoding; and source locator. Reject entries without evidence unless explicitly marked inferred/unknown. Check all numbers and units against the exact input row or passage.
2. Render a layered, text-editable SVG with named `<g>` groups and stable IDs. A source diagram must retain editable labels and paths; a one-piece raster image does not meet the editable-source requirement. Use `python /skills/weekly-skill/scripts/figure_qc.py /app/work/figure_spec.json` to check IDs, dangling edges, references, and legend coverage. For node/edge diagrams, run `python /skills/weekly-skill/scripts/figure_render.py /app/work/figure_spec.json /app/output/figure.svg`; this draws compartments, typed arrows, nodes and legend as editable SVG. For numeric CSV charts, construct `/app/work/chart_mapping.json` with real `source`, `x_column`, `x_label`, `y_label`, `unit`, and `series` entries with `column`/`label`; run `python /skills/weekly-skill/scripts/chart_render.py /app/work/chart_mapping.json /input/<actual.csv> /app/output/chart.svg`. Both renderers require actual source-grounded input and must be visually audited; use another plotting method when requested chart geometry or error bars cannot be expressed by the helper.
3. Export the SVG to the requested PDF/PNG using an installed SVG renderer (Inkscape, CairoSVG, or `rsvg-convert`), with the requested size/resolution. Inspect actual rendered files, not just exit codes. Recheck arrows, entity placement, small-text legibility, line crossings, color/shape mappings, units, and glyph coverage. Record renderer and version.
4. Deliver the SVG, the actual requested exports, `figure_spec.json` or an equivalent element/edge source map, and a QC report under `/app/output`. In `result.json`, point to existing paths. Missing export or unresolved science means `partial` with limits.

**Synthetic invocation example, not a fixed case:** With a made-up source sentence "A activates B", create `/app/work/figure_spec.json` as `{"source_version":"synthetic-v1","entities":[{"id":"A","label":"A","source":"demo.txt#line=1"},{"id":"B","label":"B","source":"demo.txt#line=1"}],"edges":[{"id":"e1","from":"A","to":"B","type":"activation","direction":"forward","source":"demo.txt#line=1"}],"legend":[{"type":"activation","label":"activates"}]}`. Run `python /skills/weekly-skill/scripts/figure_qc.py /app/work/figure_spec.json`; its illustrative output is `{"ok":true,"errors":[],"warnings":[],"counts":{"entities":2,"edges":1,"legend":1}}`. Then draw real editable SVG and export preview using the installed renderer. This example demonstrates the interface only; it is not an official answer or a substitute for rendering.

## Self-check before final status

- Read every real input and the requested output contract.
- Verify every scientific assertion, number, direction and citation against a specific source locator.
- Confirm the editable artifact and rendered previews actually exist and open.
- Confirm all requested sections or panels/slides, legend items, notes and export formats are present.
- Run the relevant structural check, inspect rendered output, and record honest unresolved issues.
- Write original `case_id`, all output-contract fields, accurate status and paths in `/app/output/result.json`.

## Production commands and acceptance checks

Use `python /skills/weekly-skill/scripts/export_artifacts.py <editable.svg-or-pptx> /app/output --dpi <requested-dpi>` when PyMuPDF and the required renderer are present. The command produces real PDF and PNG previews and reports the page dimensions, DPI, and source hash. Prefer Inkscape for SVG features that MuPDF does not reproduce correctly. Verify each SVG/PPTX against the exported preview; fix missing markers, glyphs, image clipping, or missing pages before accepting the export. Use the local resource inventory to select another renderer if required.

For a targeted edit to a supplied SVG (lxml available), run `python /skills/weekly-skill/scripts/svg_edit.py <original.svg> /app/work/changes.json /app/output/revised.svg`. Each change requires id, before, after, source and an optional attribute. Select existing stable IDs and save the command output as the change log. Compare the unchanged layers visually after exporting. Editing source values also requires updating the original data/specification and rerunning its renderer.

For grouped bar, line and scatter generation use `python /skills/weekly-skill/scripts/chart_publish.py <actual.csv|tsv|xlsx> /app/work/plot.json /app/output`. It uses matplotlib and openpyxl (for XLSX). A synthetic spec with headers Group and Value is `{"kind":"bar","x_column":"Group","x_label":"Group","y_label":"Value (a.u.)","series":[{"label":"Measurement","y_column":"Value"}]}`. Add sheet for XLSX and error_column plus error_meaning per series if supplied. SVG glyph IDs resolve to exact cells in chart-map.json, and the same run exports PDF and PNG. Apply the original chart edits to the supplied editable artifact when requested. For other requested geometries use the appropriate plotting tool and reproduce the same cell mapping. Preserve supplied uncertainty, symbols and missing observations.
