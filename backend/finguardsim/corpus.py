"""Guidance corpus preparation: pinned source files -> stable, citable passages.

Only the manifest (data/corpus/sources.json) is versioned. Raw files and built
passages stay local, so text whose licence forbids redistribution never enters
the public repository. Every source file is checked against its pinned SHA-256
before it is parsed; a silently changed source stops the build.
"""
from __future__ import annotations

import hashlib
import json
import re
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any, Literal

from pydantic import Field, model_validator

from .models import StrictModel

BUILDER_VERSION = "corpus-builder-1.3"
USER_AGENT = "FinGuardSim-research-prototype"

Line = tuple[int, str]  # (1-based page number, stripped text)


# What kind of text a source is, so binding law is never presented like guidance and a
# simulated institutional policy is never presented like real regulation. Same naming
# style as Policy.kind in data/policies.json (e.g. international_guidance_paraphrase).
SourceKind = Literal[
    "tr_law",                  # kanun (5549)
    "tr_regulation",           # yönetmelik, tebliğ
    "tr_regulator_guidance",   # MASAK rehberleri
    "international_guidance",  # FATF; not Turkish binding law
    "synthetic_policy",        # simulated bank policy written for the project; IDs start with SYN-
]


class SourceSpec(StrictModel):
    source_id: str = Field(pattern=r"^[A-Z0-9][A-Z0-9-]*$")
    title: str
    publisher: str
    kind: SourceKind
    version: str
    version_date: str | None
    available_at: datetime | None
    date_basis: str
    language: Literal["tr", "en"]
    jurisdiction: str
    url: str | None = Field(default=None, pattern=r"^https://")
    page_url: str | None = Field(default=None, pattern=r"^https://")
    sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    retrieved_on: date | None
    license: Literal["tr-official-text", "cc-by-4.0", "all-rights-reserved"]
    redistribute: bool
    attribution: str | None
    parser: Literal["coded_items", "outline", "articles", "numbered_paragraphs"]
    options: dict[str, Any] = Field(default_factory=dict)
    status: Literal["active", "pending"]
    notes: str | None

    @model_validator(mode="after")
    def _consistent(self) -> "SourceSpec":
        if self.available_at is not None and self.available_at.tzinfo is None:
            raise ValueError(f"{self.source_id}: available_at must include a timezone")
        if self.license == "all-rights-reserved" and self.redistribute:
            raise ValueError(f"{self.source_id}: all-rights-reserved text cannot be redistributed")
        if self.license == "cc-by-4.0" and not self.attribution:
            raise ValueError(f"{self.source_id}: CC BY 4.0 requires an attribution line")
        if (self.kind == "synthetic_policy") != self.source_id.startswith("SYN-"):
            raise ValueError(f"{self.source_id}: synthetic policies, and only they, use the SYN- prefix")
        if self.status == "active":
            missing = [name for name in ("url", "sha256", "available_at", "retrieved_on")
                       if getattr(self, name) is None]
            if missing:
                raise ValueError(f"{self.source_id}: active source needs {', '.join(missing)}")
        return self


class CorpusManifest(StrictModel):
    corpus_version: str = Field(pattern=r"^\d+\.\d+\.\d+$")
    max_chars: int = Field(ge=300, le=6000)
    sources: list[SourceSpec]

    @model_validator(mode="after")
    def _unique(self) -> "CorpusManifest":
        ids = [s.source_id for s in self.sources]
        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate source_id in corpus manifest")
        return self


class Passage(StrictModel):
    passage_id: str
    source_id: str
    kind: SourceKind
    jurisdiction: str
    version: str
    section: str
    title: str | None
    text: str
    page_start: int
    page_end: int
    language: str
    available_at: datetime
    license: str
    redistribute: bool
    url: str


class CorpusError(RuntimeError):
    """A source cannot be fetched, verified or parsed as pinned."""


@dataclass
class Section:
    key: str
    title: str | None = None
    lines: list[Line] = field(default_factory=list)
    number: str | int | None = None  # used by keep-filters


def load_manifest(path: Path) -> CorpusManifest:
    return CorpusManifest.model_validate(json.loads(path.read_text(encoding="utf-8")))


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def raw_path(raw_dir: Path, spec: SourceSpec) -> Path:
    return raw_dir / f"{spec.source_id}.pdf"


