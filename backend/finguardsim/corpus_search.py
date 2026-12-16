"""Retrieval over the prepared guidance corpus (data/corpus/build, roadmap item 6).

Off by default: RETRIEVAL_COLLECTION=corpus turns it on. The keyword collection in
data/policies.json then gives way to the corpus passages (the local review rubric stays).

Ranking is lexical BM25. The query is built only from tool indicators (flows, profile,
graph patterns), never from case descriptions or other free text, so untrusted text cannot
steer retrieval. National sources (law, regulation, MASAK guidance) are ranked with Turkish
query terms, international sources (FATF) with English ones; each group has its own quota.
Dense (embedding) ranking can be added later as a second ranking fused with this one.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from collections import Counter
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any

from .corpus import Passage, load_manifest, sha256_file
from .models import Case, Evidence, Policy

CORPUS_RETRIEVAL_VERSION = "corpus-bm25-1.0"
CORPUS_KINDS = frozenset({"tr_law", "tr_regulation", "tr_regulator_guidance",
                          "international_guidance", "synthetic_policy"})
INTERNATIONAL_KINDS = frozenset({"international_guidance"})
QUOTA = {"national": 3, "international": 2}  # passages per case
PER_SOURCE = 2  # at most this many passages from one source document
K1, B = 1.2, 0.75
PREFIX_MIN, PREFIX_MAX = 3, 6  # terms match on word prefixes (Turkish suffixes, plurals)
PASS_THROUGH = Decimal("0.8")  # same threshold as the local review rubric
ADAPTATION_NOTE = ("Pasajlara bölündü; sayfa üst/alt bilgileri ve dipnotlar çıkarıldı. "
                   "Split into passages; running headers, footers and footnotes removed.")

# indicator -> (Turkish terms for national sources, English terms for international sources)
QUERY_TERMS: dict[str, tuple[str, str]] = {
    "monitoring": (
        "müşteri işlemlerinin izlenmesi olağandışı karmaşık işlem",
        "ongoing monitoring unusual transactions"),
    "pass_through": (
        "hesaba gelen paranın kısa sürede başka hesaplara aktarılması transfer edilmesi hesapta tutulmadan",
        "funds transferred out quickly pass-through transit account rapid movement of funds"),
    "rapid_outflow": (
        "yatırılan paranın aynı gün kısa süre içinde çekilmesi gönderilmesi",
        "funds withdrawn shortly after deposit rapid withdrawal"),
    "repeated_amounts": (
        "aynı tutarlarda tekrarlanan bölünerek parçalı işlemler",
        "structuring repeated amounts split transactions below threshold"),
    "profile_mismatch": (
        "müşterinin mali durumu mesleği geliri ile işlemleri arasında makul orantı bulunmaması",
        "inconsistent with customer profile income expected activity"),
    "missing_information": (
        "müşterinin tanınması kimlik tespiti bilgi belge eksik yetersiz iş ilişkisinin amacı",
        "customer due diligence incomplete information purpose of the business relationship"),
    "fan_in": (
        "çok sayıda farklı kişiden gelen para transferi birçok hesaptan toplanması",
        "many different senders multiple accounts aggregation funds received from many"),
    "fan_out": (
        "çok sayıda farklı kişiye para gönderilmesi dağıtılması",
        "many recipients distribution dispersal of funds to multiple accounts"),
    "cycle": (
        "döngüsel paranın kaynağına geri dönmesi hesaplar arasında dolaştırılması",
        "circular transfers round tripping layering funds return to origin"),
    "mule_account": (
        "kiralık hesap hesabını başkasının kullanımına vermesi aracı hesap",
        "money mule account recruited mule"),
}

_STOPWORDS = frozenset(
    "ve veya ile bir bu şu için gibi olarak olan da de ki ya ise her ait kadar daha en "
    "the of and to in an or for by with on as is are be from that this at its their".split())
_FOLD = str.maketrans({"ı": "i", "ş": "s", "ç": "c", "ğ": "g", "ö": "o", "ü": "u",
                       "â": "a", "î": "i", "û": "u", "̇": None})


def tokens(text: str) -> list[str]:
    words = re.findall(r"[0-9a-z]+", text.casefold().translate(_FOLD))
    return [w for w in words if len(w) >= PREFIX_MIN and w not in _STOPWORDS]


def query_terms(text: str) -> set[str]:
    return {w[:PREFIX_MAX] for w in tokens(text)}


def indicators(case: Case, evidence: list[Evidence]) -> list[str]:
    """Deterministic indicator names from tool evidence; the only input to the query."""
    found = {e.kind: e.finding for e in evidence if e.status != "ERROR"}
    tx, kyc, graph = (found.get(kind, {}) for kind in ("transaction", "kyc", "graph"))
    result = ["monitoring"]
    if any(Decimal(row.get("pass_through_ratio") or "0") >= PASS_THROUGH
           for row in tx.get("per_currency", {}).values()):
        result.append("pass_through")
    if tx.get("outgoing_with_prior_same_currency_inflow_24h"):
        result.append("rapid_outflow")
    if tx.get("repeated_amount_groups"):
        result.append("repeated_amounts")
    if kyc.get("material_mismatch"):
        result.append("profile_mismatch")
    if case.missing_fields or kyc.get("missing_information") or kyc.get("comparison_status") == "unknown":
        result.append("missing_information")
    patterns = graph.get("patterns", [])
    result += [name for name in ("fan_in", "fan_out", "cycle") if name in patterns]
    if "fan_in" in patterns and "pass_through" in result:
        result.append("mule_account")
    return result


class _Index:
    """BM25 over word prefixes (lengths 3-6) of one group of passages."""

    def __init__(self, policies: list[Policy]):
        self.policies = policies
        self.tf: list[Counter[str]] = []
        self.length: list[int] = []
        df: Counter[str] = Counter()
        for policy in policies:
            words = tokens(policy.title + " " + policy.text)
            counts: Counter[str] = Counter(
                w[:n] for w in words for n in range(PREFIX_MIN, min(len(w), PREFIX_MAX) + 1))
            self.tf.append(counts)
            self.length.append(len(words))
            df.update(counts.keys())
        self.average = (sum(self.length) / len(self.length)) if self.length else 0.0
        size = len(policies)
        self.idf = {term: math.log(1 + (size - n + 0.5) / (n + 0.5)) for term, n in df.items()}

    def scores(self, terms: set[str]) -> list[float]:
        result = []
        for counts, length in zip(self.tf, self.length):
            score = 0.0
            for term in terms:
                tf = counts.get(term, 0)
                if tf:
                    norm = K1 * (1 - B + B * length / self.average)
                    score += self.idf[term] * tf * (K1 + 1) / (tf + norm)
            result.append(score)
        return result


_INDEX_CACHE: dict[str, dict[str, _Index]] = {}


def _indexes(policies: list[Policy]) -> dict[str, _Index]:
    key = hashlib.sha256("\n".join(f"{p.policy_id}\t{p.kind}\t{p.title}\t{p.text}" for p in policies)
                         .encode("utf-8")).hexdigest()
    if key not in _INDEX_CACHE:
        if len(_INDEX_CACHE) > 4:
            _INDEX_CACHE.clear()
        _INDEX_CACHE[key] = {
            group: _Index([p for p in policies if _group(p) == group]) for group in QUOTA}
    return _INDEX_CACHE[key]


def _group(policy: Policy) -> str:
    return "international" if policy.kind in INTERNATIONAL_KINDS else "national"


def search_corpus(case: Case, evidence: list[Evidence], policies: list[Policy]) -> list[Policy]:
    """National passages first, then international; each ordered by score, ties by ID."""
    if not policies:
        return []
    for policy in policies:
        if policy.available_at is None or policy.available_at.tzinfo is None:
            raise ValueError("Corpus passages need a timezone-aware availability date")
    names = indicators(case, evidence)
    result: list[Policy] = []
    for group, index in _indexes(policies).items():
        language = 1 if group == "international" else 0
        terms = set().union(*(query_terms(QUERY_TERMS[name][language]) for name in names))
        ranked = sorted(
            ((score, policy.policy_id, policy) for score, policy in zip(index.scores(terms), index.policies)
             if score > 0 and policy.available_at <= case.reviewed_at),
            key=lambda item: (-item[0], item[1]))
        per_source: Counter[str] = Counter()
        chosen = []
        for _, policy_id, policy in ranked:
            source = policy_id.split(":", 1)[0]
            if per_source[source] < PER_SOURCE:
                per_source[source] += 1
                chosen.append(policy)
            if len(chosen) == QUOTA[group]:
                break
        result += chosen
    return result


# --- loading ----------------------------------------------------------------

@dataclass(frozen=True)
class LoadedCorpus:
    policies: list[Policy]
    info: dict[str, Any]  # versions and hashes recorded in experiment reports
    local_only_ids: frozenset[str]  # passages whose text may not be redistributed


def load_corpus(corpus_dir: Path) -> LoadedCorpus:
    """Passages of a built corpus as Policy objects; refuses a stale or edited build."""
    manifest_path, build = corpus_dir / "sources.json", corpus_dir / "build"
    passages_path, report_path = build / "passages.jsonl", build / "report.json"
    if not passages_path.exists() or not report_path.exists():
        raise FileNotFoundError("Guidance corpus is not built: run `python scripts/build_corpus.py build` "
                                "(see data/corpus/README.md)")
    report = json.loads(report_path.read_text(encoding="utf-8"))
    if sha256_file(manifest_path) != report["manifest_sha256"]:
        raise ValueError("data/corpus/sources.json changed after the corpus was built; rebuild it")
    body = passages_path.read_bytes()
    if hashlib.sha256(body).hexdigest() != report["passages_sha256"]:
        raise ValueError("passages.jsonl does not match its build report; rebuild the corpus")
    sources = {s.source_id: s for s in load_manifest(manifest_path).sources}
    policies, local_only, used = [], set(), set()
    for line in body.decode("utf-8").splitlines():
        passage = Passage.model_validate_json(line)
        source = sources[passage.source_id]
        used.add(passage.source_id)
        pages = (f"s. {passage.page_start}" if passage.page_start == passage.page_end
                 else f"s. {passage.page_start}-{passage.page_end}")
        policies.append(Policy(
            policy_id=passage.passage_id,
            title=source.title + (f" — {passage.title}" if passage.title else ""),
            section=f"{passage.section} ({pages})", jurisdiction=passage.jurisdiction,
            version=passage.version, kind=passage.kind, source_url=passage.url, text=passage.text,
            keywords=[], available_at=passage.available_at))
        if not passage.redistribute:
            local_only.add(passage.passage_id)
    info = {
        "corpus_version": report["corpus_version"], "builder_version": report["builder_version"],
        "manifest_sha256": report["manifest_sha256"], "passages_sha256": report["passages_sha256"],
        "passages": report["passages"], "complete": report["complete"], "skipped": report["skipped"],
        "attribution": sorted(sources[s].attribution for s in used
                              if sources[s].license == "cc-by-4.0" and sources[s].attribution),
        "adaptation_note": ADAPTATION_NOTE,
    }
    return LoadedCorpus(policies, info, frozenset(local_only))


def load_collection(settings: Any) -> tuple[list[Policy], LoadedCorpus | None]:
    """The retrieval collection selected by settings.retrieval_collection."""
    from .retrieval import load_policies

    curated = load_policies(settings.data_dir / "policies.json")
    if settings.retrieval_collection == "keyword":
        return curated, None
    if settings.retrieval_collection != "corpus":
        raise ValueError("RETRIEVAL_COLLECTION must be keyword or corpus")
    corpus = load_corpus(settings.data_dir / "corpus")
    # The verbatim corpus replaces the short FATF paraphrases; the local rubric is not guidance.
    kept = [p for p in curated if p.kind == "local_research_rubric"]
    return kept + corpus.policies, corpus


def retrieval_info(corpus: LoadedCorpus | None) -> dict[str, Any]:
    if corpus is None:
        return {"collection": "keyword"}
    return {"collection": "corpus", "algorithm": CORPUS_RETRIEVAL_VERSION,
            "quota": QUOTA, "per_source": PER_SOURCE, **corpus.info}


# --- copyright: reports leave the machine, local-only texts must not ---------

_ESCAPE = re.compile(r'\\+(u[0-9a-fA-F]{4}|["\\/bfnrt])')
_CONTROL = {"b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t"}


def _unescaped(value: str) -> str:
    """Undo JSON escaping at any nesting depth, so an escaped copy of a text is found too."""
    def one(match: re.Match[str]) -> str:
        code = match.group(1)
        return chr(int(code[1:], 16)) if code[0] == "u" else _CONTROL.get(code, code)
    previous = None
    while previous != value:
        previous, value = value, _ESCAPE.sub(one, value)
    return value


def redact_local_texts(report: Any, corpus: LoadedCorpus | None) -> tuple[Any, int]:
    """Replace every local-only passage text inside a report with a placeholder.
    Fails if such a text is still present afterwards, e.g. in an escaped form."""
    if corpus is None or not corpus.local_only_ids:
        return report, 0
    local = {p.policy_id: p.text for p in corpus.policies if p.policy_id in corpus.local_only_ids}
    dumped = json.dumps(report, ensure_ascii=False)
    marks = {text: f"[{pid}: yerel metin, yeniden yayımlanamaz; sha256="
                   f"{hashlib.sha256(text.encode('utf-8')).hexdigest()[:16]}]"
             for pid, text in local.items() if text in dumped}

    def walk(value: Any) -> Any:
        if isinstance(value, str):
            for text, mark in marks.items():
                if text in value:
                    value = value.replace(text, mark)
            return value
        if isinstance(value, list):
            return [walk(item) for item in value]
        if isinstance(value, dict):
            return {key: walk(item) for key, item in value.items()}
        return value

    redacted = walk(report) if marks else report
    remaining = _unescaped(json.dumps(redacted, ensure_ascii=False))
    for pid, text in local.items():
        if text in remaining:
            raise RuntimeError(f"Local-only passage text {pid} is still in the report; it must not be written")
    return redacted, len(marks)
