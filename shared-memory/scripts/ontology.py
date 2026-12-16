import os
import re
from dataclasses import dataclass

_VALID_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

try:
    import yaml
    _yaml_available = True
except ImportError:
    _yaml_available = False


@dataclass
class OntologyConfig:
    # Node labels — core
    fact: str = "Fact"
    entity: str = "Entity"
    community_summary: str = "CommunitySummary"
    reasoning_trace: str = "ReasoningTrace"
    reasoning_step: str = "ReasoningStep"
    # Node labels — provenance
    decision: str = "Decision"
    human: str = "Human"
    ai_agent: str = "AIAgent"
    project: str = "Project"
    # Section of one project; spine, not loaded from ontology.yaml (decision:550).
    domain: str = "Domain"
    activity: str = "Activity"
    milestone: str = "Milestone"
    # First-class spine record keyed by pg_id; HAD_OUTCOME points at it.
    retrospective: str = "Retrospective"
    # Entity sub-labels: allowlist only — REM writes no labels (decision:1664).
    component: str = "Component"   # software unit we build (module/class/script/daemon)
    system: str = "System"        # service / datastore / framework / infra we run
    model: str = "Model"          # AI/ML model
    concept: str = "Concept"      # pattern / technique / principle / signal
    document: str = "Document"    # spec / ADR / doc / research artifact
    # Relationship types — core
    entity_link: str = "MENTIONS"
    entity_link_alias: str = "REPORTS_ON"
    aliases: str = "ALIASES"
    summarized_by: str = "SUMMARIZED_BY"
    reasoning_next: str = "NEXT_STEP"
    # Relationship types — provenance
    was_attributed_to: str = "WAS_ATTRIBUTED_TO"
    was_assisted_by: str = "WAS_ASSISTED_BY"
    was_generated_by: str = "WAS_GENERATED_BY"
    project_of: str = "PROJECT_OF"
    # Record→section belonging, reusing PROJECT_OF's established direction: the
    # chain reads (:Fact)-[:DOMAIN_OF]->(:Domain)-[:PROJECT_OF]->(:Project).
    # SPINE, for the same reason `domain` above is.
    domain_of: str = "DOMAIN_OF"
    acted_on_behalf_of: str = "ACTED_ON_BEHALF_OF"
    supersedes: str = "SUPERSEDES"
    informed_by: str = "INFORMED_BY"
    had_outcome: str = "HAD_OUTCOME"
    grounded_in: str = "GROUNDED_IN"  # judgement → fact (decision:550)
    # PRODUCES_INSIGHT is compliance only. The next three are grounding roles:
    # the coordinator writes them and the walks read them (decision:582).
    # REM writes none of these edges (decision:1664).
    produces_insight: str = "PRODUCES_INSIGHT"
    under_conditions: str = "UNDER_CONDITIONS"
    considered: str = "CONSIDERED"
    rejected: str = "REJECTED"
    # Typed Entity→Entity names: compliance only; saves write MENTIONS (decision:472).
    depends_on: str = "DEPENDS_ON"   # needs / requires (build/config dependency)
    part_of: str = "PART_OF"         # composition / belongs-to
    implements: str = "IMPLEMENTS"   # realises a concept / pattern
    produces: str = "PRODUCES"       # creates output / data / artifact
    consumes: str = "CONSUMES"       # uses another's output / data (runtime I/O)
    runs_on: str = "RUNS_ON"         # executes on / deployed on
    configures: str = "CONFIGURES"   # controls / parametrises / governs
    describes: str = "DESCRIBES"     # documents / specifies (Document→X)
    validates: str = "VALIDATES"     # quality-gate / test / telemetry validates X
    # Minimum grounded facts in one (project, domain) group before a thematic
    # synthesis. 3 because that axis is sparser than a single entity.
    density_threshold: int = 3
    insight_threshold: int = 2


