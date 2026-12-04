#!/bin/bash
# Copies each path content.yml lists into the package under its destination folder, and each repository's commit into
# .commits, as JupyterLite's scripts/build.sh builds its content. A pull request (GITHUB_HEAD_REF) takes each
# repository's branch of the same name when there is one. Files kept in Git LFS stay pointers, so a source never
# lists a file stored in Git LFS: only text sources are read.
set -euo pipefail

REPOSITORY_ROOT_PATH="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CONTENT_LIST_PATH="$REPOSITORY_ROOT_PATH/content.yml"
CONTENT_PATH="$REPOSITORY_ROOT_PATH/src/py/mat3ra/mcp_server/content"
CLONE_ROOT_PATH="$(mktemp -d)"

rm -rf "$CONTENT_PATH" && mkdir -p "$CONTENT_PATH"
source_count=$(yq '.sources | length' "$CONTENT_LIST_PATH")
for ((source_index = 0; source_index < source_count; source_index++)); do
  repository=$(yq ".sources[$source_index].repository" "$CONTENT_LIST_PATH")
  branch=$(yq ".sources[$source_index].branch" "$CONTENT_LIST_PATH")
  repository_name=${repository#*/}
  if [ -n "${GITHUB_HEAD_REF:-}" ]; then
    # Exit 2: no such branch. Any other failure stops the build rather than falling back to the listed branch.
    branch_status=0
    git ls-remote --exit-code "https://github.com/$repository" "refs/heads/$GITHUB_HEAD_REF" >/dev/null || branch_status=$?
    if [ "$branch_status" = 0 ]; then branch=$GITHUB_HEAD_REF; elif [ "$branch_status" != 2 ]; then exit "$branch_status"; fi
  fi
  clone_path="$CLONE_ROOT_PATH/$repository_name"
  GIT_LFS_SKIP_SMUDGE=1 git clone --quiet --depth 1 --branch "$branch" "https://github.com/$repository" "$clone_path"
  while IFS= read -r path; do
    destination_path="$CONTENT_PATH/$(yq ".sources[$source_index].paths[\"$path\"]" "$CONTENT_LIST_PATH")"
    mkdir -p "$(dirname "$destination_path")" && cp -rL "$clone_path/$path" "$destination_path"
  done < <(yq ".sources[$source_index].paths | keys | .[]" "$CONTENT_LIST_PATH")
  commit=$(git -C "$clone_path" rev-parse HEAD)
  echo "$repository_name $commit" >> "$CONTENT_PATH/.commits"
  echo "$repository_name $branch at $commit"
done
