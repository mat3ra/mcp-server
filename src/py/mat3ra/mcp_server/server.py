import functools
import inspect

from mcp.server.fastmcp import FastMCP

from .auth import login
from .job import create_job, get_property, job_status, submit_job
from .material import get_material


class PlatformTool:
    """
    Runs a tool and re-raises api-client's bare BaseException as RuntimeError, which FastMCP reports as a tool error
    instead of closing the server.
    """

    def __init__(self, tool):
        functools.update_wrapper(self, tool)
        self.tool = tool

    async def __call__(self, *args, **kwargs):
        try:
            result = self.tool(*args, **kwargs)
            return await result if inspect.isawaitable(result) else result
        except BaseException as error:
            if type(error) is not BaseException:
                raise
            raise RuntimeError(str(error)) from error


app = FastMCP("mat3ra")
for tool in (login, get_material, create_job, submit_job, job_status, get_property):
    app.add_tool(PlatformTool(tool))
