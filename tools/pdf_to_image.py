from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from tool_runtime import run_conversion


class PdfToImageTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        image_format = str(tool_parameters.get("output_format") or "jpg").strip().lower()
        if image_format not in {"jpg", "png", "webp", "tiff"}:
            image_format = "jpg"
        # pdf/to/tiff defaults MultiPage=true (one combined TIFF); this tool returns
        # one image per page, so force a file per page unless the user overrides it.
        static_fields = {"MultiPage": "false"} if image_format == "tiff" else None
        yield from run_conversion(
            self,
            tool_parameters,
            action="pdf_to_image",
            target_format=image_format,
            allowed_sources={"pdf"},
            field_mapping={
                "page_range": "PageRange",
                "image_resolution": "ImageResolution",
                "password": "Password",
            },
            static_fields=static_fields,
        )
