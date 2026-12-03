import sys

from . import auth, job, material  # noqa: F401
from .server import app

TRANSPORT_BY_MODE = {"stdio": "stdio", "http": "streamable-http"}

mode = sys.argv[1] if len(sys.argv) > 1 else "stdio"
app.run(transport=TRANSPORT_BY_MODE[mode])
