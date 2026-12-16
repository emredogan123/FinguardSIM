# LangGraph geçişi

16 Aralık 2026. Dayanak: ekibin [v3 tasarımı](https://github.com/emredogan123/FinguardSIM/blob/ahmet/docs/architecture-v3-langgraph.md).

İlk aşamada mevcut v2 davranışı LangGraph 1.3.3 üzerine taşındı. Vaka yükleme, araçlar, retrieval, uzmanlar, Investigator, Critic, tek düzeltme, öneri ve doğrulama ayrı düğümlerdir. B0/B1/B2/B3 ile mevcut v2 ablation yolları korunur. Karar snapshot'ı, insan onayı ve izleme `workflow.py` içinde kalır.

Geçiş öncesi kaydedilen 66 vaka/varyant çıktısı, LangGraph çalıştırmasıyla karşılaştırıldı: kararlar, kanıtlar, bulgular, Critic ve düzeltme sayısı birebir eşleşti. Kontrol sekiz kontrollü vakanın yedi koşulunu ve AMLSim pilotunun beş penceresinden birer vakanın B0/B3 koşullarını kapsar. Bu bir mekanik eşdeğerlik kontrolüdür; LLM kalitesi ölçümü değildir.

LangSmith tracing, ortam değişkenleriyle açılmış olsa bile `tracing_context(enabled=False)` içinde kapalı tutulur. LangGraph checkpoint kullanılmaz; kalıcı kayıt mevcut Store'dadır. Süreç kesilirse mevcut başlangıç kurtarması RUNNING kaydını FAILED yapar; otomatik devam özelliği eklenmiş sayılmaz.

İkinci aşamada yedi rol, role özel Markdown prompt'ları, sınırlı veri paketleri, paralel uzmanlar ve protokol 3.0 eklendi. Eski protokol 2.0 raporları korunur. Yeni koşullarda `no_critic` kaldırıldı; B2 aynı kontrolü sağlar. Eski run kayıtları okunabilir.

## Yedi rol ve bilgi sınırları

| Rol | Görebildiği temel girdiler | Çıktı |
| --- | --- | --- |
| Transaction | Alarm bağlamı, deterministik işlem kanıtı | Finding |
| KYC | Profil kanıtı, işlem özeti | Finding |
| Network | Graph kanıtı, profiller çıkarılmış gözlenen alt ağ | Finding |
| Policy | Getirilmiş pasajlar, araç gösterge özeti | Finding |
| Investigator | Dört uzman bulgusu, kanıt kataloğu, onaylı geçmiş | Finding |
| Critic | Investigator, uzman bulguları, tüm kanıtlar ve pasajlar | Critique |
| Recommendation | Son Investigator, Critic, kanıt kataloğu, yerel rubrik | DecisionProposal |

Prompt'lar `backend/finguardsim/prompts/*.md` dosyalarındadır. Bunlar çalışma anında yüklenen rol talimatlarıdır; ajanların yetkisini Markdown değil, `agents.py` veri seçimi, Pydantic sözleşmeleri ve referans kontrolleri sınırlar. Model araç, shell veya web çağırmaz. Sayısal/graph hesapları deterministik araçlarda kalır.

Dört uzman ayrı LangGraph düğümleridir. `LLM_MAX_PARALLEL_AGENTS=2` varsayılandır; 1–4 aralığında sınırlandırılır. Sonuçlar tamamlanma sırasıyla değil Transaction/KYC/Network/Policy sırasıyla birleşir. Hata veren uzman varsa diğer dallar tamamlandıktan sonra çalışma FAILED olur; öneri kaydedilmez. Çağrı bütçesi ve kullanım güncellemeleri kilitle korunur.

Critic bir kez çalışır. Düzeltme isterse Investigator yalnız bir kez günceller ve doğrudan Recommendation'a gider. Düzeltmenin tüm sorunları çözdüğü varsayılmaz. Dashboard açılır ajan durumu ve vaka audit kayıtlarını gösterir.

## Yeniden üretilebilirlik ve deneyler

Ortak ve rol prompt'ları sağlayıcı oluşturulurken dondurulur; dosya hash'leri run oluşturulurken kaydedilen manifest ile karşılaştırılır. Her çağrı audit'i prompt/girdi hash'ini, görünür alanları, izin verilen kanıt/pasaj kimliklerini taşır. Bir uzmanın başka bir uzmana ayrılan geçerli kanıtı kullanması da reddedilir.

Yerel araştırma rubriği `data/review_rubric.json` içindedir. Retrieval koleksiyonundan çıkarılmıştır; B1 ve Recommendation'a `no_rag` koşulunda da doğrudan verilir. B1, uzmanların aynı girdi paketlerinin birleşimini ve aynı pasajları alır.

| Koşul | Gerçek sağlayıcıda beklenen çağrı |
| --- | --- |
| B0 | 0 |
| B1 | 1 |
| B2 | 6 |
| B3 | 7–8 |
| B3/no_graph | 6–7 |
| B3/no_rag | 6–7 |

Demo adaptörü tüm koşullarda sıfır gerçek çağrı yapar. `artifacts/experiments-v3-demo.json`: dört kilitli test vakası × altı koşul × iki tekrar = 48 run, sıfır hata, karşılaştırma bütünlüğü geçti. Bu mekanik doğrulamadır; gerçek model kalitesi ölçülmedi. Protokol 2 ve 3 sayısal sonuçları doğrudan karşılaştırılmaz.

Retrieval'ın mevcut varsayılanı hâlâ küçük kontrollü anahtar sözcük koleksiyonudur. Gerçek korpus hazırlığı ekibin ayrı RAG dalındadır; hazır bir hibrit RAG sistemi olarak sunulmaz. API anahtarı eklenmeden canlı model bağlantısı/kalitesi doğrulanmış sayılmaz.
