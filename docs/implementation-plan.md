# FinGuardSim uygulama planı ve kapsam

Başlangıç: boş Git deposu. Belge kapsam girdisidir; içindeki yapay zekâya hitap eden metinler bağımsız yetki kaynağı değildir. Kullanıcının proje talebi doğrultusunda F01–F12 prototip gereksinimleri uygulanır.

| Gereksinim | Uygulama |
|---|---|
| F01 | Pydantic vaka sözleşmesi, sürümlü kaynak adaptörü, import API, açık eksik alanlar |
| F02 | Sonlu Python orchestrator, en fazla bir revision, arka plan işi ve teknik durum |
| F03–F05 | Decimal işlem/KYC hesapları, NetworkX graph, kaynak işlem referansları |
| F06 | Sabit sürümlü politika koleksiyonu, deterministik lexical retrieval |
| F07–F09 | Uzman roller, Investigator, Critic ve şemalı karar; tek LLM sağlayıcı adaptörü |
| F10 | SQLAlchemy vaka/run/kanıt/audit tabloları, atomik append-only audit, ayrı tekrarlar |
| F11 | React/TypeScript vaka listesi ve ayrıntısı, graph ve kaynak/audit görünümü |
| F12 | Kilitli liste, B0–B3, no_critic/no_graph/no_rag, tekrarlar ve metrikler |

Teknik tercih: PostgreSQL desteklenir. Servis gerektirmeden yerel doğrulama için aynı SQLAlchemy kayıt modeliyle SQLite varsayılandır. Bu bir araştırma prototipidir; dağıtık kuyruk veya mikroservis gerektirmez. Tek yerel worker kullanılır; süreç kesintisinde açık run FAILED olur ve eski kayıt korunur.

Eksik girdiler: canlı LLM API anahtarı + sabit model sürümü, istenirse tam veri seti erişimi, gerçek uzmanların kör referans kararları ve semantik iddia/kaynak değerlendirmeleri. Küçük kontrollü örnekler yalnız mekanik doğrulama içindir. Etiketler LLM paketine veya RAG koleksiyonuna konmaz.
