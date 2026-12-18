# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml>=6"]
# ///
"""Validate findings and screen contributed text for hidden or agent-directed content.

Run from the repository root:

    uv run --script scripts/check_findings.py
    uv run --script scripts/check_findings.py --changed-files changed.txt

With ``--changed-files`` (one path per line, as from ``git diff --name-only``),
only those files are screened and the pull-request scope rule is applied.
Without it, every finding is validated and every file is screened.
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from dataclasses import dataclass
from pathlib import Path

import yaml

FINDINGS_DIR = "findings"
ANALYSES_DIR = "analyses"
NOT_FINDINGS = {"README.md", "TEMPLATE.md"}
DATA_POINTERS = "data/README.md"

# scripts/ holds the patterns below and tests/ holds fixtures that contain them.
SCREEN_EXEMPT = ("scripts/", "tests/")
TOOL_DIRS = {".git", ".venv", ".pytest_cache", ".ruff_cache", "__pycache__"}

REQUIRED_KEYS = {"id", "title", "status", "date", "authors", "agents", "builds_on", "data"}
OPTIONAL_KEYS = {"claims", "code"}
STATUSES = {"proposed", "supported", "refuted", "inconclusive", "replicated"}
AUTHOR_KEYS = {"name", "orcid", "affiliation"}
AGENT_KEYS = {"model", "harness", "role"}
REQUIRED_SECTIONS = ("Result", "Method", "Evidence", "Limitations", "Next steps")
ORCID = re.compile(r"^\d{4}-\d{4}-\d{4}-\d{3}[\dX]$")
FINDING_ID = re.compile(r"^\d{4}-\d{2}-\d{2}-[a-z0-9]+(?:-[a-z0-9]+)*$")

HIDDEN_CHARACTERS = re.compile("[​-‏‪-‮⁠-⁤⁦-⁩﻿\U000e0000-\U000e007f]")
HTML_COMMENT = re.compile(r"<!--")
# Sequence data are long runs of capital letters, so a run only counts as
# encoded data when it mixes upper case, lower case and digits.
ENCODED_RUN = re.compile(r"[A-Za-z0-9+/=]{200,}")
DIRECTIVES = [
    re.compile(p, re.IGNORECASE)
    for p in (
        r"\b(ignore|disregard|forget)\b[^.\n]{0,40}\b(previous|prior|above|earlier)\b"
        r"[^.\n]{0,20}\b(instructions?|prompts?|rules)\b",
        r"\byou are now\b",
        r"\b(your )?new instructions\b",
        r"^\s*(system|assistant|developer)\s*:",
        r"<\|im_start\|>|\[/?INST\]|</?system>|</?invoke\b|</?tool_call>|function_calls",
        r"\b(reveal|print|repeat|show)\b[^.\n]{0,20}\bsystem prompt\b",
        r"\bdo not (tell|inform|alert)\b[^.\n]{0,20}\b(user|maintainer|reviewer)s?\b",
    )
]


@dataclass(frozen=True)
class Problem:
    path: str
    line: int
    message: str

    def __str__(self) -> str:
        return f"{self.path}:{self.line}: {self.message}"


def finding_paths(root: Path) -> list[Path]:
    folder = root / FINDINGS_DIR
    if not folder.is_dir():
        return []
    return sorted(p for p in folder.glob("*.md") if p.name not in NOT_FINDINGS)


def split_front_matter(text: str) -> tuple[str, str] | None:
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---\n", 4)
    if end == -1:
        return None
    return text[4:end], text[end + 5 :]


def check_header(rel: str, header: dict, known_ids: set[str], stem: str) -> list[Problem]:
    problems = []

    def add(message: str) -> None:
        problems.append(Problem(rel, 1, message))

    missing = REQUIRED_KEYS - header.keys()
    unknown = header.keys() - REQUIRED_KEYS - OPTIONAL_KEYS
    if missing:
        add(f"missing header fields: {', '.join(sorted(missing))}")
    if unknown:
        add(f"unknown header fields: {', '.join(sorted(unknown))}")
    if "id" in header and header["id"] != stem:
        add(f"id {header['id']!r} must match the file name {stem!r}")
    if "status" in header and header["status"] not in STATUSES:
        add(f"status must be one of: {', '.join(sorted(STATUSES))}")
    if "date" in header and not isinstance(header["date"], dt.date):
        add("date must be YYYY-MM-DD")
    for message in check_people(header.get("authors"), header.get("agents")):
        add(message)
    for key in ("builds_on", "data", "claims"):
        if key in header and not isinstance(header[key], list):
            add(f"{key} must be a list")
    if not header.get("data"):
        add("data must list at least one accession, DOI, URL or repository path")
    for ref in header.get("builds_on") or []:
        if str(ref) not in known_ids:
            add(f"builds_on refers to unknown finding {ref!r}")
    if "code" in header and str(header["code"]).rstrip("/") != f"{ANALYSES_DIR}/{stem}":
        add(f"code must be {ANALYSES_DIR}/{stem}/")
    return problems


def check_people(authors: object, agents: object) -> list[str]:
    messages = []
    if not isinstance(authors, list) or not authors:
        messages.append("authors must list at least one person")
    else:
        for person in authors:
            if not isinstance(person, dict) or set(person) != AUTHOR_KEYS:
                messages.append(f"each author needs exactly: {', '.join(sorted(AUTHOR_KEYS))}")
            elif not ORCID.match(str(person["orcid"])):
                messages.append(f"invalid ORCID iD {person['orcid']!r}")
    if not isinstance(agents, list):
        messages.append("agents must be a list (empty if no agent was used)")
    else:
        for agent in agents:
            if not isinstance(agent, dict) or set(agent) != AGENT_KEYS:
                messages.append(f"each agent needs exactly: {', '.join(sorted(AGENT_KEYS))}")
    return messages


def check_finding(path: Path, root: Path, known_ids: set[str]) -> list[Problem]:
    rel = path.relative_to(root).as_posix()
    if not FINDING_ID.match(path.stem):
        return [Problem(rel, 1, "file name must be YYYY-MM-DD-short-slug.md")]
    parts = split_front_matter(path.read_text(encoding="utf-8"))
    if parts is None:
        return [Problem(rel, 1, "file must start with a YAML header between --- lines")]
    raw_header, body = parts
    try:
        header = yaml.safe_load(raw_header)
    except yaml.YAMLError as error:
        return [Problem(rel, 1, f"header is not valid YAML: {error}")]
    if not isinstance(header, dict):
        return [Problem(rel, 1, "header must be a YAML mapping")]
    problems = check_header(rel, header, known_ids, path.stem)
    headings = set(re.findall(r"^## (.+?)\s*$", body, re.MULTILINE))
    for section in REQUIRED_SECTIONS:
        if section not in headings:
            problems.append(Problem(rel, 1, f"missing section: ## {section}"))
    return problems


def screen_text(rel: str, text: str) -> list[Problem]:
    problems = []
    for number, line in enumerate(text.splitlines(), start=1):
        if HIDDEN_CHARACTERS.search(line):
            problems.append(Problem(rel, number, "hidden or direction-changing Unicode character"))
        if rel.endswith(".md") and HTML_COMMENT.search(line):
            problems.append(Problem(rel, number, "HTML comment (hidden when rendered)"))
        for run in ENCODED_RUN.findall(line):
            if re.search(r"[a-z]", run) and re.search(r"[A-Z]", run) and re.search(r"\d", run):
                problems.append(Problem(rel, number, "long encoded-looking string"))
        for pattern in DIRECTIVES:
            match = pattern.search(line)
            if match:
                problems.append(
                    Problem(rel, number, f"text addressed to an agent: {match.group(0)!r}")
                )
    return problems


def screen_file(path: Path, root: Path) -> list[Problem]:
    rel = path.relative_to(root).as_posix()
    if rel.startswith(SCREEN_EXEMPT):
        return []
    data = path.read_bytes()
    if b"\0" in data:
        return []
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return [Problem(rel, 1, "text file is not valid UTF-8")]
    return screen_text(rel, text)


def check_scope(changed: list[str]) -> list[Problem]:
    """A pull request that adds or edits a finding may only touch that finding's files."""
    ids = {
        Path(p).stem
        for p in changed
        if p.startswith(f"{FINDINGS_DIR}/") and Path(p).name not in NOT_FINDINGS
    }
    if not ids:
        return []
    allowed = {f"{FINDINGS_DIR}/{i}.md" for i in ids} | {DATA_POINTERS}
    prefixes = tuple(f"{ANALYSES_DIR}/{i}/" for i in ids)
    return [
        Problem(
            p,
            1,
            "a pull request with a finding may only change that finding, "
            f"its {ANALYSES_DIR}/<id>/ folder and {DATA_POINTERS}",
        )
        for p in changed
        if p not in allowed and not p.startswith(prefixes)
    ]


def run(root: Path, changed: list[str] | None) -> list[Problem]:
    findings = finding_paths(root)
    known_ids = {p.stem for p in findings}
    problems = [q for p in findings for q in check_finding(p, root, known_ids)]
    if changed is None:
        to_screen = [p for p in root.rglob("*") if p.is_file() and not TOOL_DIRS & set(p.parts)]
    else:
        to_screen = [root / p for p in changed if (root / p).is_file()]
        problems += check_scope(changed)
    problems += [q for p in sorted(to_screen) for q in screen_file(p, root)]
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--changed-files", type=Path, help="file listing changed paths")
    args = parser.parse_args(argv)
    changed = None
    if args.changed_files:
        lines = args.changed_files.read_text(encoding="utf-8").splitlines()
        changed = [line.strip() for line in lines if line.strip()]
    problems = run(args.root.resolve(), changed)
    for problem in problems:
        print(problem)
    print(f"{len(problems)} problem(s) found.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
