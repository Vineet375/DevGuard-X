"""Compare only executions with equivalent measured coverage."""

from sqlalchemy import select

from .. import core
from ..models import Scan
from .policy import complete


def between(db, current):
    previous = db.scalar(
        select(Scan)
        .where(Scan.repo_id == current.repo_id, Scan.id < current.id)
        .order_by(Scan.id.desc())
        .limit(1)
    )
    if not previous or not current.release or not previous.release:
        return None, {}

    def covered(scan):
        return {
            (x.scanner, x.version, x.coverage.scope) for x in scan.executions if complete(x)
        }

    compatible = bool(
        current.branch == previous.branch
        and current.slug == previous.slug
        and (
            (
                current.branch == "fixture"
                and len(current.sha) == 64
                and len(previous.sha) == 64
            )
            or (
                current.trace
                and previous.trace
                and current.trace.github_id
                and current.trace.github_id == previous.trace.github_id
            )
        )
        and current.selection
        and previous.selection
        and current.selection.profile == previous.selection.profile
        and current.selection.config == previous.selection.config
    )
    common = (
        {tool for tool, _, _ in covered(current) & covered(previous)}
        if compatible
        else set()
    )

    def keys(scan):
        return {x.fingerprint for x in scan.findings if x.scanner in common}

    old, new = keys(previous), keys(current)
    before, after = previous.release, current.release
    deltas = {}
    for key, score in after.scores.items():
        prior = before.scores.get(key)
        if (
            prior is not None
            and score is not None
            and previous.files == current.files
            and (
                key in [core.TOOLS[core.policy_tool(x)] for x in common] or len(common) == 3
            )
        ):
            deltas[key] = score - prior
    result = dict(
        previous=previous.id,
        compatible=compatible,
        previous_branch=previous.branch,
        current_branch=current.branch,
        previous_sha=previous.sha,
        current_sha=current.sha,
        resolved=len(old - new),
        unknown=len(
            {
                x.fingerprint
                for s in (current, previous)
                for x in s.findings
                if x.scanner not in common
            }
        ),
        tools=sorted(common),
        added=len(new - old),
        persistent=len(old & new),
        absent=len(old - new),
        deltas=deltas,
        prior=before.status,
        current=after.status,
    )

    changes = {
        x.id: ("Persistent" if x.fingerprint in old else "New")
        for x in current.findings
        if x.scanner in common
    }
    return result, changes
