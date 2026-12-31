"""Minimal example entrypoint; the current SIMURGH API does not execute plugins."""


def run(payload: dict) -> dict:
    name = payload.get("name", "friend")
    if not isinstance(name, str):
        raise ValueError("name must be a string")
    return {"message": f"Hello, {name}!", "capability": "example.greeting"}
