"""Offline checks: plugin loads like in Dify, parameters map correctly, errors read well."""

import json

import pytest

from convertapi_client import (
    ConvertApiClient,
    ConvertApiError,
    InputFile,
    normalize_format,
    parse_parameters_json,
)
from tool_runtime import build_fields

TOOLS = [
    "convert_file",
    "office_to_pdf",
    "image_to_pdf",
    "pdf_to_word",
    "pdf_to_excel",
    "pdf_to_powerpoint",
    "pdf_to_image",
    "pdf_to_text",
    "pdf_to_pdfa",
    "merge_pdf",
    "split_pdf",
    "rotate_pdf",
    "delete_pages",
    "flatten_pdf",
    "protect_pdf",
    "unprotect_pdf",
    "compress_pdf",
    "ocr_pdf",
    "text_watermark_pdf",
    "image_watermark_pdf",
]


def test_plugin_loads_like_dify(registration):
    assert registration.configuration.name == "convertapi"
    assert registration.get_tool_provider_cls("convertapi") is not None
    provider = registration.tools_configuration[0]
    assert [t.identity.name for t in provider.tools] == TOOLS
    for name in TOOLS:
        assert registration.get_tool_cls("convertapi", name) is not None, name
    creds = {c.name: c for c in provider.credentials_schema}
    assert creds["api_token"].required is True
    assert creds["region"].default == "global"


def test_ocr_language_codes_match_api(registration):
    """The OCR language dropdown must use the API's BCP 47 codes (not fa/ua/zh-cn)."""
    provider = registration.tools_configuration[0]
    ocr = next(t for t in provider.tools if t.identity.name == "ocr_pdf")
    language = next(p for p in ocr.parameters if p.name == "language")
    codes = {o.value for o in language.options}
    assert {"fr", "uk", "zh-Hans", "zh-Hant"} <= codes
    assert not ({"fa", "ua", "zh-cn", "zh-tw"} & codes)


def test_watermark_tool_has_required_second_file(registration):
    """The image watermark tool must expose a required ImageFile input."""
    provider = registration.tools_configuration[0]
    wm = next(t for t in provider.tools if t.identity.name == "image_watermark_pdf")
    image_file = next(p for p in wm.parameters if p.name == "image_file")
    assert str(image_file.type) .endswith("file") and image_file.required is True


class FakeResponse:
    def __init__(self, status, body):
        self.status_code = status
        self._body = body

    def json(self):
        if self._body is None:
            raise ValueError("no json")
        return self._body


class FakeSession:
    def __init__(self, response):
        self.response = response
        self.calls = []

    def post(self, url, **kwargs):
        self.calls.append((url, kwargs))
        return self.response

    def get(self, url, **kwargs):
        self.calls.append((url, kwargs))
        return self.response


def client(response, region="global"):
    session = FakeSession(response)
    return ConvertApiClient({"api_token": "secret-token-value", "region": region}, session), session


PDF = InputFile("a.pdf", b"%PDF-1.4", "application/pdf")


def test_request_shape_single_file():
    c, s = client(FakeResponse(200, {"ConversionCost": 1, "Files": [
        {"FileName": "a.docx", "FileExt": "docx", "FileSize": 3, "FileData": "YWJj"}]}))
    result = c.convert("PDF", ".docx", [PDF], {"PageRange": "1-2"})
    url, kwargs = s.calls[0]
    assert url == "https://v2.convertapi.com/convert/pdf/to/docx"
    assert kwargs["headers"]["Authorization"] == "Bearer secret-token-value"
    assert kwargs["data"] == {"PageRange": "1-2", "StoreFile": "false"}
    assert kwargs["files"][0][0] == "File"
    assert result.files[0].content == b"abc" and result.conversion_cost == 1


def test_request_shape_merge_and_region():
    c, s = client(FakeResponse(200, {"Files": [{"FileName": "m.pdf", "FileData": "YQ=="}]}), "eu")
    c.convert("pdf", "merge", [PDF, PDF], {})
    url, kwargs = s.calls[0]
    assert url == "https://eu-v2.convertapi.com/convert/pdf/to/merge"
    assert [f[0] for f in kwargs["files"]] == ["Files[0]", "Files[1]"]


