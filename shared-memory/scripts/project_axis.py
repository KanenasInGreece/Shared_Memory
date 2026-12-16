"""The project axis: how a record's project is read, matched, checked and written.

It never falls back to domain (a section of a project) or scope (access control).

Server side only: never add this to ``sync_skills.sh`` or ``shared-memory-skill/``,
because the skill is a thin HTTP client and the gateway resolves the project.
"""

import os

from ontology import ONT

# The decision blob wins over the top-level field; NULL means no project, so nothing
# folds. Unlike resolve_project, blanks and non-null non-strings are returned.
PROJECT_SQL = "COALESCE(metadata->'decision'->>'project', metadata->>'project')"

# Match either stored place. Do not substitute PROJECT_SQL: COALESCE would skip a row
# that still holds the old spelling in the shadowed field.
PROJECT_MATCH_SQL = (
    "(metadata->>'project' = {p} OR metadata->'decision'->>'project' = {p})"
)

# The reserved project of a parked record: it saves and searches, but never folds and
# never gets a :Project node.
SENTINEL = "general_discussion"


# Registry (migration 022): without it a typo and a new project look the same and both
# enter silently.

PROJECT_EXISTS_SQL = "SELECT 1 FROM projects WHERE name = $1"

# Every name, unfiltered, for the key check in Python: a trigram neighbour list let
# `testing` vs `Test_Ing` (0.545, under the 0.6 floor) register as new.
PROJECT_NAMES_SQL = "SELECT name FROM projects"

# Reads the stored normalized_key: a key computed in the WHERE clause would follow the
# server locale and drift from the stored one. One statement, one round trip.
PROJECT_NAME_OR_KEY_SQL = (
    "SELECT name FROM projects WHERE name = $1 OR normalized_key = $2"
)

# The graph node is keyed on the id, which a rename does not change (migration 027).
PROJECT_ID_SQL = "SELECT id FROM projects WHERE name = $1"

# Trigram only, so registration works with the embedder down: project names are short
# and typo-shaped. Description matching belongs on the domain axis.
PROJECT_PROPOSALS_SQL = (
    "SELECT name FROM projects"
    " WHERE similarity(name, $1) >= $2"
    " ORDER BY similarity(name, $1) DESC, name"
    " LIMIT $3"
)

# Loose on purpose: a hyphenated near-miss scores low, and a rejected save with no
# proposals is a dead end.
PROPOSAL_SIMILARITY = 0.25
PROPOSAL_LIMIT = 5

def axis_key(name) -> str:
    """Return the key for both axes: ``name`` lowercased, letters and digits only.

    Names with one key are spellings of one value and no confirmation can make them two;
    a non-string gives ``""``. SQL holds a second copy, ``axis_normalize`` (migration
    035), which triggers call to fill the unique ``normalized_key`` columns. If they
    drift, the database accepts two names Python calls one, so both are checked: here
    against :data:`AXIS_KEY_FIXTURES` by ``tests/test_axis_normalized_keys.py``, there
    against the migration's own copy of that list. Change both lists together.
    """
    if not isinstance(name, str):
        return ""
    return "".join(ch for ch in name.lower() if ch.isalnum())


# The name the spelling guard (fact:1047) documents; keep it the same function.
spelling_key = axis_key


# Asserted against both functions. Unicode numerics such as ½ are left out: str.isalnum
# and POSIX [:alnum:] disagree on them, and aligning either changes the spelling guard
# (fact:1047: a misspelling must not become a project).
AXIS_KEY_FIXTURES: tuple[tuple[str, str], ...] = (
    ("orbit-relay", "orbitrelay"),
    ("Orbit_Relay", "orbitrelay"),
    ("orbit relay", "orbitrelay"),
    ("ORBIT-RELAY", "orbitrelay"),
    ("  orbit-relay  ", "orbitrelay"),
    ("orbit.relay", "orbitrelay"),
    ("orbit/relay", "orbitrelay"),
    ("alpha-service-2", "alphaservice2"),
    ("Ops2026", "ops2026"),
    ("Ãgua-Viva", "ãguaviva"),
    ("Ωmega_Project", "ωmegaproject"),
    ("Über-Tooling", "übertooling"),
    ("---", ""),
    ("", ""),
)


def same_spelling(a, b) -> bool:
    """Do two names differ only in separators and case?"""
    key = spelling_key(a)
    return bool(key) and key == spelling_key(b)


# A spelling variant is refused outright; a near match can be confirmed as distinct.
# Distinct registered pairs topped out at 0.500 and typos started at 0.78, so 0.6 sits
# between: too low trains operators to override, too high never fires.
CONFUSABLE_SIMILARITY = float(os.environ.get("PROJECT_CONFUSABLE_SIMILARITY", "0.6"))

CONFUSABLE_SQL = (
    "SELECT name FROM projects"
    " WHERE similarity(name, $1) >= $2 AND name <> $1"
    " ORDER BY similarity(name, $1) DESC, name"
    " LIMIT $3"
)


def spelling_variant_of(candidate, registered):
    """Return the registered name sharing ``candidate``'s key, else ``None``.

    Both axes use this one check. ``registered`` must be every name, never a
    similarity-filtered slice: `testing` vs `Test_Ing` scores 0.545, under the floor,
    and would register as new. Do not lower the floor to catch it: legitimately distinct
    names sit just under it. A spelling variant is exact equality of keys and cannot be
    confirmed away.
    """
    return next((n for n in (registered or []) if same_spelling(n, candidate)),
                None)