def _load() -> OntologyConfig:
    """Build the ontology config from the code defaults plus ontology.yaml.

    The spine (record, provenance and grounding labels and relations) is fixed in
    code (decision:550): spine keys in the file are ignored. The file sets only the
    entity sub-labels (`labels:`), the density threshold and the insight census rank
    (`consolidation:`); it cannot rename or redefine the framework and has no
    relationship section.
    """
    cfg = OntologyConfig()  # all spine + domain defaults; spine is fixed from here on
    # shared-memory/ontology.yaml, then a repo-root fallback for old checkouts. SMEM_ONTOLOGY_PATH overrides both.
    _here = os.path.dirname(__file__)
    _override = os.environ.get("SMEM_ONTOLOGY_PATH")
    candidates = [_override] if _override else [
        os.path.normpath(os.path.join(_here, "..", "ontology.yaml")),
        os.path.normpath(os.path.join(_here, "..", "..", "ontology.yaml")),
    ]
    if not _yaml_available:
        return cfg
    data = None
    for path in candidates:
        try:
            with open(path) as f:
                # None is an empty or comment-only file. A falsy list, number,
                # bool or string is not a mapping and must not become {}.
                data = yaml.safe_load(f)
            break
        except FileNotFoundError:
            continue
    if data is None:
        return cfg
    if not isinstance(data, dict):
        raise ValueError(
            f"ontology.yaml is not a mapping, got {type(data).__name__}"
        )
    labels = _mapping("labels", data.get("labels", {}))
    cons = _mapping("consolidation", data.get("consolidation", {}))
    # DOMAIN entity sub-labels (configurable)
    cfg.component = labels.get("component", cfg.component)
    cfg.system = labels.get("system", cfg.system)
    cfg.model = labels.get("model", cfg.model)
    cfg.concept = labels.get("concept", cfg.concept)
    cfg.document = labels.get("document", cfg.document)
    # Framework consolidation tuning (operator-tunable mechanism params, NOT domain vocab)
    cfg.density_threshold = _positive_int(
        "density_threshold", cons.get("density_threshold", cfg.density_threshold))
    cfg.insight_threshold = _positive_int(
        "insight_threshold", cons.get("insight_threshold", cfg.insight_threshold))
    return cfg


def _mapping(name: str, value):
    """A missing or null section is empty. Any other non-mapping is named and refused."""
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise ValueError(
            f"ontology.yaml: {name} is not a mapping, got {type(value).__name__}"
        )
    return value


