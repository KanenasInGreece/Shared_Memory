"""Promote a parked record to a real project: the only writer of that transition.

A parked record has no established project: it saves, searches and enriches, but is
never folded as a subject. One module owns the change because a second writer of a
gating property can bypass the gate; callers supply only the record and the basis.

Promotion is one-way: never replace a real project here, because a silent overwrite
changes a record's meaning without anyone deciding it. Each promotion leaves a ledger
row, and a wrong real project is repaired through the registry and
``normalize_projects.py``.

The Postgres metadata, the outbox row for the ``PROJECT_OF`` edge and the ledger row
commit in one transaction. Never write Neo4j directly: a partial run must leave
durable work, not half a graph.

Promote FACTS only. A retrospective takes its project from its decision
(decision:1071), so never promote a retrospective directly, and do not promote a
decision without re-deriving its retrospectives in the same transaction.

Server side only: never add this to ``sync_skills.sh`` or ``shared-memory-skill/``,
because the skill is a thin HTTP client and the transition runs on the gateway.
"""
import json
import logging

from project_axis import SENTINEL, PROJECT_SQL

log = logging.getLogger(__name__)

# The basis recorded in the ledger. Free text in the schema, so a new basis needs no
# migration; named here so callers, tests and ledger queries spell it the same.
METHOD_GROUNDING = "grounding_inheritance"


def is_parked(project) -> bool:
    """Whether ``project`` names no real project.

    Absence, blank text and the sentinel all count: a sentinel-only test would miss
    records parked by absence.
    """
    if not isinstance(project, str):
        return True
    stripped = project.strip()
    return stripped == "" or stripped == SENTINEL


def promotion_refusal(current, target) -> str | None:
    """Return why this transition is refused, or ``None`` when it may happen.

    The current value must be parked and the target a real project: the sentinel as
    target is parking, and the ledger would claim a promotion that did not occur.
    """
    if not is_parked(current):
        return (
            f"record already carries the project {current!r}; promotion is "
            f"parked → real only, and a real project is repaired through the "
            f"registry, not overwritten here"
        )
    if not isinstance(target, str) or not target.strip():
        return "target project is empty — there is nothing to promote to"
    if target.strip() == SENTINEL:
        return (
            f"target is the sentinel {SENTINEL!r} — that is parking, not "
            f"promotion, and the record is already parked"
        )
    return None


def sole_project(projects) -> str | None:
    """Return the one real project a fact's judgements agree on, else ``None``.

    Two different projects leave the record parked, which is visible and repairable;
    a judgement with no project abstains.
    """
    real = {p.strip() for p in (projects or []) if not is_parked(p)}
    return real.pop() if len(real) == 1 else None


async def promote_record(
    conn,
    pg_id: int,
    target: str,
    *,
    method: str,
    actor: str,
    note: str | None = None,
) -> dict:
    """Perform the transition for one record inside the caller's transaction.

    Returns ``{"promoted": bool, "reason": str|None, "from": str|None}``. A refusal is
    a result, so one ineligible record does not stop a run; a database error still
    raises. Nothing here commits or rolls back.
    """
    row = await conn.fetchrow(
        f"SELECT {PROJECT_SQL} AS project"
        f" FROM technical_docs WHERE id = $1 FOR UPDATE",
        pg_id,
    )
    if row is None:
        return {"promoted": False, "reason": f"no record with pg_id={pg_id}",
                "from": None}

    current = row["project"]
    refusal = promotion_refusal(current, target)
    if refusal is not None:
        log.info("promotion refused pg_id=%s → %r: %s", pg_id, target, refusal)
        return {"promoted": False, "reason": refusal, "from": current}

    target = target.strip()

    # Top-level field only: PROJECT_SQL reads the decision blob first and a fact has
    # none; a project in that blob would hide this write.
    await conn.execute(
        "UPDATE technical_docs"
        "   SET metadata = jsonb_set(COALESCE(metadata, '{}'::jsonb),"
        "                            '{project}', to_jsonb($2::text))"
        " WHERE id = $1",
        pg_id, target,
    )

    # The graph half goes through the outbox; the worker's project_of handler
    # REPLACES the record's project edge instead of adding one.
    await conn.execute(
        "INSERT INTO neo4j_outbox (pg_id, cypher_params) VALUES ($1, $2::jsonb)",
        pg_id, json.dumps({"type": "project_of", "project": target}),
    )

    # CHECKs accept only NULL or the sentinel as from_project and refuse a blank or
    # sentinel target, even if a caller skips promotion_refusal. normalize_projects.py
    # rewrites to_project and to_project_id on a rename; a target with no registry row
    # fails this transaction.
    await conn.execute(
        "INSERT INTO project_promotions"
        " (pg_id, from_project, to_project, to_project_id, method, actor, note)"
        " VALUES ($1, $2, $3, (SELECT id FROM projects WHERE name = $3),"
        "         $4, $5, $6)",
        pg_id, current, target, method, actor, note,
    )
    # Log too: the ledger is only queried once someone already suspects a problem.
    log.info(
        "promotion: pg_id=%s %s → %r via %s by %s%s",
        pg_id, "(unresolvable)" if current is None else repr(current),
        target, method, actor, f" [{note}]" if note else "",
    )

    return {"promoted": True, "reason": None, "from": current}