# One resolver for both axes; the caller passes the names in scope. `via` is exact,
# alias (a retired spelling) or normalised (a key hit on either list: the caller only
# needs to know the literal string was not on file).
VIA_EXACT = "exact"
VIA_ALIAS = "alias"
VIA_NORMALISED = "normalised"


def resolve_axis_value(supplied, registered, aliases) -> tuple:
    """Return ``(canonical, via)`` for one supplied value, else ``(None, None)``.

    Order: exact name, exact alias, name by key, alias by key. Exact comes first on
    both, so a value on file is never rewritten to another that shares its key.
    ``registered`` is every canonical name in scope; ``aliases`` maps alias to
    canonical in one hop (a chain is collapsed when a rename is written, so never
    walk it here).
    """
    if not isinstance(supplied, str) or not supplied.strip():
        return None, None
    value = supplied.strip()
    names = [n for n in (registered or []) if isinstance(n, str)]
    alias_map = {k: v for k, v in (aliases or {}).items()
                 if isinstance(k, str) and isinstance(v, str)}

    if value in names:
        return value, VIA_EXACT
    if value in alias_map:
        return alias_map[value], VIA_ALIAS

    key = axis_key(value)
    if not key:
        return None, None
    for name in names:
        if axis_key(name) == key:
            return name, VIA_NORMALISED
    for alias, canonical in alias_map.items():
        if axis_key(alias) == key:
            return canonical, VIA_NORMALISED
    return None, None


def expand_axis_spellings(canonical, registered, aliases) -> list:
    """Return every stored spelling that means ``canonical``, canonical first.

    The read side of :func:`resolve_axis_value`: records written under an earlier rule
    keep their spelling, and a filter on today's name alone would hide them. A blank or
    non-string value gives ``[]``. After ``canonical`` come registered names sharing the
    key and active aliases pointing at ``canonical``, deduplicated and sorted so a test
    can assert the SQL parameter. An alias is admitted by its target, never its key: one
    that keys the same but points elsewhere would pull another project in.
    """
    if not isinstance(canonical, str) or not canonical.strip():
        return []
    canonical = canonical.strip()
    key = axis_key(canonical)
    out = {canonical}
    for name in (registered or []):
        if isinstance(name, str) and key and axis_key(name) == key:
            out.add(name)
    for alias, target in (aliases or {}).items():
        if isinstance(alias, str) and isinstance(target, str) \
                and target.strip() == canonical:
            out.add(alias)
    return [canonical] + sorted(out - {canonical})


def unconfirmed_confusables(near, confirmed) -> list:
    """Return the near matches the caller has not confirmed it differs from.

    Confirmation names the neighbour, not a boolean flag, which can be set without
    reading anything. Names are compared by key.
    """
    if isinstance(confirmed, str):
        confirmed = [confirmed]
    keys = {spelling_key(c) for c in (confirmed or []) if isinstance(c, str)}
    return [n for n in (near or []) if spelling_key(n) not in keys]


def project_for_graph(metadata):
    """Return the project a ``:Project`` node may be made from, else ``None``.

    The sentinel is excluded, surrounding space ignored: as a node it would count as a
    project in the insight gate's two-project rule.
    """
    project = resolve_project(metadata)
    if not isinstance(project, str) or project.strip() == SENTINEL:
        return None
    return project


def project_merge_cypher(project_id, var: str = "p", name_param: str = "$project") -> str:
    """Return the Cypher that merges a record's project node (migration 027).

    With an id the node is keyed on ``project_id`` and ``name`` is a display property,
    so a rename is one property write. Without one it is keyed on ``name``;
    ``coordinator._project_identity`` returns ``None`` only for a blank or absent
    project. Do not pass ``None`` for a named project, which mints a second node:
    ``_project_identity`` raises instead.
    """
    if project_id is None:
        return f"MERGE ({var}:{ONT.project} {{name: {name_param}}})"
    return (
        f"MERGE ({var}:{ONT.project} {{project_id: $project_id}})"
        f" SET {var}.name = {name_param}"
    )


def fold_eligible(project) -> bool:
    """Whether ``project`` may fold (decision:994, the project-axis rules: P2).

    Missing, blank, non-string and sentinel values (surrounding space ignored) are
    skipped, never bucketed: records that share only the absence of a project have no
    topic in common, and one shared bucket fused unrelated facts into one narrative.
    Both partitioners call this one predicate; do not copy it.
    """
    return (
        isinstance(project, str)
        and bool(project.strip())
        and project.strip() != SENTINEL
    )


def resolve_project(metadata):
    """Return the record's project, decision blob first, else ``None``.

    The order of :data:`PROJECT_SQL`, but it also skips blank and non-string values.
    The value is returned unstripped.
    It never raises: the metadata can be client-supplied.
    """
    if not isinstance(metadata, dict):
        return None
    decision = metadata.get("decision")
    if isinstance(decision, dict):
        value = decision.get("project")
        if isinstance(value, str) and value.strip():
            return value
    value = metadata.get("project")
    if isinstance(value, str) and value.strip():
        return value
    return None