def _positive_int(key: str, value) -> int:
    """A consolidation threshold must be a YAML integer of at least 1; a float
    would be truncated, a bool is not a count, and the message names the key."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(
            f"consolidation.{key} must be a whole number of at least 1, got {value!r}"
        )
    return value


def _validate(cfg: OntologyConfig) -> OntologyConfig:
    """Refuse a non-identifier before it is interpolated into Cypher.

    The two thresholds are counts, checked in _load. Every other field must be
    a string matching the identifier pattern; a null or a number is named and refused.
    """
    for field, val in vars(cfg).items():
        if field in ("density_threshold", "insight_threshold"):
            continue
        if not isinstance(val, str) or not _VALID_IDENTIFIER.match(val):
            raise ValueError(
                f"ontology.yaml: {field}={val!r} is not a valid Cypher identifier "
                "(must match [A-Za-z_][A-Za-z0-9_]*)"
            )
    return cfg


ONT = _validate(_load())


def _entity_name_min_len(raw: str) -> int:
    """The configured minimum, or 2 when the variable is unset. A blank is unset.

    A non-integer names MIN_ENTITY_NAME_LEN and the value. A number below 1 is kept.
    """
    if isinstance(raw, str) and raw.strip() == "":
        return 2
    try:
        return int(raw)
    except (TypeError, ValueError):
        raise ValueError(
            f"MIN_ENTITY_NAME_LEN must be an integer, got {raw!r}"
        ) from None


# Inbound name gate. Leaked ids, booleans, and schema words must not become Entity nodes. This is not a casing pass; aliases unify case variants.

# Minimum entity-name length after stripping. Env-tunable. Default 2 keeps useful
# short abbreviations ("uv", "VM", "ER") while dropping single-character noise.
MIN_ENTITY_NAME_LEN: int = _entity_name_min_len(
    os.environ.get("MIN_ENTITY_NAME_LEN", "2"))

# Lowercased tokens that must never become Entity nodes.
_ENTITY_NOISE_NAMES: frozenset[str] = frozenset({
    # content-free placeholders / booleans
    "true", "false", "null", "none", "nil", "n/a", "na", "tbd", "todo",
    "yes", "no", "unknown", "undefined", "nan",
    # ontology vocabulary (relationship + label names) — schema leakage, not entities
    "mentions", "aliases", "considered", "rejected", "produces_insight",
    "under_conditions", "informed_by", "had_outcome", "grounded_in", "supersedes",
    "was_attributed_to", "was_assisted_by", "was_generated_by", "project_of",
    "reports_on", "acted_on_behalf_of", "summarized_by", "next_step",
    "fact", "entity", "decision", "human", "aiagent", "project",
    "activity", "milestone", "communitysummary", "reasoningtrace", "reasoningstep",
    "retrospective",
    # Bare schema word. The `Domain:` form is refused separately by the axis-declaration pattern.
    "domain", "domain_of",
    # entity type sub-labels + typed relationships (decision 472) — schema vocabulary
    "component", "system", "model", "concept", "document",
    "depends_on", "part_of", "implements", "produces", "consumes",
    "runs_on", "configures", "describes", "validates",
})

_NUMERIC_NAME_RE = re.compile(r"^[0-9]+$")
_WHITESPACE_RE = re.compile(r"\s+")

# `Project:` / `Domain:` is belonging, not a topic, and it already has its own edge. A registry lookup of the bare name would delete real topic hubs, because projects are often named after what they discuss.
_AXIS_DECLARATION_RE = re.compile(r"^\s*(?:project|domain)\s*:", re.IGNORECASE)


def sanitize_entity_name(raw: object) -> str | None:
    """Normalise and validate one entity name. Returns the cleaned name, or None
    if it must be rejected. Pure and deterministic — no I/O.

    Rejection rules: non-string / empty after strip; numeric-only (leaked pg-ids,
    counts); shorter than MIN_ENTITY_NAME_LEN; lowercased form in the noise set;
    an axis declaration (`Project:` / `Domain:` prefix — see
    _AXIS_DECLARATION_RE). Internal whitespace is collapsed to a single space;
    casing is preserved.

    The coordinator runs it at save ingress (facts) and at the outbox graph write.
    When a save passes ingress, each accepted name is stored in this cleaned form or
    the vocabulary spelling it resolves to; ingress refuses reserved names
    (`reserved_entity_name_reason`). Other rejects in `entities` stay verbatim in the
    record's metadata, searchable there, and never reach the graph.
    """
    if not isinstance(raw, str):
        return None
    name = _WHITESPACE_RE.sub(" ", raw.strip())
    if not name:
        return None
    if _NUMERIC_NAME_RE.match(name):
        return None
    if len(name) < MIN_ENTITY_NAME_LEN:
        return None
    if name.lower() in _ENTITY_NOISE_NAMES:
        return None
    if _AXIS_DECLARATION_RE.match(name):
        return None
    return name


def reserved_entity_name_reason(raw: object) -> str | None:
    """Return why this name is reserved and can never be an entity, else ``None``. Pure.

    Reserved means the name's meaning collides with the ontology: a schema word or
    content-free placeholder (`_ENTITY_NOISE_NAMES`), or an axis declaration
    (`Project: …`, `Domain: …`). Ingress refuses these with a 400, so the caller is
    asked what they meant.

    ⛔ Shape rejects (a leaked pg_id, a single character, an empty string) must NOT be
    refused here: the record may carry them, and the graph gate drops them. Refusing
    a save over one breaks invariant I3 (`tests/test_entity_vocabulary_ingress.py`).

    ⛔ It says nothing about project names, and must never test for one by form in
    this pure module: that is a registry question the coordinator answers
    (`fact:1215`: a project name is an axis, never an entity).
    """
    if not isinstance(raw, str):
        return None
    name = _WHITESPACE_RE.sub(" ", raw.strip())
    if not name:
        return None
    if name.lower() in _ENTITY_NOISE_NAMES:
        return "a schema word (an ontology label, relationship or placeholder)"
    if _AXIS_DECLARATION_RE.match(name):
        return "an axis declaration"
    return None


def sanitize_entity_names(raw_names: object) -> list[str]:
    """Sanitise a list of names: drop rejects, de-duplicate, preserve order."""
    seen: set[str] = set()
    out: list[str] = []
    if not isinstance(raw_names, (list, tuple, set)):
        return out
    for r in raw_names:
        n = sanitize_entity_name(r)
        if n and n not in seen:
            seen.add(n)
            out.append(n)
    return out


# An :Entity counts as referenced only with at least one incoming, non-superseded MENTIONS edge (decision:890).


# Soft evidential weight derived from source_ref, not a spine label (decision 552). The floor is discussion; observation is a deliberate qualifier, so an unmarked fact is not weighted as evidence.
DISCUSSION_CONTEXT: str = "discussion_context"    # explicit form of the default
OBSERVATION_CONTEXT: str = "observation_context"  # a conclusion reasoned out in the discussion

# A live reading has no file to cite. Without this prefix it would fall through to discussion and weigh the same as a remark.
LIVE_PREFIX: str = "live:"
_LIVE_SCHEMES: tuple[str, ...] = ("neo4j://", "bolt://", "postgres://", "postgresql://")

_CODE_SUFFIXES: tuple[str, ...] = (
    ".py", ".js", ".ts", ".tsx", ".go", ".rs", ".java", ".c", ".cc", ".cpp",
    ".h", ".sh", ".sql", ".yaml", ".yml", ".toml",
)

# Match a path component, not the substring "test". "latest" and "greatest" contain it, and a false tested kind outranks discussion in the insight prompt.
_TEST_TOKEN_RE = re.compile(r"(?:^|[/\\._-])tests?(?:[/\\._-]|$)")


def fact_kind_from_source_ref(source_ref: object) -> str:
    """Derive a fact's soft epistemic kind from its source_ref. Pure, deterministic.

    The FLOOR is 'discussion' — every fact comes out of a conversation, and a
    source_ref names the external context that upgraded it.
    'observation' is a deliberate qualifier, never a default.

      none / empty            → 'discussion'   (the floor: unmarked = conversational)
      'discussion_context'    → 'discussion'   (the explicit form of the floor)
      'observation_context'   → 'observation'  (a conclusion reasoned out in the discussion)
      'live:...' / db URI     → 'tested'       (empirical reading off the RUNNING system)
      http(s):// URL          → 'researched'   (external source)
      points into a test path → 'tested'       (empirically verified)
      a source-code file      → 'measured'     (measured from code)
      any other cited doc     → 'researched'
    """
    if not isinstance(source_ref, str) or not source_ref.strip():
        return "discussion"
    low = source_ref.strip().lower()
    if low == DISCUSSION_CONTEXT:
        return "discussion"
    if low == OBSERVATION_CONTEXT:
        return "observation"
    if low.startswith(LIVE_PREFIX) or low.startswith(_LIVE_SCHEMES):
        return "tested"
    if low.startswith(("http://", "https://")):
        return "researched"
    # strip a sub-document locator (file#L10, video@00:04) before keyword/suffix checks
    base = low.split("#", 1)[0].split("@", 1)[0].strip()
    if _TEST_TOKEN_RE.search(base):
        return "tested"
    if base.endswith(_CODE_SUFFIXES):
        return "measured"
    return "researched"


# password=/token= is cut. A schemeless user:secret@host is not cited.
# A URI cites nothing when @ shares the locus with whitespace, or when the
# password's end cannot be told. An @ in the tail is a locator only for a
# plain web host or a local file.
_SECRET_ASSIGN_RE = re.compile(
    r"(?i)(?:password|passwd|pwd|token|secret|api_?key)\s*="
)
_URI_SCHEME_RE = re.compile(r"^([A-Za-z][A-Za-z0-9+._-]*)://")
_TIME_LOCATOR_RE = re.compile(r"^([^@\s]*)@\d{1,2}(?::\d{2})+\]?$")   # video@00:04


def _until(text: str, stops: str) -> str:
    cut = len(text)
    for ch in stops:
        i = text.find(ch)
        if i != -1 and i < cut:
            cut = i
    return text[:cut]


def _cut_assignment(text: str) -> str:
    """Cut at the first password=/token=... assignment and rstrip " ?&,;"."""
    found = _SECRET_ASSIGN_RE.search(text)
    if found is None:
        return text
    return text[:found.start()].rstrip(" ?&,;")


def _citable_locus(locus: str, had_live: bool, original: str) -> str:
    """Credential-free citation. Empty when a password's end cannot be told."""
    at = "@" in locus
    spaced = any(c.isspace() for c in locus)
    if "://" not in locus:
        if at:
            if spaced or locus.count("@") != 1:
                return ""
            before = locus.split("@", 1)[0]
            if ":" in before and not _TIME_LOCATOR_RE.match(locus):
                return ""
        cut = _cut_assignment(locus)
        if cut != locus and not cut:
            return ""
        locus = cut
        if had_live:
            return locus or original
        return locus.split("#", 1)[0].split("@", 1)[0].strip()
    scheme_match = _URI_SCHEME_RE.match(locus)
    if scheme_match is None:
        return ""
    if at and spaced:
        return ""
    scheme = scheme_match.group(1)
    rest = locus[scheme_match.end():]
    authority = _until(rest, "/?#")
    tail = rest[len(authority):]
    web = scheme.lower() in ("http", "https")
    if "@" in authority:
        if rest.count("@") != 1:
            return ""
        host = authority.split("@")[1]
        path = _until(tail, "?#")
    elif "@" in tail:
        plain_web = (
            web
            and ":" not in authority
            and ("." in authority or authority.lower() == "localhost")
        )
        local_file = scheme.lower() == "file" and not authority
        if not (plain_web or local_file):
            return ""
        host = authority
        path = _until(tail, "@?#")
    else:
        host = authority
        path = _until(tail, "?#")
    if web and not had_live:
        result = host
    else:
        result = f"{scheme}://{host}{path}"
    return _cut_assignment(result)


