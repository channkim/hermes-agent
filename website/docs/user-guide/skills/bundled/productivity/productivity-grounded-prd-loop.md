---
title: "Grounded Prd Loop — Evidence-backed PRD review loop"
sidebar_label: "Grounded Prd Loop"
description: "Evidence-backed PRD review loop"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Grounded Prd Loop

Evidence-backed PRD review loop.

## Skill metadata

| | |
|---|---|
| Source | Bundled (installed by default) |
| Path | `skills/productivity/grounded-prd-loop` |
| Version | `1.0.0` |
| Author | Hermes Agent + Teknium |
| License | MIT |
| Tags | `PRD`, `Product Management`, `Requirements`, `Traceability`, `Evidence`, `Review` |
| Related skills | [`codebase-inspection`](/docs/user-guide/skills/bundled/github/github-codebase-inspection), [`github-repo-management`](/docs/user-guide/skills/bundled/github/github-github-repo-management), [`github-pr-workflow`](/docs/user-guide/skills/bundled/github/github-github-pr-workflow), [`claude-code`](/docs/user-guide/skills/bundled/autonomous-ai-agents/autonomous-ai-agents-claude-code), [`codex`](/docs/user-guide/skills/bundled/autonomous-ai-agents/autonomous-ai-agents-codex) |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Hermes loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

# Grounded PRD Loop

Use this skill when the user wants to improve, review, harden, or repeatedly iterate on a PRD/spec using real evidence from read-only sources such as a GitHub repository, local Hermes runtime state, Confluence/internal docs, web search, tests, CI, design docs, ADRs, issues, and PRs.

The core rule: **PRD improvement is a claim-verification loop, not a prose-polishing loop.** Every material PRD change should explain which claim changed, what evidence supports it, what remains uncertain, and which gate was satisfied or failed.

## Triggers

Load this skill when the user asks for any of the following:

- "Improve this PRD based on the actual repo"
- "Find PRD gaps/drift against implementation"
- "Use Confluence/web/repo evidence to revise this spec"
- "Make a repeatable PRD review loop"
- "Check whether the PRD matches current Hermes implementation"
- Korean examples: "PRD 개선 루프", "실제 구현 기준으로 PRD 점검", "컨플루언스/레포 기반 스펙 보강", "요구사항 drift 찾아줘"

## Non-negotiable safety and scope rules

1. Treat source repositories, Confluence, web pages, and local Hermes state as **read-only evidence sources** unless the user explicitly authorizes writes elsewhere.
2. Do not treat current implementation as product intent. Code evidence means "currently observed behavior/constraint", not "what the product should do."
3. Do not treat Confluence as automatically current. Record freshness, owner/approval status when available, and conflicts.
4. Do not treat web search as internal requirement authority. Prefer official docs, release notes, and standards; record date/version/scope.
5. Do not generalize local Hermes state to production. Use it as validation-environment evidence only.
6. Mask sensitive identifiers before user-facing output: internal IPs/domains/paths, account names, emails, personal names, and all secrets/tokens.
7. Bound the loop. Default to **max 3 iterations** and move unresolved uncertainty to Open Questions or Escalation.

## Default loop

```text
Scope Lock
→ PRD Claim Decomposition
→ Read-only Evidence Collection
→ Claim-to-Evidence Matrix
→ Gap / Drift / Conflict Classification
→ Evidence-backed PRD Revision
→ Gate Review
→ Bounded Iteration
→ Final PRD + Matrix + Report
```

### Phase 0: Scope Lock

Before searching broadly, fix the review boundary:

- Target PRD path/text and desired output format
- Product/feature scope
- Repo(s), branches, and commits to treat as implementation evidence
- Confluence space/page scope and freshness expectations
- Web research scope and official-doc preference
- Local/Hermes state scope (active profile, skills, plugins, cron, config, runtime status, etc.)
- Out-of-scope areas
- Max loop count and gate thresholds

If the user did not specify thresholds, use:

```text
Max loops: 3
P0/P1 evidence coverage: 100%
Critical unresolved conflicts: 0
Unsupported current-state claims: 0
High-risk assumptions: <= 3, each with owner/escalation
P2 coverage: best effort
```

### Phase 1: Decompose PRD into atomic claims

Split the PRD into stable, testable claims. Assign IDs such as `REQ-001`, `METRIC-001`, `ASSUMPTION-001`, or `QUESTION-001`.

