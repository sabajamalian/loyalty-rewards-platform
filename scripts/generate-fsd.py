#!/usr/bin/env python3
"""Generate a Functional Specification Document (FSD) as a .docx file.

Reads a JSON spec (from stdin or --input PATH) and writes a Word document
to the path given by --output.

Input JSON schema:
{
  "feature_name": str,
  "slug": str,
  "document_id": str,                 # FSD-<slug>-<yyyy-mm-dd>
  "version": str,
  "author": str,
  "status": str,                      # Draft|Review|Approved
  "source_meeting": str,              # path to transcript
  "executive_summary": str,
  "business_goals": [{"goal": str, "metric": str, "target": str}],
  "stakeholders": [{"name": str, "role": str, "responsibility": str}],
  "scope_in": [str],
  "scope_out": [str],
  "personas": [{"name": str, "description": str}],
  "user_stories": [
    {"id": str, "as_a": str, "i_want": str, "so_that": str, "priority": str}
  ],
  "functional_requirements": [
    {"id": str, "requirement": str, "related_us": str, "priority": str,
     "acceptance_criteria": str}
  ],
  "non_functional_requirements": [
    {"id": str, "category": str, "requirement": str, "measure": str}
  ],
  "business_rules": [str],
  "assumptions": [str],
  "dependencies": [str],
  "open_questions": [
    {"id": str, "question": str, "owner": str, "needed_by": str}
  ],
  "risks": [
    {"id": str, "risk": str, "impact": str, "likelihood": str,
     "mitigation": str}
  ],
  "traceability": [
    {"fr_id": str, "quote": str, "speaker": str, "timestamp": str}
  ],
  "approvals": [{"name": str, "role": str}]
}

Section order matches docs/conventions/fsd-template.md:
  1 Executive Summary
  2 Business Goals and Success Metrics
  3 Stakeholders and Roles
  4 Scope (4.1 In Scope, 4.2 Out of Scope)
  5 User Personas
  6 User Stories
  7 Functional Requirements
  8 Non-Functional Requirements
  9 Business Rules
  10 Assumptions
  11 Dependencies
  12 Open Questions
  13 Risks
  14 Traceability
  15 Approvals
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

from docx import Document
from docx.document import Document as DocxDocument
from docx.shared import Pt

ID_PATTERNS: dict[str, re.Pattern[str]] = {
    "user_stories": re.compile(r"^US-\d{3}$"),
    "functional_requirements": re.compile(r"^FR-\d{3}$"),
    "non_functional_requirements": re.compile(r"^NFR-\d{3}$"),
    "open_questions": re.compile(r"^OQ-\d{3}$"),
    "risks": re.compile(r"^R-\d{3}$"),
}


def warn(msg: str) -> None:
    print("WARN: " + msg, file=sys.stderr)


def err(msg: str) -> None:
    print("ERROR: " + msg, file=sys.stderr)


def load_spec(path: str | None) -> dict[str, Any]:
    """Load the JSON spec from a file path or stdin."""
    if path is None or path == "-":
        return json.load(sys.stdin)
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def validate_spec(spec: dict[str, Any]) -> None:
    """Validate id patterns (warn) and traceability coverage (fail)."""
    for key, pattern in ID_PATTERNS.items():
        for item in spec.get(key, []) or []:
            ident = item.get("id", "")
            if not pattern.match(ident):
                warn(
                    "id '" + str(ident) + "' in section '" + key
                    + "' does not match pattern " + pattern.pattern
                )

    fr_ids = [
        fr.get("id", "") for fr in spec.get("functional_requirements", []) or []
    ]
    trace = spec.get("traceability", []) or []
    trace_by_fr: dict[str, list[dict[str, Any]]] = {}
    for entry in trace:
        trace_by_fr.setdefault(entry.get("fr_id", ""), []).append(entry)

    missing: list[str] = []
    for fr_id in fr_ids:
        entries = trace_by_fr.get(fr_id, [])
        if not entries or not any((e.get("quote") or "").strip() for e in entries):
            missing.append(fr_id)

    if missing:
        err(
            "the following FR ids are missing a non-empty traceability quote: "
            + ", ".join(missing)
        )
        sys.exit(2)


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


def add_table(
    doc: DocxDocument, headers: list[str], rows: list[list[str]]
) -> None:
    """Add a grid-style table. If rows is empty, add a single 'None.' row."""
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
    title = "Functional Specification: " + spec.get("feature_name", "Untitled")
    doc.add_heading(title, level=0)
    meta_lines = [
        ("Document ID", spec.get("document_id", "")),
        ("Version", spec.get("version", "")),
        ("Author", spec.get("author", "")),
        ("Status", spec.get("status", "")),
        ("Source Meeting", spec.get("source_meeting", "")),
    ]
    table = doc.add_table(rows=len(meta_lines), cols=2)
    table.style = "Table Grid"
    for i, (k, v) in enumerate(meta_lines):
        cells = table.rows[i].cells
        cells[0].text = k
        cells[1].text = str(v)
        for run in cells[0].paragraphs[0].runs:
            run.bold = True
    doc.add_paragraph("")


def section_executive_summary(doc: DocxDocument, spec: dict[str, Any]) -> None:
    add_heading(doc, "1. Executive Summary", 1)
    add_paragraph(doc, spec.get("executive_summary", ""))


def section_business_goals(doc: DocxDocument, spec: dict[str, Any]) -> None:
    add_heading(doc, "2. Business Goals and Success Metrics", 1)
    rows = [
        [g.get("goal", ""), g.get("metric", ""), g.get("target", "")]
        for g in spec.get("business_goals", []) or []
    ]
    add_table(doc, ["Goal", "Metric", "Target"], rows)


def section_stakeholders(doc: DocxDocument, spec: dict[str, Any]) -> None:
    add_heading(doc, "3. Stakeholders and Roles", 1)
    rows = [
        [s.get("name", ""), s.get("role", ""), s.get("responsibility", "")]
        for s in spec.get("stakeholders", []) or []
    ]
    add_table(doc, ["Name", "Role", "Responsibility"], rows)


def section_scope(doc: DocxDocument, spec: dict[str, Any]) -> None:
    add_heading(doc, "4. Scope", 1)
    add_heading(doc, "4.1 In Scope", 2)
    add_bullets(doc, list(spec.get("scope_in", []) or []))
    add_heading(doc, "4.2 Out of Scope", 2)
    add_bullets(doc, list(spec.get("scope_out", []) or []))


def section_personas(doc: DocxDocument, spec: dict[str, Any]) -> None:
    add_heading(doc, "5. User Personas", 1)
    personas = spec.get("personas", []) or []
    if not personas:
        doc.add_paragraph("None.")
        return
    for p in personas:
        doc.add_paragraph(p.get("name", ""), style="List Bullet")
        doc.add_paragraph(p.get("description", ""))


def section_user_stories(doc: DocxDocument, spec: dict[str, Any]) -> None:
    add_heading(doc, "6. User Stories", 1)
    rows = [
        [
            us.get("id", ""),
            us.get("as_a", ""),
            us.get("i_want", ""),
            us.get("so_that", ""),
            us.get("priority", ""),
        ]
        for us in spec.get("user_stories", []) or []
    ]
    add_table(doc, ["ID", "As a", "I want", "So that", "Priority"], rows)


def section_functional_requirements(
    doc: DocxDocument, spec: dict[str, Any]
) -> None:
    add_heading(doc, "7. Functional Requirements", 1)
    rows = [
        [
            fr.get("id", ""),
            fr.get("requirement", ""),
            fr.get("related_us", ""),
            fr.get("priority", ""),
            fr.get("acceptance_criteria", ""),
        ]
        for fr in spec.get("functional_requirements", []) or []
    ]
    add_table(
        doc,
        ["ID", "Requirement", "Related US", "Priority", "Acceptance Criteria"],
        rows,
    )


def section_non_functional_requirements(
    doc: DocxDocument, spec: dict[str, Any]
) -> None:
    add_heading(doc, "8. Non-Functional Requirements", 1)
    rows = [
        [
            nfr.get("id", ""),
            nfr.get("category", ""),
            nfr.get("requirement", ""),
            nfr.get("measure", ""),
        ]
        for nfr in spec.get("non_functional_requirements", []) or []
    ]
    add_table(doc, ["ID", "Category", "Requirement", "Measure"], rows)


def section_business_rules(doc: DocxDocument, spec: dict[str, Any]) -> None:
    add_heading(doc, "9. Business Rules", 1)
    add_bullets(doc, list(spec.get("business_rules", []) or []))


def section_assumptions(doc: DocxDocument, spec: dict[str, Any]) -> None:
    add_heading(doc, "10. Assumptions", 1)
    add_bullets(doc, list(spec.get("assumptions", []) or []))


def section_dependencies(doc: DocxDocument, spec: dict[str, Any]) -> None:
    add_heading(doc, "11. Dependencies", 1)
    add_bullets(doc, list(spec.get("dependencies", []) or []))


def section_open_questions(doc: DocxDocument, spec: dict[str, Any]) -> None:
    add_heading(doc, "12. Open Questions", 1)
    rows = [
        [
            oq.get("id", ""),
            oq.get("question", ""),
            oq.get("owner", ""),
            oq.get("needed_by", ""),
        ]
        for oq in spec.get("open_questions", []) or []
    ]
    add_table(doc, ["ID", "Question", "Owner", "Needed By"], rows)


def section_risks(doc: DocxDocument, spec: dict[str, Any]) -> None:
    add_heading(doc, "13. Risks", 1)
    rows = [
        [
            r.get("id", ""),
            r.get("risk", ""),
            r.get("impact", ""),
            r.get("likelihood", ""),
            r.get("mitigation", ""),
        ]
        for r in spec.get("risks", []) or []
    ]
    add_table(doc, ["ID", "Risk", "Impact", "Likelihood", "Mitigation"], rows)


def section_traceability(doc: DocxDocument, spec: dict[str, Any]) -> None:
    add_heading(doc, "14. Traceability", 1)
    rows = [
        [
            t.get("fr_id", ""),
            t.get("quote", ""),
            t.get("speaker", ""),
            t.get("timestamp", ""),
        ]
        for t in spec.get("traceability", []) or []
    ]
    add_table(doc, ["FR ID", "Quote", "Speaker", "Timestamp"], rows)


def section_approvals(doc: DocxDocument, spec: dict[str, Any]) -> None:
    add_heading(doc, "15. Approvals", 1)
    rows = [
        [a.get("name", ""), a.get("role", ""), "", ""]
        for a in spec.get("approvals", []) or []
    ]
    add_table(doc, ["Name", "Role", "Signature", "Date"], rows)


def build_document(spec: dict[str, Any]) -> DocxDocument:
    """Build the FSD docx in-memory and return the Document."""
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)

    write_title_block(doc, spec)
    section_executive_summary(doc, spec)
    section_business_goals(doc, spec)
    section_stakeholders(doc, spec)
    section_scope(doc, spec)
    section_personas(doc, spec)
    section_user_stories(doc, spec)
    section_functional_requirements(doc, spec)
    section_non_functional_requirements(doc, spec)
    section_business_rules(doc, spec)
    section_assumptions(doc, spec)
    section_dependencies(doc, spec)
    section_open_questions(doc, spec)
    section_risks(doc, spec)
    section_traceability(doc, spec)
    section_approvals(doc, spec)
    return doc


def write_doc(spec: dict[str, Any], output_path: str) -> str:
    """Validate the spec, build the doc, and write it to output_path."""
    validate_spec(spec)
    doc = build_document(spec)
    out = Path(output_path).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out))
    return str(out)


def self_test_spec() -> dict[str, Any]:
    """Return a minimal but valid in-memory spec for smoke testing."""
    return {
        "feature_name": "Smoke Test Feature",
        "slug": "smoke-test",
        "document_id": "FSD-smoke-test-2025-01-01",
        "version": "0.1",
        "author": "Self Test",
        "status": "Draft",
        "source_meeting": "docs/meetings/none.md",
        "executive_summary": "Smoke test of the FSD generator.",
        "business_goals": [
            {"goal": "Generate doc", "metric": "Files written", "target": "1"}
        ],
        "stakeholders": [
            {"name": "Tester", "role": "QA", "responsibility": "Run smoke test"}
        ],
        "scope_in": ["Generate FSD"],
        "scope_out": ["Generate TSD"],
        "personas": [{"name": "Dev", "description": "Maintains the script."}],
        "user_stories": [
            {
                "id": "US-001",
                "as_a": "Dev",
                "i_want": "a smoke test",
                "so_that": "I trust the script",
                "priority": "High",
            }
        ],
        "functional_requirements": [
            {
                "id": "FR-001",
                "requirement": "Script writes a docx",
                "related_us": "US-001",
                "priority": "High",
                "acceptance_criteria": "File exists on disk after run.",
            }
        ],
        "non_functional_requirements": [
            {
                "id": "NFR-001",
                "category": "Performance",
                "requirement": "Runs in under 5s",
                "measure": "Wall clock",
            }
        ],
        "business_rules": ["No emojis in output."],
        "assumptions": ["python-docx is installed."],
        "dependencies": ["python-docx"],
        "open_questions": [
            {
                "id": "OQ-001",
                "question": "What font?",
                "owner": "Dev",
                "needed_by": "n/a",
            }
        ],
        "risks": [
            {
                "id": "R-001",
                "risk": "Template drift",
                "impact": "Low",
                "likelihood": "Low",
                "mitigation": "Keep template versioned.",
            }
        ],
        "traceability": [
            {
                "fr_id": "FR-001",
                "quote": "We need a smoke test.",
                "speaker": "Dev",
                "timestamp": "00:00:01",
            }
        ],
        "approvals": [{"name": "Dev", "role": "Author"}],
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Generate an FSD .docx from JSON.")
    p.add_argument(
        "--input",
        "-i",
        default=None,
        help="Path to JSON spec, or '-' for stdin. Defaults to stdin.",
    )
    p.add_argument(
        "--output", "-o", required=True, help="Path to write the .docx file."
    )
    p.add_argument(
        "--self-test",
        action="store_true",
        help="Build a minimal in-memory spec and write it.",
    )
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
