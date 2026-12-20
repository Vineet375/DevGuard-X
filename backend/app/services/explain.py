import httpx

from .. import core


def explain(row, generate):
    tips = {
        "F401": "Remove the unused import if it has no required side effects. Check that the module still loads in your trusted environment.",
        "F821": "Check the spelling and scope of the undefined name. Add the intended import or define the value before use, then test the affected path.",
        "F841": "Remove the unused assignment or use the value. Preserve any required side effects of the expression.",
        "E722": "Catch the expected exception types explicitly and test both the normal and error paths.",
        "invalid-syntax": "Correct the first parser error and rerun the same profile. Later diagnostics may depend on this fix.",
        "B101": "Use explicit validation for required checks. Verify invalid input is rejected even with optimizations.",
        "B324": "Review the digest purpose and choose a supported algorithm. Check compatibility with existing stored values.",
    }
    fallback = tips.get(
        row.rule,
        {
            "Ruff": "Review the indicated expression against the linked Ruff rule. Correct the lint issue and check intended behavior.",
            "pip-audit": "Review the advisory and listed fixes. Check compatibility before changing the direct pin.",
            "Bandit": "Review the flagged operation and its inputs against the linked rule.",
        }[core.policy_tool(row.scanner)],
    )
    impact = {
        "Ruff": "This may obscure intent or hide a programming error.",
        "Bandit": "This pattern can weaken checks if the affected code is relied on for security.",
        "pip-audit": "The declared version matches an advisory. Reachability is unverified.",
    }[core.policy_tool(row.scanner)]
    if row.rule == "F401":
        impact = (
            "An unused import adds noise and can trigger unintended module side effects."
        )
    verify = "Run the same profile again and compare coverage and the original location."
    if core.policy_tool(row.scanner) == "pip-audit":
        verify = (
            "Check the upstream fix range and compatibility, then recheck the trusted lock."
        )
    answer = {
        "impact": impact,
        "remediation": fallback,
        "verification": verify,
        "limitation": "Static evidence alone cannot confirm runtime impact. Check skipped inputs and compare matching profiles.",
        "source": "Local guidance",
        "text": f"{row.rule} · {impact} {fallback} Rerun {row.scanner} on the revised snapshot and compare coverage. Static evidence alone cannot confirm runtime impact.",
    }
    if not generate or not core.AI or row.scanner == "PyPI":
        return answer
    # No source, free-form descriptions, paths, URLs or repository names cross this boundary.
    import re

    if not re.fullmatch("[a-zA-Z0-9-]{1,64}", row.rule):
        return answer
    try:
        data = {
            "model": core.MODEL,
            "max_tokens": 320,
            "messages": [
                {
                    "role": "system",
                    "content": "Explain only this scanner rule and severity. Give potential impact, suggested remediation, verification steps and uncertainty. Do not assert exploitability, add vulnerabilities, score or decide release. Plain text only.",
                },
                {
                    "role": "user",
                    "content": f"{row.scanner} rule {row.rule}, severity {row.severity}.",
                },
            ],
        }
        response = httpx.post(
            core.PROVIDERS[core.PROVIDER],
            json=data,
            headers={"Authorization": "Bearer " + core.KEY},
            timeout=12,
            trust_env=False,
        )
        response.raise_for_status()
        generated = response.json()["choices"][0]["message"]["content"].strip()
        if generated:
            return {
                "source": "AI suggestion · verify independently",
                "text": generated[:2400],
            }
    except Exception:
        pass
    answer["source"] = "Provider unavailable · local guidance"
    return answer
