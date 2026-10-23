#!/bin/sh
# Reference copy of the sandbox used for all calibration runs (unprivileged user + mount namespace).
# Paths are those of the original machine: the repo lived at /workspace/longhaul-prep and agent work dirs under
# $LONGHAUL_TOOLS/trajwork (default /workspace/tools/trajwork). Adapt both mount targets before use.
# usage: isolate.sh <workdir> <cmd...>
# Runs cmd in a private mount namespace where /workspace/longhaul-prep (gold patches, tests, full git history)
# and all other trajwork dirs are hidden; only <workdir> stays visible under /workspace/tools/trajwork.
W="$1"; shift
exec unshare -r -m sh -c '
  set -e; W="$0"
  name=$(basename "$W"); stash=/workspace/tools/.isolate_stash_$$
  mkdir -p "$stash"; mount --bind "$W" "$stash"
  mount -t tmpfs none /workspace/longhaul-prep
  mount -t tmpfs none /workspace/tools/trajwork
  mkdir -p "/workspace/tools/trajwork/$name"; mount --bind "$stash" "/workspace/tools/trajwork/$name"
  cd "/workspace/tools/trajwork/$name"; exec "$@"' "$W" "$@"
