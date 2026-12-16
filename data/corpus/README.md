# Rehber korpusu

Regulation agent'ının atıf yapacağı rehber pasajları burada hazırlanır. Kaynakların seçimi ve kullanım koşulları: roadmap 6. madde ve `docs/rag-kaynak-listesi.md` (PR #1 ile `main`'e giriyor).

## Ne repoda, ne yerelde

| Yol | Repoda mı | İçerik |
|---|---|---|
| `sources.json` | Evet | Kaynak manifesti: kimlik, tür (`kind`), yetki alanı (`jurisdiction`), sürüm, URL, SHA-256, yayım tarihi (`available_at`), lisans, parçalama ayarı |
| `raw/` | Hayır | İndirilen kaynak dosyaları (`<source_id>.pdf`) |
| `build/` | Hayır | `passages.jsonl` (pasajlar) ve `report.json` (sayılar, uyarılar, korpus hash'i) |

MASAK rehberlerinin ve FATF-CEF-2023-11'in metni yeniden yayımlanamadığı için `raw/` ve `build/` repoya girmez. Herkes dosyaları kendi bilgisayarına indirir; hash kontrolü herkesin aynı metinle çalıştığını garanti eder.

## Kaynak türü

Her pasaj kaynağın türünü (`kind`), yetki alanını (`jurisdiction`, ör. "International guidance; not Turkish binding law") ve sürümünü (`version`) taşır. Regulation agent'ı bağlayıcı mevzuatı rehberden, gerçek kaynağı sentetik politikadan bu alanlarla ayırır. Tür adları `data/policies.json`'daki `Policy.kind` ile aynı biçimde (alt çizgili) yazılır.

| `kind` | Anlamı | Örnek |
|---|---|---|
| `tr_law` | Kanun; bağlayıcı | 5549 sayılı Kanun |
| `tr_regulation` | Yönetmelik veya tebliğ; bağlayıcı | Tedbirler Yönetmeliği |
| `tr_regulator_guidance` | MASAK rehberi; uygulama rehberi | Bankalar ŞİB rehberi |
| `international_guidance` | Uluslararası rehber; Türk hukukunda bağlayıcı değil | FATF yayınları |
| `synthetic_policy` | Proje için yazılmış sentetik kurum politikası; gerçek mevzuat değil | Kimliği `SYN-` ile başlamak zorunda |

## Komutlar

```
python scripts/build_corpus.py check     # hangi dosya var, sabitlenmiş mi, hash tutuyor mu
python scripts/build_corpus.py fetch     # eksik dosyaları indirir ve hash'i kontrol eder
python scripts/build_corpus.py build     # doğrulanmış dosyalardan pasajları üretir
```

`--source <kimlik>` ile tek kaynak seçilebilir. Hash tutmazsa betik durur: kaynak sessizce değişmiş olabilir.

Bir site otomatik indirmeyi engellerse dosyayı tarayıcıdan indirip `raw/<source_id>.pdf` adıyla kaydedin. Hash kontrolü aynı şekilde çalışır. fatf-gafi.org otomatik indirmeyi engelliyor (HTTP 403); FATF dosyaları bu yolla alınır. Engeli aşmaya (tarayıcı taklidi vb.) çalışılmaz.

## Yeni kaynak ekleme

1. `sources.json`'a `"status": "pending"` ile bir kayıt ekleyin: URL, lisans, parçalayıcı (`parser`) ve ayarları.
2. `fetch --source <kimlik>` ile indirin; `pin --source <kimlik>` hash'i ve indirme tarihini manifeste yazar.
3. `available_at` alanını elle doldurun. Kesin yayım günü bilinmiyorsa ayın son günü kullanılır; böylece kaynak, yayımlanmadan önceki bir vakada yanlışlıkla getirilmez. Sonra `"status": "active"` yapın.
4. `build` çalıştırın, `report.json`'daki uyarılara bakın.
5. `corpus_version` artırılır. Deney koşarken korpus değişmez; her deney çıktısı korpus sürümünü ve `passages_sha256`'yı kaydeder.

## Parçalayıcılar

| `parser` | Ne için | Pasaj kimliği |
|---|---|---|
| `coded_items` | Kodlu listeler (şüpheli işlem tipleri, şüphe kategorileri) | `MASAK-SIB-001-2:T-001-3.5` |
| `outline` | İçindekiler tablosu olan rehberler; başlıklar içindekilerden alınır | `MASAK-KH-2026-10:D.1:2` |
| `articles` | Mevzuat metinleri (`MADDE n –`) | `TR-5549:md4` |
| `numbered_paragraphs` | Numaralı paragraflı FATF yayınları | `FATF-RBA-BANK-2014:p59` |

Sayfa altı dipnotları için iki ayar var: `footnote_start` (dipnotun ilk satırına uyan desen; o satırdan sayfa sonuna kadar atılır) ve `numbered_footnotes` (dipnotları 1, 2, 3 … diye sırayla numaralanan yayınlar; sıradaki numarayla başlayan satırdan sayfa sonuna kadar atılır, kelimelere yapışık dipnot işaretleri de silinir). `numbered_paragraphs` ayrıca "1. Introduction" gibi numaralı bölüm başlığını, aynı numaralı paragrafın başlığı olarak alır. `summary_from_page` verilirse o sayfadan 1. paragrafa kadarki numarasız metin (yönetici özeti) `summary` kimliğiyle ayrı pasaj olur.

`skip_sections` ile kapsam dışı bölümler (ör. banka dışı sektörlere ayrılmış bölümler) derlemeye alınmaz.

Uzun bölümler cümle sınırından `max_chars` uzunluğunda parçalara bölünür; birden fazla parça varsa kimliğin sonuna `:1`, `:2` … eklenir.
