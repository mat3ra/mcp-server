import json


def get_cell_text(cell: dict) -> str:
    """
    Returns a markdown cell as it is, a code cell in a Python fence.
    """
    source = "".join(cell["source"])
    return source if cell["cell_type"] == "markdown" else f"```python\n{source}\n```"


def read_notebook(notebook: str) -> tuple[str, str]:
    """
    Returns the notebook's markdown cells, then all its cells, as text. Blank cells are left out.
    """
    cells = [cell for cell in json.loads(notebook)["cells"] if "".join(cell["source"]).strip()]
    markdown = "\n\n".join(get_cell_text(cell) for cell in cells if cell["cell_type"] == "markdown")
    return markdown, "\n\n".join(get_cell_text(cell) for cell in cells)
