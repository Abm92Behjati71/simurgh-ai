# SIMURGH AI

**سیمرغ — an extensible, multilingual AI platform.**

SIMURGH AI is an open-source-first foundation for a unified AI workspace: conversational AI, research, multimodal files and images, voice, specialist tools, and a governed plugin ecosystem.

> **Current status:** early-stage developer prototype. The repository contains a working web shell and API foundation with a safe mock chat provider. It is not yet a production AI assistant: real model adapters, accounts, persistent memory, file/image processing, voice, video, and deployment infrastructure remain roadmap work.

## Product principles

- **Provider-neutral:** route requests through adapters instead of coupling the product to one model vendor.
- **Extensible:** add specialist capabilities through versioned plugins and documented APIs.
- **Safe by design:** least-privilege tools, explicit user consent for consequential actions, and isolated plugin execution.
- **Human-governed evolution:** automated evaluation may propose changes; core changes require tests, security review, and maintainer approval.
- **Transparent limits:** communicate usage, latency, and infrastructure constraints honestly.
- **Privacy:** never commit credentials, user conversations, or personal data.

## Planned capabilities

1. Multilingual chat, web research, and citations.
2. Image and document understanding.
3. Realtime two-way voice.
4. Specialist workspaces for coding, science, engineering, commerce, and electronics/PCB design.
5. Image and video generation through configurable providers.
6. User-controlled memory and account settings.
7. Plugin directory, API, permissions, and marketplace.
8. Usage metering, subscriptions, and cost controls.

## Repository layout

- `backend/`: FastAPI service, provider abstraction, health endpoint, and API tests.
- `frontend/`: responsive web client and installable PWA shell.
- `plugins/`: example plugin manifest and contract.
- `docs/`: architecture and development guidance.
- `.github/workflows/`: automated test workflow.

## Run locally

Requirements: Python 3.11+.

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open:
- Web app: `http://127.0.0.1:8000/`
- Health check: `http://127.0.0.1:8000/health`
- Interactive API docs: `http://127.0.0.1:8000/docs`

The default `SIMURGH_PROVIDER=mock` is a local echo provider for development and does not call an AI model. Any provider name other than `mock` currently returns HTTP 503; a real provider adapter must be implemented before live AI responses are available.

## Docker

From the repository root:

```bash
docker build -f backend/Dockerfile -t simurgh-ai .
docker run --rm -p 8000:8000 simurgh-ai
```

Then open `http://127.0.0.1:8000/`.

## Configuration and security

Copy `.env.example` to `backend/.env` when running from the backend directory. Keep secrets private; never commit `.env`, API keys, or user data. Provider integration must be explicit and must not silently transmit prompts to third parties.

Before public production deployment, the platform still needs real provider adapters, authentication, persistent storage, rate limiting, observability, privacy controls, isolated plugin execution, and a security review.

## Development and contribution

See [Architecture](docs/ARCHITECTURE.md), [Security](SECURITY.md), and [Contributing](CONTRIBUTING.md). The CI workflow runs the backend API tests on pushes and pull requests to `main`.

A feature is complete only after implementation, tests, and documented operational requirements.

## License

Apache-2.0. See [LICENSE](LICENSE).