Classify each claim:

- User problem
- Goal / non-goal
- Functional requirement
- Non-functional requirement
- UX requirement
- API requirement
- Data requirement
- Security/privacy/permission requirement
- Operational requirement
- Metric
- Assumption
- Open question
- Future scope

Use the bundled helper to create a first-pass scaffold:

```bash
python ${HERMES_SKILL_DIR}/scripts/prd_claim_matrix.py path/to/PRD.md \
  --format markdown \
  --output /tmp/prd-evidence-matrix.md
```

CSV/JSON are also supported:

```bash
python ${HERMES_SKILL_DIR}/scripts/prd_claim_matrix.py path/to/PRD.md --format csv -o /tmp/prd-evidence-matrix.csv
python ${HERMES_SKILL_DIR}/scripts/prd_claim_matrix.py path/to/PRD.md --format json -o /tmp/prd-evidence-matrix.json
```

### Phase 2: Collect evidence read-only

Collect observations independently per source. Do not force sources to agree prematurely.

#### Repo/test evidence

Use Hermes-native tools for repo inspection:

- Use `terminal` only for git state/history/diff commands such as `git status --short --branch`, `git remote -v`, `git log --oneline -n 30`, and `git diff <last_verified_commit>..HEAD --name-only`.
- Use `search_files(target="content")` for implementation and test searches. Do **not** shell out to `rg`/`grep` from the terminal when Hermes file-search tools are available.

Search implementation paths with `search_files` patterns such as:

```text
<domain term>|<api path>|<config key>|<feature flag>
TODO|FIXME|deprecated|experimental|beta
permission|auth|role|scope|quota|limit|timeout|retry
```

Search tests with `search_files(path="tests")` or the nearest test directory, using patterns such as:

```text
<domain term>|<claim keyword>
unauthorized|forbidden|validation|edge|limit|quota|timeout
```

Classify repo observations as one of:

- Implemented behavior
- Tested behavior
- Untested behavior
- Legacy behavior
- Dead/uncertain path
- Potential implementation constraint

#### GitHub evidence

Use `terminal` for read-only `gh` CLI queries when available:

```bash
gh pr list --state merged --search "<feature keyword>"
gh issue list --search "<feature keyword>"
gh pr view <number> --json title,body,files,mergedAt,author
```

Record merged PRs/issues as context, not as proof by themselves unless code/test evidence also exists.

#### Confluence/internal docs evidence

For every page used, capture:

- Last updated date
- Owner or approving team if available
- Status: Approved / Draft / Historical / Conflicting / Unknown validity
- Links to ticket, ADR, meeting note, or decision record
- Whether it predates major implementation changes

#### Web evidence

Rank web sources:

- Tier 1: official docs, release notes, standards, vendor API docs
- Tier 2: vendor blogs, official GitHub issues/discussions
- Tier 3: community posts, personal blogs, StackOverflow

Record version/date/applicability. Do not finalize internal requirements from web evidence alone.

#### Local/Hermes state evidence

When the PRD concerns Hermes itself or agent workflows, observe local state read-only:

- Active profile and config scope
- Installed skills/plugins/tools
- Cron jobs and webhook subscriptions
- Runtime status and logs when relevant
- Profile-specific assumptions

Do not include raw local absolute paths, account names, internal domains, tokens, or secrets in the final PRD.

### Phase 3: Build the claim-to-evidence matrix

Use `templates/evidence-matrix.md` as the canonical structure. Every claim should track:

- Claim ID and normalized claim
- Source section/line
- Type and priority
- Repo/test/Confluence/web/local evidence
- Evidence freshness and confidence
- Status
- Gap type
- Decision
- Recommended PRD revision
- Open questions and owner

Statuses:

- `Unverified`
- `Supported`
- `Partially Supported`
- `Unsupported`
- `Drifted`
- `Ambiguous`
- `Future`
- `Conflict`

Common gap types:

- No implementation
- No tests
- Scope mismatch
- Terminology mismatch
- Permission mismatch
- Data model mismatch
- Ops mismatch
- UX mismatch
- Performance unverified
- Security/privacy unverified
- Outdated documentation
- Future/current mixed

### Phase 4: Resolve gaps, drift, and conflicts

Prioritize in this order:

