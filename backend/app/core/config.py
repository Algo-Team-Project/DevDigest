from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

SUPPORTED_LLM_PROVIDERS = {"auto", "mock", "solar", "ollama"}


def _bool_from_env(value: str | None) -> bool | None:
    if value is None:
        return None

    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False
    return None


def _normalize_llm_provider(value: str | None) -> str:
    if value is None or not value.strip():
        return "auto"

    provider = value.strip().lower()
    if provider not in SUPPORTED_LLM_PROVIDERS:
        supported = ", ".join(sorted(SUPPORTED_LLM_PROVIDERS - {"auto"}))
        raise ValueError(f"Unsupported LLM_PROVIDER '{value}'. Expected one of: {supported}.")
    return provider


@dataclass(frozen=True)
class Settings:
    upstage_api_key: str | None
    upstage_base_url: str
    upstage_model: str
    use_mock_llm: bool | None
    storage_path: Path
    chunk_max_chars: int
    llm_provider: str = "auto"
    ollama_base_url: str = "http://127.0.0.1:11434/v1"
    ollama_model: str = "llama3.2:3b"

    @classmethod
    def from_env(cls) -> "Settings":
        backend_dir = Path(__file__).resolve().parents[2]
        project_dir = backend_dir.parent

        load_dotenv(project_dir / ".env")
        load_dotenv(backend_dir / ".env")

        storage_path = Path(
            os.getenv(
                "DEV_DIGEST_STORAGE_PATH",
                str(backend_dir / ".data" / "devdigest.json"),
            )
        )
        if not storage_path.is_absolute():
            storage_path = project_dir / storage_path

        return cls(
            upstage_api_key=os.getenv("UPSTAGE_API_KEY") or None,
            upstage_base_url=os.getenv("UPSTAGE_BASE_URL", "https://api.upstage.ai/v1"),
            upstage_model=os.getenv("UPSTAGE_MODEL", "solar-pro3"),
            use_mock_llm=_bool_from_env(os.getenv("DEV_DIGEST_USE_MOCK_LLM")),
            storage_path=storage_path,
            chunk_max_chars=int(os.getenv("DEV_DIGEST_CHUNK_MAX_CHARS", "1200")),
            llm_provider=_normalize_llm_provider(os.getenv("LLM_PROVIDER")),
            ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434/v1"),
            ollama_model=os.getenv("OLLAMA_MODEL", "llama3.2:3b"),
        )

    @property
    def active_llm_provider(self) -> str:
        if self.llm_provider != "auto":
            return self.llm_provider

        if self.use_mock_llm is not None:
            return "mock" if self.use_mock_llm else "solar"

        return "solar" if self.upstage_api_key else "mock"

    @property
    def should_use_mock_llm(self) -> bool:
        return self.active_llm_provider == "mock"

    @property
    def active_llm_base_url(self) -> str:
        if self.active_llm_provider == "ollama":
            return self.ollama_base_url
        return self.upstage_base_url

    @property
    def active_llm_model(self) -> str:
        if self.active_llm_provider == "ollama":
            return self.ollama_model
        return self.upstage_model

    @property
    def active_llm_api_key(self) -> str | None:
        if self.active_llm_provider == "ollama":
            return "ollama"
        return self.upstage_api_key
