# Working on Workspace Proofkit

Use the repository root for development. Read README.md and SECURITY.md before changing the installer. Preserve the offline default and the distinction between requested and verified profiles. Do not copy local identities, state files, generated reports or credentials into the source tree.

Keep changes focused. Start with a regression test. Use synthetic fixtures, run `bash tests/ci.sh` and record any profiles that were not exercised. Review new download sources, versions, licenses and interactions with the user's existing environment. Do not install optional profiles, start services, call a model or publish anything as part of routine verification.

The five skill files are optional examples. They only apply when explicitly selected. To work on code, use wpk-code. For local checks, use wpk-audit. For documents or media, use wpk-docs or wpk-media. For long-running work, wpk-plan stores notes outside the repository.
