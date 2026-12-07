# Feat catalog progress

The API catalog contains only source-checked playable objects. Each feat is a separate file in `catalog/feats/`; the research index is not loaded by the package builder.

## Confirmed catalog

- 23 feats checked against official D&D Beyond 2024 feat materials: 17 Basic Rules feats and 6 additional Origin feats documented in the official 2024 PHB guide.
- They use `automation_mode: manual`; descriptions are original bilingual summaries, with feat rules kept manual until their BofA automation and dependencies are available.
- Epic Boon access follows the approved BofA rule: class level 20. Distances were converted at 5 ft = 1 m.

## Research candidates

- 247 unique-name candidate entries after resolving 49 repeated names to the latest edition/source, spanning 2014 and 2024 content. 49 older versions are recorded separately as superseded.
- 224 entries still need primary-source review. Each has an individual JSON file in `research/feats_candidates/` with `(TODO)` in its filename and display name. These are non-playable research records based on a community facts-only index, contain no rules text, and are not guaranteed exhaustive.
- Before adding any candidate to `catalog/feats/`, verify the full source wording and prerequisites, resolve duplicate/revised versions, and adapt mechanics to BofA rules without guessing.

