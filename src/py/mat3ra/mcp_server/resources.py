import mat3ra.notebooks as notebooks

from .server import app
from .utils import create_resource

for file_path in notebooks.TEXT_BY_PATH:
    app.add_resource(create_resource(file_path))
