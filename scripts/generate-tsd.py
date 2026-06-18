#!/usr/bin/env python3
"""Generate a Technical Specification Document (TSD) as a .docx file.

Reads a JSON spec (from stdin or --input PATH) and writes a Word document
to the path given by --output.

Input JSON schema:
{
  "feature_name": str,
  "slug": str,
  "document_id": str,                 # TSD-<slug>-<yyyy-mm-dd>
  "version": str,
  "author": str,
  "status": str,
  "linked_fsd": {"path": str, "document_id": str},
  "summary": str,
  "goals": [str],
  "non_goals": [str],
  "linked_frs": [{"fr_id": str, "tsd_section": str}],
  "high_level_design": {"text": str, "mermaid": str},
  "affected_components": [
    {"component": str, "path": str, "change_type": str, "summary": str}
  ],
  "data_model": {
    "ddl": str,
    "migrations": [{"name": str, "order": int, "description": str}],
    "backfill": str
  },
  "api_changes": [
    {
      "method": str, "path": str, "auth": str,
      "request_schema": str,
      "response_schema": str,
      "errors": [str],
      "rate_limit": str,
      "related_frs": [str]
    }
  ],
  "sequence_diagrams": [{"title": str, "mermaid": str}],
  "eventing": [
    {"name": str, "type": str, "payload_schema": str,
     "publisher": str, "consumers": [str]}
  ],
  "security_privacy": [str],
  "performance": [str],
  "observability": [str],
  "feature_flags": [{"flag": str, "phases": [str]}],
  "test_plan": {"unit": [str], "integration": [str], "e2e": [str],
                "load": [str], "coverage_target": str},
  "backward_compat": [str],
  "open_tech_questions": [{"id": str, "question": str, "owner": str}],
  "traceability": [
    {"fr_id": str, "tsd_section": str, "test_cases": [str]}
  ],
  "approvals": [{"name": str, "role": str}]
}

Section ordering matches docs/conventions/tsd-template.md exactly.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

from docx import Document
from docx.document import Document as DocxDocument
from docx.shared import Pt

TQ_PATTERN = re.compile(r"^TQ-\d{3}$")
FR_PATTERN = re.compile(r"^FR-\d{3}$")


def warn(msg: str) -> None:
    print("WARN: " + msg, file=sys.stderr)


def err(msg: str) -> None:
    print("ERROR: " + msg, file=sys.stderr)


def load_spec(path: str | None) -> dict[str, Any]:
    if path is None or path == "-":
        return json.load(sys.stdin)
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def validate_spec(spec: dict[str, Any]) -> None:
    """Validate FR coverage in traceability, mermaid presence, and TQ ids."""
    linked = spec.get("linked_frs", []) or []
    trace = spec.get("traceability", []) or []
    trace_ids = {t.get("fr_id", "") for t in trace}

    missing: list[str] = []
    for entry in linked:
        fr_id = entry.get("fr_id", "")
        if not FR_PATTERN.match(fr_id):
            warn("linked_frs id '" + str(fr_id) + "' does not match FR-### pattern.")
        if fr_id not in trace_ids:
            missing.append(fr_id)
    if missing:
        err(
            "the following linked FR ids are missing from traceability: "
            + ", ".join(missing)
        )
        sys.exit(2)

    hld = spec.get("high_level_design") or {}
    if not (hld.get("mermaid") or "").strip():
        err("high_level_design.mermaid is required and must be non-empty.")
        sys.exit(2)

    seq = spec.get("sequence_diagrams") or []
    if not seq:
        err("at least one entry in sequence_diagrams is required.")
        sys.exit(2)

    for tq in spec.get("open_tech_questions", []) or []:
        ident = tq.get("id", "")
        if not TQ_PATTERN.match(ident):
            warn("open_tech_questions id '" + str(ident) + "' must match TQ-###.")


def add_heading(doc: DocxDocument, text: str, level: int) -> None:
    doc.add_heading(text, level=level)


def add_paragraph(doc: DocxDocument, text: str) -> None:
    doc.add_paragraph(text or "")


def add_bullets(doc: DocxDocument, items: list[str]) -> None:
    if not items:
        doc.add_paragraph("None.")
        return
    for item in items:
        doc.add_paragraph(str(item), style="List Bullet")


def add_monospace(doc: DocxDocument, text: str) -> None:
    """Add a paragraph in Courier New, preserving whitespace."""
    para = doc.add_paragraph()
    para.paragraph_format.left_indent = Pt(0)
    run = para.add_run(text or "")
    run.font.name = "Courier New"
    run.font.size = Pt(9)


def add_mermaid(doc: DocxDocument, text: str) -> None:
    """Render mermaid as a labelled monospace block since Word will not draw it."""
    label = doc.add_paragraph()
    label_run = label.add_run("Mermaid:")
    label_run.bold = True
    add_monospace(doc, text or "")


def add_table(
    doc: DocxDocument, headers: list[str], rows: list[list[str]]
) -> None:
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    hdr = table.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = h
        for run in hdr[i].paragraphs[0].runs:
            run.bold = True
    if not rows:
        row = table.add_row().cells
        row[0].text = "None."
        for i in range(1, len(headers)):
            row[i].text = ""
        return
    for row_data in rows:
        cells = table.add_row().cells
        for i, val in enumerate(row_data):
            cells[i].text = "" if val is None else str(val)


def write_title_block(doc: DocxDocument, spec: dict[str, Any]) -> None:
    title = "Technical Specification: " + spec.get("feature_name", "Untitled")
    doc.add_heading(title, level=0)
    linked = spec.get("linked_fsd") or {}
    rows = [
        ("Document ID", spec.get("document_id", "")),
        ("Version", spec.get("version", "")),
        ("Author", spec.get("author", "")),
        ("Status", spec.get("status", "")),
        ("Linked FSD", str(linked.get("document_id", ""))),
        ("Linked FSD Path", str(linked.get("path", ""))),
    ]
    table = doc.add_table(rows=len(rows), cols=2)
    table.style = "Table Grid"
    for i, (k, v) in enumerate(rows):
        cells = table.rows[i].cells
        cells[0].text = k
        cells[1].text = str(v)
        for run in cells[0].paragraphs[0].runs:
            run.bold = True
    doc.add_paragraph("")


def s_summary(doc: DocxDocument, spec: dict[str, Any]) -> None:
    add_heading(doc, "1. Summary", 1)
    add_paragraph(doc, spec.get("summary", ""))


def s_goals(doc: DocxDocument, spec: dict[str, Any]) -> None:
    add_heading(doc, "2. Goals and Non-Goals", 1)
    add_heading(doc, "2.1 Goals", 2)
    add_bullets(doc, list(spec.get("goals", []) or []))
    add_heading(doc, "2.2 Non-Goals", 2)
    add_bullets(doc, list(spec.get("non_goals", []) or []))


def s_linked_frs(doc: DocxDocument, spec: dict[str, Any]) -> None:
    add_heading(doc, "3. Linked Functional Requirements", 1)
    rows = [
        [lf.get("fr_id", ""), lf.get("tsd_section", "")]
        for lf in spec.get("linked_frs", []) or []
    ]
    add_table(doc, ["FR ID", "TSD Section"], rows)


def s_high_level_design(doc: DocxDocument, spec: dict[str, Any]) -> None:
    add_heading(doc, "4. High Level Design", 1)
    hld = spec.get("high_level_design") or {}
    add_paragraph(doc, hld.get("text", ""))
    add_mermaid(doc, hld.get("mermaid", ""))


def s_affected_components(doc: DocxDocument, spec: dict[str, Any]) -> None:
    add_heading(doc, "5. Affected Components", 1)
    rows = [
        [
            c.get("component", ""),
            c.get("path", ""),
            c.get("change_type", ""),
            c.get("summary", ""),
        ]
        for c in spec.get("affected_components", []) or []
    ]
    add_table(doc, ["Component", "Path", "Change Type", "Summary"], rows)


def s_data_model(doc: DocxDocument, spec: dict[str, Any]) -> None:
    add_heading(doc, "6. Data Model", 1)
    dm = spec.get("data_model") or {}
    add_heading(doc, "6.1 DDL", 2)
    add_monospace(doc, dm.get("ddl", ""))
    add_heading(doc, "6.2 Migrations", 2)
    rows = [
        [str(m.get("order", "")), m.get("name", ""), m.get("description", "")]
        for m in dm.get("migrations", []) or []
    ]
    add_table(doc, ["Order", "Name", "Description"], rows)
    add_heading(doc, "6.3 Backfill", 2)
    add_paragraph(doc, dm.get("backfill", ""))


def s_api_changes(doc: DocxDocument, spec: dict[str, Any]) -> None:
    add_heading(doc, "7. API Changes", 1)
    api = spec.get("api_changes", []) or []
    if not api:
        doc.add_paragraph("None.")
        return
    for i, a in enumerate(api, start=1):
        add_heading(
            doc,
            "7."
            + str(i)
            + " "
            + str(a.get("method", ""))
            + " "
            + str(a.get("path", "")),
            2,
        )
        meta_rows = [
            ["Auth", a.get("auth", "")],
            ["Rate Limit", a.get("rate_limit", "")],
            ["Related FRs", ", ".join(a.get("related_frs", []) or [])],
            ["Errors", ", ".join(a.get("errors", []) or [])],
        ]
        add_table(doc, ["Field", "Value"], meta_rows)
        doc.add_paragraph("Request schema:")
        add_monospace(doc, a.get("request_schema", ""))
        doc.add_paragraph("Response schema:")
        add_monospace(doc, a.get("response_schema", ""))


def s_sequence_diagrams(doc: DocxDocument, spec: dict[str, Any]) -> None:
    add_heading(doc, "8. Sequence Diagrams", 1)
    for i, sd in enumerate(spec.get("sequence_diagrams", []) or [], start=1):
        add_heading(doc, "8." + str(i) + " " + str(sd.get("title", "")), 2)
        add_mermaid(doc, sd.get("mermaid", ""))


def s_eventing(doc: DocxDocument, spec: dict[str, Any]) -> None:
    add_heading(doc, "9. Eventing", 1)
    rows = [
        [
            e.get("name", ""),
            e.get("type", ""),
            e.get("publisher", ""),
            ", ".join(e.get("consumers", []) or []),
        ]
        for e in spec.get("eventing", []) or []
    ]
    add_table(doc, ["Name", "Type", "Publisher", "Consumers"], rows)
    for e in spec.get("eventing", []) or []:
        doc.add_paragraph(str(e.get("name", "")) + " payload schema:")
        add_monospace(doc, e.get("payload_schema", ""))


def s_security_privacy(doc: DocxDocument, spec: dict[str, Any]) -> None:
    add_heading(doc, "10. Security and Privacy", 1)
    add_bullets(doc, list(spec.get("security_privacy", []) or []))


def s_performance(doc: DocxDocument, spec: dict[str, Any]) -> None:
    add_heading(doc, "11. Performance", 1)
    add_bullets(doc, list(spec.get("performance", []) or []))


def s_observability(doc: DocxDocument, spec: dict[str, Any]) -> None:
    add_heading(doc, "12. Observability", 1)
    add_bullets(doc, list(spec.get("observability", []) or []))


def s_feature_flags(doc: DocxDocument, spec: dict[str, Any]) -> None:
    add_heading(doc, "13. Feature Flags", 1)
    rows = [
        [f.get("flag", ""), ", ".join(f.get("phases", []) or [])]
        for f in spec.get("feature_flags", []) or []
    ]
    add_table(doc, ["Flag", "Phases"], rows)


def s_test_plan(doc: DocxDocument, spec: dict[str, Any]) -> None:
    add_heading(doc, "14. Test Plan", 1)
    tp = spec.get("test_plan") or {}
    add_heading(doc, "14.1 Unit", 2)
    add_bullets(doc, list(tp.get("unit", []) or []))
    add_heading(doc, "14.2 Integration", 2)
    add_bullets(doc, list(tp.get("integration", []) or []))
    add_heading(doc, "14.3 End-to-End", 2)
    add_bullets(doc, list(tp.get("e2e", []) or []))
    add_heading(doc, "14.4 Load", 2)
    add_bullets(doc, list(tp.get("load", []) or []))
    add_heading(doc, "14.5 Coverage Target", 2)
    add_paragraph(doc, tp.get("coverage_target", ""))


def s_backward_compat(doc: DocxDocument, spec: dict[str, Any]) -> None:
    add_heading(doc, "15. Backward Compatibility", 1)
    add_bullets(doc, list(spec.get("backward_compat", []) or []))


def s_open_tech_questions(doc: DocxDocument, spec: dict[str, Any]) -> None:
    add_heading(doc, "16. Open Technical Questions", 1)
    rows = [
        [tq.get("id", ""), tq.get("question", ""), tq.get("owner", "")]
        for tq in spec.get("open_tech_questions", []) or []
    ]
    add_table(doc, ["ID", "Question", "Owner"], rows)


def s_traceability(doc: DocxDocument, spec: dict[str, Any]) -> None:
    add_heading(doc, "17. Traceability", 1)
    rows = [
        [
            t.get("fr_id", ""),
            t.get("tsd_section", ""),
            ", ".join(t.get("test_cases", []) or []),
        ]
        for t in spec.get("traceability", []) or []
    ]
    add_table(doc, ["FR ID", "TSD Section", "Test Cases"], rows)


def s_approvals(doc: DocxDocument, spec: dict[str, Any]) -> None:
    add_heading(doc, "18. Approvals", 1)
    rows = [
        [a.get("name", ""), a.get("role", ""), "", ""]
        for a in spec.get("approvals", []) or []
    ]
    add_table(doc, ["Name", "Role", "Signature", "Date"], rows)


def build_document(spec: dict[str, Any]) -> DocxDocument:
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)

    write_title_block(doc, spec)
    s_summary(doc, spec)
    s_goals(doc, spec)
    s_linked_frs(doc, spec)
    s_high_level_design(doc, spec)
    s_affected_components(doc, spec)
    s_data_model(doc, spec)
    s_api_changes(doc, spec)
    s_sequence_diagrams(doc, spec)
    s_eventing(doc, spec)
    s_security_privacy(doc, spec)
    s_performance(doc, spec)
    s_observability(doc, spec)
    s_feature_flags(doc, spec)
    s_test_plan(doc, spec)
    s_backward_compat(doc, spec)
    s_open_tech_questions(doc, spec)
    s_traceability(doc, spec)
    s_approvals(doc, spec)
    return doc


def write_doc(spec: dict[str, Any], output_path: str) -> str:
    validate_spec(spec)
    doc = build_document(spec)
    out = Path(output_path).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out))
    return str(out)


def self_test_spec() -> dict[str, Any]:
    return {
        "feature_name": "Smoke Test Feature",
        "slug": "smoke-test",
        "document_id": "TSD-smoke-test-2025-01-01",
        "version": "0.1",
        "author": "Self Test",
        "status": "Draft",
        "linked_fsd": {
            "path": "docs/specs/FSD-smoke-test-2025-01-01.docx",
            "document_id": "FSD-smoke-test-2025-01-01",
        },
        "summary": "Smoke test of the TSD generator.",
        "goals": ["Generate a valid TSD doc"],
        "non_goals": ["Generate an FSD"],
        "linked_frs": [{"fr_id": "FR-001", "tsd_section": "4"}],
        "high_level_design": {
            "text": "Single service writes a docx file.",
            "mermaid": "flowchart TD\n  A[CLI] --> B[Builder]\n  B --> C[(docx)]",
        },
        "affected_components": [
            {
                "component": "scripts/generate-tsd.py",
                "path": "scripts/generate-tsd.py",
                "change_type": "new",
                "summary": "Generates TSDs.",
            }
        ],
        "data_model": {
            "ddl": "-- no schema changes",
            "migrations": [],
            "backfill": "n/a",
        },
        "api_changes": [],
        "sequence_diagrams": [
            {
                "title": "Generate flow",
                "mermaid": "sequenceDiagram\n  CLI->>Builder: build()\n  Builder-->>CLI: ok",
            }
        ],
        "eventing": [],
        "security_privacy": ["No PII handled."],
        "performance": ["Runs in under 5s."],
        "observability": ["Prints output path on success."],
        "feature_flags": [],
        "test_plan": {
            "unit": ["self-test smoke"],
            "integration": [],
            "e2e": [],
            "load": [],
            "coverage_target": "n/a",
        },
        "backward_compat": ["No prior version."],
        "open_tech_questions": [
            {"id": "TQ-001", "question": "Lock font?", "owner": "Dev"}
        ],
        "traceability": [
            {"fr_id": "FR-001", "tsd_section": "4", "test_cases": ["self-test"]}
        ],
        "approvals": [{"name": "Dev", "role": "Author"}],
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Generate a TSD .docx from JSON.")
    p.add_argument("--input", "-i", default=None)
    p.add_argument("--output", "-o", required=True)
    p.add_argument("--self-test", action="store_true")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.self_test:
        spec = self_test_spec()
    else:
        spec = load_spec(args.input)
    out = write_doc(spec, args.output)
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
