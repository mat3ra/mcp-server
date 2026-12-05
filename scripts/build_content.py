"""
Copies each folder or file content.yml lists into the package's content folder under its served_as name, converts its
notebooks to Markdown with jupytext and writes content/sources.txt, one "<repository> <commit>" line each. On a pull
request a repository's branch of the same name is used when it exists. Git LFS files are copied as pointers.
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import jupytext
import yaml

REPOSITORY_ROOT_PATH = Path(__file__).resolve().parent.parent
CONTENT_LIST_PATH = REPOSITORY_ROOT_PATH / "content.yml"
CONTENT_PATH = REPOSITORY_ROOT_PATH / "src/py/mat3ra/mcp_server/content"
MARKDOWN_FORMAT = {"notebook_metadata_filter": "-all"}
NOTEBOOK_LINK_PATTERN = re.compile(r"(\]\((?!https?:)[^)\s]*)\.ipynb\b")
os.environ["GIT_LFS_SKIP_SMUDGE"] = "1"


def run_git(*arguments: str) -> str:
    """
    Runs git with the arguments, stopping the build if it fails; returns its output. git's own error stays on
    stderr, in the build log.
    """
    return subprocess.run(["git", *arguments], check=True, stdout=subprocess.PIPE, text=True).stdout.strip()


def get_branch(repository_url: str, branch: str) -> str:
    """
    Returns the pull request's branch if the repository has a branch of that name, otherwise branch.
    """
    head_branch = os.environ.get("GITHUB_HEAD_REF", "")
    if head_branch and run_git("ls-remote", repository_url, f"refs/heads/{head_branch}"):
        return head_branch
    return branch


def copy_source(source: dict, clone_root_path: Path, served_as_names: list[str]) -> None:
    """
    Clones the source's repository and copies each of its folders to CONTENT_PATH under its served_as name.
    """
    repository_url = f"https://github.com/{source['repository']}"
    repository_name = source["repository"].split("/")[-1]
    branch = get_branch(repository_url, source["branch"])
    clone_path = clone_root_path / repository_name
    run_git("clone", "--quiet", "--depth", "1", "--branch", branch, repository_url, str(clone_path))
    for folder in source["folders"]:
        served_as = folder["served_as"].rstrip("/")
        if any(os.path.commonpath([served_as, name]) in (served_as, name) for name in served_as_names):
            sys.exit(f"content.yml: '{served_as}' is served twice or overlaps another entry")
        served_as_names.append(served_as)
        (CONTENT_PATH / served_as).parent.mkdir(parents=True, exist_ok=True)
        # Both follow symbolic links, so a linked folder or file is served as a copy.
        if (clone_path / folder["path"]).is_dir():
            shutil.copytree(clone_path / folder["path"], CONTENT_PATH / served_as)
        else:
            shutil.copy(clone_path / folder["path"], CONTENT_PATH / served_as)
    commit = run_git("-C", str(clone_path), "rev-parse", "HEAD")
    with (CONTENT_PATH / "sources.txt").open("a") as sources_file:
        sources_file.write(f"{repository_name} {commit}\n")
    print(f"{repository_name} {branch} at {commit}")


def convert_notebooks(content_path: Path) -> None:
    """
    Replaces each notebook in content_path with its Markdown and points relative links to notebooks at the Markdown,
    since the notebooks are no longer served.
    """
    for notebook_path in sorted(content_path.rglob("*.ipynb")):
        if notebook_path.with_suffix(".md").exists():
            sys.exit(f"content: {notebook_path.with_suffix('.md')} is also a notebook's Markdown")
        jupytext.write(jupytext.read(notebook_path), notebook_path.with_suffix(".md"), fmt=MARKDOWN_FORMAT)
        notebook_path.unlink()
    for markdown_path in content_path.rglob("*.md"):
        markdown_text = markdown_path.read_text(encoding="utf-8")
        markdown_path.write_text(NOTEBOOK_LINK_PATTERN.sub(r"\1.md", markdown_text), encoding="utf-8")


def build_content() -> None:
    """
    Builds CONTENT_PATH anew from the sources of content.yml.
    """
    shutil.rmtree(CONTENT_PATH, ignore_errors=True)
    CONTENT_PATH.mkdir(parents=True)
    served_as_names: list[str] = []
    with tempfile.TemporaryDirectory() as clone_root:
        for source in yaml.safe_load(CONTENT_LIST_PATH.read_text())["sources"]:
            copy_source(source, Path(clone_root), served_as_names)
    convert_notebooks(CONTENT_PATH)


if __name__ == "__main__":
    build_content()
