# SIMURGH AI

**سیمرغ — an extensible, multilingual AI platform.**

SIMURGH AI is an open-source-first foundation for a unified AI workspace: conversational AI, research, multimodal files and images, voice, specialist tools, and a governed plugin ecosystem.

> **Current status:** early-stage developer prototype. The repository has a web/PWA shell, FastAPI service, mock provider, and an opt-in OpenAI-compatible chat adapter. It is not production-ready. Accounts, persistent memory, file/image understanding, voice, video, specialist tools, plugin isolation, billing, and production operations remain unfinished.

## Product principles

- **Provider-neutral:** use an OpenAI-compatible adapter or add a dedicated provider behind the gateway.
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

Open `http://127.0.0.1:8000/`. API health: `/health`; interactive docs: `/docs`.

### Connect a real model

The default provider is `mock`, a local echo implementation that makes no external model calls. A real provider can be enabled using an API that implements the OpenAI Chat Completions format:

1. Copy `.env.example` to `backend/.env`.
2. Set `SIMURGH_PROVIDER=openai-compatible`.
3. Set `SIMURGH_API_KEY` to a valid provider key.
4. Set `SIMURGH_MODEL` to a model identifier supported by that provider.
5. Set `SIMURGH_BASE_URL` to the provider's API root, ending before `/chat/completions`.
6. Restart the backend.

Example API root: `https://api.openai.com/v1`. Compatible third-party endpoints may use a different URL and model identifier. Check the provider's data handling, retention, and pricing before sending real conversations. Never commit `backend/.env` or expose API keys in frontend code.

The adapter sends one user message to `POST {SIMURGH_BASE_URL}/chat/completions`. It currently does not implement streaming, tool calls, image input, retries, or provider-specific authentication. Failed upstream requests return a sanitized HTTP 502 response; there is no silent fallback to another provider.

## Docker

From the repository root:

```bash
docker build -f backend/Dockerfile -t simurgh-ai .
docker run --rm -p 8000:8000 --env-file backend/.env simurgh-ai
```

For mock mode, the env file is optional.

## Security and production readiness

Keep secrets private; never commit `.env`, API keys, or user data. Provider integration must be explicit and must not silently transmit prompts to third parties.

Before public production deployment, the platform still needs authentication, persistent storage, rate limiting, observability, privacy controls, isolated plugin execution, provider cost controls, and a security review.

## Development and contribution

See [Architecture](docs/ARCHITECTURE.md), [Security](SECURITY.md), and [Contributing](CONTRIBUTING.md). CI runs backend tests on pushes and pull requests to `main`.

A feature is complete only after implementation, tests, and documented operational requirements.

## License

Apache-2.0. See [LICENSE](LICENSE).
