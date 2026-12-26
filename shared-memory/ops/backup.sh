#!/usr/bin/env bash
#
# backup.sh — quiesced backup of both stores on the gateway host. Postgres is the source of truth; Neo4j holds non-derivable HAD_OUTCOME edges, so a Postgres-only dump cannot rebuild the graph.
# Quiesce sheds writes and fences the daemons, then the outbox drains so the snapshots match. A trap resumes the gateway, and its TTL does too if this script dies. A partial dump is never promoted.
#
#   bash shared-memory/ops/backup.sh
#   bash shared-memory/ops/backup.sh --dry-run
#   bash shared-memory/ops/backup.sh --verify [NAME]
#   bash shared-memory/ops/backup.sh --env /path/.env

set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

# ── CLI ──────────────────────────────────────────────────────────────────────
MODE="backup"
VERIFY_TARGET=""
# shared-memory/.env first, then a pre-0.6 repo-root fallback. The repo-root path alone found no file, so backups landed on local disk with no quiesce token.
ENV_FILE="$REPO_ROOT/shared-memory/.env"
[[ -f "$ENV_FILE" ]] || ENV_FILE="$REPO_ROOT/.env"
while [[ $# -gt 0 ]]; do
  case "$1" in
    -dr|--dry-run) MODE="dry-run" ;;
    --verify)      MODE="verify"; [[ $# -gt 1 && "$2" != -* ]] && { VERIFY_TARGET="$2"; shift; } ;;
    --env)         ENV_FILE="${2:?--env needs a path}"; shift ;;
    -h|--help)     awk 'NR==1{next} /^#/{sub(/^# ?/,""); print; next} {exit}' "${BASH_SOURCE[0]}"; exit 0 ;;
    *) echo "unknown argument: $1 (try --help)" >&2; exit 2 ;;
  esac
  shift
done

red() { printf '\033[31m%s\033[0m\n' "$*"; }
grn() { printf '\033[32m%s\033[0m\n' "$*"; }
ylw() { printf '\033[33m%s\033[0m\n' "$*"; }
die() { red "✗ $*"; exit 1; }

