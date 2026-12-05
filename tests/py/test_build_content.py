import build_content
import jupytext
import pytest
from build_content import convert_notebooks, copy_source

SOURCE = {"repository": "mat3ra/api-examples", "branch": "main"}
OVERLAP_CASES = [
    {"served_as": "made", "served_as_names": ["made"]},
    {"served_as": "made/specific_examples", "served_as_names": ["made"]},
    {"served_as": "made", "served_as_names": ["made/specific_examples"]},
]
NOTEBOOK_LINK_CASES = [
    {"text": "[slab](create_slab.ipynb)", "markdown": "[slab](create_slab.md)"},
    {"text": "[slab](../made/create_slab.ipynb#top)", "markdown": "[slab](../made/create_slab.md#top)"},
    {
        "text": "[slab](https://example.com/create_slab.ipynb)",
        "markdown": "[slab](https://example.com/create_slab.ipynb)",
    },
]


@pytest.mark.parametrize("case", OVERLAP_CASES)
def test_copy_source_overlap(case, tmp_path, monkeypatch):
    monkeypatch.setattr(build_content.Repo, "clone_from", lambda *arguments, **keywords: None)
    monkeypatch.delenv("GITHUB_HEAD_REF", raising=False)
    source = {**SOURCE, "folders": [{"path": "other/materials_designer", "served_as": case["served_as"]}]}

    with pytest.raises(SystemExit) as error:
        copy_source(source, tmp_path, case["served_as_names"])
    assert str(error.value) == f"content.yml: '{case['served_as']}' is served twice or overlaps another entry"


@pytest.mark.parametrize("case", NOTEBOOK_LINK_CASES)
def test_convert_notebooks(case, tmp_path):
    jupytext.write(jupytext.reads(case["text"], fmt="md"), tmp_path / "notebook.ipynb")

    convert_notebooks(tmp_path)

    assert [path.name for path in tmp_path.iterdir()] == ["notebook.md"]
    assert (tmp_path / "notebook.md").read_text(encoding="utf-8") == f"{case['markdown']}\n"
