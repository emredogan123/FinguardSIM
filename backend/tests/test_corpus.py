"""Corpus preparation. Parser tests use synthetic text; real-file tests run only when
the (gitignored) source files are present locally."""
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from finguardsim.corpus import (
    CorpusError, SourceSpec, build, build_source, extract_pages, load_manifest,
    parse_articles, parse_coded_items, parse_numbered_paragraphs, parse_outline, verify,
)

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "data" / "corpus" / "sources.json"
RAW = ROOT / "data" / "corpus" / "raw"


def spec(**overrides) -> SourceSpec:
    base = dict(
        source_id="TEST-SRC", title="Test source", publisher="Test", kind="tr_regulator_guidance",
        version="1", version_date=None,
        available_at="2026-01-31T23:59:59+03:00", date_basis="test", language="tr",
        jurisdiction="test", url="https://example.org/source.pdf", page_url=None,
        sha256="0" * 64, retrieved_on="2026-12-16", license="all-rights-reserved",
        redistribute=False, attribution=None, parser="coded_items",
        options={"code_pattern": r"T-\d+\.\d+"}, status="active", notes=None)
    base.update(overrides)
    return SourceSpec.model_validate(base)


def lines(*texts, page=1):
    return [(page, t) for t in texts]


def test_manifest_is_valid_and_masak_text_stays_local():
    manifest = load_manifest(MANIFEST)
    assert len({s.source_id for s in manifest.sources}) == len(manifest.sources)
    for source in manifest.sources:
        if source.publisher == "MASAK":
            assert source.license == "all-rights-reserved" and not source.redistribute
            assert source.kind == "tr_regulator_guidance"
        if source.publisher.startswith("FATF"):
            assert source.kind == "international_guidance"
        if source.status == "active":
            assert source.sha256 and source.available_at and source.available_at.tzinfo


def test_active_source_must_be_pinned_and_dated():
    with pytest.raises(ValidationError, match="active source needs sha256"):
        spec(sha256=None)
    with pytest.raises(ValidationError, match="timezone"):
        spec(available_at="2026-01-31T23:59:59")
    spec(sha256=None, available_at=None, status="pending")  # pending may be incomplete


def test_licence_rules_are_enforced():
    with pytest.raises(ValidationError, match="cannot be redistributed"):
        spec(redistribute=True)
    with pytest.raises(ValidationError, match="attribution"):
        spec(license="cc-by-4.0", redistribute=True, attribution=None)


def test_synthetic_policies_are_marked_in_their_id():
    with pytest.raises(ValidationError, match="SYN- prefix"):
        spec(kind="synthetic_policy")
    with pytest.raises(ValidationError, match="SYN- prefix"):
        spec(source_id="SYN-BANK-POLICY")
    spec(source_id="SYN-BANK-POLICY", kind="synthetic_policy")


def test_hash_mismatch_stops_the_build(tmp_path):
    path = tmp_path / "TEST-SRC.pdf"
    path.write_bytes(b"%PDF-changed")
    with pytest.raises(CorpusError, match="mismatch"):
        verify(spec(), path)


def test_coded_items_keep_codes_groups_and_join_wrapped_lines():
    sections = parse_coded_items(lines(
        "6. Tipler", "Giriş metni.",
        "MÜŞTERİ PROFİLİNE İLİŞKİN", "TİPLER",
        "T-1.1", "Belgelerin yetersiz olması ve müşte-", "rinin isteksiz davranması.",
        "T-1.2 Hediye teklif edilmesi.",
        "BANKACILIK İŞLEMLERİNE İLİŞKİN TİPLER",
        "T-2.1 Çok sayıda kişi adına hesap açtırılması; KA/TFM",
        "KONTROLLERİ HAKKINDA SORU SORULMASI",
        "T-2.10 Ayrı kod, T-2.1 ile karışmaz.",
    ), r"T-\d+\.\d+", "TİPLER")
    assert [s.key for s in sections] == ["intro", "T-1.1", "T-1.2", "T-2.1", "T-2.10"]
    assert sections[1].title == "MÜŞTERİ PROFİLİNE İLİŞKİN TİPLER"
    assert sections[3].title == "BANKACILIK İŞLEMLERİNE İLİŞKİN TİPLER"
    passages, _ = build_source(spec(), ["\n".join(t for _, t in lines(
        "T-1.1", "Belgelerin yetersiz olması ve müşte-", "rinin isteksiz davranması."))], 1500)
    assert passages[0].text == "Belgelerin yetersiz olması ve müşterinin isteksiz davranması."
    # an upper-case line that is not followed by a code stays in the item text
    assert "KONTROLLERİ HAKKINDA" in " ".join(t for _, t in sections[3].lines)


