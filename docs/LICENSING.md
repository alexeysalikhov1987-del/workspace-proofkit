# License and dependency review

## Project status

Workspace Proofkit code and documentation are available under the [MIT License](../LICENSE). Retain the copyright and permission notice in copies or substantial portions. Third-party components have their own licensing terms.

## External software

The source archive includes no downloaded dependency trees, upstream skill packs, binaries, model weights, media or browser distributions. Core uses Python's standard library and Bash. The optional profiles install or invoke independent tools. They keep their own terms. The following inventory links to upstream projects for review. It is not a complete license clearance for a binary distribution or all transitive dependencies.

| Area | Upstream review points |
| --- | --- |
| Documents | [MarkItDown](https://github.com/microsoft/markitdown) and [Docling](https://github.com/docling-project/docling) list MIT. Check [Docling Core](https://github.com/docling-project/docling-core), [Docling Parse](https://github.com/docling-project/docling-parse), [pdfplumber](https://github.com/jsvine/pdfplumber), [pypdfium2](https://github.com/pypdfium2-team/pypdfium2), [Pillow](https://github.com/python-pillow/Pillow) and [pandas](https://github.com/pandas-dev/pandas) separately. [Tesseract](https://github.com/tesseract-ocr/tesseract) lists Apache-2.0. Language data is external. |
| Graph | Review the exact [graphifyy](https://pypi.org/project/graphifyy/) package and parser dependencies before installation. The adapter depends on a version-specific ignore API. |
| Media | [FFmpeg](https://github.com/FFmpeg/FFmpeg/blob/master/LICENSE.md) licensing varies with build flags. Review [yt-dlp](https://github.com/yt-dlp/yt-dlp), [yt-dlp-ejs](https://pypi.org/project/yt-dlp-ejs/) and [HyperFrames](https://github.com/heygen-com/hyperframes) separately, including bundled components. |
| Browser | [Playwright](https://github.com/microsoft/playwright) lists Apache-2.0. Check [Playwright CLI](https://www.npmjs.com/package/@playwright/cli), [skills](https://github.com/vercel-labs/skills) and Chromium notices separately. |
| Audit | [Agnix](https://github.com/agent-sh/agnix) lists MIT and Apache-2.0. Inspect [Promptfoo](https://github.com/promptfoo/promptfoo), [Hono](https://github.com/honojs/hono) and [Plugin Eval](https://github.com/openai/plugins/tree/main/plugins/plugin-eval) at the installed revisions. No general license is assumed for the plugins collection. |
| Montage | [OpenMontage](https://github.com/OpenMontageInc/OpenMontage) lists AGPL-3.0. Review [Remotion licensing](https://www.remotion.dev/docs/license) for your organization and use case. Do not bundle these checkouts with the core. |
| Package check | [Paperclip](https://github.com/paperclipai/paperclip) lists MIT. Only package presence is tested. |
| Optional references | [Ponytail](https://github.com/DietrichGebert/ponytail) and [Superpowers](https://github.com/obra/superpowers) list MIT. Keep notices with any future copies. |
| CI | [Checkout](https://github.com/actions/checkout) is used by the offline core workflow on GitHub Actions. |

Exact direct version selections are in install.py. Review those revisions again before release. Dependency resolution can change between installations. Save resolved locks, package notices and any build-specific information privately before deciding whether to distribute a prepared environment.
