# Plugin Submission

## Plugin information

- **Author**: convertapi
- **Plugin name**: convertapi
- **Version**: 0.2.0 (update from 0.1.0)
- **Source repository**: https://github.com/ConvertAPI/convertapi-integration-dify
- **Contact**: support@convertapi.com

## Submission type

- [ ] New plugin
- [x] Version update

## What changed

This update, by us at ConvertAPI (https://www.convertapi.com), grows the plugin from 7 tools to 20, covering the full PDF toolkit, and fixes the OCR language codes.

New tools (all take Dify files and return Dify files):

- **Image to PDF**: JPG, PNG, HEIC, HEIF, TIFF, WebP, GIF, BMP or SVG to PDF, with page size, orientation and optional PDF/A.
- **PDF to PowerPoint**: PDF to an editable PPTX, one slide per page.
- **PDF to Image**: render each page as JPG, PNG, WebP or TIFF at a chosen resolution (one file per page).
- **PDF to Text**: extract a PDF's text to TXT (OCR for scanned pages).
- **PDF to PDF/A**: convert to a PDF/A archival file, with a conformance-level choice.
- **Split PDF**: split by page count, by ranges, into single pages, or at bookmarks (returns multiple files).
- **Rotate PDF**: rotate pages by 90/180/270 degrees.
- **Delete PDF Pages**: remove given pages or blank pages.
- **Flatten PDF**: flatten form fields, widgets and annotations into static content.
- **Protect PDF**: encrypt with an open and/or owner password (AES-256 by default).
- **Unprotect PDF**: remove password protection given the current password.
- **Add Text Watermark** and **Add Image Watermark**: stamp text or overlay an image/logo.

Fixes and internals:

- **OCR language codes corrected** to the API's BCP 47 values: `fr` (was mislabelled `fa`), `uk` (was `ua`), `zh-Hans`/`zh-Hant` (were `zh-cn`/`zh-tw`). The previous codes are no longer valid in the API.
- The HTTP client now supports a second named file input (for the image watermark's `ImageFile`) and normalizes source-format aliases (`jpeg`→`jpg`, `tif`→`tiff`), and accepts hyphenated destination formats (e.g. `delete-pages`, `text-watermark`, `image-watermark`).

Every new tool exposes the common parameters directly and keeps the **Extra parameters (JSON)** escape hatch for the rest.

## Risk level

- [ ] Low risk
- [x] Medium risk
- [ ] High risk

The plugin processes user-uploaded files and sends them to an external service (ConvertAPI) for conversion.

## Required checks

- [x] I have read and followed the [Marketplace submission requirements](https://github.com/langgenius/dify-plugins/blob/main/docs/plugin-submission-requirements.md).
- [x] I have read and comply with the [Plugin Development Guidelines](https://docs.dify.ai/en/develop-plugin/publishing/standards/contributor-covenant-code-of-conduct).
- [x] I tested this plugin on Dify Community Edition, or documented any limitation below.
- [x] The package contains only files needed at runtime.
- [x] The package does not contain secrets, local credentials, `.env` files, `.git` directories, virtual environments, caches, logs, or IDE files.
- [x] The package does not contain executables or bundled binaries, or I explained why they are required below.
- [x] The plugin README includes setup steps, usage instructions, required APIs or credentials, connection requirements, and the source repository link.
- [x] The plugin includes `PRIVACY.md` or a hosted privacy policy, and `manifest.yaml` references it.
- [x] All user-facing text is primarily in English.

## Security and privacy notes

- File operations: the plugin reads the files passed to a tool from Dify and uploads them over HTTPS to ConvertAPI. It does not touch the local filesystem.
- Network: requests go only to fixed ConvertAPI hosts (`v2.convertapi.com` or one of the regional `*-v2.convertapi.com` hosts picked from a fixed list). There is no user-controlled URL or arbitrary URL fetching.
- Results are requested inline (`StoreFile=false`), so ConvertAPI converts in memory and does not store the files.
- The token is sent only in the `Authorization` header and is never included in messages or errors. Requests have connect and read timeouts.
- The optional "Extra parameters (JSON)" field cannot override the file, token or storage fields.

## Local validation

```
$ pytest -v            # plugin loaded with dify_plugin's PluginRegistration, as the runtime does
14 offline passed      # loads all 20 tools, request shapes, error messages, OCR-code and watermark checks
23 live passed         # against https://v2.convertapi.com (7 original + the new tools)
```

Every converter and its parameters were verified against the live ConvertAPI metadata (`/info/openapi` and `get_conversion_parameters`), not guessed. New converters were smoke-tested against the live API, including the two-file image watermark and multi-output split.

## Reviewer notes

Tested on Dify Community Edition against the live ConvertAPI API: each tool runs on real files and returns a Dify file (or files, for split and PDF-to-image), with a JSON summary. Error cases (unsupported pair, bad page range, wrong input type, invalid extra-parameters JSON, missing watermark text) fail the node with a readable message, so Dify's error handling applies.

Self-hosted note: the plugin reads input files from the Dify API, so Docker installs need `INTERNAL_FILES_URL=http://api:5001` (documented in the README).