# Safe .env loader — parses KEY=VALUE lines only (no shell execution, so a value
# with spaces can't run as a command), skips comments/blank/malformed lines,
# strips matched surrounding quotes, and lets a pre-set environment var win.
load_env() {
  local f="$1" line key val
  [[ -f "$f" ]] || return 0
  # awk first: a repeated key, in any casing or behind `export`, takes its last line's value.
  while IFS= read -r line || [[ -n "$line" ]]; do
    [[ "$line" == *=* ]] || continue
    key="${line%%=*}"; val="${line#*=}"
    key="${key#"${key%%[![:space:]]*}"}"; key="${key%"${key##*[![:space:]]}"}"
    val="${val#"${val%%[![:space:]]*}"}"; val="${val%"${val##*[![:space:]]}"}"
    [[ "$key" =~ ^[A-Za-z_][A-Za-z0-9_]*$ ]] || continue
    [[ -n "${!key+x}" ]] && continue                       # already in env → keep it
    [[ "$val" =~ ^\".*\"$ || "$val" =~ ^\'.*\'$ ]] && val="${val:1:${#val}-2}"
    export "$key=$val"
  done < <(awk '
    { sub(/\r$/, "") }
    /^[[:space:]]*(#|$)/ || !/=/ { next }
    {
      key = substr($0, 1, index($0, "=") - 1)
      sub(/^[[:space:]]+/, "", key); sub(/[[:space:]]+$/, "", key)
      if (tolower(key) ~ /^export[[:space:]]/) { key = substr(key, 7); sub(/^[[:space:]]+/, "", key) }
      u = toupper(key)
      if (!(u in name)) { name[u] = key; order[++n] = u } else if (name[u] != key) mixed[u] = 1
      last[u] = substr($0, index($0, "=") + 1)
    }
    END { for (i = 1; i <= n; i++) { u = order[i]; print (u in mixed ? u : name[u]) "=" last[u] } }
  ' "$f")
}

# ── Config (private .env first, then env, then defaults) ─────────────────────
load_env "$ENV_FILE"

GATEWAY_URL="${GATEWAY_URL:-http://localhost:8888}"
DOCKER="${DOCKER:-docker}"
PG_CONTAINER="${PG_CONTAINER:-postgres-vector}"
NEO4J_CONTAINER="${NEO4J_CONTAINER:-neo4j-memory}"
PG_DB="${PG_DB:-agent_data}"
PG_USER="${PG_USER:-postgres}"
NEO4J_USER="${NEO4J_USER:-neo4j}"
# Where APOC writes the export = Neo4j's server.directories.import. Auto-detected
# at run time (SHOW SETTINGS) so it works on any deployment; this is only the
# fallback if that query fails. Set it explicitly to skip auto-detection.
NEO4J_IMPORT_DIR="${NEO4J_IMPORT_DIR:-/var/lib/neo4j/import}"
BACKUP_DIR="${BACKUP_DIR:-$HOME/.shared-memory/backups}"
BACKUP_RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-14}"
# The framework's own logs: credential + gateway audit trails, dreaming metrics,
# daily logs. Captured by default — they exist nowhere else, and the monitor
# reads this directory to surface warnings.
BACKUP_INCLUDE_LOGS="${BACKUP_INCLUDE_LOGS:-1}"
LOG_DIR="${SHARED_MEMORY_LOG_DIR:-$HOME/.shared-memory/logs}"
BACKUP_LOCKFILE="${BACKUP_LOCKFILE:-$HOME/.shared-memory/backup.lock}"
# Quiesce dead-man TTL: the gateway defaults to 900s if omitted in the body, but
# backup.sh explicitly passes this value (default 120s) so an abandoned quiesce
# resumes promptly. The fence is held across the drain, re-armed, and held through
# the dumps until resume. Must stay above the dump duration so the fence does not
# lapse before the re-arm or before dumps finish. A 202 comes only if the lock
# connection failed.
BACKUP_QUIESCE_MAX_SECONDS="${BACKUP_QUIESCE_MAX_SECONDS:-120}"
BACKUP_DRAIN_MAX_SECONDS="${BACKUP_DRAIN_MAX_SECONDS:-120}"
BACKUP_DRAIN_POLL_SECONDS="${BACKUP_DRAIN_POLL_SECONDS:-2}"
BACKUP_QUIESCE_REQUIRED="${BACKUP_QUIESCE_REQUIRED:-0}"
BACKUP_ADMIN_TOKEN="${BACKUP_ADMIN_TOKEN:-}"
PG_PASSWORD="${PG_PASSWORD:-}"
NEO4J_PASSWORD="${NEO4J_PASSWORD:-}"
PREFIX="sm-backup"

command -v "$DOCKER"   >/dev/null || die "'$DOCKER' not found"
command -v python3     >/dev/null || die "python3 not found (needed for JSON parsing)"
command -v sha256sum   >/dev/null || die "sha256sum not found"

# Empty on a miss, a parse error, or a genuinely absent key. Callers must treat that as unknown, never as false or zero. A JSON bool is printed as text because Python's False is not the JSON spelling.
json_get() { python3 -c 'import sys,json
try:
    d=json.load(sys.stdin)
    for k in sys.argv[1].split("."):
        d=d.get(k,{}) if isinstance(d,dict) else {}
    if isinstance(d, bool):
        print(str(d).lower())
    else:
        print(d if isinstance(d,(int,float,str)) else "")
except Exception:
    print("")' "$1" 2>/dev/null; }

dcurl() { curl -s --max-time 15 "$@"; }
# The handshake blocks for the whole drain. The 15s client timed out first, so backups ran unquiesced whenever a dream was in flight.
qcurl() { curl -s --max-time "$(( BACKUP_QUIESCE_MAX_SECONDS + 30 ))" "$@"; }

# Token and both passwords stay off the host's argv. `docker exec -e` is visible in ps for the whole dump; --env-file is not.
# Create the 0700 directory as a bare statement. Inside `$(...)` the assignments die with the subshell, the trap sees empty paths, and the token files leak in /tmp.
_SECRETS_DIR=""
_AUTH_HEADER_FILE=""
_NEO4J_ENV_FILE=""
_PG_ENV_FILE=""
init_secrets_dir() {
  [[ -n "$_SECRETS_DIR" ]] && return 0
  _SECRETS_DIR="$(mktemp -d)"
  chmod 700 "$_SECRETS_DIR"
  _AUTH_HEADER_FILE="$_SECRETS_DIR/auth-header"
  _NEO4J_ENV_FILE="$_SECRETS_DIR/neo4j.env"
  _PG_ENV_FILE="$_SECRETS_DIR/pg.env"
  printf 'Authorization: Bearer %s\n' "$BACKUP_ADMIN_TOKEN" > "$_AUTH_HEADER_FILE"
  printf 'NEO4J_PASSWORD=%s\n' "$NEO4J_PASSWORD" > "$_NEO4J_ENV_FILE"
  printf 'PGPASSWORD=%s\n' "$PG_PASSWORD" > "$_PG_ENV_FILE"
  chmod 600 "$_AUTH_HEADER_FILE" "$_NEO4J_ENV_FILE" "$_PG_ENV_FILE"
}
cleanup_secrets_dir() {
  [[ -n "$_SECRETS_DIR" ]] && rm -rf "$_SECRETS_DIR"
  _SECRETS_DIR=""; _AUTH_HEADER_FILE=""; _NEO4J_ENV_FILE=""; _PG_ENV_FILE=""
}

# Defined before the trap. Under `set -u`, a signal in the gap would make resume() read an unbound QUIESCED and abort instead of releasing the fence.
QUIESCED=0
# Which of the three skip reasons happened. The old message folded "no token" and "unreachable" into one string. Defined here so `set -u` cannot trip the trap.
QUIESCE_SKIP_REASON=""

# One trap for the whole script. Both cleanups no-op if they never started, so --dry-run is safe too.
on_exit() { resume || ylw "  ! failed to resume gateway in exit trap — quiesce will auto-resume on TTL"; cleanup_secrets_dir; }
trap on_exit EXIT INT TERM

# Three different failures, named in QUIESCE_SKIP_REASON: no token, curl failed, or 401/403 (token present but not admin).
# >>> QUIESCE_FN
quiesce() {
  if [[ -z "$BACKUP_ADMIN_TOKEN" ]]; then
    QUIESCE_SKIP_REASON="no admin token — BACKUP_ADMIN_TOKEN is unset; mint one with bootstrap_tokens.sh --add (role=admin) and set it in shared-memory/.env"
    return 1
  fi
  local resp code body
  if ! resp="$(qcurl -w $'\n%{http_code}' -X POST "$GATEWAY_URL/admin/backup" \
    -H "@$_AUTH_HEADER_FILE" -H 'Content-Type: application/json' \
    -d "{\"state\":\"quiesce\",\"max_seconds\":$BACKUP_QUIESCE_MAX_SECONDS}")"; then
    QUIESCE_SKIP_REASON="gateway unreachable at $GATEWAY_URL — check it is running (systemctl --user status hive-mind-gateway.service) and that GATEWAY_URL is correct"
    return 1
  fi
  code="$(tail -n1 <<<"$resp")"; body="$(sed '$d' <<<"$resp")"
  case "$code" in
    200) QUIESCED=1; grn "  ✓ quiesced — client writes shed, daemons fenced" ;;
    202) QUIESCED=1; ylw "  ! quiesced — lock connection failed; daemons not fenced ($(json_get reason <<<"$body"))" ;;
    401) QUIESCE_SKIP_REASON="BACKUP_ADMIN_TOKEN was rejected (HTTP 401 — invalid or expired); re-mint it with bootstrap_tokens.sh"; return 1 ;;
    403) QUIESCE_SKIP_REASON="BACKUP_ADMIN_TOKEN lacks the admin role (HTTP 403) — re-run bootstrap_tokens.sh --add with role=admin for this token"; return 1 ;;
    "")  QUIESCE_SKIP_REASON="gateway unreachable at $GATEWAY_URL (no HTTP response)"; return 1 ;;
    *)   QUIESCE_SKIP_REASON="quiesce request returned HTTP $code from $GATEWAY_URL"; ylw "  ! quiesce request returned HTTP $code"; return 1 ;;
  esac
  return 0
}
# <<< QUIESCE_FN
resume() {
  [[ "$QUIESCED" -eq 1 ]] || return 0
  QUIESCED=0
  dcurl --fail -X POST "$GATEWAY_URL/admin/backup" \
    -H "@$_AUTH_HEADER_FILE" -H 'Content-Type: application/json' \
    -d '{"state":"resume"}' >/dev/null 2>&1
}

# Drain via GET /admin/outbox. The backup token is confined to /admin/*, so a telemetry poll is always 403 and can only time out. Do not default a missing outbox.pending to 0: that printed "drained" while Neo4j was still behind. A 403 body is printed once so a pre-0.9.92 gateway is not mistaken for a missing key.
drain_outbox() {
  local waited=0 pend warned=0
  while (( waited < BACKUP_DRAIN_MAX_SECONDS )); do
    local tel; tel="$(dcurl "$GATEWAY_URL/admin/outbox" \
      -H "@$_AUTH_HEADER_FILE")" || break
    pend="$(json_get outbox.pending <<<"$tel")"
    if [[ -z "$pend" ]]; then
      if (( warned == 0 )); then
        warned=1
        ylw "  ! outbox.pending absent from $GATEWAY_URL/admin/outbox — cannot tell whether the outbox is drained; polling on"
        local msg; msg="$(json_get message <<<"$tel")"
        [[ -z "$msg" ]] && msg="$(json_get error <<<"$tel")"
        msg="${msg//[[:cntrl:]]/}"
        [[ -n "$msg" ]] && ylw "    $msg"
      fi
    elif [[ "$pend" == "0" ]]; then
      grn "  ✓ outbox drained"; return 0
    fi
    sleep "$BACKUP_DRAIN_POLL_SECONDS"; waited=$(( waited + BACKUP_DRAIN_POLL_SECONDS ))
  done
  ylw "  ! outbox not fully drained after ${BACKUP_DRAIN_MAX_SECONDS}s — proceeding (restore self-heals on replay)"
}

# Passwords go through --env-file, not `docker exec -e`, which stays visible in ps on the gateway host for the whole dump. The username is not a secret and stays on argv.
neo4j_count() {  # $1 = cypher count query → integer (or empty)
  $DOCKER exec --env-file "$_NEO4J_ENV_FILE" "$NEO4J_CONTAINER" \
    cypher-shell -u "$NEO4J_USER" --format plain "$1" 2>/dev/null | tail -n1
}

dump_postgres() {  # $1 = dest path
  $DOCKER exec --env-file "$_PG_ENV_FILE" "$PG_CONTAINER" \
    pg_dump -U "$PG_USER" -Fc "$PG_DB" > "$1.tmp" 2>/dev/null \
    && mv "$1.tmp" "$1" || { rm -f "$1.tmp"; return 1; }
}

# Count TOC entries with the container's pg_restore. A host `command -v` always failed and every manifest recorded 0. The archive is on the host, so it is piped in; --list needs no credentials.
pgdump_toc() {  # $1 = path to a .pgdump file → TOC entry count on stdout, or empty on failure
  $DOCKER exec -i "$PG_CONTAINER" pg_restore --list < "$1" 2>/dev/null | grep -cvE '^;|^$'
}

# Resolve Neo4j's configured import dir (where APOC writes) so we read the export
# from the right place regardless of the deployment's server.directories.import.
resolve_import_dir() {
  local d
  d="$($DOCKER exec --env-file "$_NEO4J_ENV_FILE" "$NEO4J_CONTAINER" \
    cypher-shell -u "$NEO4J_USER" --format plain \
    "SHOW SETTINGS YIELD name,value WHERE name='server.directories.import' RETURN value" \
    2>/dev/null | tail -n +2 | tr -d '"' | tail -1)"
  if   [[ -z "$d"   ]]; then echo "$NEO4J_IMPORT_DIR"          # query failed → fallback
  elif [[ "$d" == /* ]]; then echo "$d"                       # absolute path
  else echo "/var/lib/neo4j/$d"; fi                           # relative to neo4j home
}

dump_neo4j() {  # $1 = dest path (.cypher.gz)
  local fname="${PREFIX}-export.cypher" idir
  idir="$(resolve_import_dir)"
  # APOC writes into the container's import dir; stream it out and gzip, then clean up.
  $DOCKER exec --env-file "$_NEO4J_ENV_FILE" "$NEO4J_CONTAINER" \
    cypher-shell -u "$NEO4J_USER" --format plain \
    "CALL apoc.export.cypher.all('$fname', {format:'cypher-shell'}) YIELD file RETURN file" \
    >/dev/null 2>&1 || return 1
  $DOCKER exec "$NEO4J_CONTAINER" cat "$idir/$fname" 2>/dev/null | gzip > "$1.tmp" || { rm -f "$1.tmp"; return 1; }
  $DOCKER exec "$NEO4J_CONTAINER" rm -f "$idir/$fname" >/dev/null 2>&1
  [[ -s "$1.tmp" ]] || { rm -f "$1.tmp"; return 1; }
  mv "$1.tmp" "$1"
}

# ── Modes ────────────────────────────────────────────────────────────────────
do_dry_run() {
  init_secrets_dir   # bare statement, not $(...) — see the QF-1 comment above
  echo "Shared Memory — backup DRY RUN (no writes, no quiesce)"; echo
  local pgsize nodes rels
  pgsize="$($DOCKER exec --env-file "$_PG_ENV_FILE" "$PG_CONTAINER" \
    psql -U "$PG_USER" -d "$PG_DB" -tAc "SELECT pg_size_pretty(pg_database_size('$PG_DB'))" 2>/dev/null)"
  nodes="$(neo4j_count 'MATCH (n) RETURN count(n)')"
  rels="$(neo4j_count 'MATCH ()-[r]->() RETURN count(r)')"
  printf '  Postgres DB size : %s\n' "${pgsize:-unknown}"
  printf '  Neo4j nodes/rels : %s / %s\n' "${nodes:-?}" "${rels:-?}"
  echo
  mkdir -p "$BACKUP_DIR"
  local free count total
  free="$(df -h "$BACKUP_DIR" | awk 'NR==2{print $4}')"
  count="$(find "$BACKUP_DIR" -name "${PREFIX}-*.manifest.json" 2>/dev/null | wc -l | tr -d ' ')"
  total="$(du -sh "$BACKUP_DIR" 2>/dev/null | awk '{print $1}')"
  printf '  Backup dir       : %s\n' "$BACKUP_DIR"
  printf '  Free space       : %s\n' "${free:-?}"
  printf '  Existing sets    : %s (using %s)\n' "$count" "${total:-0}"
  printf '  Retention        : %s days\n' "$BACKUP_RETENTION_DAYS"
  echo; grn "Dry run complete — no changes made."
}

do_verify() {
  local manifest
  if [[ -n "$VERIFY_TARGET" ]]; then
    manifest="$BACKUP_DIR/${VERIFY_TARGET%.manifest.json}.manifest.json"
  else
    manifest="$(find "$BACKUP_DIR" -name "${PREFIX}-*.manifest.json" 2>/dev/null | sort | tail -n1)"
  fi
  [[ -f "$manifest" ]] || die "no manifest found to verify (looked in $BACKUP_DIR)"
  echo "Verifying: $(basename "$manifest")"
  local base; base="${manifest%.manifest.json}"
  local fail=0

  # 1. sha256 of each artifact matches the manifest
  local pg_sha neo_sha
  pg_sha="$(json_get pg_sha256    < "$manifest")"
  neo_sha="$(json_get neo4j_sha256 < "$manifest")"
  if [[ "$(sha256sum "$base.pgdump"     | awk '{print $1}')" == "$pg_sha"  ]]; then grn "  ✓ pgdump sha256 OK"; else red "  ✗ pgdump sha256 MISMATCH"; fail=1; fi
  if [[ "$(sha256sum "$base.cypher.gz"  | awk '{print $1}')" == "$neo_sha" ]]; then grn "  ✓ cypher.gz sha256 OK"; else red "  ✗ cypher.gz sha256 MISMATCH"; fail=1; fi

  # 2. structural integrity
  if gzip -t "$base.cypher.gz" 2>/dev/null; then grn "  ✓ cypher.gz gzip integrity OK"; else red "  ✗ cypher.gz corrupt"; fail=1; fi
  local logs_sha_m; logs_sha_m="$(json_get logs_sha256 < "$manifest")"
  if [[ -n "$logs_sha_m" ]]; then
    if [[ ! -f "$base.logs.tar.gz" ]]; then
      red "  ✗ manifest claims a logs artifact but $base.logs.tar.gz is missing"; fail=1
    elif [[ "$(sha256sum "$base.logs.tar.gz" | awk '{print $1}')" == "$logs_sha_m" ]]; then
      grn "  ✓ logs archive sha256 OK"
    else
      red "  ✗ logs archive sha256 MISMATCH"; fail=1
    fi
  else
    # Absence is normal: every set written before logs were captured has none.
    echo "  i no logs artifact in this set (predates log capture, or disabled)"
  fi

  # Same container pg_restore as the manifest. A host check never found the tool, so this cross-check never ran. An absent manifest count is unknown, not a mismatch.
  local live_toc manifest_toc
  live_toc="$(pgdump_toc "$base.pgdump")"
  manifest_toc="$(json_get pg_toc_entries < "$manifest")"
  if [[ "$live_toc" =~ ^[0-9]+$ ]]; then
    # A recorded 0 is the old host-side fallback, not a real empty archive. Treating it as observed would mismatch every set written before the container count.
    if [[ -n "$manifest_toc" && "$manifest_toc" != "0" ]]; then
      if [[ "$live_toc" == "$manifest_toc" ]]; then
        grn "  ✓ pgdump archive readable, TOC entries $live_toc (matches manifest)"
      else
        red "  ✗ pgdump TOC entries $live_toc, manifest recorded $manifest_toc — MISMATCH"; fail=1
      fi
    else
      grn "  ✓ pgdump archive readable via container pg_restore, TOC entries $live_toc (manifest predates a working count — nothing to cross-check)"
    fi
  else
    red "  ✗ pgdump archive unreadable (container pg_restore --list failed)"; fail=1
  fi

  # Informational only. An unquiesced backup is still restorable; the mismatch shows up here instead of only after restore.
  local quiesced quiesce_mode
  quiesced="$(json_get quiesced < "$manifest")"
  quiesce_mode="$(json_get quiesce_mode < "$manifest")"
  case "$quiesced" in
    true)  grn "  i quiesced at backup time (${quiesce_mode:-full drain})" ;;
    false) ylw "  i NOT quiesced at backup time (${quiesce_mode:-unquiesced}) — a daemon may have written during the dump" ;;
    *)     ylw "  i quiesce state unknown (manifest predates this field)" ;;
  esac

  echo
  [[ "$fail" -eq 0 ]] && { grn "Backup set VERIFIED."; return 0; } || die "Backup set FAILED verification."
}

do_backup() {
  init_secrets_dir   # bare statement, not $(...) — see the QF-1 comment above;
                     # the script-wide `trap on_exit` already installed covers
                     # cleanup, nothing further to install here.
  mkdir -p "$BACKUP_DIR"
  local ts name base
  ts="$(date +%Y%m%d-%H%M%S)"; name="${PREFIX}-${ts}"; base="$BACKUP_DIR/$name"
  echo "Shared Memory — backup → $base.*"

  local initial_quiesced=0
  local gen_before="" held_before="" reading1_ok=0
  local rearm_code="" rearm_gen="" rearm_ok=0
  local gen_after="" held_after="" reading2_ok=0

  # Quiesce (best-effort unless required).
  if quiesce; then
    initial_quiesced="$QUIESCED"
    drain_outbox
    # Reading 1: after drain, before re-arm
    local outbox_before
    if outbox_before="$(dcurl "$GATEWAY_URL/admin/outbox" -H "@$_AUTH_HEADER_FILE" 2>/dev/null)"; then
      held_before="$(json_get lock_held <<<"$outbox_before")"
      gen_before="$(json_get quiesce_generation <<<"$outbox_before")"
      if [[ -n "$held_before" && -n "$gen_before" ]]; then
        reading1_ok=1
      fi
    fi

    # Re-arm dead-man timer before dumps
    local rearm_resp rearm_body
    if rearm_resp="$(qcurl -w $'\n%{http_code}' -X POST "$GATEWAY_URL/admin/backup" \
        -H "@$_AUTH_HEADER_FILE" -H 'Content-Type: application/json' \
        -d "{\"state\":\"quiesce\",\"max_seconds\":$BACKUP_QUIESCE_MAX_SECONDS}" 2>/dev/null)"; then
      rearm_code="$(tail -n1 <<<"$rearm_resp")"
      rearm_body="$(sed '$d' <<<"$rearm_resp")"
      rearm_gen="$(json_get quiesce_generation <<<"$rearm_body")"
      if [[ "$rearm_code" == "200" && -n "$rearm_gen" && "$rearm_gen" == "$gen_before" ]]; then
        rearm_ok=1
      fi
    fi
  else
    if [[ "$BACKUP_QUIESCE_REQUIRED" == "1" ]]; then die "quiesce required but unavailable: ${QUIESCE_SKIP_REASON:-reason unknown}"; fi
    ylw "  ! proceeding WITHOUT quiesce (${QUIESCE_SKIP_REASON:-reason unknown}) — online dumps, restore self-heals"
  fi

  # Counts captured under quiesce for the manifest.
  local nodes rels; nodes="$(neo4j_count 'MATCH (n) RETURN count(n)')"; rels="$(neo4j_count 'MATCH ()-[r]->() RETURN count(r)')"

  # Dump Postgres FIRST (source of truth + outbox), then Neo4j.
  dump_postgres "$base.pgdump"   || die "pg_dump failed"
  grn "  ✓ postgres dumped"
  dump_neo4j    "$base.cypher.gz" || die "neo4j APOC export failed (is NEO4J_apoc_export_file_enabled=true?)"
  grn "  ✓ neo4j dumped"

  if [[ "$initial_quiesced" -eq 1 ]]; then
    # Reading 2: after dumps, before resume
    local outbox_after
    if outbox_after="$(dcurl "$GATEWAY_URL/admin/outbox" -H "@$_AUTH_HEADER_FILE" 2>/dev/null)"; then
      held_after="$(json_get lock_held <<<"$outbox_after")"
      gen_after="$(json_get quiesce_generation <<<"$outbox_after")"
      if [[ -n "$held_after" && -n "$gen_after" ]]; then
        reading2_ok=1
      fi
    fi
  fi

  resume || ylw "  ! failed to resume gateway — quiesce will auto-resume on TTL"   # release the quiesce as early as possible — dumps are done

  # Determine quiesced state and mode according to evidence
  local was_quiesced=0 quiesce_mode=""
  if [[ "$initial_quiesced" -eq 1 ]]; then
    if [[ "$reading1_ok" -ne 1 || "$reading2_ok" -ne 1 ]]; then
      was_quiesced=0
      quiesce_mode="fence_unknown"
      ylw "  ! fence unknown — /admin/outbox reading empty or failed; quiesce state cannot be verified"
    elif [[ "$held_before" == "true" && "$held_after" == "true" && "$rearm_ok" -eq 1 && "$gen_before" == "$gen_after" ]]; then
      was_quiesced=1
      quiesce_mode="full"
      grn "  ✓ quiesce fence held throughout dump (generation $gen_before)"
    else
      was_quiesced=0
      quiesce_mode="lost_during_dump"
      ylw "  ! fence lost during dump — lock lapsed or generation changed ($gen_before -> rearm:${rearm_gen:-?} -> $gen_after); daemons may have written during the dump (check BACKUP_QUIESCE_MAX_SECONDS)"
    fi
  fi

  # With BACKUP_QUIESCE_REQUIRED=1, a false result is not promoted: only the newest failed pair is kept
  if [[ "$BACKUP_QUIESCE_REQUIRED" == "1" && "$was_quiesced" -ne 1 ]]; then
    local failed_pg="$BACKUP_DIR/${PREFIX}-failed-latest.pgdump"
    local failed_neo="$BACKUP_DIR/${PREFIX}-failed-latest.cypher.gz"
    rm -f "$failed_pg" "$failed_neo"
    mv "$base.pgdump" "$failed_pg"
    mv "$base.cypher.gz" "$failed_neo"
    red "  ✗ quiesce required but fence failed (${quiesce_mode:-unquiesced}) — backup not promoted"
    red "    newest failed pair kept at: $failed_pg and $failed_neo"
    exit 1
  fi

  # Manifest LAST — its presence marks the set complete (verify keys off it).
  local pg_sha neo_sha pg_toc
  # Logs are the fourth artifact. Without them a restored host has the corpus and nothing for the monitor to warn from. Opt out with BACKUP_INCLUDE_LOGS=0 when audit trails must not leave the host.
  logs_sha=""; logs_bytes=""
  if [[ "$BACKUP_INCLUDE_LOGS" == "1" && -d "$LOG_DIR" ]]; then
    if tar czf "$base.logs.tar.gz" -C "$(dirname "$LOG_DIR")" "$(basename "$LOG_DIR")" 2>/dev/null; then
      logs_sha="$(sha256sum "$base.logs.tar.gz" | awk '{print $1}')"
      logs_bytes="$(stat -c%s "$base.logs.tar.gz" 2>/dev/null || echo '')"
      grn "  ✓ logs captured ($(du -h "$base.logs.tar.gz" | awk '{print $1}'))"
    else
      # Never fatal: the corpus is the thing that cannot be reconstructed. A
      # missing logs artifact is recorded as absent, which restore reads the same
      # way it reads a set written before this existed.
      ylw "  ! could not capture $LOG_DIR — continuing without it"
      rm -f "$base.logs.tar.gz"
    fi
  fi

  pg_sha="$(sha256sum "$base.pgdump"    | awk '{print $1}')"
  neo_sha="$(sha256sum "$base.cypher.gz" | awk '{print $1}')"
  pg_toc="$(pgdump_toc "$base.pgdump")"
  [[ "$pg_toc" =~ ^[0-9]+$ ]] || { ylw "  ! could not list pgdump TOC via the container — recording pg_toc_entries as null (sha256/gzip integrity still validated)"; pg_toc=""; }
  python3 - "$base.manifest.json" <<PY
import json, sys
json.dump({
  "name": "$name", "created": "$(date -Iseconds)",
  "pg_db": "$PG_DB",
  "pg_file": "$name.pgdump", "pg_sha256": "$pg_sha",
  "pg_toc_entries": int("$pg_toc") if "$pg_toc" else None,
  "neo4j_file": "$name.cypher.gz", "neo4j_sha256": "$neo_sha",
  "neo4j_nodes": "${nodes:-}", "neo4j_rels": "${rels:-}",
  "quiesced": bool($was_quiesced),
  "quiesce_mode": "$quiesce_mode" or None,
  "logs_file": "$name.logs.tar.gz" if "$logs_sha" else None,
  "logs_sha256": "$logs_sha" or None,
  "logs_bytes": int("$logs_bytes") if "$logs_bytes" else None,
}, open(sys.argv[1], "w"), indent=2)
PY
  grn "  ✓ manifest written"

  # Retention — only ever touches our own prefix, older than N days.
  local pruned=0
  while IFS= read -r f; do rm -f "$f"; pruned=$((pruned+1)); done < <(
    find "$BACKUP_DIR" -maxdepth 1 -name "${PREFIX}-*" -type f -mtime +"$BACKUP_RETENTION_DAYS" 2>/dev/null)
  (( pruned > 0 )) && ylw "  ! pruned $pruned file(s) older than ${BACKUP_RETENTION_DAYS}d"

  echo; grn "Backup complete: $name (nodes=${nodes:-?} rels=${rels:-?})"
}

# ── Single-instance lock + dispatch ──────────────────────────────────────────
mkdir -p "$(dirname "$BACKUP_LOCKFILE")"
exec 9>"$BACKUP_LOCKFILE" || die "cannot open lockfile $BACKUP_LOCKFILE"
if ! flock -n 9; then die "another backup is already running (lock: $BACKUP_LOCKFILE)"; fi

case "$MODE" in
  dry-run) do_dry_run ;;
  verify)  do_verify ;;
  backup)  do_backup ;;
esac
