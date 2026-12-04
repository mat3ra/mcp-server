#!/bin/bash
# Copies each folder content.yml lists into the package's content folder under its `served_as` name, and writes
# content/sources.txt: one line per repository, its name and the commit the folders were copied from. JupyterLite's
# scripts/build.sh builds its content the same way. On a pull request (GITHUB_HEAD_REF set), a repository's branch
# with the pull request's branch name is used when it exists. Files stored in Git LFS are copied as pointers, so
# content.yml never lists a folder of them.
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
  while IFS=$'\t' read -r path served_as; do
    mkdir -p "$(dirname "$CONTENT_PATH/$served_as")" && cp -rL "$clone_path/$path" "$CONTENT_PATH/$served_as"
  done < <(yq ".sources[$source_index].folders[] | .path + \"\t\" + .served_as" "$CONTENT_LIST_PATH")
  commit=$(git -C "$clone_path" rev-parse HEAD)
  echo "$repository_name $commit" >> "$CONTENT_PATH/sources.txt"
  echo "$repository_name $branch at $commit"
done
