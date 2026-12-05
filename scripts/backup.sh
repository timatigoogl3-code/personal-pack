#!/usr/bin/env bash
#
# backup.sh - timestamped, verified, rotated tar backups.
#
# Usage:
#   backup.sh -d DEST [OPTIONS] SOURCE...
#
# Each run creates DEST/<prefix>-<timestamp>.tar.<ext>, verifies that the
# archive can be listed, writes a .sha256 next to it, points DEST/latest at
# it, and rotates out old snapshots beyond the retention count.
#
# Examples:
#   backup.sh -d /mnt/backups ~/Documents ~/Pictures
#   backup.sh -d /mnt/backups -k 14 -e '*.cache' -e node_modules ~/projects
#   backup.sh -d /mnt/backups -c zstd -n ~/Downloads   # dry run
#
# Restore a snapshot (paths are stored relative to /):
#   tar -xzf /mnt/backups/latest -C /tmp/restore
#
# Exit codes: 0 ok, 1 error, 2 usage error, 3 another run holds the lock.

set -euo pipefail

PROG=${0##*/}
PREFIX=backup
COMPRESSION=gzip
KEEP=7
DRY_RUN=0
QUIET=0
DEST=
EXCLUDES=()
SOURCES=()

usage() {
    sed -n '/^# Usage:/,/^# Exit codes/p' "$0" | sed 's/^# \{0,1\}//'
}

log() {
    (( QUIET )) && return 0
    printf '%s [%s] %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$PROG" "$*" >&2
}

die()  { printf '%s [%s] ERROR: %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$PROG" "$*" >&2; exit 1; }

while getopts ':d:e:k:c:p:qnh' opt; do
    case "$opt" in
        d) DEST=$OPTARG ;;
        e) EXCLUDES+=("$OPTARG") ;;
        k) KEEP=$OPTARG ;;
        c) COMPRESSION=$OPTARG ;;
        p) PREFIX=$OPTARG ;;
        q) QUIET=1 ;;
        n) DRY_RUN=1 ;;
        h) usage; exit 0 ;;
        :) die "option -$OPTARG requires an argument" ;;
        *) usage >&2; exit 2 ;;
    esac
done
shift $((OPTIND - 1))
SOURCES=("$@")

[[ -n $DEST ]] || { usage >&2; exit 2; }
(( ${#SOURCES[@]} > 0 )) || { usage >&2; exit 2; }
[[ $KEEP =~ ^[0-9]+$ ]] || die "-k must be a non-negative integer"
[[ $PREFIX =~ ^[A-Za-z0-9._-]+$ ]] || die "-p may only contain letters, digits, '.', '_' and '-'"

case "$COMPRESSION" in
    gzip)  EXT=.tar.gz;  COMPRESS=(gzip -c);   TEST=(gzip -t);  TAR_READ=(tar -tzf) ;;
    bzip2) EXT=.tar.bz2; COMPRESS=(bzip2 -c);  TEST=(bzip2 -t); TAR_READ=(tar -tjf) ;;
    xz)    EXT=.tar.xz;  COMPRESS=(xz -c);     TEST=(xz -t);    TAR_READ=(tar -tJf) ;;
    zstd)  EXT=.tar.zst; COMPRESS=(zstd -q -c); TEST=(zstd -q -t); TAR_READ=(tar --zstd -tf) ;;
    none)  EXT=.tar;     COMPRESS=(cat);       TEST=(true);     TAR_READ=(tar -tf) ;;
    *) die "unsupported compression '$COMPRESSION' (gzip|bzip2|xz|zstd|none)" ;;
esac

for cmd in tar "${COMPRESS[0]}" sha256sum; do
    command -v "$cmd" >/dev/null 2>&1 || die "required command not found: $cmd"
done

for src in "${SOURCES[@]}"; do
    [[ -e $src ]] || die "source does not exist: $src"
done

TIMESTAMP=$(date '+%Y%m%d-%H%M%S')
ARCHIVE="$DEST/$PREFIX-$TIMESTAMP$EXT"
CHECKSUM="$ARCHIVE.sha256"
LINK="$DEST/latest"
LOCK="$DEST/.$PREFIX.lock"

if (( DRY_RUN )); then
    log "dry run: would create $ARCHIVE"
    log "dry run: sources: ${SOURCES[*]}"
    (( ${#EXCLUDES[@]} )) && log "dry run: excludes: ${EXCLUDES[*]}"
    log "dry run: would keep the newest $KEEP snapshot(s)"
    exit 0
fi

mkdir -p -- "$DEST"

# Serialize runs into the same destination. flock is optional.
if command -v flock >/dev/null 2>&1; then
    exec 9>"$LOCK"
    if ! flock -n 9; then
        printf '%s [%s] ERROR: another backup is already running (lock: %s)\n' \
            "$(date '+%Y-%m-%d %H:%M:%S')" "$PROG" "$LOCK" >&2
        exit 3
    fi
fi

PARTIAL="$ARCHIVE.partial"
trap 'rm -f -- "$PARTIAL"' EXIT

TAR_OPTS=(--create --file - --warning=no-file-changed)
for pat in "${EXCLUDES[@]}"; do
    TAR_OPTS+=(--exclude="$pat")
done

log "backing up ${#SOURCES[@]} source(s) to $ARCHIVE"
log "sources: ${SOURCES[*]}"

# tar stores absolute paths relative to / by default, so a restore recreates
# the tree under the extraction directory.
tar "${TAR_OPTS[@]}" -- "${SOURCES[@]}" | "${COMPRESS[@]}" > "$PARTIAL"

# Verify: the compressor's own test, then a full archive listing.
"${TEST[@]}" "$PARTIAL" || die "compressed archive is corrupt: $PARTIAL"
"${TAR_READ[@]}" "$PARTIAL" >/dev/null || die "archive cannot be listed: $PARTIAL"

mv -f -- "$PARTIAL" "$ARCHIVE"
trap - EXIT

( cd -- "$DEST" && sha256sum -- "$(basename "$ARCHIVE")" > "$(basename "$CHECKSUM")" )

ln -sfn -- "$(basename "$ARCHIVE")" "$LINK"

log "created $ARCHIVE ($(du -h -- "$ARCHIVE" | cut -f1))"

# Rotation: names sort chronologically, so keep the newest $KEEP.
if (( KEEP > 0 )); then
    mapfile -t OLD < <(find "$DEST" -maxdepth 1 -type f -name "$PREFIX-*$EXT" | sort -r | tail -n +"$((KEEP + 1))")
    for path in "${OLD[@]}"; do
        f=${path##*/}
        log "rotating out $f"
        rm -f -- "$DEST/$f" "$DEST/$f.sha256"
    done
fi

log "done"
