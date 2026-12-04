# Novulis Squat Assessment Skill

This directory contains the document-derived assessment standard separated from application code (`FR-SK-01` – `FR-SK-07`).

## Editing Rules & Live Re-Assessment
1. Every criterion must reference at least one page in `1..35` (`source_index.yaml`).
2. Only `SQ-DEPTH` has a `document` tolerance (`tolerance_source: "document"`).
3. If you add a numeric tolerance to another criterion (such as `SQ-BACK-ANGLE`) that is not in the supplied document, set `tolerance_source: "product_default"`. The UI will automatically label findings using it as `"product default, not in the supplied document"`.
4. After editing `squat_skill.yaml`, click **Re-assess with Current Skill** in the UI (or `POST /api/jobs/{id}/reassess`) to re-run evaluation without re-processing the video.
