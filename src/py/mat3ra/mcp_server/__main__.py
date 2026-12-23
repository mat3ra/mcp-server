import sys

from . import examples, resources  # noqa: F401
from .credentials import credential_source
from .domain_verification import DomainVerification
from .server import app

TRANSPORT_BY_MODE = {"stdio": "stdio", "http": "streamable-http"}

app.add_platform_tools()
credential_source.register_tools(app)
credential_source.register_routes(app)
DomainVerification.from_environment().register_routes(app)
mode = sys.argv[1] if len(sys.argv) > 1 else "stdio"
app.run(transport=TRANSPORT_BY_MODE[mode])
