# Security Policy

## Supported versions

Fixes go into a new release of the latest minor version. They are not backported.

| Version | Supported |
|---|---|
| 0.4.x | Yes |
| 0.3.x and earlier | No: upgrade to 0.4.x |

Use the `[auth]` extra with nodus-auth 0.2.0 or later (the extra requires it): 0.1.x
signs and verifies tokens through python-jose, which has an unfixed critical
vulnerability.

## Reporting a vulnerability

Please **do not** open a public GitHub issue for security vulnerabilities.

Report privately to: **shawnknight@the-master-plan.com**

Include a description, steps to reproduce, and potential impact.
You will receive a response within 72 hours.
