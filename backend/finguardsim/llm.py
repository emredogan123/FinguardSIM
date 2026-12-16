"""Fixed OpenAI/Gemini destinations; no LLM tools, SQL, shell or web access."""
import hashlib
import json
import re
from decimal import Decimal
from threading import RLock, BoundedSemaphore

import httpx
from pydantic import BaseModel

from .config import Settings
from .models import Run
from .prompting import PROMPT_VERSION, freeze_prompts

def strict_schema(schema: dict) -> dict:
    schema = json.loads(json.dumps(schema))
    def walk(value):
        if isinstance(value, dict):
            value.pop("default", None)
            if value.get("type") == "object":
                value["additionalProperties"] = False
                value["required"] = list(value.get("properties", {}))
            for nested in value.values():
                walk(nested)
        elif isinstance(value, list):
            for nested in value:
                walk(nested)
    walk(schema)
    return schema


class Provider:
    def __init__(self, settings: Settings, run: Run, audit):
        self.settings, self.run, self.audit = settings, run, audit
        self.lock = getattr(audit, "lock", RLock())
        self.slots = BoundedSemaphore(max(1, min(4, settings.max_parallel_agents)))
        self.prompts, hashes = freeze_prompts()
        expected = run.versions.get("prompt_files_sha256")
        if expected is not None and expected != hashes:
            raise RuntimeError("Prompt files changed after the run was created")
        run.versions["prompt_files_sha256"] = hashes

    def complete(self, role: str, instruction: str, schema: type[BaseModel], payload: dict, demo_factory):
        with self.slots:
            return self._complete(role, instruction, schema, payload, demo_factory)

    def _complete(self, role, instruction, schema, payload, demo_factory):
        prompt = self.prompts[role]
        instructions = prompt.common + "\n" + prompt.role + "\nROLE: " + role + "\n" + instruction
        data = json.dumps(payload, ensure_ascii=False, sort_keys=True)
        metadata = {"role": role, "prompt_version": PROMPT_VERSION,
                    "common_prompt_sha256": prompt.common_sha256, "role_prompt_sha256": prompt.role_sha256,
                    "instructions_sha256": hashlib.sha256(instructions.encode()).hexdigest(),
                    "payload_sha256": hashlib.sha256(data.encode()).hexdigest(),
                    "visible_fields": sorted(payload),
                    "allowed_evidence_ids": payload.get("allowed_evidence_ids", []),
                    "allowed_passage_ids": payload.get("allowed_passage_ids", [])}
        if len(data) > self.settings.max_input_chars:
            raise RuntimeError("LLM input budget exceeded; data was not silently truncated")
        if self.run.provider == "demo":
            result = schema.model_validate(demo_factory())
            self.audit("demo_role", {**metadata, "mode": "controlled_test_adapter", "llm_calls": 0,
                                     "output": result.model_dump(mode="json")})
            return result
        if self.run.provider not in ("openai", "gemini"):
            raise RuntimeError("Unsupported live provider")
        api_key, model = self.settings.credentials(self.run.provider)
        if not api_key or not model:
            raise RuntimeError("Canlı LLM için seçilen sağlayıcının API anahtarı ve modeli gereklidir")
        with self.lock:
            if self.run.usage.calls >= self.settings.max_calls:
                raise RuntimeError("LLM call budget exceeded")
            self.run.usage.calls += 1
            self.audit("llm_request", {**metadata, "provider": self.run.provider, "model": model,
                                      "max_output_tokens": self.settings.max_output_tokens})
        if self.run.provider == "gemini":
            return self._gemini(role, instructions, data, schema, api_key, model)
        # store:false, no tool declarations, fixed provider endpoint. Never log the auth header.
        with httpx.Client(timeout=self.settings.timeout_seconds) as client:
            response = client.post("https://api.openai.com/v1/responses",
                headers={"Authorization": f"Bearer {self.settings.api_key}"},
                json={"model": self.settings.model, "store": False, "instructions": instructions,
                      "input": data, "max_output_tokens": self.settings.max_output_tokens,
                      "text": {"format": {"type": "json_schema", "name": schema.__name__,
                                          "strict": True, "schema": strict_schema(schema.model_json_schema())}}})
        if response.status_code >= 400:
            # Response bodies may contain user inputs; keep failure metadata only.
            raise RuntimeError(f"LLM HTTP {response.status_code}; request_id={response.headers.get('x-request-id', 'unknown')}")
        body = response.json()
        usage = body.get("usage", {})
        self._record_usage(role, body.get("id"), body.get("model"), usage, body.get("status"),
                           usage.get("input_tokens", 0), usage.get("output_tokens", 0))
        if body.get("status") != "completed":
            raise RuntimeError("LLM response incomplete")
        outputs = [part["text"] for item in body.get("output", [])
                   for part in item.get("content", []) if part.get("type") == "output_text"]
        if not outputs:
            raise RuntimeError("LLM returned no structured output (possible refusal)")
        return schema.model_validate_json("".join(outputs))

    def _gemini(self, role, instructions, data, schema, api_key, model):
        # Constrain model to a model ID, never a URL or a resource path.
        if not re.fullmatch(r"gemini-[A-Za-z0-9._-]+", model):
            raise RuntimeError("GEMINI_MODEL geçerli bir Gemini model kimliği olmalıdır")
        with httpx.Client(timeout=self.settings.timeout_seconds) as client:
            response = client.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                headers={"x-goog-api-key": api_key},
                json={"systemInstruction": {"parts": [{"text": instructions}]},
                      "contents": [{"role": "user", "parts": [{"text": data}]}],
                      "generationConfig": {"maxOutputTokens": self.settings.max_output_tokens,
                                           "responseMimeType": "application/json",
                                           "responseJsonSchema": strict_schema(schema.model_json_schema())}})
        if response.status_code >= 400:
            hint = {429: "Ücretsiz kota / hız sınırı dolmuş olabilir; AI Studio kotasını kontrol edin.",
                    400: "İstek veya model yapılandırması reddedildi.",
                    403: "API anahtarı, proje izni veya bölge erişimini kontrol edin.",
                    404: "Model bu hesap için bulunamadı; GEMINI_MODEL ayarını kontrol edin."}.get(response.status_code, "")
            # Never expose provider response bodies or credentials in run errors.
            raise RuntimeError(f"Gemini HTTP {response.status_code}. {hint}")
        body = response.json()
        usage = body.get("usageMetadata", {})
        if "promptTokenCount" not in usage:
            raise RuntimeError("Gemini usage metadata missing; token consumption is unknown")
        candidates = body.get("candidates", [])
        candidate = candidates[0] if candidates else {}
        self._record_usage(role, body.get("responseId"), body.get("modelVersion"), usage, candidate.get("finishReason"),
                           usage["promptTokenCount"], usage.get("candidatesTokenCount", 0) + usage.get("thoughtsTokenCount", 0))
        if candidate.get("finishReason") != "STOP":
            raise RuntimeError("Gemini output incomplete or blocked; no decision accepted")
        outputs = [part["text"] for part in candidate.get("content", {}).get("parts", [])
                   if "text" in part and not part.get("thought")]
        if not outputs:
            raise RuntimeError("Gemini returned no structured output")
        return schema.model_validate_json("".join(outputs))

    def _record_usage(self, role, response_id, model, usage, status, input_tokens, output_tokens):
        with self.lock:
            self.run.usage.input_tokens += input_tokens
            self.run.usage.output_tokens += output_tokens
            input_price, output_price = self.settings.prices(self.run.provider)
            if input_price and output_price:
                self.run.usage.cost_usd = (Decimal(input_price) * self.run.usage.input_tokens
                                          + Decimal(output_price) * self.run.usage.output_tokens) / 1000000
            self.run.versions.setdefault("returned_models", []).append(model)
            self.audit("llm_response", {"role": role, "provider": self.run.provider, "response_id": response_id,
                                        "model": model, "usage": usage, "status": status})
