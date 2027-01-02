# Workspace Proofkit

**Check what a Linux workspace can actually do before starting a task.**

A command can be on PATH while its browser is missing, its OCR language is unavailable or its video encoder cannot produce a readable file. Proofkit installs a small set of local helpers and runs tests against synthetic inputs. Each requested suite returns a JSON report and an exit status.

**v0.1.0-rc.1 · Pre-release** | [MIT license](LICENSE) | [Security](SECURITY.md) | [Contributing](CONTRIBUTING.md)

The [Linux CI workflow](https://github.com/alexeysalikhov1987-del/workspace-proofkit/actions/workflows/check.yml) runs 27 offline core tests on Python 3.11, 3.12, 3.13 and 3.14. The standalone FFmpeg check also passed. All eight optional profiles are **experimental**. Their complete installations have not been verified. In particular, the first browser trial could not start because the Chromium executable was missing.

Workspace Proofkit is an independent project. External tools retain their [own licenses](docs/LICENSING.md).

## Try it without a permanent install

[Download the main branch](https://github.com/alexeysalikhov1987-del/workspace-proofkit/archive/refs/heads/main.zip) · [View the trial script](try.sh) · [Report a trial result](https://github.com/alexeysalikhov1987-del/workspace-proofkit/issues/new?title=Linux%20trial%20%E2%80%93%20&body=Linux%20distribution%20and%20version%3A%0APython%20version%3A%0ACommand%20%28bash%20try.sh%20or%20bash%20try.sh%20--ffmpeg%29%3A%0AResult%20%28ok%20or%20failing%20check%20names%29%3A%0AWhat%20was%20unclear%20or%20unexpected%3F%0A%0APlease%20omit%20full%20logs%2C%20usernames%2C%20paths%2C%20tokens%20and%20private%20files.%20For%20security%20issues%2C%20see%20SECURITY.md.)

On Linux, unpack the main branch and open a terminal in the extracted directory. You need Python 3.11+, Bash and standard shell utilities. The trial is available on **main**. The earlier v0.1.0-rc.1 archive has the manual quick start below.

```bash
bash try.sh
```

Look for `"ok": true` in the JSON output. The script uses a temporary home, performs the core checks and cleans up on exit. It downloads no packages and sends no report. It requires no API key or administrator access.

If FFmpeg and ffprobe are already installed, try `bash try.sh --ffmpeg`. This also generates a one-second test clip, checks the frame count and decodes it. A failed check produces a nonzero exit code. For help, see [how to read the checks](#read-a-report).

**Help test Linux compatibility.** We welcome results from minimal Linux images and distributions other than Ubuntu, especially where a tool is missing. Check [existing issues](https://github.com/alexeysalikhov1987-del/workspace-proofkit/issues) first. Share your distribution, Python version and failed check names, or tell us what made setup confusing. Omit full logs, private paths and credentials. Follow [SECURITY.md](SECURITY.md) for sensitive findings.

## Install the offline core

Use Linux with Python 3.11 or newer, Bash, standard shell utilities and a trusted PATH. Start in the unpacked source directory. No API key, account, system installation or model call is needed.

```bash
python3 -IB install.py --dry-run
python3 -IB install.py
source "$HOME/.local/share/workspace-proofkit/env.sh"
python3 -IB "$WPK/verify.py"
```

The installer creates a private directory under your home and runs the core checks. It leaves shell startup files, agent settings and other projects alone. Source the activation script in each new Bash session. The five skills live under `$WPK/skills`. Read them directly or register selected directories using your agent's normal configuration.

For a disposable trial that leaves no installation behind, use a temporary home in a subshell.

```bash
(
  set -eu
  scratch=$(mktemp -d)
  trap 'rm -rf -- "$scratch"' EXIT
  export HOME="$scratch"
  python3 -IB install.py --prefix "$scratch/kit"
  source "$scratch/kit/env.sh"
  wpk-plan
  python3 -IB "$WPK/verify.py"
)
```

## Read a report

The default suite checks the installed file manifest, executable bits, five skill headers, Bash activation and planning command. A successful core run makes no claim about optional tools. The report lists each selected suite and its checks. Missing files, failed checks and unknown suites return a nonzero exit status.

For a complete example see [the sample report](docs/core-report.json). Try an additional offline test when FFmpeg and ffprobe are on PATH.

```bash
python3 -IB "$WPK/verify.py" --suite ffmpeg
```

The test creates a one-second 320×240 clip, requires exactly 25 frames and decodes the output. Temporary files are removed at exit.

| If this check is false | What to check first |
| --- | --- |
| `ffmpeg-on-path` or `ffprobe-on-path` | The named executable was not found on PATH. Check that your FFmpeg package includes both tools and that they are executable in the same shell. |
| `generate` | Check FFmpeg's lavfi color source and MPEG-4 encoder. If generation fails, fix it before investigating probe or decode failures. |
| `probe` | With a working encoder and ffprobe, the clip must report exactly 25 frames. |
| `decode` | Check whether FFmpeg can decode MPEG-4 video. |

The two PATH checks only test availability. A command can be present and still fail. Run `bash try.sh` without `--ffmpeg` to test the core alone. To try an updated verifier without changing an older installation, run the trial from the new source directory.

## Add capabilities deliberately

Use the same prefix each time. First inspect the plan. This command makes no changes.

```bash
python3 -IB install.py --with docs,graph --dry-run
```

Optional installation runs third-party package managers and may execute upstream build scripts. Use a disposable Linux environment without credentials. Review [the dependency inventory](docs/LICENSING.md) and [operating limits](SECURITY.md) first. If you have approved the network access and package sources, run the following separately.

```bash
python3 -IB install.py --with docs,graph --allow-network
source "$HOME/.local/share/workspace-proofkit/env.sh"
python3 -IB "$WPK/verify.py" --suite docs,graph
```

| Profile | What the check exercises | Additional requirements |
| --- | --- | --- |
| core | Local installation, skill metadata and notebook | Bash and Python |
| docs | HTML conversion and OCR of a generated PDF | Python venv, pip, Tesseract with eng |
| graph | Symbol lookup in a disposable Python project | Python venv and pip |
| media | Tool versions and a video round trip | Python venv, pip, Node.js, npm, FFmpeg and ffprobe |
| browser | Browser startup and offline page title | Node.js, npm and Chromium system libraries |
| audit | Static checks of five skills and a local echo test | Git, curl, Node.js, npm, Linux x86_64 or aarch64 |
| montage | Python imports and Remotion package resolution | Git, Python venv, pip, Node.js and npm |
| paper | Package metadata without starting a service | Node.js and npm |
| guides | Local reference file presence | Git |

Use Python 3.12 and Node.js 24 as the initial targets for optional profiles. Package versions are defined in install.py. First-time dependency resolution depends on upstream availability. The full graph is not locked. The ffmpeg suite requires system tools only and is available through verify.py without installing media.

## Work with the helpers

- Run `wpk-plan` in a project directory to create or reopen task_plan.md, progress.md and findings.md under a per-directory key in `~/.local/state/workspace-proofkit`.
- Run `wpk-graph "symbol"` from one authorized source directory after adding graph. Use `--status` to check cache freshness. The index lives in `~/.cache/workspace-proofkit/graph`.
- Run `wpk-pdf input.pdf new-output --lang eng` after adding docs. Use `--ocr` to force OCR. The destination must be new. Compare output to the source before relying on tables or scanned numbers.
- In the audit profile use `plugin-eval analyze "$WPK/skills/wpk-code" --format json`. This wrapper only accepts analysis and rejects metric packs.

## Maintenance

Run `bash tests/ci.sh` for the offline test suite. CI also compares the output of `bash try.sh` with [the sample report](docs/core-report.json) and verifies the files listed in SHA256SUMS. After an intentional edit, run `sha256sum path/to/file` and update that entry in SHA256SUMS. Add entries for new source files and remove entries for deleted ones. Check the result with `sha256sum --check --strict --quiet SHA256SUMS`. For repeated use, review [the contributor guide](CONTRIBUTING.md) and [maintenance workflow](docs/MAINTENANCE.md).

Reinstalling identical core files is supported. A differing local file or an unmanaged nonempty directory stops installation. Choose a fresh prefix for a new version. After an interrupted optional install, inspect install.json in the prefix for the last requested batch and rerun verification. This file records provisioning outcomes, not verification results.

To retire an installation, close the activated shell and remove only the dedicated prefix after checking its contents. Review any private notes and graph cache separately. Keep notes you still need.
