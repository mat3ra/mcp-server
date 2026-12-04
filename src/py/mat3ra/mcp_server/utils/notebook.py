import json


def get_python_block(source: str) -> str:
    """
    Returns Python source in a Markdown fence.
    """
    return f"```python\n{source}\n```"


def get_cell_text(cell: dict) -> str:
    """
    Returns a markdown cell as it is, a code cell in a Python fence.
    """
    source = "".join(cell["source"])
    return source if cell["cell_type"] == "markdown" else get_python_block(source)


def read_notebook(notebook: str) -> str:
    """
    Returns the notebook as Markdown. Blank cells are left out.
    """
    cells = [cell for cell in json.loads(notebook)["cells"] if "".join(cell["source"]).strip()]
    return "\n\n".join(get_cell_text(cell) for cell in cells)
