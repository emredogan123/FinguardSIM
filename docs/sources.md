# Veri kaynakları ve kontrollü politika koleksiyonu

Güncelleme: 12 Aralık 2026. Ana kaynak IBM AMLSim'in yayımlanmış 20K örneğidir: 20.000 hesap, 120.558 işlem ve FinGuardSim kurallarıyla oluşturulan 100 pilot vaka. [Kaynak manifesti, alarm üretimi ve değerlendirme sınırları](amlsim-integration.md). Küçük IBM örneği de korunur. Diğer kaynaklar indirilmiş veya entegre edilmiş gibi raporlanmaz.

## Korunan küçük kaynak örneği: IBM AMLSim

Kaynak: [IBM/AMLSim, sabit commit 7338a4bcb1af9bcfea2201ad7daccfe2a4d569ca](https://github.com/IBM/AMLSim/tree/7338a4bcb1af9bcfea2201ad7daccfe2a4d569ca/sample/outputs). Araştırma atfı: Toyotaro Suzumura ve Hiroki Kanezashi, AMLSim. [Resmî README](https://github.com/IBM/AMLSim) kullanma/atıf bilgisini açıklar.

Özgün `accounts.csv` (30 hesap), `alerts.csv` (2 mevcut alarm), `tx.csv` (45 işlem), `LICENSE` ve kaynak commit yanıtı `data/raw/amlsim/` altında tutulur. Dosyalar değiştirilmemiştir. Kaynak [Apache-2.0 lisansı](https://github.com/IBM/AMLSim/blob/7338a4bcb1af9bcfea2201ad7daccfe2a4d569ca/LICENSE) korunmuştur. Kaynak kimliği, indirme tarihi, SHA256'lar ve açık dönüştürme varsayımları `manifest.json` içindedir; adaptör yüklemede checksum'u doğrular. Bu küçük legacy örnek, güncel AMLSim'in `alert_transactions.csv` şemasıyla aynı değildir.

| Özgün alan | Kullanım |
|---|---|
| `ALERT_KEY`, `ACCOUNT_ID`, `EVENT_DATE` | Var olan alarm, inceleme öznesi ve özgün alarm tarihi |
| `TXN_ID`, `ACCOUNT_ID`, `COUNTER_PARTY_ACCOUNT_NUM` | İşlem kimliği ve yönlü transfer bağlantısı |
| `TXN_AMOUNT_ORIG`, `start`, `end`, `tx_count` | Özgün miktar; start=end ve tx_count=1 doğrulanır |
| `TXN_SOURCE_TYPE_CODE` | Transfer türü; yalnız veri, talimat değil |
| `ALERT_TEXT`, `CHECK_NAME`, `Escalated_To_Case_Investigation` | Sonuç/tipoloji sızıntısını önlemek için vaka paketinden çıkarılır |
| `suspicious`, `isFraud`, `modelID` | Kaynak etiketleri; KYC veya referans karar olarak kullanılmaz |

`AMLSIM-0` ve `AMLSIM-1` vaka kimlikleri özgün alarm kimliklerinden türetilir. Her alarm için, örnekte bulunan ve özgün alarm gününün sonuna kadar olan bütün gözlemlenmiş işlemler kullanılır. İkinci alarmda yalnız 26 işlem bu koşula uyar; daha sonraki işlemler geçmiş incelemeye sızdırılmaz. Veri tam banka ağı değildir; dış işlemler ve profil bilinmiyor olarak kalır. KYC mesleği, geliri ve şirket/sahiplik ilişkisi türetilmez.

Bu legacy CSV'de para birimi yoktur. `XXX` adaptörde tek belirsiz nominal birim olarak atanır; gerçek USD/TRY anlamına gelmez. `transaction.currency` eksik olarak korunur. Toplamlar yalnız bu nominal örneğin tekrarlanabilir aritmetiğidir; gerçek parasal toplam veya para birimi dönüşümü olarak kullanılamaz. Miktarlar başka para birimleriyle toplanmaz. Bu sınır ilgili `Case.simulated_context` içinde arayüz ve modele sunulur.

`start` günlerinin `2017-01-01 UTC + start gün` şeklinde takvimleştirilmesi açık adaptör bağlamıdır; kaynak [conf.json](https://github.com/IBM/AMLSim/blob/7338a4bcb1af9bcfea2201ad7daccfe2a4d569ca/conf.json) bu temel tarihi kullanır. Legacy örneğin kendi ayrıntılı zaman dilimi belgesi bulunmadığından eşleme özgün zaman gerçeği gibi sunulmaz. 2017 alarm tarihleri korunur; `reviewed_at=2026-11-03` geriye dönük araştırma incelemesidir. Böylece 2026'da yazılan rubrik 2017'de mevcutmuş gibi gösterilmez.

Adaptör özgün veriyle uçtan uca mekanik incelemeyi destekler. Dört öneri için bağımsız referans etiketi bulunmadığından bu iki vaka kontrollü karar doğruluğu deneyinin paydasına katılmaz. Özgün escalation/SAR/fraud etiketleri karar önerilerine çevrilmez.

## Kontrollü test vakaları

`data/cases.json` sekiz elle yazılmış, tamamen simüle edilmiş alarm, işlem ve varsa profil içerir. Harici benchmark iddiası taşımaz. Vaka kimlikleri nötrdür. Dört geliştirme ve dört test kimliği ile dondurulmuş referans öneriler `data/evaluation_manifest.json` içindedir. Bu dosya yalnız deney değerlendirme aracında okunur; API/orchestrator/retrieval'e verilmez. [Yerel inceleme rubriği v2](review-rubric-v2.md) etiketleme ölçütünü açıklar.

Geliştirme/test yapıları benzerdir. Bu ayrım yalnız mekanik deney protokolünü doğrular; bağımsız gerçek dünya genellemesi, model üstünlüğü veya analist zaman tasarrufu göstermez. Kontrollü demo sağlayıcısının sonuçları gerçek LLM kalitesi değildir.

## Değerlendirilen diğer kaynaklar

| Kaynak | Doğrulanan erişim/lisans/alan | Bu teslimde durum |
|---|---|---|
| [AMLNet v1, DOI 10.5281/zenodo.16736515](https://zenodo.org/records/16736515) | Açık kayıt; 691.3 MB CSV. Kayıt CC BY-NC 4.0 koşulunu belirtir; ticari kullanım ayrı izin ister. `nameOrig/nameDest` yönlü bağlantısı, AUD miktarı ve zamansal metadata açıklanmıştır. `isMoneyLaundering`, `isFraud`, tipoloji ve risk alanları sonuç veya üretilmiş metadata olabilir. Bunlar karar doğrusu veya doğrulanmış KYC sayılamaz. | Tam veri indirilmedi, vaka oluşturulmadı; şema dosya üzerinde doğrulanmadı. Mevcut alarm tablosu belirtilmediğinden var olan alarm eşlemesi ayrıca gereklidir. Canlı entegrasyon iddiası yok. |
| [SynthAML v1 koleksiyonu, DOI 10.6084/m9.figshare.c.6504421.v1](https://doi.org/10.6084/m9.figshare.c.6504421.v1) | Koleksiyon açık; öğe indirme sayfası bu oturumda 403 verdi. [Yazarların veri makalesi](https://doi.org/10.1038/s41597-023-02569-2) alarm ID/tarih/raporlandı-kapatıldı sonucu ile işlem zamanı, credit/debit, tür ve standardize log-DKK büyüklüğünü açıklar. Gerçek para miktarı, karşı taraf ağı ve meslek/gelir alanı bu şemada yoktur. | Veri dosyaları indirilmedi; dosya lisansı bu oturumda doğrulanamadığından yeniden dağıtılmadı. Standardize log büyüklükler gerçek DKK olarak toplanamaz; graph bağlantısı uydurulamaz. Üç öneriye ait referans karar yerine bildirim sonucu kullanılamaz. |

Diğer kaynaklar için lisans, gerçek dosya başlıkları, var olan alarm eşlemesi ve desteklenen deneyler doğrulanmadan ortak sözleşmeye otomatik aktarım yapılmaz. Araştırma kapsamı bu erişim sınırlarını gizlemez.

## Kontrollü politika koleksiyonu

`data/policies.json`, iki kısa özgün Türkçe araştırmacı özeti ve yerel inceleme rubriğini içerir. Özetler [FATF Banking Sector RBA, Ekim 2014](https://www.fatf-gafi.org/content/dam/fatf-gafi/guidance/Risk-Based-Approach-Banking-Sector.pdf.coredownload.pdf) paragraf 59–60 ve 66–68'e bağlanır. Kaynak paragraf 8 rehberin bağlayıcı olmadığını açıklar. Yerel eşikler FATF'ye atfedilmez; ulusal bağlayıcı mevzuat koleksiyonu bulunduğu iddia edilmez. Tam FATF metni yeniden dağıtılmamıştır; özetler resmî çeviri değildir.

Kaynak kimliği, bölüm, yargı alanı, kaynak türü, sürüm, URL ve `available_at` korunur. FATF kaynağında yalnız ay bilgisi bulunduğundan 2014 ay sonu ihtiyatlı availability sınırıdır. Güncel yerel rubrik 2026-12-12 tarihli v2 sürümüdür. Retrieval bu tarihten sonraki bir kaynağı geçmiş vaka incelemesine getirmez. Metadata anahtar kelime araması tek kontrollü koleksiyonla sınırlıdır; serbest internet araştırması yoktur.

Bir kaynağın bulunması veya kimliğinin geçerli olması, iddiayı semantik olarak desteklediğini kanıtlamaz. Ayrı değerlendirme alanları kanıt/iddia ve kaynak/iddia doğruluğunu ölçmek için vardır; insan değerlendirmesi yapılmayan alanlar ölçülmüş gibi doldurulamaz.
