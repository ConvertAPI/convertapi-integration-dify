from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from tool_runtime import run_conversion


class PdfToPdfaTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        yield from run_conversion(
            self,
            tool_parameters,
            action="pdf_to_pdfa",
            target_format="pdfa",
            allowed_sources={"pdf"},
            field_mapping={"pdfa_version": "PdfaVersion", "password": "Password"},
        )
