import json

import pytest

from mat3ra.mcp_server.utils.notebook import get_cell_text, read_notebook

CELL_TEXT_CASES = [
    {"cell": {"cell_type": "markdown", "source": ["# Title\n", "Prose."]}, "text": "# Title\nProse."},
    {"cell": {"cell_type": "code", "source": "help(create_slab)"}, "text": "```python\nhelp(create_slab)\n```"},
]
NOTEBOOK = {
    "cells": [
        {"cell_type": "markdown", "source": "# Create a slab"},
        {"cell_type": "code", "source": " \n"},
        {"cell_type": "code", "source": "help(create_slab)"},
        {"cell_type": "markdown", "source": "Prose."},
    ]
}


@pytest.mark.parametrize("case", CELL_TEXT_CASES)
def test_get_cell_text(case):
    assert get_cell_text(case["cell"]) == case["text"]


def test_read_notebook():
    assert read_notebook(json.dumps(NOTEBOOK)) == (
        "# Create a slab\n\nProse.",
        "# Create a slab\n\n```python\nhelp(create_slab)\n```\n\nProse.",
    )
