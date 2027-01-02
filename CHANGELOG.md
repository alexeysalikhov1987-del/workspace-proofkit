# Changelog

## Unreleased

- Test the offline core on Python 3.11 through 3.14 in Linux CI. Verify source checksums and compare trial output with the documented JSON report.
- Added separate FFmpeg and ffprobe availability checks to the ffmpeg and media suites. The frame check now rejects counts such as 125 that previously matched 25.
- Use the disposable trial or a fresh installation prefix for the updated verifier. The installer preserves existing files.
- Added a disposable Linux trial with a JSON result and optional FFmpeg checks.
- Fixed trial launches from another directory with a relative TMPDIR or a CDPATH that printed a path before the JSON report.

## 0.1.0-rc.1 (pre-release)

- Introduced an isolated core for Linux with an explicit destination and a preview mode.
- Separated eight optional installation profiles from offline verification.
- Added local skill examples, planning notes and JSON checks for installation integrity.
- Added synthetic integration tests and a read-only CI definition.
- Kept document, code indexing, media and audit adapters optional. Live integration coverage depends on the selected environment.
