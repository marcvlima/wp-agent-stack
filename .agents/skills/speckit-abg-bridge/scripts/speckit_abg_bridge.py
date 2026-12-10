#!/usr/bin/env python3
"""speckit-abg-bridge — convert a Spec Kit feature directory into an ABG tree DRAFT.

Reads specs/NNN-name/{spec.md,plan.md,tasks.md,...} and emits:

  1. draft-tree.json  — {"op":"apply","tree":{"root": ...}} payload, NEVER sent
     by this script. A human/agent reviews it, then submits via A2A
     (op:apply) only after the plan-decomposition TOP review gate.
  2. report.md        — gap list: tasks missing Premise/Gate/commands,
     judgment-vocabulary hits, unmapped tasks, spec_uris resolved.

This tool writes NOTHING to ABG. It is a mechanical extractor; all judgment
(altitude, readiness, parent choice) stays with the reviewing model per
hub ADRs 0085-0086 / OM sections 10.5-10.6.

Usage:
  speckit_abg_bridge.py [--feature-dir specs/001-foo] [--repo owner/repo]
                        [--parent owner/repo#N] [--group risegenai]
                        [--out-dir /tmp/abg-draft]
"""
import argparse
import json
import os
import re
import sys

ISSUE_HOME = "lakenbeach/risegen-agentic-backlog-gate"
JOURNEY = "Evolution Journey V1"

# Mirrors pkg/policy/readiness.go JudgmentVocabulary — keep in sync.
JUDGMENT_WORDS = [
    "as needed", "as appropriate", "appropriately", "properly",
    "as necessary", "if needed", "adjust accordingly", "improve the",
    "clean up the", "refactor cleanly",
]

TASK_RE = re.compile(r"^\s*-\s*\[(?P<mark>[ xX])\]\s*(?P<id>T\d+)\s*(?P<rest>.*)$")
US_RE = re.compile(r"^#{2,4}\s*User Story\s+(?P<num>\d+)\s*[-–—:]?\s*(?P<title>.*)$", re.M)
PHASE_RE = re.compile(r"^##\s*Phase\s+\d+.*$", re.M)
P_RE = re.compile(r"\[P\]")
US_LABEL_RE = re.compile(r"\[(US\d+)\]")
FILE_RE = re.compile(r"(?:src|tests|docs|scripts|pkg|cmd|internal|api|web|app|lib|migrations?|contracts?)/[\w\-./{}]+")
CMD_RE = re.compile(r"`[^`]*(?:test|pytest|go test|npm|uv run|make|quality-guard|cargo|pytest)[^`]*`")


def read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def detect_feature_dir(root):
    for cand in (".specify/feature.json",):
        p = os.path.join(root, cand)
        if os.path.exists(p):
            try:
                data = json.load(open(p))
                d = data.get("feature_directory") or data.get("path")
                if d:
                    return os.path.join(root, d)
            except Exception:
                pass
    specs = os.path.join(root, "specs")
    if os.path.isdir(specs):
        dirs = sorted(d for d in os.listdir(specs)
                      if os.path.isdir(os.path.join(specs, d)))
        if dirs:
            return os.path.join(specs, dirs[-1])
    return None


def parse_spec_stories(spec_text):
    """Return ordered [(num, title, priority, section_text)]."""
    stories = []
    matches = list(US_RE.finditer(spec_text))
    for i, m in enumerate(matches):
        start = m.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(spec_text)
        section = spec_text[start:end]
        title = m.group("title").strip()
        pm = re.search(r"\(Priority:\s*P(\d+)\)", title)
        priority = int(pm.group(1)) if pm else 99
        if pm:
            title = title[:pm.start()].strip(" -–—")
        stories.append((int(m.group("num")), title, priority, section))
    stories.sort(key=lambda s: (s[2], s[0]))
    return stories


def parse_tasks(tasks_text):
    """Return list of dicts: id, done, parallel, us, desc, phase_idx."""
    tasks = []
    phase_idx = 0
    for line in tasks_text.splitlines():
        pm = PHASE_RE.search(line)
        if line.startswith("## Phase"):
            phase_idx += 1
            continue
        m = TASK_RE.match(line)
        if not m:
            continue
        rest = m.group("rest").strip()
        parallel = bool(P_RE.search(rest))
        us = US_LABEL_RE.search(rest)
        us_label = us.group(1) if us else None
        desc = US_LABEL_RE.sub("", rest)
        desc = P_RE.sub("", desc).strip(" -–—")
        tasks.append({
            "id": m.group("id"),
            "done": m.group("mark").lower() == "x",
            "parallel": parallel,
            "us": us_label,
            "desc": desc,
            "phase": phase_idx,
        })
    return tasks


