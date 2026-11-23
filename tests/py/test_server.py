import asyncio
from unittest.mock import MagicMock

import pytest

from mat3ra.mcp_server.server import PlatformTool

PLATFORM_TOOL_CASES = [
    {"raised": BaseException("Job is not in a submittable state"), "expected": RuntimeError},
    {"raised": KeyboardInterrupt(), "expected": KeyboardInterrupt},
]


@pytest.mark.parametrize("case", PLATFORM_TOOL_CASES)
def test_platform_tool(case):
    with pytest.raises(case["expected"]):
        asyncio.run(PlatformTool(MagicMock(side_effect=case["raised"]))())
