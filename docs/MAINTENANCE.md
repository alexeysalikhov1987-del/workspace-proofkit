# Maintainer workflow

## Review a change

Start with the patch and its regression test. Check whether it changes the core manifest, writes outside the prefix, introduces a new network call or enables a background service. Review both clean installation and retry behavior. Compare the selected suites before and after the patch on the same image.

For assisted review in Codex, provide only the authorized diff, synthetic fixtures and a redacted report. Ask for the smallest failing test, the affected code paths and a proposed fix. A maintainer checks the evidence and decides whether to merge. No model is called by the kit or its CI workflow.

## Prepare a release

1. Confirm rights for first-party code and document upstream changes. Review every added source, dependency and install hook. Keep the MIT notice with each distribution.
2. Run the core tests on clean Linux installations. Test each advertised optional profile in a separate disposable environment. Keep unsuccessful checks visible.
3. Inspect the file list and metadata. Exclude credentials, environment files, private notes, indexes, logs, caches, downloaded tools and previous Git history.
4. Create an archive from an explicit source allowlist. Check hashes, unpack into a new directory and run the README quick start. Confirm that the published version matches the tested files.
5. Record affected profiles, supported platforms, known limitations and migration instructions in the changelog. Request a human release decision.

## Evidence to collect

Track distinct external problem reports, reproducible fixes, accepted contributions and releases. Keep a record of the test cases that caught a regression. If a funded model-assisted workflow is later enabled, measure reviewed changes, confirmed defects, accepted test suggestions and actual cost per reviewed change. Do not infer adoption from downloads or internal test counts alone.