def origin_location(source_ref: object) -> str:
    """Citable ORIGIN locus from source_ref (decision 916: where a fold cites).

    Pure: empty, discussion, and observation cite nothing. A leading live: is
    dropped. Without a scheme, a live reading that remains citable is returned
    whole, so its @ stays; any other path drops a # or @ locator. A credential
    assignment is cut. user:secret@host cites nothing, and so does a URI that
    cannot tell where a password ends. The stored source_ref is unchanged.
    """
    if not isinstance(source_ref, str) or not source_ref.strip():
        return ""
    s = source_ref.strip()
    low = s.lower()
    if low in (DISCUSSION_CONTEXT, OBSERVATION_CONTEXT):
        return ""
    had_live = low.startswith(LIVE_PREFIX)
    locus = s[len(LIVE_PREFIX):].strip() if had_live else s
    return _citable_locus(locus, had_live, s)


# A missing type must not mint a stub under the wrong label. That left the real Decision or Retrospective node unlinked.
RECORD_TYPE_LABELS: dict[str, str] = {
    "decision":      ONT.decision,
    "retrospective": ONT.retrospective,
    "fact":          ONT.fact,
}


def record_label_for_type(record_type: object) -> str:
    """Graph label for a technical_docs record type. Plain facts carry no
    explicit `type`, so None or an unrecognised type resolves to Fact, which keeps
    an untyped legacy row on a real label."""
    if not isinstance(record_type, str):
        return ONT.fact
    return RECORD_TYPE_LABELS.get(record_type.strip().lower(), ONT.fact)


