from pathlib import Path

import mat3ra.notebooks as notebooks
from mcp.server.fastmcp.resources import TextResource

from .server import app

MIME_TYPE_BY_SUFFIX = {".md": "text/markdown", ".py": "text/x-python"}


def create_resource(path: str) -> TextResource:
    """
    Returns the file at path in mat3ra-notebooks as the resource mat3ra://<path>, titled by its first heading.
    """
    return TextResource(
        uri=f"mat3ra://{path}",
        title=notebooks.get_title(path) or None,
        mime_type=MIME_TYPE_BY_SUFFIX[Path(path).suffix],
        text=notebooks.TEXT_BY_PATH[path],
    )


for file_path in notebooks.TEXT_BY_PATH:
    app.add_resource(create_resource(file_path))
