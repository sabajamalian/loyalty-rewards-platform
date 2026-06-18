#!/usr/bin/env python3
"""Apply a TSD-derived plan to Azure DevOps, or print a dry-run plan.

Reads a JSON plan and either:
  - validates it and prints a tree (default --dry-run), writing a normalized
    copy next to the linked TSD; or
  - applies it via the Azure DevOps REST API v7.1 (--apply).

Input JSON schema:
{
  "feature_name": str,
  "slug": str,
  "linked_tsd": {"path": str, "document_id": str},
  "team_velocity_points": int,
  "iteration_root_path": str,
  "area_path": str,
  "sprints": [{"name": str, "start_date": str, "finish_date": str}],
  "epics": [
    {
      "title": str,
      "description": str,
      "tags": [str],
      "features": [
        {
          "title": str,
          "description": str,
          "stories": [
            {
              "title": str,
              "description": str,
              "acceptance_criteria": str,
              "story_points": int,
              "sprint": str,
              "tasks": [
                {"title": str, "description": str, "estimate_hours": float}
              ]
            }
          ]
        }
      ]
    }
  ]
}
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
from pathlib import Path
from typing import Any, Iterable

import requests

API_VERSION = "7.1"


def warn(msg: str) -> None:
    print("WARN: " + msg, file=sys.stderr)


def err(msg: str) -> None:
    print("ERROR: " + msg, file=sys.stderr)


def load_plan(path: str) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def parse_iso_date(value: str) -> dt.date:
    return dt.date.fromisoformat(value)


def validate_plan(plan: dict[str, Any]) -> None:
    """Validate sprint dates, sprint references, and report points balance."""
    sprints = plan.get("sprints", []) or []
    if not sprints:
        err("plan must contain at least one sprint.")
        sys.exit(2)

    parsed: list[tuple[str, dt.date, dt.date]] = []
    for s in sprints:
        name = s.get("name", "")
        try:
            start = parse_iso_date(s.get("start_date", ""))
            finish = parse_iso_date(s.get("finish_date", ""))
        except ValueError:
            err(
                "sprint '" + str(name)
                + "' has invalid ISO yyyy-mm-dd dates."
            )
            sys.exit(2)
        if not (finish > start):
            err(
                "sprint '" + str(name)
                + "' finish_date must be after start_date."
            )
            sys.exit(2)
        parsed.append((name, start, finish))

    parsed_sorted = sorted(parsed, key=lambda x: x[1])
    for i in range(len(parsed_sorted) - 1):
        a_name, a_start, a_finish = parsed_sorted[i]
        b_name, b_start, b_finish = parsed_sorted[i + 1]
        if b_start <= a_finish:
            err(
                "sprints '" + a_name + "' and '" + b_name + "' overlap."
            )
            sys.exit(2)

    sprint_names = {s.get("name", "") for s in sprints}
    points_per_sprint: dict[str, int] = {n: 0 for n in sprint_names}

    for epic in plan.get("epics", []) or []:
        for feature in epic.get("features", []) or []:
            for story in feature.get("stories", []) or []:
                sname = story.get("sprint", "")
                if sname not in sprint_names:
                    err(
                        "story '" + str(story.get("title", ""))
                        + "' references unknown sprint '" + str(sname) + "'."
                    )
                    sys.exit(2)
                points_per_sprint[sname] += int(story.get("story_points", 0) or 0)

    velocity = plan.get("team_velocity_points")
    print("Story points per sprint:")
    for name, pts in points_per_sprint.items():
        line = "  " + name + ": " + str(pts)
        if isinstance(velocity, int) and velocity > 0:
            upper = velocity * 1.2
            lower = velocity * 0.5
            if pts > upper:
                line += " (WARN: exceeds 1.2x velocity " + str(velocity) + ")"
            elif pts < lower:
                line += " (WARN: below 0.5x velocity " + str(velocity) + ")"
        print(line)


def normalize_plan(plan: dict[str, Any]) -> dict[str, Any]:
    """Return a sorted, defaulted copy of the plan for the dry-run artifact."""
    out: dict[str, Any] = {
        "feature_name": plan.get("feature_name", ""),
        "slug": plan.get("slug", ""),
        "linked_tsd": plan.get("linked_tsd", {}) or {},
        "team_velocity_points": plan.get("team_velocity_points"),
        "iteration_root_path": plan.get("iteration_root_path", ""),
        "area_path": plan.get("area_path", ""),
        "sprints": [
            {
                "name": s.get("name", ""),
                "start_date": s.get("start_date", ""),
                "finish_date": s.get("finish_date", ""),
            }
            for s in plan.get("sprints", []) or []
        ],
        "epics": [],
    }
    for epic in plan.get("epics", []) or []:
        ne = {
            "title": epic.get("title", ""),
            "description": epic.get("description", ""),
            "tags": list(epic.get("tags", []) or []),
            "features": [],
        }
        for feature in epic.get("features", []) or []:
            nf = {
                "title": feature.get("title", ""),
                "description": feature.get("description", ""),
                "stories": [],
            }
            for story in feature.get("stories", []) or []:
                ns = {
                    "title": story.get("title", ""),
                    "description": story.get("description", ""),
                    "acceptance_criteria": story.get("acceptance_criteria", ""),
                    "story_points": int(story.get("story_points", 0) or 0),
                    "sprint": story.get("sprint", ""),
                    "tasks": [
                        {
                            "title": t.get("title", ""),
                            "description": t.get("description", ""),
                            "estimate_hours": float(t.get("estimate_hours", 0) or 0),
                        }
                        for t in story.get("tasks", []) or []
                    ],
                }
                nf["stories"].append(ns)
            ne["features"].append(nf)
        out["epics"].append(ne)
    return out


def print_tree(plan: dict[str, Any]) -> None:
    print(
        "Plan: "
        + plan.get("feature_name", "")
        + " (slug=" + plan.get("slug", "") + ")"
    )
    print("Iteration root: " + plan.get("iteration_root_path", ""))
    print("Area path: " + plan.get("area_path", ""))
    print("Sprints:")
    for s in plan.get("sprints", []) or []:
        print(
            "  - "
            + s.get("name", "")
            + " ["
            + s.get("start_date", "")
            + " to "
            + s.get("finish_date", "")
            + "]"
        )
    for epic in plan.get("epics", []) or []:
        print("Epic: " + epic.get("title", ""))
        for feature in epic.get("features", []) or []:
            print("  Feature: " + feature.get("title", ""))
            for story in feature.get("stories", []) or []:
                print(
                    "    Story: "
                    + story.get("title", "")
                    + " ("
                    + str(story.get("story_points", 0))
                    + " pts, sprint="
                    + story.get("sprint", "")
                    + ")"
                )
                for task in story.get("tasks", []) or []:
                    print(
                        "      Task: "
                        + task.get("title", "")
                        + " ("
                        + str(task.get("estimate_hours", 0))
                        + "h)"
                    )


def dryrun_artifact_path(plan: dict[str, Any], suffix: str) -> Path:
    """Compute the docs/specs path for the dry-run or result artifact."""
    today = dt.date.today().isoformat()
    linked = plan.get("linked_tsd", {}) or {}
    tsd_path = linked.get("path", "")
    if tsd_path:
        base_dir = Path(tsd_path).parent
    else:
        base_dir = Path("docs/specs")
    base_dir.mkdir(parents=True, exist_ok=True)
    return base_dir / ("azdo-" + suffix + "-" + today + ".json")


def write_normalized_plan(plan: dict[str, Any]) -> Path:
    out_path = dryrun_artifact_path(plan, "plan")
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(normalize_plan(plan), fh, indent=2, sort_keys=True)
    return out_path


# ---------------------------------------------------------------------------
# Apply mode helpers
# ---------------------------------------------------------------------------


class AzdoClient:
    """Minimal Azure DevOps REST v7.1 client using PAT basic auth."""

    def __init__(self, org_url: str, project: str, pat: str) -> None:
        self.org_url = org_url.rstrip("/")
        self.project = project
        self.session = requests.Session()
        self.session.auth = ("", pat)

    def _url(self, path: str) -> str:
        return self.org_url + "/" + self.project + path

    def _check(self, resp: requests.Response, ctx: str) -> dict[str, Any]:
        if resp.status_code >= 400:
            err(
                ctx
                + " failed: HTTP "
                + str(resp.status_code)
                + " "
                + resp.text
            )
            raise SystemExit(3)
        if not resp.text:
            return {}
        return resp.json()

    def get_iteration_node(self, full_path: str) -> dict[str, Any] | None:
        """Return the iteration classification node, or None if missing."""
        path = (
            "/_apis/wit/classificationnodes/iterations/"
            + full_path.replace("\\", "/")
            + "?api-version=" + API_VERSION
        )
        resp = self.session.get(self._url(path))
        if resp.status_code == 404:
            return None
        return self._check(resp, "get_iteration_node " + full_path)

    def upsert_iteration(
        self,
        root_path: str,
        name: str,
        start_date: str,
        finish_date: str,
    ) -> dict[str, Any]:
        """Create or update an iteration under root_path."""
        existing_full = root_path + "\\" + name
        existing = self.get_iteration_node(existing_full)
        body = {
            "name": name,
            "attributes": {
                "startDate": start_date + "T00:00:00Z",
                "finishDate": finish_date + "T00:00:00Z",
            },
        }
        if existing is None:
            url = (
                "/_apis/wit/classificationnodes/iterations/"
                + root_path.replace("\\", "/")
                + "?api-version=" + API_VERSION
            )
            resp = self.session.post(
                self._url(url),
                json=body,
                headers={"Content-Type": "application/json"},
            )
            return self._check(resp, "create iteration " + name)
        url = (
            "/_apis/wit/classificationnodes/iterations/"
            + existing_full.replace("\\", "/")
            + "?api-version=" + API_VERSION
        )
        resp = self.session.patch(
            self._url(url),
            json=body,
            headers={"Content-Type": "application/json"},
        )
        return self._check(resp, "update iteration " + name)

    def assign_team_iteration(
        self, team: str, iteration_id: str
    ) -> dict[str, Any]:
        url = (
            "/" + team
            + "/_apis/work/teamsettings/iterations?api-version=" + API_VERSION
        )
        resp = self.session.post(
            self._url(url),
            json={"id": iteration_id},
            headers={"Content-Type": "application/json"},
        )
        return self._check(resp, "assign iteration " + iteration_id)

    def create_work_item(
        self, work_item_type: str, ops: list[dict[str, Any]]
    ) -> dict[str, Any]:
        url = (
            "/_apis/wit/workitems/$"
            + work_item_type
            + "?api-version=" + API_VERSION
        )
        resp = self.session.post(
            self._url(url),
            data=json.dumps(ops),
            headers={"Content-Type": "application/json-patch+json"},
        )
        return self._check(resp, "create " + work_item_type)

    def patch_work_item(
        self, work_item_id: int, ops: list[dict[str, Any]]
    ) -> dict[str, Any]:
        url = (
            "/_apis/wit/workitems/"
            + str(work_item_id)
            + "?api-version=" + API_VERSION
        )
        resp = self.session.patch(
            self._url(url),
            data=json.dumps(ops),
            headers={"Content-Type": "application/json-patch+json"},
        )
        return self._check(resp, "patch work item " + str(work_item_id))


def field_op(field: str, value: Any) -> dict[str, Any]:
    return {"op": "add", "path": "/fields/" + field, "value": value}


def parent_link_op(parent_url: str) -> dict[str, Any]:
    return {
        "op": "add",
        "path": "/relations/-",
        "value": {
            "rel": "System.LinkTypes.Hierarchy-Reverse",
            "url": parent_url,
        },
    }


def load_results(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    with open(path, "r", encoding="utf-8") as fh:
        try:
            return json.load(fh)
        except json.JSONDecodeError:
            return []


def append_result(path: Path, record: dict[str, Any]) -> None:
    existing = load_results(path)
    existing.append(record)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(existing, fh, indent=2)


def find_result(
    results: Iterable[dict[str, Any]],
    work_type: str,
    title: str,
    parent_id: int | None,
) -> dict[str, Any] | None:
    for r in results:
        if (
            r.get("type") == work_type
            and r.get("title") == title
            and r.get("parent_id") == parent_id
        ):
            return r
    return None


def apply_plan(
    plan: dict[str, Any],
    org_url: str,
    project: str,
    pat: str,
    team: str | None,
) -> None:
    """Create iterations and work items in Azure DevOps."""
    client = AzdoClient(org_url, project, pat)
    result_path = dryrun_artifact_path(plan, "result")
    results = load_results(result_path)

    iteration_root = plan.get("iteration_root_path", "")
    area_path = plan.get("area_path", "")
    iteration_ids: dict[str, str] = {}

    for sprint in plan.get("sprints", []) or []:
        node = client.upsert_iteration(
            iteration_root,
            sprint.get("name", ""),
            sprint.get("start_date", ""),
            sprint.get("finish_date", ""),
        )
        iteration_ids[sprint.get("name", "")] = str(node.get("identifier", ""))
        if team:
            try:
                client.assign_team_iteration(team, str(node.get("identifier", "")))
            except SystemExit:
                warn("could not assign iteration to team; continuing.")

    def create(
        work_type: str,
        title: str,
        ops: list[dict[str, Any]],
        parent_id: int | None,
    ) -> dict[str, Any]:
        existing = find_result(results, work_type, title, parent_id)
        if existing is not None:
            print(
                "Skip (already created): "
                + work_type
                + " '"
                + title
                + "' id="
                + str(existing.get("id"))
            )
            return existing
        wi = client.create_work_item(work_type, ops)
        wi_id = int(wi.get("id"))
        wi_url = wi.get("url", "")
        if parent_id is not None and wi_url:
            parent_url = client.org_url + "/_apis/wit/workItems/" + str(parent_id)
            client.patch_work_item(wi_id, [parent_link_op(parent_url)])
        record = {
            "type": work_type,
            "id": wi_id,
            "title": title,
            "parent_id": parent_id,
        }
        results.append(record)
        append_result(result_path, record)
        print("Created " + work_type + " id=" + str(wi_id) + " '" + title + "'")
        return record

    for epic in plan.get("epics", []) or []:
        epic_ops = [
            field_op("System.Title", epic.get("title", "")),
            field_op("System.Description", epic.get("description", "")),
            field_op("System.AreaPath", area_path),
            field_op("System.Tags", "; ".join(epic.get("tags", []) or [])),
        ]
        epic_rec = create("Epic", epic.get("title", ""), epic_ops, None)
        for feature in epic.get("features", []) or []:
            feat_ops = [
                field_op("System.Title", feature.get("title", "")),
                field_op("System.Description", feature.get("description", "")),
                field_op("System.AreaPath", area_path),
            ]
            feat_rec = create(
                "Feature", feature.get("title", ""), feat_ops, int(epic_rec["id"])
            )
            for story in feature.get("stories", []) or []:
                sprint_path = (
                    iteration_root + "\\" + story.get("sprint", "")
                )
                story_ops = [
                    field_op("System.Title", story.get("title", "")),
                    field_op("System.Description", story.get("description", "")),
                    field_op(
                        "Microsoft.VSTS.Common.AcceptanceCriteria",
                        story.get("acceptance_criteria", ""),
                    ),
                    field_op(
                        "Microsoft.VSTS.Scheduling.StoryPoints",
                        int(story.get("story_points", 0) or 0),
                    ),
                    field_op("System.IterationPath", sprint_path),
                    field_op("System.AreaPath", area_path),
                ]
                story_rec = create(
                    "User Story",
                    story.get("title", ""),
                    story_ops,
                    int(feat_rec["id"]),
                )
                for task in story.get("tasks", []) or []:
                    task_ops = [
                        field_op("System.Title", task.get("title", "")),
                        field_op(
                            "System.Description", task.get("description", "")
                        ),
                        field_op(
                            "Microsoft.VSTS.Scheduling.OriginalEstimate",
                            float(task.get("estimate_hours", 0) or 0),
                        ),
                        field_op("System.IterationPath", sprint_path),
                        field_op("System.AreaPath", area_path),
                    ]
                    create(
                        "Task",
                        task.get("title", ""),
                        task_ops,
                        int(story_rec["id"]),
                    )

    print("Apply complete. Result file: " + str(result_path))


# ---------------------------------------------------------------------------
# Self-test plan
# ---------------------------------------------------------------------------


def self_test_plan() -> dict[str, Any]:
    return {
        "feature_name": "Smoke Test",
        "slug": "smoke",
        "linked_tsd": {
            "path": "docs/specs/TSD-smoke-2025-01-01.docx",
            "document_id": "TSD-smoke-2025-01-01",
        },
        "team_velocity_points": 20,
        "iteration_root_path": "Project\\Smoke",
        "area_path": "Project\\Smoke",
        "sprints": [
            {
                "name": "Sprint 1",
                "start_date": "2025-01-06",
                "finish_date": "2025-01-19",
            },
            {
                "name": "Sprint 2",
                "start_date": "2025-01-20",
                "finish_date": "2025-02-02",
            },
        ],
        "epics": [
            {
                "title": "Smoke epic",
                "description": "Self test epic.",
                "tags": ["self-test"],
                "features": [
                    {
                        "title": "Smoke feature",
                        "description": "Self test feature.",
                        "stories": [
                            {
                                "title": "Smoke story",
                                "description": "Self test story.",
                                "acceptance_criteria": "Validation passes.",
                                "story_points": 3,
                                "sprint": "Sprint 1",
                                "tasks": [
                                    {
                                        "title": "Run validation",
                                        "description": "Self test task.",
                                        "estimate_hours": 1.0,
                                    }
                                ],
                            }
                        ],
                    }
                ],
            }
        ],
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Apply or dry-run a TSD-derived plan against Azure DevOps."
    )
    p.add_argument("--plan", help="Path to plan JSON.")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", default=True)
    mode.add_argument("--apply", action="store_true")
    p.add_argument("--org", default=None, help="https://dev.azure.com/<org>")
    p.add_argument("--project", default=None)
    p.add_argument("--team", default=None)
    p.add_argument(
        "--pat-env",
        default="AZDO_PAT",
        help="Name of env var holding the PAT.",
    )
    p.add_argument("--self-test", action="store_true")
    return p.parse_args(argv)


def prompt_if_missing(value: str | None, label: str) -> str:
    if value:
        return value
    return input(label + ": ").strip()


def resolve_pat(pat_env: str) -> str:
    pat = os.environ.get(pat_env, "")
    if not pat:
        err(
            "PAT environment variable '"
            + pat_env
            + "' is not set. Export it before running with --apply."
        )
        sys.exit(2)
    return pat


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    if args.self_test:
        plan = self_test_plan()
        validate_plan(plan)
        print_tree(plan)
        out = write_normalized_plan(plan)
        print("Normalized plan written to: " + str(out))
        return 0

    if not args.plan:
        err("--plan is required unless --self-test is used.")
        return 2

    plan = load_plan(args.plan)
    validate_plan(plan)

    if args.apply:
        org = prompt_if_missing(args.org, "Azure DevOps org URL")
        project = prompt_if_missing(args.project, "Project name")
        pat = resolve_pat(args.pat_env)
        apply_plan(plan, org, project, pat, args.team)
        return 0

    print_tree(plan)
    out = write_normalized_plan(plan)
    print("Normalized plan written to: " + str(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