# Role word to spine relation (decision 582). A flat GROUNDED_IN would erase considered, rejected, and the soft informed_by case.
GROUNDING_ROLES: dict[str, str] = {
    "based_on":         ONT.grounded_in,   # positive evidence / basis
    "grounded_in":      ONT.grounded_in,
    "considered":       ONT.considered,
    "rejected":         ONT.rejected,
    "under_conditions": ONT.under_conditions,
    "informed_by":      ONT.informed_by,   # soft input (not hard basis)
}

# Default only when the operator names no role (decision 582). An explicit role always wins; discussion is the only soft kind.
_FACT_KIND_DEFAULT_ROLE: dict[str, str] = {
    "discussion": ONT.informed_by,
    # observation / tested / measured / researched → GROUNDED_IN (below)
}


def default_grounding_role(fact_kind: object) -> str:
    """Default grounding relation for a fact of the given kind when the operator
    named no explicit role (asserted_by=system_default). Pure, deterministic."""
    return _FACT_KIND_DEFAULT_ROLE.get(fact_kind, ONT.grounded_in)


# Derived from both role maps so a new role cannot be invisible to a traversal. Matching GROUNDED_IN alone hides a discussion that defaulted to INFORMED_BY.
GROUNDING_RELATIONS: tuple[str, ...] = tuple(sorted(
    set(GROUNDING_ROLES.values()) | set(_FACT_KIND_DEFAULT_ROLE.values()) | {ONT.grounded_in}
))


# Outcome states, not valence. `reversed` still drives the supersession cascade. Code-pinned; ontology.yaml cannot rename them.
RETRO_RATINGS: frozenset[str] = frozenset({
    "validated", "mixed", "refined", "pending", "reversed",
})


