#!/usr/bin/env bash
# Replaces the files of the latest build, the release on the tag rolling (build.yml's rolling job, which says when
# it runs): run in a folder with the profiles job's files, with GH_TOKEN, GH_REPO and STABLE_TAG (the pattern of a
# stable version's tag) set, and GitHub's GITHUB_SHA (the commit built), GITHUB_SERVER_URL and GITHUB_OUTPUT.
# Sets the step's output updated=true once the release holds this commit's files; a commit behind the latest
# build's leaves it as it is, without the output. The release's notes are .github/rolling-notes.md, its ${NAME}s
# filled in and its comment lines dropped.
set -euo pipefail

# the latest build's commit, if there is one yet: this commit replaces it only from at or ahead of it (or
# as main's tip, where main's history was rewritten)
rolling=$(gh api "repos/$GH_REPO/git/matching-refs/tags/rolling" \
  --jq '.[] | select(.ref == "refs/tags/rolling") | .object.sha')
if [ -n "$rolling" ]; then
  status=$(gh api "repos/$GH_REPO/compare/$rolling...$GITHUB_SHA" --jq .status)
  if [ "$status" = diverged ]; then
    main=$(gh api "repos/$GH_REPO/git/ref/heads/main" --jq .object.sha)
    [ "$main" != "$GITHUB_SHA" ] || status=ahead
  fi
  if [ "$status" != ahead ] && [ "$status" != identical ]; then
    echo "::notice::the latest build is $rolling, newer than $GITHUB_SHA ($status): leaving it as it is"
    exit 0
  fi
fi
title="Latest build ($(<version.txt))"
profiles=
while IFS=$'\t' read -r key name; do
  profiles+=$'\n'"  - $name: \`avionics-panel-ifr1-$key.mfproj\`"
done <profiles.tsv
declare -A fill=(
  [README]=$GITHUB_SERVER_URL/$GH_REPO/blob/main/README.md
  [SETUP]=$GITHUB_SERVER_URL/$GH_REPO/blob/main/docs/setup.md
  [CHECKS]=$GITHUB_SERVER_URL/$GH_REPO/blob/main/docs/checks.md
  [PROFILES]=$profiles
  [GH_REPO]=$GH_REPO
)
# the template without its comment lines, each ${NAME} replaced by its value, taken as it is (quoted, so no & in
# it stands for the match)
notes=$(sed '/^<!--.*-->$/d' "$(dirname "${BASH_SOURCE[0]}")/../rolling-notes.md")
for name in "${!fill[@]}"; do
  notes=${notes//"\${$name}"/"${fill[$name]}"}
done
if [[ $notes == *"\${"* ]]; then
  echo "::error::a \${NAME} of .github/rolling-notes.md is not filled in"
  exit 1
fi
# GitHub's latest release is this one only until a version is published (docs/development.md#releases)
published=$(gh api --paginate "repos/$GH_REPO/releases?per_page=100" \
  --jq '.[] | select(.draft == false and .prerelease == false) | .tag_name')
if grep -qE "$STABLE_TAG" <<<"$published"; then latest=false; else latest=true; fi
gh release view rolling >/dev/null 2>&1 ||
  gh release create rolling --latest="$latest" --target "$GITHUB_SHA" --title "$title" --notes "$notes"
id=$(gh api "repos/$GH_REPO/releases/tags/rolling" --jq .id)
assets() {
  gh api --paginate "repos/$GH_REPO/releases/$id/assets?per_page=100" \
    --jq '.[] | [.id, .name, .digest] | @tsv'
}
rename_asset() {
  gh api -X PATCH "repos/$GH_REPO/releases/assets/$1" -f name="$2" >/dev/null </dev/null
}
# Only manage the build's files, including retired profiles and interrupted uploads.
managed='(avionics-panel-ifr1-([a-z0-9-]+[.]mfproj|cards[.]zip)|SHA256SUMS)'
list=$(assets)
while IFS=$'\t' read -r asset name _; do
  if [[ $name =~ ^next[.]$managed$ ]]; then
    gh api -X DELETE "repos/$GH_REPO/releases/assets/$asset" </dev/null
  fi
done <<<"$list"
names=(avionics-panel-ifr1-*.mfproj avionics-panel-ifr1-cards.zip SHA256SUMS)
mkdir next
for name in "${names[@]}"; do cp "$name" "next/next.$name"; done
gh release upload rolling next/*
# Verify the entire staged set before touching any live download.
list=$(assets)
for name in "${names[@]}"; do
  hash=$(sha256sum "$name")
  digest=$(awk -F'\t' -v n="next.$name" '$2 == n { print $3 }' <<<"$list")
  if [ "$digest" != "sha256:${hash%% *}" ]; then
    echo "::error::next.$name missing or digest mismatch"
    exit 1
  fi
done
# A failed rename should not leave a mix of two builds. Undo completed renames while
# the backups are still available, each recorded first: GitHub may have applied a rename
# that it answers with an error. A rerun also repairs a network outage or a killed job.
declare -A saved=() promoted=()
restore_assets() {
  local name
  for name in "${!promoted[@]}"; do
    rename_asset "${promoted[$name]}" "next.$name" || echo "::warning::Could not unstage $name"
  done
  for name in "${!saved[@]}"; do
    rename_asset "${saved[$name]}" "$name" || echo "::warning::Could not restore $name"
  done
}
trap restore_assets EXIT
for name in "${names[@]}"; do
  new=$(awk -F'\t' -v n="next.$name" '$2 == n { print $1 }' <<<"$list")
  old=$(awk -F'\t' -v n="$name" '$2 == n { print $1 }' <<<"$list")
  if [ -n "$old" ]; then
    saved[$name]=$old
    rename_asset "$old" "previous.$old.$name"
  fi
  promoted[$name]=$new
  rename_asset "$new" "$name"
done
trap - EXIT
# Remove backups and obsolete profiles only after every replacement succeeded.
list=$(assets)
while IFS=$'\t' read -r asset name _; do
  if [[ $name =~ ^(previous[.][0-9]+[.])?$managed$ && " ${names[*]} " != *" $name "* ]]; then
    gh api -X DELETE "repos/$GH_REPO/releases/assets/$asset" </dev/null
  fi
done <<<"$list"
# the tag goes last, once every file is in place, so it never names a commit whose files are not all
# there (a failed update leaves it on the commit before, and a re-run repairs it). It names this commit
# even when main moved on during the update, as the files are this commit's: a newer commit's run waits
# for this one and moves it again, and one that fails leaves the tag on the files' commit. A ref this
# token moves starts no workflow
gh api -X PATCH "repos/$GH_REPO/git/refs/tags/rolling" -f sha="$GITHUB_SHA" -F force=true >/dev/null
gh release edit rolling --title "$title" --prerelease=false --latest="$latest" --target "$GITHUB_SHA" \
  --notes "$notes" >/dev/null
echo "updated=true" >>"$GITHUB_OUTPUT"
