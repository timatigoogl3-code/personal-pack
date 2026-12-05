#!/usr/bin/env bash
#
# backup.sh - incremental snapshot backups with rsync.
#
# Every run creates a timestamped snapshot under DEST/snapshots/. Files that
# did not change are hardlinked to the previous snapshot, so keeping N
# snapshots costs little more than one. Old snapshots are pruned by count.
#
# Usage:
#   ./backup.sh -s ~/Documents -s ~/Projects -d /mnt/backup
#   ./backup.sh -c ./backup.env
#   ./backup.sh -n -c ./backup.env          # dry run, writes nothing
#
# Config file (sourced as bash, default: backup.env next to this script):
#   BACKUP_SOURCES=("$HOME/Documents" "$HOME/Projects")
#   BACKUP_DEST="/mnt/backup"
#   BACKUP_EXCLUDES=(".cache/" "node_modules/" "*.tmp")
#   RETENTION=14
#   LOG_DIR="$HOME/.local/state/backup"
#   EXTRA_RSYNC_ARGS=(--one-file-system)
#
# Layout of the destination:
#   DEST/snapshots/2025-01-31_120000/   one directory per run
#   DEST/latest -> snapshots/<newest>   convenience symlink
#
set -Eeuo pipefail

SCRIPT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)

# ---------------------------------------------------------------------------
# Defaults (overridden by config file, then by command line)
# ---------------------------------------------------------------------------
BACKUP_SOURCES=()
BACKUP_EXCLUDES=()
BACKUP_DEST=""
RETENTION=7
LOG_DIR=""
EXTRA_RSYNC_ARGS=()
DRY_RUN=0
CONFIG_FILE=${BACKUP_CONFIG:-$SCRIPT_DIR/backup.env}

CLI_SOURCES=()
CLI_EXCLUDES=()
CLI_DEST=""
CLI_RETENTION=""

LOG_FILE=""
LOCK_FILE=""
LOCK_DIR=""
INCOMPLETE_DIR=""
START_SECONDS=$SECONDS

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
log() {
    local level=$1 line
    shift
    line=$(printf '%s [%s] %s' "$(date '+%F %T')" "$level" "$*")
    printf '%s\n' "$line"
    if [[ -n $LOG_FILE ]]; then
        printf '%s\n' "$line" >>"$LOG_FILE"
    fi
}

info() { log INFO "$*"; }
warn() { log WARN "$*"; }
die() { log ERROR "$*"; exit 1; }

setup_logging() {
    if [[ -n $LOG_DIR ]]; then
        mkdir -p -- "$LOG_DIR"
        LOG_FILE=$LOG_DIR/backup-$(date +%F).log
    fi
}

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
usage() {
    cat <<'EOF'
Usage: backup.sh [options]

  -s, --source PATH       Directory to back up (repeatable)
  -e, --exclude PATTERN   rsync exclude pattern (repeatable)
  -d, --dest PATH         Backup destination
  -r, --retention N      Number of snapshots to keep (default: 7)
  -c, --config FILE      Config file to source (default: ./backup.env)
  -n, --dry-run          Show what would happen, write nothing
  -h, --help             Show this help

Examples:
  backup.sh -s ~/Documents -s ~/Projects -d /mnt/backup -r 14
  backup.sh -c /etc/backup.env -n

A source with a trailing slash copies its contents; without one the
directory itself is copied. The destination must not be inside a source.
EOF
}

resolve_path() {
    realpath -m -- "$1" 2>/dev/null ||
        readlink -f -- "$1" 2>/dev/null ||
        printf '%s\n' "$1"
}

