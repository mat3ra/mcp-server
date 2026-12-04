#!/bin/bash
# Copies the paths content.yml lists into the package, each under its repository's name with the commit in .commit,
# as JupyterLite's scripts/build.sh builds its content. A pull request (GITHUB_HEAD_REF) takes each repository's
# branch of the same name when there is one. Files kept in Git LFS stay pointers: only text files are served.
set -euo pipefail

REPOSITORY_ROOT_PATH="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CONTENT_LIST_PATH="$REPOSITORY_ROOT_PATH/content.yml"
CONTENT_PATH="$REPOSITORY_ROOT_PATH/src/py/mat3ra/mcp_server/content"
CLONE_ROOT_PATH="$(mktemp -d)"

rm -rf "$CONTENT_PATH"
source_count=$(yq '.sources | length' "$CONTENT_LIST_PATH")
for ((source_index = 0; source_index < source_count; source_index++)); do
  repository=$(yq ".sources[$source_index].repository" "$CONTENT_LIST_PATH")
  ref=$(yq ".sources[$source_index].ref" "$CONTENT_LIST_PATH")
  repository_name=${repository#*/}
  if [ -n "${GITHUB_HEAD_REF:-}" ]; then
    # Exit 2: no such branch. Any other failure stops the build rather than falling back to the listed ref.
    ref_status=0
    git ls-remote --exit-code "https://github.com/$repository" "refs/heads/$GITHUB_HEAD_REF" >/dev/null || ref_status=$?
    if [ "$ref_status" = 0 ]; then ref=$GITHUB_HEAD_REF; elif [ "$ref_status" != 2 ]; then exit "$ref_status"; fi
  fi
  clone_path="$CLONE_ROOT_PATH/$repository_name"
  GIT_LFS_SKIP_SMUDGE=1 git clone --quiet --depth 1 --revision "$ref" "https://github.com/$repository" "$clone_path"
  while IFS= read -r path; do
    mkdir -p "$(dirname "$CONTENT_PATH/$repository_name/$path")"
    cp -r "$clone_path/$path" "$CONTENT_PATH/$repository_name/$path"
  done < <(yq ".sources[$source_index].paths[]" "$CONTENT_LIST_PATH")
  commit=$(git -C "$clone_path" rev-parse HEAD)
  echo "$commit" > "$CONTENT_PATH/$repository_name/.commit"
  echo "$repository_name $ref at $commit"
done
