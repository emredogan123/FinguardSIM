# LangGraph geçişi

16 Aralık 2026. Dayanak: ekibin [v3 tasarımı](https://github.com/emredogan123/FinguardSIM/blob/ahmet/docs/architecture-v3-langgraph.md).

İlk aşamada mevcut v2 davranışı LangGraph 1.3.3 üzerine taşındı. Vaka yükleme, araçlar, retrieval, uzmanlar, Investigator, Critic, tek düzeltme, öneri ve doğrulama ayrı düğümlerdir. B0/B1/B2/B3 ile mevcut v2 ablation yolları korunur. Karar snapshot'ı, insan onayı ve izleme `workflow.py` içinde kalır.

Geçiş öncesi kaydedilen 66 vaka/varyant çıktısı, LangGraph çalıştırmasıyla karşılaştırıldı: kararlar, kanıtlar, bulgular, Critic ve düzeltme sayısı birebir eşleşti. Kontrol sekiz kontrollü vakanın yedi koşulunu ve AMLSim pilotunun beş penceresinden birer vakanın B0/B3 koşullarını kapsar. Bu bir mekanik eşdeğerlik kontrolüdür; LLM kalitesi ölçümü değildir.

LangSmith tracing, ortam değişkenleriyle açılmış olsa bile `tracing_context(enabled=False)` içinde kapalı tutulur. LangGraph checkpoint kullanılmaz; kalıcı kayıt mevcut Store'dadır. Süreç kesilirse mevcut başlangıç kurtarması RUNNING kaydını FAILED yapar; otomatik devam özelliği eklenmiş sayılmaz.

İkinci aşama aynı dalda ayrı commit ile yedi rol, role özel Markdown prompt'ları, sınırlı veri paketleri, paralel uzmanlar ve protokol 3.0'ı ekler. Eski protokol 2.0 raporları korunur.
