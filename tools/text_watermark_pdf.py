from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from tool_runtime import run_conversion


class TextWatermarkPdfTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        yield from run_conversion(
            self,
            tool_parameters,
            action="text_watermark_pdf",
            target_format="text-watermark",
            allowed_sources={"pdf"},
            field_mapping={
                "text": "Text",
                "style": "Style",
                "font_size": "FontSize",
                "font_color": "FontColor",
                "opacity": "Opacity",
                "rotate": "Rotate",
                "page_range": "PageRange",
                "password": "Password",
            },
        )
