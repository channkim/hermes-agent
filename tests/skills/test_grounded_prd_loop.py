"""Tests for the grounded-prd-loop claim matrix helper."""

from __future__ import annotations

import csv
import importlib.util
import json
import sys
from io import StringIO
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "skills" / "productivity" / "grounded-prd-loop" / "scripts" / "prd_claim_matrix.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("prd_claim_matrix", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_extract_claims_skips_code_blocks_and_assigns_stable_ids():
    mod = _load_module()
    markdown = """# Notification PRD

## Goals

- Users must be able to configure project email notifications.
- This paragraph is context only.

```text
The parser must not extract this code-block sentence.
```

~~~text
The parser should not extract this tilde-fenced sentence.
~~~

## Security

Admins should be required to approve workspace-level changes.
"""

    claims = mod.extract_claims(markdown)

    assert [claim.id for claim in claims] == ["REQ-001", "REQ-002"]
    assert claims[0].section == "Goals"
    assert claims[0].type == "Functional requirement"
    assert claims[1].section == "Security"
    assert claims[1].type == "Security/privacy requirement"
    assert all("code-block" not in claim.claim for claim in claims)
    assert all("tilde-fenced" not in claim.claim for claim in claims)


def test_extract_claims_avoids_english_substring_false_positives():
    mod = _load_module()
    markdown = """# PRD

Cancellation history is shown in the audit log.
The unsupported legacy export path is documented for context.
Users can export active reports.
"""

    claims = mod.extract_claims(markdown)

    assert [claim.claim for claim in claims] == ["Users can export active reports."]


def test_extract_claims_supports_korean_requirement_language():
    mod = _load_module()
    markdown = """# 알림 PRD

## 요구사항

- 사용자는 프로젝트별 이메일 알림 설정을 변경할 수 있어야 한다.
- 향후 webhook 채널을 지원한다.
"""

    claims = mod.extract_claims(markdown, prefix="PRD")

    assert [claim.id for claim in claims] == ["PRD-001", "PRD-002"]
    assert claims[0].type == "Functional requirement"
    assert claims[1].type == "Future scope"


def test_write_json_and_csv_include_evidence_fields():
    mod = _load_module()
    claims = mod.extract_claims("# PRD\n\nUsers must be able to export reports.")

    json_out = StringIO()
    mod.write_json(claims, json_out)
    parsed = json.loads(json_out.getvalue())
    assert parsed[0]["repo_evidence"] == ""
    assert parsed[0]["evidence_freshness"] == ""
    assert parsed[0]["review_status"] == "Unreviewed"
    assert parsed[0]["status"] == "Unverified"

    csv_out = StringIO()
    mod.write_csv(claims, csv_out)
    row = next(csv.DictReader(StringIO(csv_out.getvalue())))
    assert row["id"] == "REQ-001"
    assert "confluence_evidence" in row
    assert "decision" in row
    assert "last_verified" in row


def test_markdown_output_contains_gate_scaffold_terms():
    mod = _load_module()
    claims = mod.extract_claims("# PRD\n\nThe API should require admin permission.")

    out = StringIO()
    mod.write_markdown(claims, out)
    text = out.getvalue()

    assert "PRD Claim-to-Evidence Matrix" in text
    assert "REQ-001" in text
    assert "Security/privacy unverified" in text
    assert "Local/Hermes state" in text
    assert "Evidence freshness" in text
    assert "Review status" in text


def test_empty_claim_outputs_are_still_usable():
    mod = _load_module()
    claims = mod.extract_claims("# PRD\n\nBackground context only.")

    markdown_out = StringIO()
    mod.write_markdown(claims, markdown_out)
    assert "No likely claims were extracted" in markdown_out.getvalue()

    csv_out = StringIO()
    mod.write_csv(claims, csv_out)
    header = csv_out.getvalue().splitlines()[0]
    assert "repo_evidence" in header
    assert "last_verified" in header


def test_main_writes_output_and_returns_error_for_missing_file(tmp_path, capsys):
    mod = _load_module()
    prd = tmp_path / "PRD.md"
    output = tmp_path / "nested" / "matrix.json"
    prd.write_text("# PRD\n\nUsers should be able to export reports.\n", encoding="utf-8")

    assert mod.main([str(prd), "--format", "json", "--output", str(output)]) == 0
    parsed = json.loads(output.read_text(encoding="utf-8"))
    assert parsed[0]["id"] == "REQ-001"

    assert mod.main([str(tmp_path / "missing.md")]) == 2
    captured = capsys.readouterr()
    assert "error: failed to read" in captured.err
