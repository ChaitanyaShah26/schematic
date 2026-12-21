# Security policy

## Supported versions

Only the latest release of schematic receives fixes.

## Reporting a vulnerability

Please do not open a public issue. Use GitHub's private vulnerability reporting
(**Security > Report a vulnerability** on the repository page), or email [hello@chaitanyashah.is-a.dev](mailto:hello@chaitanyashah.is-a.dev) .
Include the version, the steps to reproduce and the impact you observed. You can expect an
acknowledgement within 5 working days.

## Scope

schematic runs local scripts on files you give it and produces files meant to be shared. Relevant
reports include: generated files that execute untrusted input (script injection through spec or
document content), path traversal when reading or writing files, and sanitisation bypasses for
embedded SVG or HTML. Agent behaviour that ignores the skill's instructions is not a vulnerability
in this project.