def spec_uris_for(feature_dir, repo):
    """Canonical GitHub URLs for committed spec artifacts."""
    if not repo:
        return []
    base = f"https://github.com/{repo}/blob/main/"
    uris = []
    for name in ("spec.md", "plan.md", "research.md", "data-model.md",
                 "quickstart.md", "tasks.md"):
        p = os.path.join(feature_dir, name)
        if os.path.exists(p):
            uris.append(base + os.path.relpath(p).replace(os.sep, "/"))
    contracts = os.path.join(feature_dir, "contracts")
    if os.path.isdir(contracts):
        for fn in sorted(os.listdir(contracts)):
            uris.append(base + os.path.relpath(
                os.path.join(contracts, fn)).replace(os.sep, "/"))
    return uris


def task_body(t, repo):
    files = sorted(set(FILE_RE.findall(t["desc"])))
    cmds = sorted(set(CMD_RE.findall(t["desc"])))
    judgment = [w for w in JUDGMENT_WORDS if w in t["desc"].lower()]
    lines = [
        "## type\ntask",
        f"## Parent\n<story-ref>",
        f"## implementation_repo\n{repo or '<repo>'}",
        "## Summary",
        t["desc"],
        "",
        "## Premise",
        "<TODO: exact falsifiable description of current code/repo state — "
        "executor must STOP on mismatch>",
        "",
        "## Gate",
        "<TODO: literal command + pass criterion, e.g. `uv run pytest "
        "tests/test_x.py -q` exits 0>",
        "",
        "## DoD",
        "- <TODO: observable done condition>",
    ]
    if files:
        lines += ["", "## Files", *[f"- `{f}`" for f in files]]
    if cmds:
        lines += ["", "## Commands seen in spec", *[f"- `{c}`" for c in cmds]]
    lines += ["", "## Parallel",
              ("parallel-safe per Spec Kit [P] marker — may run alongside "
               "other [P] tasks in the same phase once disjoint file scope "
               "is confirmed" if t["parallel"] else
               "serialized — Spec Kit phase ordering; confirm at draft time "
               "whether a real dependency exists (ADR 0086)"),
              "", "## Non-goals", "- <TODO>"]
    return "\n".join(lines), {"files": files, "cmds": cmds, "judgment": judgment}


def story_body(num, title, priority, section, uris, repo):
    # Acceptance scenarios: Given/When/Then bullets under the story section.
    scenarios = re.findall(r"\*\*Given\*\*[^\n]*(?:\n(?!\s*\*\*Given\*\*)[^\n]*)*",
                           section)
    acc = "\n".join(s.strip() for s in scenarios[:10]) or \
        "<TODO: acceptance scenarios from spec.md>"
    return "\n".join([
        "## type\nstory",
        "## Parent\n<feature-ref>",
        "## lucens_journey_ref\n" + JOURNEY,
        "## spec_kind\nspeckit",
        "## spec_uris",
        *[f"- {u}" for u in uris],
        "## repos",
        f"- {repo or '<repo>'}",
        "## Summary",
        f"User Story {num} (P{priority}): {title}. "
        "Agent-readable spec slice from the Spec Kit feature directory; "
        "see spec_uris for the authoritative spec.md section.",
        "## Acceptance",
        acc,
        "## Open questions / spikes",
        "",
        "## Tasks",
        "<filled by tasks.md mapping>",
    ])


