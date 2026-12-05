#!/usr/bin/env bash
# backup.sh - verified, rotating directory backups.
#
# Usage:
#   backup.sh -s SOURCE [-s SOURCE ...] [-d DEST] [-k KEEP] [-e PATTERN ...] [-n]
#
# Options:
#   -s SOURCE    Directory to back up. Repeatable. Required.
#   -d DEST      Directory where archives are written (default: ./backups).
#   -k KEEP      Number of archives to keep in DEST (default: 7).
#   -e PATTERN   Exclude pattern passed to tar. Repeatable.
#   -n           Dry run: print what would happen, write nothing.
#   -h           Show this help.
#
# Each run writes DEST/backup-YYYYmmdd-HHMMSS.tar.gz plus a matching
# .sha256 checksum file, then prunes archives older than the newest KEEP.
# Sources are stored as basename(SOURCE)/... relative to their parent dir.
#
# Restore:
#   mkdir /some/restore && cd /some/restore
#   tar -xzf DEST/backup-...tar.gz
#   sha256sum -c DEST/backup-...tar.gz.sha256   # optional integrity check

set -euo pipefail

SOURCES=()
EXCLUDES=()
DEST="./backups"
KEEP=7
DRY_RUN=0

log() { printf '[%s] %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$*"; }
die() { log "ERROR: $*" >&2; exit 1; }

usage() {
  awk 'NR == 1 { next }
       /^#/   { sub(/^# ?/, ""); print; next }
       { exit }' "$0"
}

prune_old_backups() {
  local files=() f
  shopt -s nullglob
  files=( "$DEST"/backup-*.tar.gz )
  shopt -u nullglob
  (( ${#files[@]} > KEEP )) || return 0
  while IFS= read -r f; do
    if (( DRY_RUN )); then
      log "Would prune $f"
    else
      log "Pruning $f"
      rm -f -- "$f" "$f.sha256"
    fi
  done < <(printf '%s\n' "${files[@]}" | sort -r | tail -n +"$((KEEP + 1))")
}

while getopts ":s:d:k:e:nh" opt; do
  case "$opt" in
    s) SOURCES+=("$OPTARG") ;;
    d) DEST="$OPTARG" ;;
    k) KEEP="$OPTARG" ;;
    e) EXCLUDES+=("$OPTARG") ;;
    n) DRY_RUN=1 ;;
    h) usage; exit 0 ;;
    :) die "option -$OPTARG requires an argument" ;;
   \?) die "unknown option: -$OPTARG (try -h)" ;;
  esac
done
shift $((OPTIND - 1))
(( $# == 0 )) || die "unexpected arguments: $*"

(( ${#SOURCES[@]} > 0 )) || { usage >&2; die "at least one -s SOURCE is required"; }
[[ $KEEP =~ ^[0-9]+$ ]] && (( KEEP >= 1 )) || die "-k KEEP must be a positive integer"
for src in "${SOURCES[@]}"; do
  [[ -d "$src" ]] || die "source is not a directory: $src"
done

DEST=$(mkdir -p "$DEST" && cd "$DEST" && pwd -P)

LOCK="$DEST/.backup.lock"
mkdir "$LOCK" 2>/dev/null || die "another backup appears to be running (lock: $LOCK)"
trap 'rmdir "$LOCK" 2>/dev/null || true' EXIT

TIMESTAMP=$(date +%Y%m%d-%H%M%S)
ARCHIVE="$DEST/backup-$TIMESTAMP.tar.gz"
[[ -e "$ARCHIVE" ]] && ARCHIVE="$DEST/backup-$TIMESTAMP-$$.tar.gz"

tar_args=( -czf "$ARCHIVE" )
for e in ${EXCLUDES[@]+"${EXCLUDES[@]}"}; do
  tar_args+=( --exclude="$e" )
done

for src in "${SOURCES[@]}"; do
  abs=$(cd "$src" && pwd -P)
  base=$(basename "$abs")
  parent=$(dirname "$abs")
  [[ "$DEST" != "$abs" ]] || die "destination cannot be the same directory as source: $DEST"
  if [[ "$DEST" == "$abs"/* ]]; then
    rel=${DEST#"$abs"}; rel=${rel#/}
    tar_args+=( --exclude="$base/$rel" )
  fi
  tar_args+=( -C "$parent" "$base" )
done

if (( DRY_RUN )); then
  log "Dry run: would create $ARCHIVE from:"
  for src in "${SOURCES[@]}"; do log "  $src"; done
  prune_old_backups
  exit 0
fi

log "Backing up ${#SOURCES[@]} source(s) to $ARCHIVE"
set +e
tar "${tar_args[@]}"
status=$?
set -e
if (( status > 1 )); then
  rm -f -- "$ARCHIVE"
  die "tar failed (exit $status)"
elif (( status == 1 )); then
  log "WARNING: some files changed while being read; archive was still written"
fi

tar -tzf "$ARCHIVE" >/dev/null 2>&1 || { rm -f -- "$ARCHIVE"; die "archive verification failed"; }
if command -v sha256sum >/dev/null 2>&1; then
  ( cd "$DEST" && sha256sum "$(basename "$ARCHIVE")" > "$(basename "$ARCHIVE").sha256" )
else
  ( cd "$DEST" && shasum -a 256 "$(basename "$ARCHIVE")" > "$(basename "$ARCHIVE").sha256" )
fi
log "Archive: $ARCHIVE ($(du -h "$ARCHIVE" | cut -f1))"

prune_old_backups
