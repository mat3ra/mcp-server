import os

from mcp.server.fastmcp import FastMCP

app = FastMCP(
    "mat3ra",
    instructions=(
        "To run a calculation: log in with login; find or save the material with save_material; create the job with "
        "create_job; show the user its settings and page link; submit it with submit_job; report its status with "
        "job_status; once it is finished, read the result with get_property."
    ),
    port=int(os.environ.get("FASTMCP_PORT", 8000)),
)
