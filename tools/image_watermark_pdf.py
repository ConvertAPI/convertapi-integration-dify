from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from tool_runtime import run_conversion


class ImageWatermarkPdfTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        yield from run_conversion(
            self,
            tool_parameters,
            action="image_watermark_pdf",
            target_format="image-watermark",
            allowed_sources={"pdf"},
            extra_file_params={"image_file": "ImageFile"},
            field_mapping={
                "style": "Style",
                "opacity": "Opacity",
                "scale": "Scale",
                "page_range": "PageRange",
                "password": "Password",
            },
        )