def test_outline_uses_contents_page_and_nests_numbered_subsections():
    toc = lines("İÇİNDEKİLER", "A) GİRİŞ ......... 4", "B) YASA DIŞI ÖDEME ALTYAPILARI .... 5",
                "1) Tahsilat Hesapları ve Havuz", "Yapıları ........ 5", "2) Hesap Rotasyonu ....... 6")
    body = lines("REHBER BAŞLIĞI", "A) GİRİŞ", "Giriş metni.", "B) YASA DIŞI ÖDEME ALTYAPILARI",
                 "1) Tahsilat Hesapları ve Havuz", "Yapıları", "Havuz metni.",
                 "2) Hesap Rotasyonu", "Rotasyon metni.")
    sections, warnings = parse_outline(toc, body)
    assert warnings == []
    assert [(s.key, s.title) for s in sections] == [
        ("A", "GİRİŞ"), ("B", "YASA DIŞI ÖDEME ALTYAPILARI"),
        ("B.1", "Tahsilat Hesapları ve Havuz Yapıları"), ("B.2", "Hesap Rotasyonu")]
    assert [t for _, t in sections[2].lines] == ["Havuz metni."]
    assert sections[1].lines == []  # parent heading directly followed by its first subsection


def test_outline_matches_a_decimal_heading_worded_differently_in_the_body():
    toc = lines("4.1. Özel Dikkat ....... 5", "4.2. Teknolojik Risklere Karşı Tedbir .... 5")
    body = lines("4.1. Özel Dikkat", "Bir.", "4.2. Teknolojik Riskler", "İki.")
    sections, warnings = parse_outline(toc, body)
    assert [s.key for s in sections] == ["4.1", "4.2"]
    assert [t for _, t in sections[1].lines] == ["İki."]
    assert any("by number only" in w for w in warnings)


def test_articles_take_title_from_preceding_line_and_filter():
    sections = parse_articles(lines(
        "İKİNCİ BÖLÜM", "Müşterinin tanınması",
        "MADDE 3 – (1) Yükümlüler müşterinin kimliğini tespit eder.",
        "Şüpheli işlem bildirimi",
        "MADDE 4 – (1) Şüpheli işlemler Başkanlığa bildirilir.", "(2) Usul yönetmelikle belirlenir.",
        "İşlemlerin ertelenmesi", "MADDE 19/A – (1) Erteleme.",
        "GEÇİCİ MADDE 1 – Geçiş hükmü."), keep=["4", "19/A"])
    assert [(s.key, s.title) for s in sections] == [("md4", "Şüpheli işlem bildirimi"),
                                                    ("md19A", "İşlemlerin ertelenmesi")]
    assert [t for _, t in sections[0].lines][-1] == "(2) Usul yönetmelikle belirlenir."


def test_legislation_drops_page_footnotes_part_titles_and_footnote_markers():
    footnote = r"^(?:\(\d{1,3}\)|\d{1,3})\s+\d{1,2}/\d{1,2}/\d{4}\s+tarihli"
    pages = ["Amaç\nMADDE 1 – (1) Amaç metni.\nİKİNCİ BÖLÜM\nYükümlülükler\nMüşterinin tanınması8\n"
             "8 27/12/2020 tarihli ve 7262 sayılı Kanunla değiştirilmiştir.\nbu dipnot devam eder",
             "MADDE 3 – (1) Yükümlüler kimliği tespit eder.\n(Değişik: 24/2/2021) (2) İkinci fıkra.\n"
             "Şüpheli işlem bildirimi (1)(2)\nMADDE 4 – (1) Bildirim yapılır."]
    source = spec(parser="articles", options={"articles": ["3", "4"], "footnote_start": footnote})
    passages, _ = build_source(source, pages, 1500)
    assert [(p.passage_id, p.title) for p in passages] == [
        ("TEST-SRC:md3", "Müşterinin tanınması"), ("TEST-SRC:md4", "Şüpheli işlem bildirimi")]
    assert passages[0].text == "(1) Yükümlüler kimliği tespit eder. (Değişik: 24/2/2021) (2) İkinci fıkra."
    assert (passages[0].page_start, passages[0].page_end) == (2, 2)


def test_numbered_paragraphs_ignore_contents_lines_and_out_of_sequence_numbers():
    sections = parse_numbered_paragraphs(lines(
        "1. Introduction ........ 3", "Foreword text.",
        "1. Banks should identify risk.", "3. not a paragraph start", "2. Monitoring is ongoing."),
        keep=[2])
    assert [s.key for s in sections] == ["p2"]
    assert [t for _, t in sections[0].lines] == ["Monitoring is ongoing."]


