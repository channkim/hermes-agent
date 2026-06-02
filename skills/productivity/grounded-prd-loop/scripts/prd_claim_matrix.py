#!/usr/bin/env python3
"""Generate a PRD claim-to-evidence matrix scaffold from Markdown.

This helper is intentionally conservative: it does not decide whether a claim is
true. It extracts likely requirement statements, assigns stable IDs, and emits a
review scaffold that an agent or human can fill with read-only evidence from
repo, tests, Confluence, web, and local runtime state.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable, TextIO

ENGLISH_CLAIM_RE = re.compile(
    r"\b(must|shall|should|will|can|cannot|can't|supports?|provides?|requires?|allows?|enables?)\b",
    re.IGNORECASE,
)

KOREAN_CLAIM_MARKERS = (
    "사용자는",
    "제공",
    "지원",
    "필수",
    "가능",
    "불가",
    "해야",
    "한다",
    "된다",
)

STATUS_VALUES = (
    "Unverified",
    "Supported",
    "Partially Supported",
    "Unsupported",
    "Drifted",
    "Ambiguous",
    "Future",
    "Conflict",
)

GAP_TYPES = (
    "None",
    "No implementation",
    "No tests",
    "Scope mismatch",
    "Terminology mismatch",
    "Permission mismatch",
    "Data model mismatch",
    "Ops mismatch",
    "UX mismatch",
    "Performance unverified",
    "Security/privacy unverified",
    "Outdated documentation",
    "Future/current mixed",
)


@dataclass(frozen=True)
class Claim:
    id: str
    section: str
    claim: str
    source_line: int
    type: str = "Unclassified"
    priority: str = "Unassigned"
    repo_evidence: str = ""
    test_evidence: str = ""
    confluence_evidence: str = ""
    web_evidence: str = ""
    local_evidence: str = ""
    evidence_freshness: str = ""
    confidence: str = "Unverified"
    status: str = "Unverified"
    gap_type: str = ""
    risk: str = ""
    decision: str = ""
    recommended_revision: str = ""
    open_questions: str = ""
    owner: str = ""
    review_status: str = "Unreviewed"
    last_verified: str = ""


def _strip_markdown(line: str) -> str:
    line = line.strip()
    line = re.sub(r"^[-*+]\s+", "", line)
    line = re.sub(r"^\d+[.)]\s+", "", line)
    line = re.sub(r"^>\s*", "", line)
    line = re.sub(r"^#+\s*", "", line)
    return line.strip()


def _looks_like_claim(text: str) -> bool:
    if not text or len(text) < 12:
        return False
    lowered = text.lower()
    if lowered.startswith(("example:", "예:", "note:", "참고:")):
        return False
    return bool(ENGLISH_CLAIM_RE.search(text) or any(marker in text for marker in KOREAN_CLAIM_MARKERS))


def _classify_claim(text: str, section: str) -> str:
    lowered = f"{section} {text}".lower()
    checks = [
        ("Metric", ("metric", "kpi", "success", "measure", "지표", "성공")),
        ("Security/privacy requirement", ("auth", "permission", "role", "privacy", "retention", "security", "권한", "인증", "보안", "개인정보")),
        ("Operational requirement", ("rollout", "feature flag", "deploy", "monitor", "alert", "rollback", "env", "운영", "배포", "모니터링")),
        ("Data requirement", ("schema", "database", "migration", "field", "event", "데이터", "스키마")),
        ("API requirement", ("api", "endpoint", "request", "response", "error code")),
        ("UX requirement", ("ux", "screen", "page", "component", "message", "화면", "사용자 경험")),
        ("Non-functional requirement", ("latency", "p95", "performance", "availability", "scalability", "성능", "가용성")),
        ("Future scope", ("future", "roadmap", "later", "향후", "추후")),
        ("Non-goal", ("non-goal", "out of scope", "제외", "범위 밖")),
    ]
    for label, needles in checks:
        if any(needle in lowered for needle in needles):
            return label
    return "Functional requirement"


def extract_claims(markdown: str, prefix: str = "REQ") -> list[Claim]:
    """Extract likely requirement claims from Markdown text."""
    claims: list[Claim] = []
    section = "Overview"
    in_code = False

    for line_no, raw_line in enumerate(markdown.splitlines(), start=1):
        stripped = raw_line.strip()
        if stripped.startswith(("```", "~~~")):
            in_code = not in_code
            continue
        if in_code:
            continue
        heading = re.match(r"^(#{1,6})\s+(.+?)\s*$", raw_line)
        if heading:
            section = _strip_markdown(heading.group(2)) or section
            continue
        text = _strip_markdown(raw_line)
        if _looks_like_claim(text):
            claim_id = f"{prefix}-{len(claims) + 1:03d}"
            claims.append(
                Claim(
                    id=claim_id,
                    section=section,
                    claim=text,
                    source_line=line_no,
                    type=_classify_claim(text, section),
                )
            )
    return claims


def write_csv(claims: Iterable[Claim], out: TextIO) -> None:
    claims = list(claims)
    writer = csv.DictWriter(out, fieldnames=list(asdict(claims[0]).keys()) if claims else list(Claim("", "", "", 0).__dict__.keys()))
    writer.writeheader()
    for claim in claims:
        writer.writerow(asdict(claim))


def write_json(claims: Iterable[Claim], out: TextIO) -> None:
    json.dump([asdict(c) for c in claims], out, ensure_ascii=False, indent=2)
    out.write("\n")


def write_markdown(claims: Iterable[Claim], out: TextIO) -> None:
    claims = list(claims)
    out.write("# PRD Claim-to-Evidence Matrix\n\n")
    out.write("Use this scaffold to verify each PRD claim against read-only evidence. Do not mark a claim as supported without concrete source links or file/test references.\n\n")
    out.write("## Status values\n\n")
    out.write("- " + "\n- ".join(STATUS_VALUES) + "\n\n")
    out.write("## Gap types\n\n")
    out.write("- " + "\n- ".join(GAP_TYPES) + "\n\n")
    if not claims:
        out.write("No likely claims were extracted. Add claims manually or rerun with a more explicit PRD.\n")
        return
    for claim in claims:
        out.write(f"## {claim.id}: {claim.claim}\n\n")
        out.write(f"- Section: {claim.section}\n")
        out.write(f"- Source line: {claim.source_line}\n")
        out.write(f"- Type: {claim.type}\n")
        out.write(f"- Priority: {claim.priority}\n")
        out.write("- Evidence:\n")
        out.write("  - Repo: \n")
        out.write("  - Test: \n")
        out.write("  - Confluence: \n")
        out.write("  - Web: \n")
        out.write("  - Local/Hermes state: \n")
        out.write("- Evidence freshness: \n")
        out.write("- Confidence: Unverified\n")
        out.write("- Status: Unverified\n")
        out.write("- Gap type: \n")
        out.write("- Risk: \n")
        out.write("- Decision: \n")
        out.write("- Recommended revision: \n")
        out.write("- Open questions: \n")
        out.write("- Owner: \n")
        out.write("- Review status: Unreviewed\n")
        out.write("- Last verified: \n\n")


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate a PRD claim-to-evidence matrix scaffold from Markdown.")
    parser.add_argument("prd", type=Path, help="Path to a Markdown PRD")
    parser.add_argument("--format", choices=("markdown", "csv", "json"), default="markdown")
    parser.add_argument("--prefix", default="REQ", help="Requirement ID prefix, e.g. REQ or PRD")
    parser.add_argument("--output", "-o", type=Path, help="Output path; defaults to stdout")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        markdown = args.prd.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"error: failed to read {args.prd}: {exc}", file=sys.stderr)
        return 2

    claims = extract_claims(markdown, prefix=args.prefix)
    writer = {"markdown": write_markdown, "csv": write_csv, "json": write_json}[args.format]

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("w", encoding="utf-8", newline="" if args.format == "csv" else None) as fh:
            writer(claims, fh)
    else:
        writer(claims, sys.stdout)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
