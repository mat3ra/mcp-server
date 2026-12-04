#!/bin/bash
# Copies each folder or file content.yml lists into the package's content folder under its served_as name, converts
# its notebooks to Markdown with jupytext and writes content/sources.txt, one "<repository> <commit>" line each. On a
# pull request a repository's branch of the same name is used when it exists. Git LFS files are copied as pointers.
set -euo pipefail

REPOSITORY_ROOT_PATH="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CONTENT_LIST_PATH="$REPOSITORY_ROOT_PATH/content.yml"
CONTENT_PATH="$REPOSITORY_ROOT_PATH/src/py/mat3ra/mcp_server/content"
CLONE_ROOT_PATH="$(mktemp -d)"
trap 'rm -rf "$CLONE_ROOT_PATH"' EXIT

rm -rf "$CONTENT_PATH" && mkdir -p "$CONTENT_PATH"
served_as_names=()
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
    # The +"..." form: macOS's bash 3.2 treats an empty array as unset under set -u.
    for earlier_served_as in ${served_as_names[@]+"${served_as_names[@]}"}; do
      if [[ "$served_as" == "$earlier_served_as" || "$served_as" == "$earlier_served_as"/* || "$earlier_served_as" == "$served_as"/* ]]; then
        echo "content.yml: '$served_as' is served twice or overlaps another entry" >&2
        exit 1
      fi
    done
    served_as_names+=("$served_as")
    mkdir -p "$(dirname "$CONTENT_PATH/$served_as")" && cp -rL "$clone_path/$path" "$CONTENT_PATH/$served_as"
  done < <(yq ".sources[$source_index].folders[] | .path + \"\t\" + .served_as" "$CONTENT_LIST_PATH")
  commit=$(git -C "$clone_path" rev-parse HEAD)
  echo "$repository_name $commit" >> "$CONTENT_PATH/sources.txt"
  echo "$repository_name $branch at $commit"
done
find "$CONTENT_PATH" -name '*.ipynb' | while IFS= read -r notebook_path; do
  [ ! -e "${notebook_path%.ipynb}.md" ] || { echo "content: ${notebook_path%.ipynb}.md is also a notebook's Markdown" >&2; exit 1; }
done
find "$CONTENT_PATH" -name '*.ipynb' -exec jupytext --quiet --to md --opt notebook_metadata_filter=-all {} +
# Relative links to a notebook would otherwise name a file that is no longer served.
find "$CONTENT_PATH" -name '*.md' -exec perl -pi -e 's/(\]\((?!https?:)[^)\s]*)\.ipynb\b/$1.md/g' {} +
find "$CONTENT_PATH" -name '*.ipynb' -delete
