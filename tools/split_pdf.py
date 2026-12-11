from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from tool_runtime import run_conversion


class SplitPdfTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        yield from run_conversion(
            self,
            tool_parameters,
            action="split_pdf",
            target_format="split",
            allowed_sources={"pdf"},
            field_mapping={"mode": "Mode", "value": "Value", "password": "Password"},
        )