def test_numbered_paragraphs_keep_summary_take_chapter_title_and_drop_footnotes():
    pages = ["Table of Contents\nExecutive Summary ........ 2",
             "Executive Summary\nFraud is a growing crime.\n1. Introduction\n1. Fraud is growing.1 Criminals adapt.\n"
             "1  See Europol (2023) and\nINTERPOL (2022).",
             "2. Banks monitor customers2 continuously and report risks3.\n2  FATF (2012).\n3  INR 10."]
    source = spec(parser="numbered_paragraphs", language="en",
                  options={"id_prefix": "p", "numbered_footnotes": True, "summary_from_page": 2})
    passages, _ = build_source(source, pages, 1500)
    assert [(p.passage_id, p.title, p.text) for p in passages] == [
        ("TEST-SRC:summary", "Executive Summary", "Fraud is a growing crime."),
        ("TEST-SRC:p1", "Introduction", "Fraud is growing. Criminals adapt."),
        ("TEST-SRC:p2", None, "Banks monitor customers continuously and report risks.")]


def test_skip_sections_drops_out_of_scope_sections():
    page = "T-1.1 Bankalar için gösterge.\nT-1.2 Kuyumcular için gösterge."
    passages, _ = build_source(spec(options={"code_pattern": r"T-\d+\.\d+", "skip_sections": ["T-1.2"]}), [page], 1500)
    assert [p.section for p in passages] == ["T-1.1"]


def test_long_sections_are_split_with_numbered_passage_ids():
    sentence = "Bu cümle bölünme testi içindir ve yeterince uzundur. "
    page = "T-1.1 " + sentence * 60 + "\nT-1.2 Kısa."
    passages, _ = build_source(spec(), [page], 400)
    ids = [p.passage_id for p in passages]
    assert ids[0] == "TEST-SRC:T-1.1:1" and ids[-1] == "TEST-SRC:T-1.2"
    assert all(len(p.text) <= 400 for p in passages)
    assert {(p.kind, p.jurisdiction, p.version) for p in passages} == {("tr_regulator_guidance", "test", "1")}
    assert passages[0].available_at.isoformat() == "2026-01-31T23:59:59+03:00"


def test_build_skips_pending_and_missing_sources_and_reports_incomplete(tmp_path):
    manifest = tmp_path / "sources.json"
    manifest.write_text(json.dumps({"corpus_version": "0.1.0", "max_chars": 1500, "sources": [
        json.loads(spec().model_dump_json()),
        json.loads(spec(source_id="TEST-PENDING", sha256=None, status="pending").model_dump_json()),
    ]}), encoding="utf-8")
    report = build(manifest, tmp_path / "raw", tmp_path / "out")
    assert report["passages"] == 0 and report["complete"] is False
    assert report["skipped"] == {"TEST-SRC": "raw file missing: run fetch",
                                 "TEST-PENDING": "pending: not pinned yet"}


@pytest.mark.skipif(not (RAW / "MASAK-SIB-001-2.pdf").exists(), reason="local source file not present")
def test_real_bank_guide_yields_all_173_coded_types():
    source = next(s for s in load_manifest(MANIFEST).sources if s.source_id == "MASAK-SIB-001-2")
    path = RAW / "MASAK-SIB-001-2.pdf"
    verify(source, path)
    passages, warnings = build_source(source, extract_pages(path), 1500)
    coded = [p for p in passages if p.section.startswith("T-001-")]
    assert len(coded) == 173 and warnings == []
    assert {p.title for p in coded} >= {"MÜŞTERİ PROFİLİNE İLİŞKİN TİPLER",
                                        "BANKACILIK İŞLEMLERİNE İLİŞKİN TİPLER"}


@pytest.mark.skipif(not (RAW / "TR-5549.pdf").exists(), reason="local source file not present")
def test_real_law_yields_selected_articles_without_footnotes():
    source = next(s for s in load_manifest(MANIFEST).sources if s.source_id == "TR-5549")
    path = RAW / "TR-5549.pdf"
    verify(source, path)
    passages, _ = build_source(source, extract_pages(path), 1500)
    assert [(p.section, p.title) for p in passages] == [
        ("md3", "Müşterinin tanınması"), ("md4", "Şüpheli işlem bildirimi"),
        ("md15", "Başkası hesabına işlem yapıldığının beyan edilmemesi"),
        ("md19A", "İşlemlerin ertelenmesi")]
    assert not any("tarihli ve 7262 sayılı" in p.text for p in passages)


@pytest.mark.parametrize("source_id, paragraphs", [("FATF-RBA-BANK-2014", 87), ("FATF-CEF-2023-11", 109)])
def test_real_fatf_publications_yield_every_numbered_paragraph(source_id, paragraphs):
    path = RAW / f"{source_id}.pdf"
    if not path.exists():
        pytest.skip("local source file not present")
    source = next(s for s in load_manifest(MANIFEST).sources if s.source_id == source_id)
    verify(source, path)
    passages, _ = build_source(source, extract_pages(path), 1500)
    assert sorted({int(p.section[1:]) for p in passages if p.section != "summary"}) == list(range(1, paragraphs + 1))
    assert not any("ILLICIT FINANCIAL FLOWS FROM" in p.text or "See Europol" in p.text for p in passages)
