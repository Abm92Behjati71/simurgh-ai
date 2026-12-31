import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator


class PluginRuntime(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["python", "wasm", "remote"]
    minimum_version: str = Field(min_length=1, max_length=32)


class PluginManifest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal["1.0"]
    id: str = Field(pattern=r"^[a-z0-9]+([.-][a-z0-9]+)*$", max_length=120)
    name: str = Field(min_length=1, max_length=80)
    version: str = Field(pattern=r"^\d+\.\d+\.\d+([+-][a-zA-Z0-9.-]+)?$", max_length=40)
    description: str = Field(min_length=1, max_length=500)
    entrypoint: str = Field(min_length=1, max_length=120)
    permissions: list[Literal["documents.read", "web.search", "network.http"]] = Field(default_factory=list, max_length=10)
    capabilities: list[str] = Field(default_factory=list, max_length=30)
    runtime: PluginRuntime

    @field_validator("entrypoint")
    @classmethod
    def validate_entrypoint(cls, value: str) -> str:
        if value.startswith("/") or ".." in Path(value).parts or "\\" in value:
            raise ValueError("Entrypoint must be a relative path inside the plugin package.")
        return value


def discover_plugins(root: Path | None = None) -> dict:
    plugin_root = root or Path(__file__).resolve().parents[2] / "plugins"
    discovered = []
    rejected = []
    if not plugin_root.is_dir():
        return {"plugins": [], "rejected_manifests": []}
    for manifest_path in sorted(plugin_root.glob("*/manifest.json")):
        try:
            raw = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest = PluginManifest.model_validate(raw)
            package_root = manifest_path.parent.resolve()
            entrypoint_path = (package_root / manifest.entrypoint).resolve()
            if not entrypoint_path.is_relative_to(package_root) or not entrypoint_path.is_file():
                raise ValueError("Plugin entrypoint must exist inside its package.")
            discovered.append({
                **manifest.model_dump(),
                "status": "manifest_only",
                "executable": False,
            })
        except (OSError, json.JSONDecodeError, ValidationError, ValueError):
            rejected.append(manifest_path.parent.name)
    return {"plugins": discovered, "rejected_manifests": rejected}
