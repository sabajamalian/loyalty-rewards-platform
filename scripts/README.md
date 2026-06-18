# Skill helper scripts

These three Python scripts are invoked by the Copilot skills to turn JSON
specs into Word documents and to push planning data into Azure DevOps.

Requires Python 3.10 or newer. Install dependencies once with:

```
pip install python-docx requests
```

## generate-fsd.py

Generates a Functional Specification Document as a `.docx` from a JSON spec.

```
python3 scripts/generate-fsd.py --input spec.json --output docs/specs/FSD-<slug>-<date>.docx
python3 scripts/generate-fsd.py --self-test --output /tmp/_smoke_fsd.docx
```

Input JSON keys (top level): `feature_name`, `slug`, `document_id`,
`version`, `author`, `status`, `source_meeting`, `executive_summary`,
`business_goals`, `stakeholders`, `scope_in`, `scope_out`, `personas`,
`user_stories`, `functional_requirements`, `non_functional_requirements`,
`business_rules`, `assumptions`, `dependencies`, `open_questions`,
`risks`, `traceability`, `approvals`. Every FR id must reappear in
`traceability` with a non-empty `quote`, otherwise the script exits 2.

## generate-tsd.py

Generates a Technical Specification Document as a `.docx` from a JSON spec.

```
python3 scripts/generate-tsd.py --input spec.json --output docs/specs/TSD-<slug>-<date>.docx
python3 scripts/generate-tsd.py --self-test --output /tmp/_smoke_tsd.docx
```

Input JSON keys (top level): `feature_name`, `slug`, `document_id`,
`version`, `author`, `status`, `linked_fsd`, `summary`, `goals`,
`non_goals`, `linked_frs`, `high_level_design`, `affected_components`,
`data_model`, `api_changes`, `sequence_diagrams`, `eventing`,
`security_privacy`, `performance`, `observability`, `feature_flags`,
`test_plan`, `backward_compat`, `open_tech_questions`, `traceability`,
`approvals`. Every FR id in `linked_frs` must also appear in
`traceability`. Mermaid blocks are rendered as monospace text with a
"Mermaid:" label since Word does not draw Mermaid natively.

## azdo-apply.py

Validates a TSD-derived plan and either prints a dry-run tree (default)
or applies it to Azure DevOps via the REST API v7.1.

```
# Dry-run, writes docs/specs/azdo-plan-<date>.json next to the linked TSD
python3 scripts/azdo-apply.py --plan plan.json

# Self-test (validation + dry-run print only, no network)
python3 scripts/azdo-apply.py --self-test

# Apply (PAT must be in the env var named by --pat-env, default AZDO_PAT)
export AZDO_PAT=<your pat>
python3 scripts/azdo-apply.py --plan plan.json --apply \
    --org https://dev.azure.com/<org> --project <project> [--team <team>]
```

Plan input JSON top-level keys: `feature_name`, `slug`, `linked_tsd`,
`team_velocity_points`, `iteration_root_path`, `area_path`, `sprints`,
`epics`. Each story must reference a sprint by `name`. Sprint dates
must be ISO `yyyy-mm-dd`, finish must be after start, and sprints must
not overlap. The applier writes
`docs/specs/azdo-result-<date>.json` after each successful create so
reruns skip items already recorded; on failure the partial result file
is left in place so you can clean up manually.
