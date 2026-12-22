#!/usr/bin/env bash
# A version's release, for the tag TAG (build.yml's release job, which says when it runs): run in a folder with
# the profiles job's files, with GH_TOKEN, GH_REPO, TAG and STABLE_TAG (the pattern of a stable version's tag) set,
# and GitHub's GITHUB_SHA (the commit built).
set -euo pipefail

# A stray v* tag must never sort above the published versions and become Latest.
if ! [[ ${TAG%%-*} =~ $STABLE_TAG && $TAG =~ ^[^-]+(-[a-zA-Z0-9]+([.-][a-zA-Z0-9]+)*)?$ ]]; then
  echo "::error::Expected a version tag such as v1.0.0 or v1.1.0-rc.1"
  exit 1
fi
# Resolve the full ref to a commit (including annotated tags) again before each write.
# A queued run or a rerun can outlive the tag that triggered it.
check_tag() {
  local commit
  commit=$(gh api "repos/$GH_REPO/commits/$encoded_ref" --jq .sha)
  if [ "$commit" != "$GITHUB_SHA" ]; then
    echo "::error::$TAG now names $commit, built $GITHUB_SHA"
    exit 1
  fi
}
encoded_ref=$(jq -rn --arg ref "refs/tags/$TAG" '$ref | @uri')
status=$(gh api "repos/$GH_REPO/compare/main...$GITHUB_SHA" --jq .status)
if [ "$status" != identical ] && [ "$status" != behind ]; then
  echo "::error::$TAG names $GITHUB_SHA, which is not on main ($status): no release"
  exit 1
fi
# the published versions, pre-releases aside, and this one, lowest first: a tag without a published
# release (a stray one, or one whose run failed) counts for nothing
published=$(gh api --paginate "repos/$GH_REPO/releases?per_page=100" \
  --jq '.[] | select(.draft == false and .prerelease == false) | .tag_name')
versions=$({ grep -E "$STABLE_TAG" <<<"$published" | grep -vxF "$TAG" || true; echo "$TAG"; } | sort -V)
# a pre-release is never the latest release, and a version only where none is higher, so a fix of an
# older line (v1.0.1 after v1.1.0) leaves the latest release as it is
if [[ $TAG == *-* ]]; then
  kind=(--prerelease --latest=false)
elif [ "$(tail -n 1 <<<"$versions")" = "$TAG" ]; then
  kind=(--prerelease=false --latest)
else
  kind=(--prerelease=false --latest=false)
fi
names=(avionics-panel-ifr1-*.mfproj avionics-panel-ifr1-cards.zip SHA256SUMS)
if ! gh release view "$TAG" >/dev/null 2>&1; then
  # the notes of the changes since the published version below this one; without one GitHub would start
  # them at its latest release, which can be Latest build, so the first version gets notes of its own
  previous=$(awk -v t="$TAG" '$0 == t { print p; exit } { p = $0 }' <<<"$versions")
  if [ -n "$previous" ]; then
    notes=(--generate-notes --notes-start-tag "$previous")
  else
    # its files by name, as the README's links are Latest build's
    profiles=
    while IFS=$'\t' read -r key name; do
      profiles+=$'\n'"- $name: \`avionics-panel-ifr1-$key.mfproj\`"
    done <profiles.tsv
    notes=(--notes "The first version. Its files are below, a project per profile and the cards and cheat sheets \
in \`avionics-panel-ifr1-cards.zip\`:"$'\n'"$profiles")
  fi
  check_tag
  gh release create "$TAG" --draft --verify-tag --title "$TAG" "${notes[@]}"
fi
if [ "$(gh release view "$TAG" --json isDraft --jq .isDraft)" = true ]; then
  check_tag
  gh release upload "$TAG" --clobber "${names[@]}"
  check_tag
  gh release edit "$TAG" --draft=false "${kind[@]}" >/dev/null
  exit 0
fi
# published already: by hand, before its files, or by a run of the tag before it was moved. The files it
# has must be this build's (the projects to the byte, the cards zip by its files); it gets the ones it
# lacks, and none it has is replaced, as people may have downloaded them. In published/, the files it
# will have: its own, and this build's where it lacks them
assets=$(gh release view "$TAG" --json assets --jq '.assets[].name')
missing=() differ=()
mkdir published
for name in "${names[@]}"; do
  [ "$name" != SHA256SUMS ] || continue
  if ! grep -qxF "$name" <<<"$assets"; then
    missing+=("$name")
    cp "$name" published/
    continue
  fi
  gh release download "$TAG" -p "$name" -D published
  if [[ $name == *.zip ]]; then
    python3 -c 'import sys, zipfile; a, b = (zipfile.ZipFile(p) for p in sys.argv[1:])
sys.exit(a.namelist() != b.namelist() or any(a.read(n) != b.read(n) for n in a.namelist()))' \
      "$name" "published/$name" || differ+=("$name")
  else
    cmp -s "$name" "published/$name" || differ+=("$name")
  fi
done
if [ ${#differ[@]} != 0 ]; then
  echo "::error::$TAG is published with files of another build (was the tag moved?): ${differ[*]}"
  exit 1
fi
# Check the final bytes before any repair. A matching zip by content can still have a different
# digest. Only upload this run's attested manifest, never a new, unattested one.
if grep -qxF SHA256SUMS <<<"$assets"; then
  gh release download "$TAG" -p SHA256SUMS -D published
else
  missing+=(SHA256SUMS)
  cp SHA256SUMS published/
fi
(cd published && sha256sum avionics-panel-ifr1-*.mfproj avionics-panel-ifr1-cards.zip) >expected
if ! cmp -s expected published/SHA256SUMS; then
  echo "::error::$TAG SHA256SUMS does not match the final release files, refusing repair"
  exit 1
fi
if [ ${#missing[@]} != 0 ]; then
  echo "::warning::$TAG was published before its files: adding ${missing[*]}"
  check_tag
  gh release upload "$TAG" "${missing[@]/#/published/}"
fi
