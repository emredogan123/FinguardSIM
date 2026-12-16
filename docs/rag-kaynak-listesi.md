# Rehber korpusu: kaynak listesi

Durum: **Öncelik 1 listesi 16 Aralık 2026'da kabul edildi.** Liste kapalı değil; gerekirse yeni kaynak eklenir (bkz. "Sonradan kaynak ekleme"). Bu belge roadmap 6. maddenin ilk iki alt işini kapsar: kaynak listesi ve telif kontrolü. Kaynaklar ve kullanım koşulları 16 Aralık 2026'da resmî sitelerden kontrol edildi. Tasarımın geri kalanı için bkz. [architecture-v3-langgraph.md](architecture-v3-langgraph.md), "Kaynak korpusu ve RAG".

## Seçim ölçütleri

1. Banka uyarısını inceleyen analistin kararına doğrudan yarar: şüpheli işlem tipi, risk göstergesi, müşteri tanıma, sürekli izleme, sıkılaştırılmış tedbir.
2. Resmî yayımlayıcıdan gelir (MASAK, FATF, Resmî Gazete).
3. Sürümü ve yayım tarihi bellidir. `available_at` alanı ve tarih filtresi buna dayanır.
4. Vakalarımızdaki göstergelerle eşleşir: profil uyumsuzluğu, eksik profil, para toplama (fan-in), dağıtma (fan-out), döngü, üçüncü kişi hesapları.

## Kullanım koşulları (telif kontrolü)

| Kaynak türü | Durum | Repoda ne tutulur |
|---|---|---|
| Türk mevzuatı: kanun, Cumhurbaşkanlığı kararnamesi, yönetmelik, tebliğ, genelge | 5846 sayılı FSEK md. 31'e göre resmen yayımlanmış bu metinlerin çoğaltılması ve işlenmesi serbesttir (mevzuat.gov.tr'den kontrol edildi). | Metin ve pasajlar repoya konabilir. |
| MASAK rehberleri | FSEK md. 31'in saydığı türlerden değil. MASAK sitesinin altbilgisinde "Tüm hakları saklıdır" yazıyor; incelediğimiz PDF'lerde ayrı bir lisans notu bulamadık. | **Metin repoya konmaz.** Repoda kaynak kimliği, URL, SHA-256 ve indirme betiği tutulur; metin yerelde indirilir. İstenirse MASAK'tan yazılı izin istenebilir. |
| FATF yayınları | FATF'ın güncel kullanım koşullarına göre yazılı içerik **CC BY 4.0** lisanslı. Koşullar, yayın tarihi ne olursa olsun bütün içeriğe uygulanıyor; eski PDF'lerin içindeki "All rights reserved" notunun yerini almış görünüyor. Logo, kapak ve görseller lisansın dışında. | Metin repoya konabilir. Şartlar: atıf `FATF (ay, yıl), Başlık, URL`; yapılan değişiklik belirtilir; Türkçe özet uyarlama sayılır ve FATF'ın istediği uyarı cümlesi eklenir; çeviri "Unofficial translation" diye işaretlenir. Başka kurumlarla ortak yayınlarda (ör. CEF 2023: FATF, Interpol, Egmont Group) koşulların ortak kurumların haklarını kapsayıp kapsamadığı belli değil; bu yayınların metni repoya konmaz. |

**Mevcut korpusta yapılacak düzeltme:** `data/policies.json` içindeki iki FATF kaydı (`FATF-RBA-2014-59-60`, `FATF-RBA-2014-66-68`) Türkçe özettir. Bu, FATF koşullarında uyarlama sayılır. Bu kayıtlara FATF'ın atıf biçimi ve uyarlama uyarısı eklenmeli.

## Öncelik 1: ilk korpus

