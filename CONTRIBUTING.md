# Contributing

Contributions are welcome. Discuss substantial changes in an issue before opening a pull request.

## Expectations

- Keep provider-specific behavior behind the provider interface.
- Add tests for behavior changes and update relevant documentation.
- Never commit API keys, access tokens, private user data, or production logs.
- Plugins must declare a stable ID, version, capabilities, and minimum permissions.
- Do not add code that executes untrusted plugins in the API process. A sandboxed runtime is required before third-party plugins are enabled.
- Core self-modification and releases require human maintainer approval.

## Pull requests

Describe the problem, proposed change, test evidence, security/privacy impact, and any migration requirements. Keep pull requests focused.
