"""Versioned, allow-listed role prompts, frozen once per provider/run."""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

PROMPT_VERSION = "finguardsim-3.0"
DIRECTORY = Path(__file__).with_name("prompts")
ROLE_FILES = {name: name for name in ("transaction", "kyc", "network", "investigator", "critic", "recommendation", "single_agent")}
ROLE_FILES.update(policy="regulation", investigator_revision="investigator")


@dataclass(frozen=True)
class Prompt:
    common: str
    role: str
    common_sha256: str
    role_sha256: str


def freeze_prompts():
    texts = {name: (DIRECTORY / f"{name}.md").read_text(encoding="utf-8")
             for name in {"common", *ROLE_FILES.values()}}
    hashes = {name: sha256(text.encode()).hexdigest() for name, text in texts.items()}
    prompts = {role: Prompt(texts["common"], texts[file], hashes["common"], hashes[file]) for role, file in ROLE_FILES.items()}
    return prompts, dict(sorted(hashes.items()))
