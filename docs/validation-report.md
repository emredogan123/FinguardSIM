# Doğrulama durumu — 3 Kasım 2026

> **12 Aralık 2026 notu:** Karar etiketleri dörde çıktı (CLOSE / MONITOR / FURTHER_REVIEW / SEND_TO_COMPLIANCE_REVIEW; rubrik 2.0, protokol 2.0). Etiket geçişinden sonra `pytest -q` 52 test geçti, `npm run build` başarılı, demo deneyi yeniden üretildi (`artifacts/experiments-demo.json`). Aşağıdaki metin 3 Kasım durumudur; içindeki REVIEW eski etikettir ve FURTHER_REVIEW'a karşılık gelir.

Bu rapor gerçek yerel çalıştırmalara dayanır. Canlı LLM deney sonucu değildir.

## Çalıştırılan kontroller

- `python -m pytest -q`: **51 geçti**, 3.40 saniye. Bir Starlette/httpx deprecation uyarısı var; test başarısızlığı yok.
- `npm run build`: TypeScript kontrolü ve Vite derlemesi başarılı.
- Son B0–B3/ablation deneyi: 3 kilitli test vakası × 7 koşul × 2 tekrar = **42 başarılı run**, 0 FAILED. Karşılaştırma bütünlüğü geçti; ana varyantların kanıt paketleri aynı. Gerçek LLM çağrısı/token: 0.
- 6 kontrollü vaka ve checksum denetimli 2 özgün IBM AMLSim alarmı ortak Case şemasından geçti. Özgün iki alarmın gözlem pencerelerinde 45 ve 26 işlem var.
- Tarayıcıda vaka listesi, kontrollü B3 demo çalıştırması ve özgün AMLSim alarmının B3 demo sonucu doğrulandı. Özgün alarmda REVIEW ile profil, para birimi ve dış kapsam eksikleri korundu.
- Karar → işlem analizi kanıtı → `AMLSIM-TX-12` özgün işlem kaydı bağlantısı tarayıcıda doğrulandı. Ajan bulguları ve Critic denetimi görüntülendi. Backend API testleri audit ve ayrı run geçmişini de kontrol eder.
- `docs/schemas` içindeki dört JSON şeması koddan yeniden üretildi.

Deneyin tam kayıtları: `artifacts/experiments-demo.json`. Yeniden çalıştırma talimatları: `README.md` ve `docs/experiment-protocol.md`. Deney CLI varsayılan olarak dashboarddan ayrı `artifacts/experiments.db` kullanır.

## Kabul ölçütlerinin kapsamı

| Ölçüt | Mekanik doğrulama |
|---|---|
| AT01–AT03 | Vaka doğrulama, bilinmeyen profil, Decimal toplamları, para birimi ayrımı, graph tanıkları ve eksik bilgili REVIEW örneği |
| AT04–AT05 | Gerçek kaynak bölümü, geçersiz kaynak/kanıt kimliği reddi, yapılandırılmış bulgular ve iddia referansları |
| AT06–AT07 | Kontrollü desteksiz iddia/kesinlik/alternatif denetimi; sonlu akış, şema ve en fazla bir düzeltme |
| AT08 | Ayrı run, atomik kayıt, audit/kanıt değiştirme veya eksiltme reddi; kesilen çalışmanın FAILED olması |
| AT09 | Derlenen dashboard ve tarayıcıda vaka/karar/kanıt/işlem bağlantısı, uzman ve Critic görünümü |
| AT10 | Aynı kilitli listeyle 7 koşul ve 2 tekrar; süre/kullanım ve paydalı metrikler |
| AT11 | Bozuk girdi, araç/sağlayıcı hatası, geçersiz referans, veri talimatı denemesi ve gelecek bilgi testleri |

Bu tablo kontrollü adaptör ve deterministik kod doğrulamasıdır. Canlı modelin aynı kabul davranışını sağlayacağını veya iddialarının doğru olacağını kanıtlamaz.

## Tamamlanmayan dış doğrulamalar

- Ortamda API anahtarı ve sabit model kimliği bulunmadığı için gerçek LLM çağrısı yapılmadı. Sağlayıcı adaptörünün JSON protokolü kontrollü HTTP yanıtıyla test edildi; canlı erişim, gerçek model davranışı, token/maliyet ve model kalitesi doğrulanmadı.
- İddia desteği, politika ilgililiği ve iddia/kaynak uyumu için kör insan anotasyonu yapılmadı. Bu metrikler raporda ölçülmemiş/null.
- Gerçek uzmanlar tarafından model çıktısından bağımsız hazırlanmış, büyük ve temsili bir referans vaka kümesi bulunmuyor. Altı kontrollü vakanın benzer dev/test yapısı genelleme kanıtı değildir.
- PostgreSQL için sürücü, şema ve örnek servis yapılandırması var; çalışan bir PostgreSQL sunucusunda test yapılmadı. Kalıcılık testleri SQLite üzerinde çalıştı.
- AMLNet ve SynthAML tam dosyaları bu teslimde yüklenmedi; kaynak erişimi/alan/lisans sınırları `docs/sources.md` içinde. Entegre edilmiş gibi raporlanmıyor.

Prototip üstünlük, suç olasılığı, ulusal mevzuata uyum veya ölçülmemiş insan zaman tasarrufu iddia etmez.