def verify(spec: SourceSpec, path: Path) -> None:
    if spec.sha256 is None:
        raise CorpusError(f"{spec.source_id}: no pinned SHA-256; run the pin step first")
    actual = sha256_file(path)
    if actual != spec.sha256:
        raise CorpusError(f"{spec.source_id}: SHA-256 mismatch (pinned {spec.sha256[:12]}…, "
                          f"file {actual[:12]}…). The source may have changed; do not build.")


def fetch(spec: SourceSpec, raw_dir: Path, timeout: int = 60) -> Path:
    """Download the source file unless it is already present. Does not verify."""
    target = raw_path(raw_dir, spec)
    if target.exists():
        return target
    manual = f"download it in a browser from {spec.page_url or spec.url} and save it as {target}"
    if not spec.url:
        raise CorpusError(f"{spec.source_id}: no direct URL; {manual}")
    request = urllib.request.Request(spec.url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = response.read()
    except (urllib.error.URLError, TimeoutError) as exc:
        raise CorpusError(f"{spec.source_id}: download failed ({exc}); {manual}") from exc
    if not data.startswith(b"%PDF"):
        raise CorpusError(f"{spec.source_id}: response is not a PDF; {manual}")
    raw_dir.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(".part")
    partial.write_bytes(data)
    partial.replace(target)
    return target


def extract_pages(path: Path) -> list[str]:
    from pypdf import PdfReader  # only the build step needs PDF parsing

    return [page.extract_text() or "" for page in PdfReader(path).pages]


# --- text helpers -----------------------------------------------------------

_PAGE_NUMBER = re.compile(r"^\d{1,3}$")
_LEADER = re.compile(r"\s*(?:\.\s*){3,}\s*(\d{1,3})\s*$|\s*…+\s*(\d{1,3})\s*$")


_FOOTNOTE_NUMBER = re.compile(r"^(\d{1,3})\s+\S")
_FOOTNOTE_MARKER = re.compile(r"(?<=[a-z])([’”)]?[.,;:]?)\d{1,3}(?=[.,;:]?(?:\s|$))")


def _lines(pages: list[str], first: int, last: int, drop: list[re.Pattern[str]],
           footnote_start: re.Pattern[str] | None = None, numbered_footnotes: bool = False) -> list[Line]:
    """Cleaned lines of the page range. Page-bottom footnotes are dropped: from the first
    line matching footnote_start, or (numbered_footnotes) from the first line that starts
    with the next expected footnote number, to the end of that page."""
    result: list[Line] = []
    footnote = 0  # last footnote number seen, for documents numbering footnotes 1, 2, 3 …
    for number in range(max(first, 1), min(last, len(pages)) + 1):
        raw_lines = [raw.strip() for raw in pages[number - 1].splitlines()]
        for index, raw in enumerate(raw_lines):
            # footnote_start sees the raw spacing: footnotes often are "12  Text" (two spaces)
            starts = _FOOTNOTE_NUMBER.match(raw) if numbered_footnotes else None
            if (footnote_start and footnote_start.search(raw)) or (starts and int(starts.group(1)) == footnote + 1):
                for rest in raw_lines[index:]:
                    later = _FOOTNOTE_NUMBER.match(rest)
                    if later and footnote < int(later.group(1)) <= footnote + 3:
                        footnote = int(later.group(1))
                break
            text = re.sub(r"\s+", " ", raw).strip()
            if not text or _PAGE_NUMBER.match(text) or any(p.search(text) for p in drop):
                continue
            result.append((number, text))
    return result


def _join(lines: list[Line]) -> str:
    out = ""
    for _, text in lines:
        if len(out) > 1 and out.endswith("-") and out[-2].isalpha() and text[:1].islower():
            out = out[:-1] + text  # word hyphenated across a line break
        else:
            out = f"{out} {text}" if out else text
    return re.sub(r"\s+", " ", out).strip()


def _norm(value: str) -> str:
    value = value.casefold().replace("̇", "").replace("ı", "i")
    return re.sub(r"[^0-9a-zçğöşü]", "", value)


def _is_upper(text: str) -> bool:
    letters = [c for c in text if c.isalpha()]
    return len(letters) >= 6 and text == text.upper()


def _chunks(text: str, max_chars: int) -> list[str]:
    if len(text) <= max_chars:
        return [text]
    sentences = re.split(r"(?<=[.;:!?])\s+(?=[\"“(A-ZÇĞİÖŞÜ0-9])", text)
    parts: list[str] = []
    current = ""
    for sentence in sentences:
        while len(sentence) > max_chars:  # one over-long sentence: split on a word boundary
            cut = sentence.rfind(" ", 0, max_chars)
            cut = cut if cut > 0 else max_chars
            if current:
                parts.append(current)
                current = ""
            parts.append(sentence[:cut].strip())
            sentence = sentence[cut:].strip()
        if current and len(current) + 1 + len(sentence) > max_chars:
            parts.append(current)
            current = sentence
        else:
            current = f"{current} {sentence}" if current else sentence
    if current:
        parts.append(current)
    return parts


# --- parsers ----------------------------------------------------------------

def parse_coded_items(lines: list[Line], code_pattern: str, group_suffix: str | None = None) -> list[Section]:
    """Items that start with a code (e.g. T-001-3.5, SK-04); upper-case runs ending in
    group_suffix are group headings and become the title of the following items."""
    code = re.compile(rf"^({code_pattern})(?![\w.])\s*(.*)$")
    intro = Section(key="intro")
    sections: list[Section] = []
    group: str | None = None
    pending: list[Line] = []

    def target() -> Section:
        return sections[-1] if sections else intro

    def flush(next_is_item: bool) -> None:
        nonlocal group
        if not pending:
            return
        joined = _join(pending)
        if next_is_item and group_suffix and joined.endswith(group_suffix):
            group = joined.replace(" / ", " ").replace("/ ", " ")
        else:
            target().lines.extend(pending)
        pending.clear()

    for page, text in lines:
        match = code.match(text)
        if match:
            flush(next_is_item=True)
            item = Section(key=match.group(1), title=group)
            if match.group(2):
                item.lines.append((page, match.group(2)))
            sections.append(item)
        elif group_suffix and _is_upper(text):
            pending.append((page, text))
        else:
            flush(next_is_item=False)
            target().lines.append((page, text))
    flush(next_is_item=False)
    return ([intro] if intro.lines else []) + sections


_LABEL = re.compile(r"^(?:(?P<letter>[A-ZÇĞİÖŞÜ])\)|(?P<paren>\d{1,2})\)|"
                    r"(?P<dec>\d{1,2}(?:\.\d{1,2})*)\.?)\s*(?P<title>[^\d\s.].*)$")


def parse_toc(lines: list[Line]) -> list[tuple[str, str, str]]:
    """Table-of-contents entries as (section key, heading text, title).
    'A)' starts a top level; '1)' under it becomes 'A.1'; '4.1.' stays '4.1'."""
    entries: list[tuple[str, str, str]] = []
    top: str | None = None
    buffer = ""
    for _, text in lines:
        if not buffer and not _LABEL.match(text):
            continue
        buffer = f"{buffer} {text}".strip()
        leader = _LEADER.search(buffer)
        if not leader:
            continue
        heading, buffer = buffer[:leader.start()].strip(), ""
        label = _LABEL.match(heading)
        if not label:
            continue
        if label["letter"]:
            top = key = label["letter"]
        elif label["paren"]:
            key = f"{top}.{label['paren']}" if top else label["paren"]
        else:
            key = label["dec"]
        entries.append((key, heading, label["title"].strip()))
    return entries


def _find_heading(body: list[Line], start: int, heading: str) -> tuple[int, int] | None:
    """Index and line count of the heading, allowing it to wrap over up to three lines."""
    wanted = _norm(heading)
    for i in range(start, len(body)):
        window = ""
        for j in range(i, min(i + 3, len(body))):
            window += _norm(body[j][1])
            if window.startswith(wanted):
                return i, j - i + 1
            if not wanted.startswith(window):
                break
    return None


def parse_outline(toc_lines: list[Line], body: list[Line]) -> tuple[list[Section], list[str]]:
    """Split the body at the headings listed in the table of contents, in order."""
    warnings: list[str] = []
    starts: list[tuple[int, int, str, str]] = []  # (line index, heading line count, key, title)
    position = 0
    for key, heading, title in parse_toc(toc_lines):
        found = _find_heading(body, position, heading)
        if not found and re.fullmatch(r"\d{1,2}(?:\.\d{1,2})*", key):
            # The body may word a decimal heading differently from the contents page;
            # a line that starts with the same number (e.g. "4.2. ") is then the heading.
            number = re.compile(rf"^{re.escape(key)}\.?\s+[^\d\s]")
            found = next(((i, 1) for i in range(position, len(body)) if number.match(body[i][1])), None)
            if found:
                warnings.append(f"heading matched by number only: {heading} -> {body[found[0]][1]}")
        if not found:
            warnings.append(f"heading not found in body: {heading}")
            continue
        starts.append((found[0], found[1], key, title))
        position = found[0] + found[1]
    sections = []
    for n, (index, size, key, title) in enumerate(starts):
        end = starts[n + 1][0] if n + 1 < len(starts) else len(body)
        sections.append(Section(key=key, title=title, lines=body[index + size:end]))
    if not starts:
        warnings.append("no table-of-contents heading matched; nothing parsed")
    return sections, warnings


_ARTICLE = re.compile(r"^(?P<kind>EK |GEÇİCİ )?MADDE\s+(?P<num>\d+(?:/[A-ZÇĞİÖŞÜ])?)\s*[–—-]\s*(?P<rest>.*)$")
_PART_HEADING = re.compile(r"^(?:[A-ZÇĞİÖŞÜ]+\s+)?(?:BÖLÜM|KISIM)$")


def parse_articles(lines: list[Line], keep: list[str] | None = None) -> list[Section]:
    """Turkish legislation split at 'MADDE n –'. The short line right before an article
    is its title (e.g. 'Şüpheli işlem bildirimi')."""
    sections: list[Section] = []
    skip_part_title = False
    for page, text in lines:
        if _PART_HEADING.match(text):  # "İKİNCİ BÖLÜM" and the part title on the next line
            skip_part_title = True
            continue
        if skip_part_title:
            skip_part_title = False
            continue
        match = _ARTICLE.match(text)
        if not match:
            if sections:
                sections[-1].lines.append((page, text))
            continue
        title = None
        if sections and sections[-1].lines:
            # drop footnote markers such as "tanınması8" or "transferler (1)(2)"
            last = re.sub(r"(?:\s*\(\d{1,2}\))+$", "", sections[-1].lines[-1][1])
            last = re.sub(r"(?<=[^\d\s(])\d{1,2}$", "", last).strip()
            if last and len(last) <= 80 and not last.endswith((".", ":", ";", ",", ")")):
                sections[-1].lines.pop()
                title = last
        prefix = {"EK ": "ekmd", "GEÇİCİ ": "gmd"}.get(match["kind"] or "", "md")
        section = Section(key=f"{prefix}{match['num'].replace('/', '')}", title=title,
                          number=None if match["kind"] else match["num"])
        if match["rest"]:
            section.lines.append((page, match["rest"]))
        sections.append(section)
    if keep is not None:
        sections = [s for s in sections if s.number in set(keep)]
    return sections


_PARAGRAPH = re.compile(r"^(\d{1,3})\.\s+(\S.*)$")


def _is_heading(text: str) -> bool:
    return len(text) <= 80 and not text.endswith((".", ":", ";", ","))


def parse_numbered_paragraphs(lines: list[Line], prefix: str = "p", keep: list[int] | None = None,
                              summary_from_page: int | None = None) -> list[Section]:
    """Paragraphs numbered 1., 2., 3. … in strict sequence; table-of-contents lines and
    out-of-sequence numbers (lists inside paragraphs) do not start a paragraph. A numbered
    chapter heading ("1. Introduction") directly followed by the paragraph with the same
    number becomes that paragraph's title. With summary_from_page, the unnumbered text from
    that page up to paragraph 1 (an executive summary) becomes the section "summary"."""
    sections: list[Section] = []
    summary: Section | None = None
    expected = 1
    for page, text in lines:
        match = _PARAGRAPH.match(text)
        if (not sections and summary_from_page is not None and page >= summary_from_page
                and not (match and int(match.group(1)) == 1)):
            if summary is None:
                summary = Section(key="summary", title=text if _is_heading(text) else None)
                if summary.title:
                    continue
            summary.lines.append((page, text))
            continue
        last = sections[-1] if sections else None
        if (match and last and int(match.group(1)) == last.number and len(last.lines) == 1
                and last.title is None and _is_heading(last.lines[0][1])):
            last.title = last.lines[0][1]
            last.lines = [(page, match.group(2))]
        elif match and int(match.group(1)) == expected and not _LEADER.search(text):
            sections.append(Section(key=f"{prefix}{expected}", lines=[(page, match.group(2))], number=expected))
            expected += 1
        elif sections:
            sections[-1].lines.append((page, text))
    if keep is not None:
        sections = [s for s in sections if s.number in set(keep)]
    return ([summary] if summary and summary.lines else []) + sections


# --- build ------------------------------------------------------------------

def build_source(spec: SourceSpec, pages: list[str], max_chars: int) -> tuple[list[Passage], list[str]]:
    if spec.available_at is None or spec.url is None:
        raise CorpusError(f"{spec.source_id}: only active (pinned) sources can be built")
    options = spec.options
    first, last = options.get("pages", [1, len(pages)])
    drop = [re.compile(p) for p in options.get("drop_lines", [])]
    footnote = re.compile(options["footnote_start"]) if options.get("footnote_start") else None
    warnings: list[str] = []
    if spec.parser == "coded_items":
        sections = parse_coded_items(_lines(pages, first, last, drop), options["code_pattern"],
                                     options.get("group_suffix"))
    elif spec.parser == "outline":
        toc_first, toc_last = options["toc_pages"]
        sections, warnings = parse_outline(_lines(pages, toc_first, toc_last, drop),
                                           _lines(pages, options["body_start_page"], last, drop))
    elif spec.parser == "articles":
        sections = parse_articles(_lines(pages, first, last, drop, footnote), options.get("articles"))
    else:
        sections = parse_numbered_paragraphs(_lines(pages, first, last, drop, footnote,
                                                    bool(options.get("numbered_footnotes"))),
                                             options.get("id_prefix", "p"), options.get("keep"),
                                             options.get("summary_from_page"))
    skip = set(options.get("skip_sections", []))  # e.g. sections written for other sectors
    passages: list[Passage] = []
    for section in sections:
        if section.key in skip:
            continue
        text = _join(section.lines)
        if options.get("numbered_footnotes"):
            # in-text footnote markers glued to a word: "intelligence.1", "Recommendations25"
            text = _FOOTNOTE_MARKER.sub(r"\1", text)
        if not text:  # e.g. a parent heading followed directly by its first subsection
            continue
        page_numbers = [page for page, _ in section.lines]
        parts = _chunks(text, max_chars)
        for index, part in enumerate(parts, 1):
            suffix = f":{index}" if len(parts) > 1 else ""
            passages.append(Passage(
                passage_id=f"{spec.source_id}:{section.key}{suffix}", source_id=spec.source_id,
                kind=spec.kind, jurisdiction=spec.jurisdiction, version=spec.version,
                section=section.key, title=section.title, text=part,
                page_start=min(page_numbers), page_end=max(page_numbers), language=spec.language,
                available_at=spec.available_at, license=spec.license,
                redistribute=spec.redistribute, url=spec.url))
    ids = [p.passage_id for p in passages]
    duplicates = sorted({i for i in ids if ids.count(i) > 1})
    if duplicates:
        raise CorpusError(f"{spec.source_id}: duplicate passage IDs {duplicates[:5]}")
    if not passages:
        raise CorpusError(f"{spec.source_id}: parser produced no passages")
    return passages, warnings


def build(manifest_path: Path, raw_dir: Path, out_dir: Path, only: set[str] | None = None) -> dict[str, Any]:
    """Build passages for every active source whose raw file is present and verified.
    Writes passages.jsonl and report.json; the report says whether the corpus is complete."""
    manifest = load_manifest(manifest_path)
    report: dict[str, Any] = {
        "corpus_version": manifest.corpus_version, "builder_version": BUILDER_VERSION,
        "manifest_sha256": sha256_file(manifest_path), "sources": {}, "skipped": {},
    }
    passages: list[Passage] = []
    for spec in manifest.sources:
        if only and spec.source_id not in only:
            continue
        if spec.status != "active":
            report["skipped"][spec.source_id] = "pending: not pinned yet"
            continue
        path = raw_path(raw_dir, spec)
        if not path.exists():
            report["skipped"][spec.source_id] = "raw file missing: run fetch"
            continue
        verify(spec, path)
        built, warnings = build_source(spec, extract_pages(path), manifest.max_chars)
        passages.extend(built)
        report["sources"][spec.source_id] = {"passages": len(built), "sha256": spec.sha256,
                                             "warnings": warnings}
    out_dir.mkdir(parents=True, exist_ok=True)
    body = "".join(p.model_dump_json() + "\n" for p in passages)
    (out_dir / "passages.jsonl").write_text(body, encoding="utf-8", newline="\n")
    report["passages"] = len(passages)
    report["passages_sha256"] = hashlib.sha256(body.encode("utf-8")).hexdigest()
    report["complete"] = not report["skipped"] and not only
    (out_dir / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                         encoding="utf-8", newline="\n")
    return report