# Spine is code-pinned and is what NREM walks (decision 550). DOMAIN_LABELS is only the compliance allowlist: no writer stamps those sub-labels (decision:1664).
SPINE_LABELS: frozenset[str] = frozenset({
    ONT.fact, ONT.entity, ONT.community_summary, ONT.reasoning_trace,
    ONT.reasoning_step, ONT.decision, ONT.human, ONT.ai_agent,
    ONT.project, ONT.domain, ONT.activity, ONT.milestone, ONT.retrospective,
})
# DOMAIN_LABELS = configurable subject types; ONT.domain (`:Domain`) is the spine section axis and is in SPINE_LABELS.
DOMAIN_LABELS: frozenset[str] = frozenset({
    ONT.component, ONT.system, ONT.model, ONT.concept, ONT.document,
})
SPINE_RELATIONSHIPS: frozenset[str] = frozenset({
    ONT.entity_link, ONT.entity_link_alias, ONT.aliases, ONT.summarized_by,
    ONT.reasoning_next, ONT.was_attributed_to, ONT.was_assisted_by,
    ONT.was_generated_by, ONT.project_of, ONT.domain_of, ONT.acted_on_behalf_of,
    ONT.supersedes, ONT.informed_by, ONT.had_outcome,
    ONT.produces_insight, ONT.under_conditions, ONT.considered, ONT.rejected,
    ONT.grounded_in,
})
DOMAIN_RELATIONSHIPS: frozenset[str] = frozenset({
    ONT.depends_on, ONT.part_of, ONT.implements, ONT.produces, ONT.consumes,
    ONT.runs_on, ONT.configures, ONT.describes, ONT.validates,
})

# ── Ontology vocabulary (compliance reference) ────────────────────────────────
# Every node label / relationship type the schema defines = spine ∪ domain.
# Anything in the live graph outside these sets is legacy or foreign drift —
# surfaced by compliance telemetry and reusable by cleanup tooling.
KNOWN_LABELS: frozenset[str] = SPINE_LABELS | DOMAIN_LABELS
KNOWN_RELATIONSHIPS: frozenset[str] = SPINE_RELATIONSHIPS | DOMAIN_RELATIONSHIPS


def derived_belonging_cypher(hops: int = 4) -> str:
    """Read-only Cypher: a judgement's project is its decision's PROJECT_OF; domains are the same-project union of own, grounded, and judged sections (decision:1736).

    A retrospective anchors through HAD_OUTCOME. Walks do not cross project nodes. Binds `$pg_ids`; hops cap the grounding walk.
    """
    rels = "|".join(GROUNDING_RELATIONS)
    return (
        f"UNWIND $pg_ids AS wanted"
        f" MATCH (j {{pg_id: wanted}})"
        f" WHERE j:{ONT.decision} OR j:{ONT.retrospective}"
        # A retrospective reaches its decision; a decision is its own anchor.
        f" OPTIONAL MATCH (j)<-[:{ONT.had_outcome}]-(dec:{ONT.decision})"
        f" WITH wanted, j, CASE WHEN j:{ONT.decision} THEN j ELSE dec END AS a"
        f" WHERE a IS NOT NULL"
        # THE project node. Every section below is checked against this node.
        f" MATCH (a)-[:{ONT.project_of}]->(p:{ONT.project})"
        f" WITH wanted, p,"
        f"      CASE WHEN j = a THEN [a] ELSE [j, a] END AS anchors"
        # Own sections: asserted on the record or on its anchor.
        f" UNWIND anchors AS n"
        f" OPTIONAL MATCH (n)-[:{ONT.domain_of}]->(od:{ONT.domain})"
        f"                  -[:{ONT.project_of}]->(p)"
        f" WITH wanted, p, anchors, collect(DISTINCT od.name) AS own"
        # Judged sections: what the JUDGEMENTS on the grounding walk assert.
        # An intermediate decision's sections are operator-asserted, exactly
        # like the anchor's own, so they count too.
        f" UNWIND anchors AS n1"
        f" OPTIONAL MATCH (n1)-[:{rels}*1..{hops}]->(m)"
        f"                   -[:{ONT.domain_of}]->(jd:{ONT.domain})"
        f"                   -[:{ONT.project_of}]->(p)"
        f"   WHERE (m:{ONT.decision} OR m:{ONT.retrospective})"
        f"     AND coalesce(m.superseded, false) = false"
        f" WITH wanted, p, anchors, own, collect(DISTINCT jd.name) AS judged"
        # Grounded sections: the live facts either anchor rests on.
        f" UNWIND anchors AS n2"
        f" OPTIONAL MATCH (n2)-[:{rels}*1..{hops}]->(f:{ONT.fact})"
        f"                   -[:{ONT.domain_of}]->(gd:{ONT.domain})"
        f"                   -[:{ONT.project_of}]->(p)"
        f"   WHERE coalesce(f.superseded, false) = false"
        f" WITH wanted, p, own, judged, collect(DISTINCT gd.name) AS grounded"
        f" RETURN wanted AS anchor_pg_id, p.name AS project,"
        f"        own + [x IN judged WHERE NOT x IN own]"
        f"            + [x IN grounded WHERE NOT x IN own AND NOT x IN judged]"
        f"        AS domains"
    )
