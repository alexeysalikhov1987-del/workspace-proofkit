# Contributing

Issues and pull requests are welcome. Use these steps in a working copy of the repository.

1. Reproduce the problem with a generated input and a failing test. Record Python and Linux versions, requested profile and failing check names. Remove identifying paths.
2. Keep the patch limited to the affected path. Preserve the offline install and avoid implicit writes outside the chosen prefix.
3. Run `bash tests/ci.sh`. For an optional integration, rerun its suite in a disposable image and report any skipped tools or network restrictions.
4. Explain the behavior change, tests, privacy implications and any upstream version or license change. Include only code you have permission to contribute.

For an issue, describe the expected result, the actual result and a minimal local reproduction. For security reports follow SECURITY.md. Do not include home directories, account names, service tokens or complete logs.