| Kimlik (öneri) | Kaynak | Yayımlayan, sürüm, tarih | Dil | Ne işe yarar | Kullanım |
|---|---|---|---|---|---|
| `MASAK-SIB-001-2` | Şüpheli İşlem Bildirim Rehberi (Bankalar ve Bankacılık Faaliyeti ile Sınırlı Olmak Üzere PTT), MSK-RHB-ŞİB-001, 45 sayfa | MASAK, sürüm 2.0, 08.05.2024 (ilk sürüm 2014) | TR | 6. bölümde (s. 34–45) **173 kodlu şüpheli işlem tipi** var. Kodlar `T-001-<grup>.<sıra>` biçiminde; pasaj kimliği hazır. Gruplar: müşteri profili (8), işlemler (4), bankacılık işlemleri (112), terör örgütü bağlantısı ve riskli ülkeler (23), kâr amacı gütmeyen kuruluşlar (9), kitle imha silahlarının finansmanı (17). | Yalnız kimlik + URL + hash |
| `MASAK-SK-2026-08` | Şüphe Kategorileri Referans Tablosu, 13 sayfa | MASAK, 21.08.2026 | TR | `SK-01`, `SK-02` … kodlu şüphe kategorileri; her biri için açıklama ve ilgili kanun maddesi. Recommendation ve Regulation'ın şüpheyi doğru kategoriyle adlandırması için. | Yalnız kimlik + URL + hash |
| `MASAK-KH-2026-10` | Kiralık Hesaplarla Mücadele Şüpheli İşlem Bildirimi Rehberi, 46 sayfa | MASAK, Ekim 2026 (PDF tarihi 09.10.2026) | TR | Grafla en çok örtüşen Türkçe kaynak: tahsilat hesapları ve havuz yapıları, fonların aktarılması ve dağıtılması, hesap rotasyonu, çok katmanlı yapılar, kiralık hesapların tespiti, ŞİB'den önce yapılacaklar ve **bankalar için risk göstergeleri** (H.1, s. 29–31). | Yalnız kimlik + URL + hash |
| `MASAK-ST-2025-09` | Sıkılaştırılmış Tedbirler Rehberi, 19 sayfa | MASAK, Eylül 2025 (PDF tarihi 29.09.2025) | TR | Özel dikkat gerektiren işlemler, riskli ülkeler, yüksek riskli durumlar, sıkılaştırılmış müşteri tanıma. MONITOR ile FURTHER_REVIEW arasındaki "ek bilgi iste" adımları için. | Yalnız kimlik + URL + hash |
| `TR-5549` | 5549 sayılı Suç Gelirlerinin Aklanmasının Önlenmesi Hakkında Kanun | 11.10.2006 tarihli; RG 18.10.2006 / 26323; kullanılan birleştirilmiş metinde son değişiklik 7521 sayılı Kanun (yürürlük 26.07.2024) | TR | Md. 3 (müşterinin tanınması), md. 4 (şüpheli işlem bildirimi: bildirimin hukuki eşiği), md. 15 (başkası hesabına işlem yapıldığının beyan edilmemesi), md. 19/A (işlemlerin ertelenmesi). | Metin repoya konabilir |
| `TR-OTY` | Suç Gelirlerinin Aklanmasının ve Terörün Finansmanının Önlenmesine Dair Tedbirler Hakkında Yönetmelik | RG 09.01.2008 / 26751; kullanılan birleştirilmiş metinde son değişiklik 11845 sayılı Cumhurbaşkanı Kararı (yürürlük 07.10.2026) | TR | Md. 17 (başkası hesabına hareket edenler), md. 18 (özel dikkat gerektiren işlemler), md. 19 (müşteri durumunun ve işlemlerin izlenmesi), md. 22 (işlemin reddi), md. 25 (riskli ülkeler), md. 26/A (sıkılaştırılmış tedbirler), md. 27–28 (şüpheli işlem bildirimi). | Metin repoya konabilir |
| `FATF-REC-2026-06` | The FATF Recommendations | FATF, "As amended June 2026" | EN | Yalnız ilgili bölümler: R.1 (risk temelli yaklaşım), R.10 (müşteri tanıma), R.20 (şüpheli işlem bildirimi) ve yorum notları. Sayfadaki PDF bağlantıları 2012 ve Şubat 2025 dosya adlarını gösteriyor; Haziran 2026 metninin hangi dosyada olduğu hazırlama sırasında doğrulanacak. | CC BY 4.0, atıfla |
| `FATF-RBA-BANK-2014` | Risk-Based Approach Guidance for the Banking Sector | FATF, Ekim 2014 | EN | Korpusta zaten iki özetle var (paragraf 59–60 ve 66–68). FATF'ın kendi notuna göre 2025'te R.1'de yapılan değişiklikleri yansıtmıyor; bu sınır pasajda belirtilir. | CC BY 4.0, atıfla |
| `FATF-CEF-2023-11` | Illicit Financial Flows from Cyber-Enabled Fraud | FATF, Kasım 2023 | EN | Para katırı (money mule) göstergeleri: profile uymayan sık ve büyük işlemler, küçük deneme ödemesinin ardından büyük ödemeler, başkası adına işlem; ağ analiziyle bulunan örnek vakalar. | Ortak yayın (FATF, Interpol, Egmont Group); temkinli davranılıp metin yalnız yerelde tutulur |

## Öncelik 2: gerekirse sonra

