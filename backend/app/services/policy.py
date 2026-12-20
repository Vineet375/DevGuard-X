from collections import Counter

from ..core import TOOLS, policy_tool
from ..models import ReleaseAssessment

PENALTIES = {
    "Critical": 40,
    "High": 25,
    "Medium": 10,
    "Low": 4,
    "Informational": 1,
    "Unknown": 8,
}
WEIGHTS = {"Security": 0.45, "Code Quality": 0.25, "Dependencies": 0.30}


def complete(execution):
    coverage = execution.coverage
    return bool(
        execution.status == "Completed"
        and coverage
        and coverage.state == "Complete"
        and coverage.eligible
        and coverage.eligible > 0
        and coverage.analysed == coverage.eligible
        and coverage.skipped == 0
    )


def assess(executions, findings):
    findings = list({f.fingerprint or i: f for i, f in enumerate(findings)}.values())
    scores = {}
    checks = []
    for tool, category in TOOLS.items():
        rows = [f for f in findings if policy_tool(f.scanner) == tool]
        ok = any(policy_tool(x.scanner) == tool and complete(x) for x in executions)
        score = max(0, 100 - sum(PENALTIES[f.severity] for f in rows)) if ok else None
        scores[category] = score
        state = "PASSED"
        if not ok:
            state = "INCOMPLETE"
            reason = next(
                (
                    x.detail
                    for x in executions
                    if policy_tool(x.scanner) == tool
                    and x.detail
                    and x.status != "Completed"
                ),
                "Coverage unavailable. Review scanner details.",
            )
        elif tool == "Bandit" and any(f.severity in {"Critical", "High"} for f in rows):
            state, reason = "BLOCKED", "Review high or critical security findings."
        elif tool == "pip-audit" and rows:
            state, reason = (
                "BLOCKED",
                "Review every reported dependency advisory.",
            )
        elif tool == "Ruff" and score < 85:
            state, reason = "WARNING", "Quality below 85. Review lint findings."
        else:
            reason = {
                "Ruff": "Quality is at least 85.",
                "Bandit": "No high or critical findings.",
                "pip-audit": "No advisories returned for the checked pins.",
            }[tool]
        checks.append(dict(category=category, status=state, reason=reason))
        if (
            not ok
            and rows
            and (
                tool == "pip-audit"
                or (
                    tool == "Bandit"
                    and any(f.severity in {"Critical", "High"} for f in rows)
                )
            )
        ):
            checks.append(
                dict(
                    category=category,
                    status="BLOCKED",
                    reason="Blocking findings remain despite incomplete coverage.",
                )
            )
    states = {c["status"] for c in checks}
    decision = next(
        s for s in ["INCOMPLETE", "BLOCKED", "WARNING", "PASSED"] if s in states
    )
    scores["Overall"] = (
        None
        if "INCOMPLETE" in states
        else round(sum(scores[k] * w for k, w in WEIGHTS.items()))
    )
    return ReleaseAssessment(
        status=decision,
        scores=scores,
        checks=checks,
        counts=dict(Counter(f.severity for f in findings)),
    )
