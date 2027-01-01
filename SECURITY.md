# Security Policy

## Reporting

Do not publish exploitable vulnerabilities, credentials, or personal data in public issues. Until a private security contact is configured, repository owners should enable GitHub private vulnerability reporting or provide a dedicated security email in this file.

## Implemented prototype controls

- Passwords are hashed with Argon2id; raw session tokens are never stored in the database.
- Browser sessions use HttpOnly and SameSite=Lax cookies; enable the Secure flag behind HTTPS.
- Cookie-authenticated API mutations with an Origin header are rejected unless its host matches the request Host; non-browser clients without Origin remain supported.
- Text chat supports authenticated server-sent-event streaming; incomplete responses are not persisted.
- Conversation, document, and memory access is scoped to the authenticated owner.
- Uploaded document and image sizes and parser resource use are bounded; original image binaries are not retained.
- Plugin manifests are validated but third-party plugin code is not executed.

These controls are a development baseline, not a production security certification.

## Baseline rules

- Store secrets in environment variables or a managed secret store, never in source control.
- Treat prompts, files, plugin output, and retrieved web content as untrusted input.
- Add distributed rate limits, login abuse protection, a synchronizer-token CSRF mechanism for deployments that need cross-site workflows, request size enforcement at the reverse proxy, and audit logging before public deployment.
- Keep plugins isolated with least-privilege permissions and resource limits.
- Obtain explicit consent before sending user content to external model providers.
- Review dependencies and container images; patch known vulnerabilities.
- Do not deploy the prototype as a public production service without a security review.
