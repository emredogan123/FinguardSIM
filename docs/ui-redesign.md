# Arayüz düzenlemesi — 12 Aralık 2026

Kullanıcı tarafından sağlanan soru listesi, yanıt belgesi, akış şeması ve koyu dashboard referansı incelendi. Boş soru formu cevap kaynağı sayılmadı. Yanıt belgesinin sonundaki notta 9 ve 17. cevapların örnek olduğu, E12'de ise şemanın görülmediği belirtiliyor; bunlar doğrulanmış banka politikası, yasal süre veya şema onayı olarak uygulanmadı.

## Tasarıma yansıyan ihtiyaçlar

| Kaynak | Uygulanan değişiklik |
|---|---|
| Cevap 4, 15 ve E4: dağınık bilgi / yan yana karşılaştırma | Vaka özeti; müşteri profili, normalize beklenen tutar ve aynı para birimindeki gözlenen giriş; işlemler ve ağ tek sekmede |
| Cevap 14: izleme ve bildirime sevk ayrımı | REVIEW: “Ek bilgi / izleme”; ESCALATE: “Uyum incelemesine gönder”. Üç öneri sözleşmesi korunur. (12 Aralık 2026: dört seçeneğe geçildi; arayüz etiketleri “İzlemeye al”, “Ek inceleme / bilgi gerekli”, “Uyum değerlendirmesine gönder”.) İzleme otomasyonu veya resmî bildirim eklenmedi. |
| Cevap 16 ve E9: kaynak ve gerekçe; belirsiz yüzde yerine kanıt | Tek tıkla kanıt ve kaynak işlem; karşı kanıt ve alternatif açıklamalar açılır ayrıntıda. Suç olasılığı / güven yüzdesi eklenmedi. |
| E2, E3: gerekçe ve geçmiş | Run geçmişi, kullanım, sürüm ve audit kayıtları ayrı sekmede; ham JSON ilk ekrandan kaldırıldı, ayrıntılarda korunur. |
| Akış şeması | Vaka → uzman analizleri → Investigator → Critic → karar adım göstergesi. Dört uzman bulgu kartı ve en fazla bir düzeltme görünümü. Atlanan modüller uygulanmış gibi gösterilmez. |
| Görsel referans | Koyu lacivert yüzeyler; mavi gezinme ve eylemler; mor/turkuaz kart vurguları; sütun ve halka grafiği. Veriler gerçek yerel kayıtlardan türetilir. |

Genel bakışta sayaçlar ve grafikler vaka başına **son** run üzerinden hesaplanır; örnek banka hacimleri ve oranları kopyalanmaz. İşlem grafiği para miktarını değil işlem adedini gösterir. Ayrı para birimleri birleştirilmez; XXX nominal birim olarak gösterilir.

Bu değişiklik analist karar/onay kayıt sistemi veya otomatik bilgi talebi değildir. Son kararın insanda kaldığı belirtilir; bankacılık aksiyonu yoktur. Sağlayıcı adaptörü ve sonlu backend akışı korunmuştur. Policy retrieval mevcut deterministik araç sonuçlarına bağlı çalışır; görseldeki dört uzman kartı ayrı, serbest paralel LLM servisleri iddiası taşımaz.

## Doğrulama

- TypeScript ve Vite derlemesi başarılı.
- Mevcut 51 backend testi geçti (bir Starlette/httpx deprecation uyarısı).
- Tarayıcıda genel bakış, vaka özeti, kanıt → kaynak işlem, işlem/ağ görünümü ve eski run geçmişi kontrol edildi.
- FGS-005 üzerinde yeni B3 demo çalıştırması tamamlandı, REVIEW ve eksik profil alanları korundu; gerçek LLM çağrısı yapılmadı.
