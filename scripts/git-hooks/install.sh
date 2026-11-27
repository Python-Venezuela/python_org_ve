#!/bin/sh
# Copy the tracked commit-msg hook into this clone's .git/hooks directory.
#
# .git/hooks is not part of the repository, so a fresh clone has no hook
# until this runs. Cursor Cloud Agents point core.hooksPath at their own
# dispatcher and then chain to .git/hooks before they append the co-author
# trailer. Installing the hook is still what a normal local git uses. The
# pull-request workflow is what rejects a commit the hook could not clean.

set -eu

cd "$(git rev-parse --show-toplevel)"

common=$(git rev-parse --git-common-dir)
case $common in
    /*) ;;
    *) common="$(pwd)/$common" ;;
esac

mkdir -p "$common/hooks"
cp scripts/git-hooks/commit-msg "$common/hooks/commit-msg"
chmod +x "$common/hooks/commit-msg"

printf '%s\n' "Installed commit-msg into $common/hooks/commit-msg"

configured=$(git config --get core.hooksPath || true)
if [ -n "$configured" ]; then
    printf '%s\n' "core.hooksPath is $configured"
    printf '%s\n' "If that directory is Cursor's dispatcher, it runs this hook and then writes the co-author trailer again."
fi
