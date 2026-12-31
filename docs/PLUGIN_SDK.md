# SIMURGH plugin manifest contract

SIMURGH uses versioned, declarative plugin manifests. The current API discovers and validates manifests but does not execute plugin code.

## Package layout

A plugin package is a directory below plugins/ and contains a manifest.json. The manifest declares a stable reverse-domain identifier, semantic version, short description, relative entrypoint, requested permissions, capabilities, and runtime.

Example:

~~~json
{
  "schema_version": "1.0",
  "id": "org.example.knowledge-tool",
  "name": "Knowledge Tool",
  "version": "1.0.0",
  "description": "A sample specialist capability.",
  "entrypoint": "plugin.py",
  "permissions": ["documents.read"],
  "capabilities": ["knowledge.summarize"],
  "runtime": {"type": "python", "minimum_version": "3.11"}
}
~~~

## Current validation rules

- Unknown manifest fields are rejected.
- Plugin IDs and semantic versions must match the declared formats.
- Entrypoints must be relative and cannot traverse outside the package.
- Permissions are restricted to the currently declared allowlist.
- Runtime type must be python, wasm, or remote.
- Invalid manifests are reported separately from valid manifests.

The public endpoint GET /api/v1/plugins returns validated manifests. Every discovered plugin is marked manifest_only and executable=false.

## Execution and security status

No plugin entrypoint is imported, executed, or granted access to application data. The manifest is metadata only. A future runtime must provide isolated execution, signed package provenance, per-capability consent, network egress controls, CPU/memory/time limits, audit records, and explicit user approval for consequential actions. Never run third-party plugin code inside the API process.

## Contributing

Contributors can add a package directory with a manifest and tests. Do not include secrets, user data, or credentials. Keep requested permissions minimal and document every capability. Core maintainers review the manifest and code before any future runtime integration.
