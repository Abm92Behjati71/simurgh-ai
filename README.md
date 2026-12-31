# SIMURGH AI

**سیمرغ — an extensible, multilingual AI platform.**

SIMURGH AI is an open-source-first platform blueprint for a unified AI workspace: conversational AI, research, multimodal files and images, voice, specialist tools, and a governed plugin ecosystem.

> This repository is an early-stage foundation, not a claim that every capability is already implemented. Model access, hosting, inference costs, and production security must be configured and validated before public deployment.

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

## Architecture (initial)

- `backend/`: FastAPI service, provider abstraction, plugin contracts, health endpoint.
- `frontend/`: lightweight responsive web client / PWA starting point.
- `plugins/`: example plugin manifest and contract.
- `docs/`: architecture, security, and contribution guidance.

The first milestone is a small, testable web prototype. Production deployment will require persistent storage, authentication, rate limiting, observability, provider credentials, privacy controls, and security review.

## Quick start

Requirements: Python 3.11+.

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/health` for the health check and `http://127.0.0.1:8000/docs` for the API docs.

The chat endpoint returns a clear configuration error until a provider is configured. No API key is required for the health endpoint.

## Configuration

Copy `.env.example` to `.env` and configure only the provider you intend to use. Keep `.env` private; never commit secrets. Provider integration is intentionally explicit and must not silently send user data to third parties.

## Development status

See [Architecture](docs/ARCHITECTURE.md), [Security](SECURITY.md), and [Contributing](CONTRIBUTING.md). The roadmap is incremental; a feature is complete only after implementation, tests, and documented operational requirements.

## License

Apache-2.0. See [LICENSE](LICENSE).