parse_args() {
    while (($#)); do
        case $1 in
            -s | --source)
                [[ $# -ge 2 ]] || die "$1 needs a value"
                CLI_SOURCES+=("$2")
                shift 2
                ;;
            -e | --exclude)
                [[ $# -ge 2 ]] || die "$1 needs a value"
                CLI_EXCLUDES+=("$2")
                shift 2
                ;;
            -d | --dest)
                [[ $# -ge 2 ]] || die "$1 needs a value"
                CLI_DEST=$2
                shift 2
                ;;
            -r | --retention)
                [[ $# -ge 2 ]] || die "$1 needs a value"
                CLI_RETENTION=$2
                shift 2
                ;;
            -c | --config)
                [[ $# -ge 2 ]] || die "$1 needs a value"
                CONFIG_FILE=$2
                shift 2
                ;;
            -n | --dry-run)
                DRY_RUN=1
                shift
                ;;
            -h | --help)
                usage
                exit 0
                ;;
            *)
                die "unknown option: $1 (try --help)"
                ;;
        esac
    done
}

load_config() {
    if [[ -f $CONFIG_FILE ]]; then
        # shellcheck disable=SC1090
        source "$CONFIG_FILE"
    elif [[ $CONFIG_FILE != "$SCRIPT_DIR/backup.env" ]]; then
        die "config file not found: $CONFIG_FILE"
    fi
}

apply_overrides() {
    ((${#CLI_SOURCES[@]})) && BACKUP_SOURCES=("${CLI_SOURCES[@]}")
    ((${#CLI_EXCLUDES[@]})) && BACKUP_EXCLUDES+=("${CLI_EXCLUDES[@]}")
    [[ -n $CLI_DEST ]] && BACKUP_DEST=$CLI_DEST
    [[ -n $CLI_RETENTION ]] && RETENTION=$CLI_RETENTION
    return 0
}

validate() {
    command -v rsync >/dev/null 2>&1 || die "rsync is required but not installed"
    ((${#BACKUP_SOURCES[@]})) || die "no sources given (use -s or BACKUP_SOURCES)"
    [[ -n $BACKUP_DEST ]] || die "no destination given (use -d or BACKUP_DEST)"
    [[ $RETENTION =~ ^[0-9]+$ ]] && ((RETENTION >= 1)) ||
        die "retention must be a positive integer, got: $RETENTION"

    local src
    for src in "${BACKUP_SOURCES[@]}"; do
        [[ -e $src ]] || die "source does not exist: $src"
    done

    if ((DRY_RUN)); then
        [[ -d $BACKUP_DEST ]] || warn "destination does not exist yet: $BACKUP_DEST"
    else
        mkdir -p -- "$BACKUP_DEST" || die "cannot create destination: $BACKUP_DEST"
        [[ -w $BACKUP_DEST ]] || die "destination is not writable: $BACKUP_DEST"
    fi

    local dest_real src_real
    dest_real=$(resolve_path "$BACKUP_DEST")
    for src in "${BACKUP_SOURCES[@]}"; do
        src_real=$(resolve_path "$src")
        if [[ $dest_real == "$src_real" || $dest_real == "$src_real"/* ]]; then
            die "destination ($BACKUP_DEST) is inside source ($src); pick another destination"
        fi
    done
}

acquire_lock() {
    ((DRY_RUN)) && return 0
    if command -v flock >/dev/null 2>&1; then
        LOCK_FILE=$BACKUP_DEST/.backup.lock
        exec 9>"$LOCK_FILE"
        flock -n 9 || die "another backup is already running (lock: $LOCK_FILE)"
    else
        LOCK_DIR=$BACKUP_DEST/.backup.lock.d
        mkdir -- "$LOCK_DIR" 2>/dev/null ||
            die "another backup is already running (lock: $LOCK_DIR)"
    fi
}

release_lock() {
    if [[ -n $LOCK_DIR && -d $LOCK_DIR ]]; then
        rmdir -- "$LOCK_DIR" 2>/dev/null || true
    fi
}

cleanup() {
    local rc=$?
    trap - EXIT
    if [[ -n $INCOMPLETE_DIR && -d $INCOMPLETE_DIR ]]; then
        rm -rf -- "$INCOMPLETE_DIR"
    fi
    release_lock
    exit "$rc"
}

# ---------------------------------------------------------------------------
# Backup
# ---------------------------------------------------------------------------
latest_snapshot() {
    find "$BACKUP_DEST/snapshots" -mindepth 1 -maxdepth 1 -type d -name '20*' \
        2>/dev/null | sort | tail -n 1 || true
}

prune_snapshots() {
    local keep=$1 dry=${2:-0}
    local -a snaps=()
    [[ -d $BACKUP_DEST/snapshots ]] || return 0
    mapfile -t snaps < <(
        find "$BACKUP_DEST/snapshots" -mindepth 1 -maxdepth 1 -type d -name '20*' |
            sort -r
    )
    local count=${#snaps[@]} i
    if ((count <= keep)); then
        info "retention: $count snapshot(s), limit $keep - nothing to prune"
        return 0
    fi
    for ((i = keep; i < count; i++)); do
        if ((dry)); then
            info "dry run: would prune ${snaps[i]##*/}"
        else
            info "pruning ${snaps[i]##*/}"
            rm -rf -- "${snaps[i]}"
        fi
    done
}

run_backup() {
    local snapshots=$BACKUP_DEST/snapshots
    local snap latest link_dest final target
    snap=$(date +%Y-%m-%d_%H%M%S)
    while [[ -e $snapshots/$snap || -e $snapshots/.incomplete-$snap ]]; do
        snap=$snap-$RANDOM
    done

    latest=$(latest_snapshot)
    link_dest=""
    [[ -n $latest ]] && link_dest=$latest

    local -a rsync_args=(-aHAX --numeric-ids --delete --stats --human-readable)
    ((DRY_RUN)) && rsync_args+=(-n -v)

    local e
    if ((${#BACKUP_EXCLUDES[@]})); then
        for e in "${BACKUP_EXCLUDES[@]}"; do
            rsync_args+=(--exclude="$e")
        done
    fi
    [[ -n $link_dest ]] && rsync_args+=(--link-dest="$link_dest")
    if ((${#EXTRA_RSYNC_ARGS[@]})); then
        rsync_args+=("${EXTRA_RSYNC_ARGS[@]}")
    fi

    final=$snapshots/$snap
    if ((DRY_RUN)); then
        target=$final
        info "dry run: would create snapshot $snap"
    else
        mkdir -p -- "$snapshots"
        INCOMPLETE_DIR=$snapshots/.incomplete-$snap
        target=$INCOMPLETE_DIR
        mkdir -- "$target"
    fi

    info "sources: ${BACKUP_SOURCES[*]}"
    info "destination: $BACKUP_DEST"
    [[ -n $link_dest ]] && info "hardlinking unchanged files from: ${link_dest##*/}"

    if ! rsync "${rsync_args[@]}" -- "${BACKUP_SOURCES[@]}" "$target/"; then
        die "rsync failed; snapshot discarded"
    fi

    if ((DRY_RUN)); then
        prune_snapshots "$RETENTION" 1
        info "dry run complete in $((SECONDS - START_SECONDS))s; nothing written"
        return 0
    fi

    mv -- "$INCOMPLETE_DIR" "$final"
    INCOMPLETE_DIR=""
    ln -sfn "snapshots/$snap" "$BACKUP_DEST/latest"
    prune_snapshots "$RETENTION"

    info "snapshot complete: $final"
    info "snapshot size: $(du -sh -- "$final" | cut -f1), total: $(du -sh -- "$snapshots" | cut -f1)"
    info "finished in $((SECONDS - START_SECONDS))s"
}

main() {
    parse_args "$@"
    load_config
    apply_overrides
    validate
    setup_logging
    acquire_lock

    trap cleanup EXIT
    trap 'exit 130' INT TERM
    trap 'log ERROR "backup failed (exit $?)"' ERR

    info "backup starting (dry-run: $DRY_RUN, retention: $RETENTION)"
    run_backup
}

main "$@"
