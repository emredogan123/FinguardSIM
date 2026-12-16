import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def load_env(path: Path = ROOT / ".env") -> None:
    if path.exists():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            if line.strip() and not line.lstrip().startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


@dataclass
class Settings:
    database_url: str = "sqlite:///./artifacts/finguardsim.db"
    api_key: str = field(default="", repr=False)
    model: str = ""
    gemini_api_key: str = field(default="", repr=False)
    gemini_model: str = "gemini-2.5-flash-lite"
    gemini_input_price: str = ""
    gemini_output_price: str = ""
    default_provider: str = "demo"
    primary_dataset: str = "IBM-AMLSim-20K"
    max_calls: int = 10
    max_output_tokens: int = 1800
    max_input_chars: int = 120000
    timeout_seconds: float = 60
    input_price: str = ""
    output_price: str = ""
    data_dir: Path = ROOT / "data"
    retrieval_collection: str = "keyword"  # "corpus": data/corpus/build passages (roadmap 6)

    def credentials(self, provider: str) -> tuple[str, str]:
        if provider == "gemini":
            return self.gemini_api_key, self.gemini_model
        if provider == "openai":
            return self.api_key, self.model
        return "", ""

    def prices(self, provider: str) -> tuple[str, str]:
        if provider == "gemini":
            return self.gemini_input_price, self.gemini_output_price
        return self.input_price, self.output_price

    @classmethod
    def from_env(cls):
        load_env()
        return cls(database_url=os.getenv("DATABASE_URL", cls.database_url),
                   api_key=os.getenv("OPENAI_API_KEY", ""), model=os.getenv("OPENAI_MODEL", ""),
                   gemini_api_key=os.getenv("GEMINI_API_KEY", ""),
                   gemini_model=os.getenv("GEMINI_MODEL", cls.gemini_model),
                   gemini_input_price=os.getenv("GEMINI_INPUT_USD_PER_MILLION", ""),
                   gemini_output_price=os.getenv("GEMINI_OUTPUT_USD_PER_MILLION", ""),
                   default_provider=os.getenv("LLM_PROVIDER", "demo"),
                   primary_dataset=os.getenv("PRIMARY_DATASET", cls.primary_dataset),
                   max_calls=int(os.getenv("LLM_MAX_CALLS", "10")),
                   max_output_tokens=int(os.getenv("LLM_MAX_OUTPUT_TOKENS", "1800")),
                   max_input_chars=int(os.getenv("LLM_MAX_INPUT_CHARS", "120000")),
                   timeout_seconds=float(os.getenv("LLM_TIMEOUT_SECONDS", "60")),
                   input_price=os.getenv("LLM_INPUT_USD_PER_MILLION", ""),
                   output_price=os.getenv("LLM_OUTPUT_USD_PER_MILLION", ""),
                   retrieval_collection=os.getenv("RETRIEVAL_COLLECTION", "keyword"))
