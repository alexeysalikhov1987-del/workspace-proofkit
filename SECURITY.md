# Security and privacy

Run the kit as an unprivileged user in a trusted, disposable Linux environment. It is an installer and a set of checks, not a sandbox. Keep the installation prefix outside repositories, shared directories and synchronized folders. Use an empty private directory with mode 0700 or let the installer create one.

The default install copies an explicit file list and performs local tests. It does not configure services or require account credentials. Verification uses temporary fixtures, a temporary HOME and a restricted environment. The JSON report omits paths and process output. Installer errors and third-party logs may still contain paths or package details. Review logs before sharing.

Optional provisioning can fetch code from PyPI, npm, GitHub and browser distribution servers. Installers and package lifecycle scripts can execute code with your permissions and see inherited settings. Run them without credentials. Disable network access at the environment boundary when a task requires isolation. Telemetry flags and offline browser contexts alone cannot enforce that boundary.

Graph extraction stages selected code locally. Ignore rules and filename and content filters are best effort. Work only on a trusted, stable source directory that you have permission to index. Do not include secrets. Local indexes can contain source-derived information. Do not share the cache or planning notes. Treat untrusted documents and media as potentially unsafe and isolate their parsers.

The manifest detects accidental changes relative to a local baseline. It cannot authenticate an untrusted release. Release archives are currently unsigned.

For sensitive findings, use a private reporting channel agreed with the maintainer. If no such channel exists, request one without revealing details. Never attach credentials, private project files or exploit material to a public issue.
