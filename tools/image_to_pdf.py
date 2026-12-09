from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from tool_runtime import run_conversion


class ImageToPdfTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        yield from run_conversion(
            self,
            tool_parameters,
            action="image_to_pdf",
            target_format="pdf",
            allowed_sources={"bmp", "gif", "heic", "heif", "jpg", "png", "svg", "tiff", "webp"},
            source_aliases={"jpeg": "jpg", "tif": "tiff"},
            field_mapping={
                "page_size": "PageSize",
                "page_orientation": "PageOrientation",
                "pdfa": "Pdfa",
            },
        )
