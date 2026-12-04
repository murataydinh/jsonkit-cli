# Security Policy

## Supported Versions

Security fixes are applied to the latest version on the default branch.

## Reporting a Vulnerability

Please do not report potential vulnerabilities in public issues.

Use GitHub's **Report a vulnerability** option in the repository's Security
tab to send a private report. Include the affected version or commit, steps to
reproduce the issue, expected behaviour, and any relevant impact.

Do not include live passwords, API keys, access tokens, private keys, or other
credentials in a report. Replace them with clearly fake examples.

## About JSON Redaction

The `jsonkit redact` command masks values based on object key names. It is a
convenience feature, not a complete secrets detector. It does not inspect
values and cannot guarantee that a JSON document is safe to publish. Always
review redacted output before sharing it.
