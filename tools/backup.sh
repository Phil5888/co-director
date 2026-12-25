#!/usr/bin/env bash
# Backup: git push (if a remote exists), repository bundle and renders via rsync.
# Target for renders and bundle: BACKUP_DIR from film.conf (e.g. an external disk or a cloud folder).
set -u
ROOT="${FILM_ROOT:-$(cd "$(dirname "$0")/../.." && pwd)}"
[ -f "$ROOT/film.conf" ] && . "$ROOT/film.conf"
cd "$ROOT" || exit 1
rc=0
if git remote | grep -q .; then
  echo "+ git push --all"; git push --all || rc=1
else
  echo "WARNING: no git remote set up (git remote add origin <private repository>)"; rc=1
fi
if [ -n "${BACKUP_DIR:-}" ]; then
  mkdir -p "$BACKUP_DIR"
  echo "+ git bundle create $BACKUP_DIR/repo.bundle --all"; git bundle create "$BACKUP_DIR/repo.bundle" --all || rc=1
  # reference pictures are not in git
  if [ -d references ]; then echo "+ rsync -a references/ $BACKUP_DIR/references/"; rsync -a references/ "$BACKUP_DIR/references/" || rc=1; fi
  if [ -d renders ]; then echo "+ rsync -a renders/ $BACKUP_DIR/renders/"; rsync -a renders/ "$BACKUP_DIR/renders/" || rc=1; fi
else
  echo "WARNING: BACKUP_DIR is not set in film.conf, renders are not backed up"; rc=1
fi
[ $rc = 0 ] && echo "Backup ok" || echo "Backup incomplete (see warnings)"
exit $rc