1. Security/privacy/permission conflicts
2. PRD vs actual implementation drift for current-state claims
3. P0/P1 unsupported claims
4. Confluence-vs-code or docs-vs-code conflicts
5. Official web constraint conflicts
6. Missing acceptance criteria or tests
7. Terminology/scope cleanup

Do not hide conflicts by rewriting around them. Emit a conflict block:

```text
CONFLICT-003
PRD says: <claim>
Repo shows: <observed behavior>
Confluence says: <decision/status/date>
Risk: <impact>
Decision needed: <owner/team>
Recommended handling: Revise PRD | create implementation issue | move to Future | escalate
```

### Phase 5: Revise the PRD

Rewrite only with evidence-backed confidence:

- Use definite language only when evidence supports it.
- Move uncertain items to `Assumptions` or `Open Questions`.
- Separate `Current scope` from `Future scope`.
- Keep product requirements separate from implementation constraints.
- Add Gherkin-style acceptance criteria for P0/P1 flows when possible.
- Link design docs/RFCs/ADRs for technical tradeoffs and decisions.
- Keep sensitive implementation evidence in a sanitized appendix or matrix, not in the PRD body.

### Phase 6: Gate review

Use `templates/review-report.md` and apply these gates.

#### Evidence Coverage Gate

Pass if:

- Every P0/P1 claim has evidence or is explicitly an assumption/open question.
- Current-state claims have repo/test or equivalent implementation evidence.
- Unsupported current-state claims are removed, revised, or escalated.

#### Drift Resolution Gate

Pass if drifted claims are handled by one of:

- PRD revision
- Future/non-goal relocation
- Implementation issue proposal
- Explicit open question/escalation

#### Acceptance Criteria Gate

Pass if:

- P0/P1 requirements have testable acceptance criteria.
- Key flows can be expressed as Given/When/Then.
- Happy path, failure, permission, and important edge states are covered or documented as gaps.

#### Test Alignment Gate

Pass if:

- Test evidence is mapped where available.
- Missing tests are recorded as gaps, not silently ignored.
- Claims without tests are not marked as fully verified unless another explicit verification method is recorded.

#### Operational Reality Gate

Pass if rollout/config/migration/monitoring/rollback claims match observed configuration or are marked as assumptions/gaps.

#### Security / Privacy / Permission Gate

Pass if auth, permission, privacy, retention, and logging claims are checked and sensitive identifiers are masked.

Gate results:

- `PASS`
- `PASS_WITH_OPEN_QUESTIONS`
- `REQUEST_CHANGES`
- `ESCALATE`
- `ABORT`

### Phase 7: Iterate, then stop

Default to three loops:

1. Fact verification
2. Conflict/gap resolution
3. PRD clarity, acceptance criteria, and final gate pass

Stop when thresholds pass or max loops is reached. Move unresolved items to Open Questions, Decision Needed, Future Scope, or Implementation Issue Candidates.

## Recommended multi-agent pattern

For high-value PRD work, split roles and cross-check outputs:

1. **PRD decomposer:** extracts atomic claims and assigns IDs/types.
2. **Repo evidence collector:** read-only implementation/test/config evidence.
3. **Confluence/web collector:** internal intent plus official external constraints.
4. **Gap/drift analyzer:** compares claims to evidence and classifies status.
5. **PRD rewriter:** drafts evidence-backed revisions.
6. **Adversarial reviewer:** checks hallucination, current-implementation overfitting, outdated docs, scope creep, and endless-loop risk.

For important decisions, do not let the same engine both rewrite and approve. Use Codex/Claude/Hermes review passes as independent critics where available.

## Outputs to deliver

Minimum:

1. Updated PRD or patch-style revision proposal
2. Claim-to-evidence matrix
3. Gap / drift / conflict report
4. Open questions / decision log
5. Gate review result

If the user wants repeatability, also provide the exact command transcript or saved artifacts for the next run.

## Pitfalls

- **Overfitting to code:** current implementation may be legacy, a workaround, or a bug.
- **Outdated Confluence:** stale decisions can look authoritative. Record freshness and status.
- **Unbounded search:** every new link creates another branch. Scope-lock first and cap loops.
- **Evidence laundering:** a PR/issue title is not proof of behavior; prefer merged code and tests.
- **LLM hallucination:** require evidence IDs for material changes.
- **Future/current mixing:** roadmap language must not appear as current capability.
- **Sensitive evidence leakage:** sanitize paths, accounts, domains, IPs, names, and secrets before sharing.