def test_request_shape_extra_files_image_watermark():
    c, s = client(FakeResponse(200, {"Files": [{"FileName": "wm.pdf", "FileData": "YQ=="}]}))
    logo = InputFile("logo.png", b"\x89PNG", "image/png")
    c.convert("pdf", "image-watermark", [PDF], {"Opacity": "50"}, {"ImageFile": logo})
    url, kwargs = s.calls[0]
    assert url == "https://v2.convertapi.com/convert/pdf/to/image-watermark"
    fields = [f[0] for f in kwargs["files"]]
    assert fields == ["File", "ImageFile"]
    assert kwargs["files"][1][1][0] == "logo.png"
    assert kwargs["data"] == {"Opacity": "50", "StoreFile": "false"}


@pytest.mark.parametrize(
    "status,body,expected",
    [
        (401, {"Code": 4013, "Message": "User credentials are invalid"}, "rejected the token"),
        (402, {"Code": 4020, "Message": "No conversions left"}, "no conversions left"),
        (404, None, "no converter for this format pair"),
        (400, {"Code": 4000, "Message": "Parameter validation error.",
               "InvalidParameters": {"PageRange": ["Bad range"]}}, "PageRange: Bad range"),
        (503, None, "server error"),
        (500, {"Code": 5001, "Message": "Conversion failed. Invalid pages range."}, "Check the file and the parameters"),
    ],
)
def test_error_messages(status, body, expected):
    c, _ = client(FakeResponse(status, body))
    with pytest.raises(ConvertApiError) as err:
        c.convert("pdf", "docx", [PDF])
    assert expected in str(err.value)
    assert "secret-token-value" not in str(err.value)


def test_build_fields_preserves_passwords_but_trims_others():
    fields = build_fields(
        {"page_range": " 1-3 ", "password": "  s3cret  ", "user_password": " p@ss ", "extra_parameters": ""},
        {"page_range": "PageRange", "password": "Password", "user_password": "UserPassword"},
    )
    assert fields["PageRange"] == "1-3"
    # Passwords must reach the API exactly as typed, spaces included.
    assert fields["Password"] == "  s3cret  "
    assert fields["UserPassword"] == " p@ss "


def test_pdf_to_image_tiff_multipage_through_tool(registration, monkeypatch):
    """PDF to Image must send MultiPage=false for TIFF, overridable, and nothing for JPG."""
    import tool_runtime
    from convertapi_client import ConversionResult, OutputFile

    captured: dict = {}

    class FakeClient:
        def __init__(self, credentials, session=None):
            pass

        def convert(self, source, target, files, parameters=None, extra_files=None):
            captured["target"] = target
            captured["fields"] = dict(parameters or {})
            return ConversionResult(files=[OutputFile(f"demo.{target}", target, 4, b"II*\x00")], conversion_cost=1)

    monkeypatch.setattr(tool_runtime, "ConvertApiClient", FakeClient)

    from dify_plugin.entities.tool import ToolRuntime

    cls = registration.get_tool_cls("convertapi", "pdf_to_image")

    class FakeFile:
        filename = "demo.pdf"
        extension = ".pdf"
        mime_type = "application/pdf"
        blob = b"%PDF-1.4"

    def run(params):
        captured.clear()
        inst = cls(runtime=ToolRuntime(credentials={"api_token": "x"}, user_id="t", session_id="t"), session=None)
        list(inst._invoke({"input_file": FakeFile(), **params}))
        return captured

    assert run({"output_format": "tiff"})["fields"].get("MultiPage") == "false"
    assert run({"output_format": "tiff", "extra_parameters": '{"MultiPage": true}'})["fields"].get("MultiPage") == "true"
    jpg = run({"output_format": "jpg"})
    assert jpg["target"] == "jpg" and "MultiPage" not in jpg["fields"]


def test_missing_token_and_bad_region():
    with pytest.raises(ConvertApiError, match="token is missing"):
        ConvertApiClient({})
    with pytest.raises(ConvertApiError, match="Unknown region"):
        ConvertApiClient({"api_token": "x", "region": "mars"})


def test_format_and_extra_parameters_validation():
    assert normalize_format(" .DOCX ") == "docx"
    with pytest.raises(ConvertApiError):
        normalize_format("../etc")
    assert parse_parameters_json('{"PageRange": "1-3", "Pdfa": true, "Timeout": 60.0}') == {
        "PageRange": "1-3", "Pdfa": "true", "Timeout": "60"}
    for bad in ["[1]", "{not json", json.dumps({"Token": "x"}), json.dumps({"Files[0]": "x"})]:
        with pytest.raises(ConvertApiError):
            parse_parameters_json(bad)
