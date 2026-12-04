import sys

from . import job, library, material  # noqa: F401
from .credentials import credential_source
from .server import app

TRANSPORT_BY_MODE = {"stdio": "stdio", "http": "streamable-http"}

credential_source.register_tools(app)
library.add_pages()
mode = sys.argv[1] if len(sys.argv) > 1 else "stdio"
app.run(transport=TRANSPORT_BY_MODE[mode])