| Kaynak | Tarih | Neden şimdi değil |
|---|---|---|
| MASAK ŞİB Rehberi, Ödeme ve Elektronik Para Kuruluşları (MSK-RHB-ŞİB-006, sürüm 2.0) | Haziran 2024 | Vakalarımız banka vakası; karşı taraf ödeme kuruluşu olan vakalar gelirse eklenir. |
| MASAK Hawala ve Benzeri Alternatif Değer Transfer Sistemleri ŞİB Rehberi | Eylül 2026 | Döviz/hawala deseni olan vaka yok. |
| MASAK Finansal Kuruluşlara Yönelik Terörizmin Finansmanıyla Mücadele Rehberi | 2025 | Terörün finansmanı vakası yok. |
| MASAK Gerçek Faydalanıcı rehberi, Kamusal Nüfuz Sahibi Kişiler rehberi | 2022 | Tüzel kişi veya siyasi nüfuz sahibi müşteri vakası gelirse. |
| FATF Professional Money Laundering | Temmuz 2018 | Örgütlü katır ağları; CEF 2023 raporu ilk sürüm için yeterli. |
| FATF Combating End-to-End Illicit Financial Flows Linked to Scam Compounds | 2026 | Ağ analizi ve kümeleme önerileri; Network bulgusunu desteklemek için eklenebilir. |
| FATF–Egmont Trade-Based Money Laundering: Risk Indicators | Mart 2021 | Ticaret vakası yok. |
| Uyum Programı Yönetmeliği | RG 16.09.2008 / 26999 | Kurum içi süreçle ilgili; tek vaka kararına az katkı. |

## Kapsam dışı

- MASAK'ın diğer sektör rehberleri (noter, avukat, kuyumcu, emlak vb.).
- MASAK'ın 2015 tarihli "Bankalar için … temel esaslar" broşürü: eski eşik tutarları içeriyor, 2024 rehberi yerini tutuyor.
- Türkiye'nin FATF karşılıklı değerlendirme raporu (5. tur): ülke düzeyinde bir değerlendirme, vaka kararına girmez.
- Yaptırım listeleri ve duyurular: yaptırım taraması ayrı bir iş, bu projenin kapsamında değil.

## Hazırlama betiği için notlar

- **Pasaj kimliği:** `<kaynak>:<bölüm veya kod>`; aynı bölümde birden fazla pasaj varsa sonuna `:<sıra>` eklenir. Örnekler: `MASAK-SIB-001-2:T-001-3.5`, `MASAK-KH-2026-10:D.1:2`, `FATF-REC-2026-06:R20`, `TR-5549:md4`.
- **Sürüm:** Kaynak güncellenirse yeni kimlik verilir (`SIB-001-2` → `SIB-001-3`). Eski kimlik silinmez; eski deney çıktılarındaki atıflar çözülmeye devam eder.
- **Tarih filtresi:** `available_at` = yayım tarihi. Vakaların inceleme tarihleri sentetik: kontrollü vakalar 03.11.2026, AMLSim 20K 12.12.2026. Öncelik 1'deki bütün kaynaklar bu tarihlerden önce yayımlandığı için filtre şu an hiçbirini dışarıda bırakmıyor. Bu tarihlerden sonra yayımlanan bir kaynak eklenirse o vakalarda getirilmez.
- **Boyut:** Öncelik 1 birkaç yüz pasaj eder (yalnız banka rehberinde 173 tip var). Tasarımda dendiği gibi ayrı bir vektör veritabanı gerekmez.
- **Dil:** MASAK kaynakları Türkçe, FATF kaynakları İngilizce, vaka metinleri Türkçe. Gömme modeli iki dili de desteklemeli; seçim ekipte.
- **Hash:** Betik indirdiği her dosyanın SHA-256'sını listedeki değerle karşılaştırır. Değer tutmazsa durur: kaynak sessizce değişmiş olabilir.
- **FATF dosyaları:** fatf-gafi.org otomatik indirmeyi engelliyor (HTTP 403). FATF PDF'leri tarayıcıdan indirilip `data/corpus/raw/<kimlik>.pdf` adıyla kaydedilir; hash kontrolü aynı şekilde çalışır.

## Sonradan kaynak ekleme

Öncelik 2'deki bir kaynak ya da yeni bir kaynak şu adımlarla eklenir:

1. Bu belgedeki öncelik 1 tablosuna bir satır eklenir: kimlik, kaynak, yayımlayan, sürüm, tarih, dil, ne işe yaradığı, kullanım koşulu.
2. Kaynağın kullanım koşulu kontrol edilir ve yukarıdaki üç türden birine göre karar verilir: metin repoya konur ya da yalnız kimlik, URL ve hash tutulur.
3. Hazırlama betiğinin kaynak listesine URL ve SHA-256 eklenir.
4. Retrieval değerlendirmesi yeniden çalıştırılır. Yeni kaynak recall@5'i düşürürse nedeni not edilir.
5. Korpusun sürüm numarası artırılır.

**Deney sırasında korpus değişmez.** Her deney çıktısı kullandığı korpus sürümünü kaydeder. Deney koşulurken eklenen bir kaynak, bir sonraki deney sürümüne girer. Böylece koşullar arasındaki fark korpus değişikliğinden değil, mimari farkından gelir.

## Açık soru

MASAK rehberleri için yalnız yerel indirme yeterli mi, yoksa MASAK'tan yazılı izin isteyelim mi? İzin gelirse pasaj metinleri de repoda tutulabilir; deney başkaları tarafından daha kolay tekrarlanır.