def feature_body(title, desc, uris, parent):
    return "\n".join([
        "## type\nfeature",
        "## Parent\n" + (parent or "<epic-ref — set via relink after apply>"),
        "## lucens_journey_ref\n" + JOURNEY,
        "## Summary",
        f"Spec Kit feature '{title}' becomes backlog structure through the "
        "speckit-abg-bridge draft + plan-decomposition review gate (hub ADR "
        "0085). Spec artifacts are committed under specs/ and referenced by "
        "spec_uris; ABG remains the only source of truth for structure, "
        "status and evidence. " + (desc or ""),
        "## Acceptance",
        "- Draft tree passes op:validate and every task passes exec_readiness "
        "before apply.",
        "- Applied only via op:apply after TOP review; relinked under the "
        "chosen epic.",
        "- spec_uris point at canonical github.com URLs, never relative paths.",
        "## Stories",
        "<one per spec.md user story>",
        "## Out of scope",
        "- Spec Kit implement/converge as backlog executor (ADR 0067).",
        "## Risks",
        "- tasks.md/ABG drift: mitigated by spec_uris + versioned specs.",
        "## References",
        *[f"- {u}" for u in uris],
        "- https://github.com/lakenbeach/risegen-hub/blob/main/docs/decisions/"
        "0085-speckit-spec-authoring-front-end-abg-pipeline.md",
    ])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--feature-dir")
    ap.add_argument("--repo", help="owner/repo of the implementation repo")
    ap.add_argument("--parent", help="owner/repo#N epic/opportunity ref")
    ap.add_argument("--group", default="risegenai")
    ap.add_argument("--root", default=".")
    ap.add_argument("--out-dir", default=None)
    args = ap.parse_args()

    fdir = args.feature_dir or detect_feature_dir(args.root)
    if not fdir or not os.path.isdir(fdir):
        print("error: no feature dir (pass --feature-dir or run /speckit-specify)",
              file=sys.stderr)
        return 2
    fdir = os.path.abspath(fdir)

    spec_text = read(os.path.join(fdir, "spec.md"))
    plan_text = read(os.path.join(fdir, "plan.md"))
    tasks_text = read(os.path.join(fdir, "tasks.md"))

    m = re.search(r"^#\s*Feature Specification:\s*(.+)$", spec_text, re.M)
    title = m.group(1).strip() if m else os.path.basename(fdir)

    stories = parse_spec_stories(spec_text)
    tasks = parse_tasks(tasks_text)
    uris = spec_uris_for(fdir, args.repo)

    # Group open tasks by US label; unlabelled tasks attach to a synthetic
    # "cross-cutting" story only if stories exist, else to the feature.
    by_us = {}
    unlabeled = []
    for t in tasks:
        if t["done"]:
            continue
        if t["us"]:
            by_us.setdefault(t["us"], []).append(t)
        else:
            unlabeled.append(t)

    story_nodes = []
    report = ["# speckit-abg-bridge report", "",
              f"feature_dir: {fdir}", f"repo: {args.repo or '<unset>'}",
              f"stories_in_spec: {len(stories)}",
              f"open_tasks_in_tasks_md: {sum(len(v) for v in by_us.values()) + len(unlabeled)}",
              ""]
    gaps = []

    for num, stitle, prio, section in stories:
        us_key = f"US{num}"
        stasks = by_us.get(us_key, [])
        tbody = story_body(num, stitle, prio, section, uris, args.repo)
        children = []
        for t in stasks:
            b, tm = task_body(t, args.repo)
            children.append({
                "type": "task", "title": f"{t['id']}: {t['desc'][:90]}",
                "repo": args.repo or ISSUE_HOME, "summary": b,
            })
            if not tm["cmds"]:
                gaps.append(f"{t['id']}: no gate command found in description")
            if tm["judgment"]:
                gaps.append(f"{t['id']}: judgment vocabulary {tm['judgment']}")
            if "<TODO" in b:
                gaps.append(f"{t['id']}: Premise/Gate/DoD placeholders need "
                            "drafting-model fill before TOP review")
        story_nodes.append({
            "type": "story",
            "title": f"US{num} (P{prio}): {stitle}",
            "repo": ISSUE_HOME,
            "summary": tbody,
            "spec_kind": "speckit",
            "spec_uris": uris,
            "children": children,
        })
        report.append(f"- story US{num} '{stitle}': {len(stasks)} tasks")

    if unlabeled:
        report.append(f"- WARNING: {len(unlabeled)} tasks without [USn] label "
                      "(setup/foundational/polish) — attach to a Feature-level "
                      "story or leave for manual placement")
        for t in unlabeled:
            gaps.append(f"{t['id']}: no [USn] label — phase-only task")

    if not stories:
        gaps.append("no user stories parsed from spec.md — tree will be "
                    "feature-only; decompose manually")

    root = {
        "type": "feature",
        "title": title,
        "repo": ISSUE_HOME,
        "summary": feature_body(title, "", uris, args.parent),
        "children": story_nodes,
    }
    draft = {"op": "apply", "group": args.group,
             "tree": {"root": root}}

    out = args.out_dir or fdir
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "draft-tree.json"), "w") as f:
        json.dump(draft, f, indent=1)
    gap_lines = [f"- {g}" for g in gaps] or ["- none"]
    with open(os.path.join(out, "report.md"), "w") as f:
        f.write("\n".join(report + ["", "## Gaps to close before TOP review",
                                    *gap_lines]) + "\n")

    print(f"wrote {out}/draft-tree.json and report.md")
    print(f"stories={len(story_nodes)} tasks="
          f"{sum(len(s['children']) for s in story_nodes)} gaps={len(gaps)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
