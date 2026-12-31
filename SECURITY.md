# Security Policy

## Reporting

Do not publish exploitable vulnerabilities, credentials, or personal data in public issues. Until a private security contact is configured, repository owners should enable GitHub private vulnerability reporting or provide a dedicated security email in this file.

## Baseline rules

- Store secrets in environment variables or a managed secret store, never in source control.
- Treat prompts, files, plugin output, and retrieved web content as untrusted input.
- Enforce authentication, authorization, rate limits, request size limits, and audit logging before public deployment.
- Keep plugins isolated with least-privilege permissions and resource limits.
- Obtain explicit consent before sending user content to external model providers.
- Review dependencies and container images; patch known vulnerabilities.
- Do not deploy the prototype as a public production service without a security review.
