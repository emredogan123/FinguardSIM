# Mimari kararlar ve uygulama eşlemesi — v2

Dayanak: kökteki `FinGuardSim_Guncellenmis_Sistem_ve_Dashboard_Tasarimi.md`. Kullanıcının bu belgeyi uygulama talebi, önceki üç önerili prototipin kapsamını genişletir.

Ana veri kaynağı artık [IBM AMLSim 20K pilotudur](amlsim-integration.md). `amlsim.py` kaynak hash'lerini doğrular, gözlenen işlem kurallarıyla 100 vaka üretir ve açık kapsam sınırları uygular. KYC bilinmeyen kalır; fraud etiketleri ajanlardan ve dört sonuçlu referanslardan ayrıdır. Eski kontrollü deneyler ayrı veri kaynağıdır.

## Üç katman

1. **Bilgi toplama:** `aggregation.py` alarm bağlamını, Case snapshot’ını, görünür ağı ve açık müşteri kimliğiyle eşleşen geçmiş onayları toplar. Kaynakta olmayan tetikleyici, müşteri, segment veya banka bilgisi uydurulmaz. Geçmiş kayıtlar veri seti + müşteri kimliği + inceleme anıyla sınırlıdır; fixture hesap numarasının yeniden kullanımı müşteri ilişkisi sayılmaz.
2. **Hibrit analiz:** Orchestrator deterministik sonlu akıştır. Transaction ve Network araçtır; ayrıca LLM agent çağrılmaz. KYC ve Policy yorumları, Investigator, Critic ve Recommendation rollerine ortak kanıt paketi verilir. Critic en fazla bir düzeltme turu açar. Küçük, kontrollü korpus için tek anahtar kelime retrieval yaklaşımı korunur; gereksiz vector servisi kurulmaz. PostgreSQL destekli SQLAlchemy modeli sürer; yerel doğrulamalar SQLite üzerindedir.
3. **İnsan ve kayıt:** `workflow.py` analist kararı, override, ikinci inceleme, izleme, yeniden açma ve vaka olaylarını ayrı tablolarda atomik tutar. `expected_revision` çakışmaları reddeder. Karar, vaka + run + kaynak/bağlam snapshot’ı ve SHA256 ile saklanır. Reviewer onayı, ekrandaki sonradan değişmiş başka veriyi değil, sabit karar kaydını hedefler.

## Dört öneri ve geçişler

`CLOSE`, `MONITOR`, `FURTHER_REVIEW`, `SEND_TO_COMPLIANCE`. MONITOR analist kaydında sinyal ve gelecek tarih/olay koşulu; FURTHER_REVIEW ise istenen bilgi listesi gerektirir. Override gerekçesi zorunludur. Uyum değerlendirmesi resmî bildirim değildir.

`NEW → ANALYZING → IN_REVIEW → PENDING_REVIEW`. İkinci inceleme onayından sonra insan kararına göre `CLOSED`, `MONITOR`, `INFORMATION_NEEDED` veya `COMPLIANCE_REVIEW`. Geri gönderme veya gerekçeli yeniden açma `IN_REVIEW` durumuna döner. Eski kararlar/snapshot’lar silinmez. Onay bekleyen, kapalı veya izlenen vakada yeni analiz için önce ilgili süreç tamamlanır ya da vaka yeniden açılır.

Eski REVIEW ve ESCALATE kayıtları okunurken FURTHER_REVIEW ve SEND_TO_COMPLIANCE olarak sunulur; `legacy_recommendation` orijinal etiketi korur. V1 deney raporu yeniden yazılmaz. V2 dört-sınıflı referans manifesti ve açıkça simüle MONITOR örnekleri FGS-007 (dev), FGS-008 (test) ayrı sürümlüdür. Orijinal AMLSim veri byte/hash’leri değişmez.

## Dashboard

- Alarm, izleme, ikinci inceleme, uyum ve arşiv kuyrukları kalıcı durumdan türetilir. Sayaçlar ölçülmüş kayıt sayılarıdır.
- Tek Case Workspace: sticky başlık; alarm bağlamı; beklenen/gözlenen; okunabilir işlem özeti ve filtreli tablo; ağ; geçmiş vakalar; destek/karşı kanıt/alternatif/eksik bilgi bölümleri; politika; Investigator; görünür Critic; insan kararı ve audit.
- Araştırmacı ekranı güncel offline rapordan sınıf/kanıt ölçümleri, süre, çağrı/token ve maliyeti gösterir. İnsan kabul/override/geri gönderme/yeniden açma sayıları gerçek kayıtlardan gelir. İnsan bilgi toplama ve rapor yazma süreleri ölçülmemiş/null; vaka güven yüzdesi yoktur.

## Bilinçli sınırlar

Rol seçimi **yerel demo kimliğidir**, üretim kimlik doğrulaması değildir. Sabit kişiler `X-Demo-Actor` ile seçilir; API rol kontrolleri ve analist/reviewer ayrımı uygulanır. Gerçek bankada doğrulanmış oturum/SSO gerekir. Varsayılan sunucu 127.0.0.1 dinler. Bu teslim gerçek müşteri verisi veya resmî bildirim entegrasyonu değildir.

İzleme planı kalıcıdır; yeni olayın girilmesi ve vaka açılması kullanıcı tarafından yapılır. Banka olay aboneliği veya otomatik zamanlayıcı yoktur. Önceki karar anına gelecekteki politika/insan kararı taşınmaz. Yerel v2 rubrik 12 Aralık 2026 tarihli olduğundan daha eski as-of paketlerine getirilmez.

`bank_visible` modu özneye veya açıkça iç banka hesabına değen mevcut transferleri tutar. Harici bankanın sonraki hareketleri türetilmez. Graph filtreleri mevcut kenarlarda çalışır; döngü tanığı aynı fonun geri dönüşü sayılmaz. Güncel Case ile karar snapshot’ı kullanıcıya ayrı sunulur.

## Yerel deneme

Analist (demo) ile vaka açın ve analizi çalıştırın. Kanıtları kontrol edip karar, not ve gerekli planı ikinci incelemeye gönderin. İkinci inceleyici (demo) rolünde onay kuyruğundan snapshot’ı açın; notla onaylayın veya geri gönderin. Onaylı MONITOR izleme kuyruğuna gelir; yeni olay gerekçesiyle açılabilir. Araştırmacı rolü offline karşılaştırma ekranını açar. Demo model kalitesi kanıtı değildir.
