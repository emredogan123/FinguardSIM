# FinGuardSim

Güncel geliştirme sürümü: **LangGraph ve yedi ajan, protokol v3**. [Uygulanan mimari](docs/langgraph-migration.md). [Karar eşlemesi ve yerel kullanım](docs/architecture-v2.md). [Güncel tasarım belgesi](FinGuardSim_Guncellenmis_Sistem_ve_Dashboard_Tasarimi.md).

LangGraph geçişi `codex/langgraph-v3` dalında aşamalı uygulanır: [geçiş ve doğrulama notları](docs/langgraph-migration.md).

Vaka çalışma alanı, dört öneri, analist override, sabit karar snapshot’ı, ikinci inceleme, izleme ve yeniden açma akışları kalıcı kayıtlarla uygulanır. Sağ üstteki demo rolü seçimi üretim kimlik doğrulaması değildir.

Varsayılan veri kaynağı **IBM AMLSim 20K**: yayımlanmış 20.000 sentetik hesap ve 120.558 işlemden, gözlenen işlemlere dayalı FinGuardSim kurallarıyla 100 pilot vaka oluşturulur. [Veri aktarımı ve sınırlar](docs/amlsim-integration.md). Kuyruktaki veri kaynağı seçimi küçük IBM örneğini ve kontrollü test vakalarını da açar.


[Tarihsel v1 kullanım senaryoları (PDF)](output/pdf/FinGuardSim_Use_Cases.pdf) · [Mimari ve arayüz v2](docs/architecture-v2.md) · [V2 doğrulama](docs/validation-v2.md)

![AMLSim dashboard](artifacts/dashboard-amlsim.jpg)

Sentetik bir AML alarmını; işlem, müşteri profili, hesap ağı ve kontrollü politika kanıtlarıyla inceleyen yerel araştırma prototipi. Öneriler `CLOSE`, `MONITOR`, `FURTHER_REVIEW` veya `SEND_TO_COMPLIANCE`; teknik hatalar ayrı `FAILED` durumudur.

## Yerel çalıştırma

Python 3.12+ ve Node.js 22.12+ gerekir. PowerShell'de proje kökünden:

```powershell
.\scripts\setup.ps1
.\scripts\start.ps1
```

Dashboard: <http://127.0.0.1:8000> · API şeması: <http://127.0.0.1:8000/docs>

Bu çalışma alanında bağımlılıklar `.venv` ve `frontend/node_modules` içine kurulur; kurulmuş ortamda yalnız `start.ps1` yeterlidir. Sistem `python` komutu çalışmıyorsa kurulumda `-PythonPath 'C:\tam\yol\python.exe'` kullanın. Betik çalıştırma ilkesi engel çıkarırsa aşağıdaki doğrudan komutları kullanın; sistem güvenlik ayarını değiştirmeniz gerekmez.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-lock.txt
cd frontend
npm.cmd ci
npm.cmd run build
cd ..
.\.venv\Scripts\python.exe -m uvicorn finguardsim.app:create_app --factory --app-dir backend --host 127.0.0.1 --port 8000
```

Vaka seçin, varyantı ve sağlayıcıyı seçerek incelemeyi başlatın. Sonuçtan kanıta, araç çıktısına, kaynak işlemine ve politika bölümüne ulaşabilirsiniz. Her inceleme yeni bir run oluşturur; geçmiş sonuçları audit sekmesinden açabilirsiniz.

## Demo ve canlı LLM

Varsayılan `demo` adaptörü, deterministik araçlar ve açık yerel araştırma ölçütlerinden yapılandırılmış test yanıtları üretir. **Gerçek LLM çağrısı yapmaz; model kalitesi, çok ajanlı mimari üstünlüğü veya analist zaman tasarrufu kanıtı değildir.** B0 tamamen kural baseline'dır.

Ücretsiz kotayla Gemini denemesi için [Gemini kurulumunu](docs/gemini-setup.md) izleyin. `GEMINI_API_KEY` ve `GEMINI_MODEL` yalnız yerel `.env` dosyasındadır. Dashboardda Google Gemini seçilir; OpenAI anahtarından bağımsız çalışır. Ücretsiz kota hesap/projeye bağlıdır; uygulama hesabın faturalandırma durumunu doğrulayamaz.

Canlı kullanım için `.env.example` dosyasını `.env` olarak kopyalayıp yalnız backend tarafında `OPENAI_API_KEY` ve `OPENAI_MODEL` ayarlayın. Karşılaştırma için sabit model sürümü kullanın. Sunucuyu yeniden başlatıp dashboard sağlayıcısından OpenAI seçin. Anahtar frontend'e ve run kayıtlarına yazılmaz. Model boş bırakılırsa canlı seçenek devre dışıdır; sessizce başka model seçilmez.

Adaptör OpenAI Responses veya Gemini generateContent API'sini yapılandırılmış JSON çıktısıyla, iki sabit sağlayıcı adresinden birine bağlanarak kullanır. Açıklamalar, politika metinleri ve önceki ajan yanıtları güvenilmeyen veri olarak işlenir; modele shell, SQL, web veya araç yürütme yetkisi verilmez. Şema ve kanıt referansları kodla doğrulanır. Bir referansın bulunması, iddianın anlamsal doğruluğunu kanıtlamaz. API tasarımı için [OpenAI belgeleri](https://developers.openai.com/api/docs/guides/structured-outputs?api-mode=responses) ve [Gemini API referansı](https://ai.google.dev/api/generate-content) kullanıldı.

Çağrı/girdi/çıktı sınırları `.env` üzerinden ayarlanır. Her gerçek çağrının rolü, model kimliği, prompt sürümü/hash'i ve kullanım bilgisi audit'e girer. Fiyatlar sağlanmazsa maliyet `null` olur. Ağ hatasında tüketilmiş ancak sağlayıcının raporlamadığı tokenlar biliniyormuş gibi yazılmaz. Canlı çağrı yapılabilmesi, sağlayıcı hesabındaki erişim ve API kotasına bağlıdır.

## Mimari ve veri

- FastAPI + Pydantic: vaka/kanıt/run/karar sözleşmeleri ve arka plan çalıştırma.
- Decimal + NetworkX: para birimi bazında sayısal ve graph hesapları.
- Sabit yerel koleksiyon üzerinde kontrollü anahtar sözcük retrieval.
- Sonlu akış: LangGraph: deterministik araçlar → paralel Transaction/KYC/Network/Policy ajanları → Investigator → Critic → en fazla bir düzeltme → Recommendation → analist → ikinci inceleme.
- SQLAlchemy: vaka, run, kanıt ve audit tabloları. Audit eklenir; geçmiş satırları yeniden yazılmaz.
- React + TypeScript: vaka listesi ve ayrıntısı, kaynak bağlantıları ve audit.

SQLite, servis kurmadan yerel çalıştırma için varsayılandır; veriler `artifacts/finguardsim.db` içine kalıcı yazılır. PostgreSQL kullanmak için:

```powershell
$env:POSTGRES_PASSWORD='yerel-parolaniz'
docker compose up -d
$env:DATABASE_URL='postgresql+psycopg://finguard:URL_ENCODED_PASSWORD@localhost:5432/finguard'
.\scripts\start.ps1
```

PostgreSQL sürücüsü ve şema yolu bulunur; yerel doğrulamalar SQLite üzerinde yapılmıştır. Tek uygulama süreci kullanın. Süreç yarıda kesilirse açık run yeniden başlatmada `FAILED` olur; yeni run ile tekrar denenir. Çok süreçli dağıtık iş yürütme bu teslimin kapsamı değildir.

Kaynaklar, lisanslar, alan eşlemeleri ve sınırlamalar [docs/sources.md](docs/sources.md) içinde; geliştirme eşlemesi [docs/implementation-plan.md](docs/implementation-plan.md) içindedir. JSON sözleşmeleri [docs/schemas](docs/schemas) altında bulunur. Aynı vaka kimliği farklı içerikle üzerine yazılamaz; yeni veri sürümüne yeni kimlik verin. İnceleme penceresi dışındaki işlemler ve gelecekte öğrenilmiş profil bilgileri reddedilir; gelecekte yayımlanmış politika bölümleri retrieval'a alınmaz.

`POST /api/cases` ortak vaka JSON'unu kabul eder. Örnek istek şemaları `/docs` içinde görünür. Veri etiketleri karar girdisi olarak kabul edilmez. Ham veri, gözlem, model yorumu ve simüle edilmiş bağlam ayrı tutulur. Profilde bulunmayan gelir ve meslek uydurulmaz. Para birimleri dönüşüm olmadan birleştirilmez. Gelir/akış oranları ve graph eşikleri yerel araştırma göstergeleridir; yasal eşik veya suç olasılığı değildir.

## Doğrulama ve deneyler

```powershell
.\.venv\Scripts\python.exe -m pytest -q
$env:PYTHONPATH='backend'
.\.venv\Scripts\python.exe -m finguardsim.experiments --provider demo --split test --repeats 2 --output artifacts/experiments-v3-demo.json
```

Aynı komutta `--provider openai` canlı deney yapar. API anahtarı/model yoksa başlamadan hata verir. Kilitli test listesi tüm B0–B3 ve `no_graph`/`no_rag` koşullarında aynıdır. Geliştirme ve test vakaları ayrıdır. Özel referans öneriler modele veya retrieval'a aktarılmaz. Graph/RAG çıkarımı bilgi erişimini de değiştirir; etkiler yalnız ajan mimarisine atfedilemez. Toplam token bütçesi varyantlar arasında eşitlenmemiştir; sınırlar ve tüketim açık kaydedilir.

Rapor; confusion matrix, sınıf başına precision/recall/F1, yanlış kapatma, gereksiz escalation, REVIEW, tekrar tutarlılığı, hata oranları, süre ve kullanım ölçümlerini içerir. Her oran paydasını belirtir. İddia desteği ve kaynak ilgililiği için insan anotasyonu yoksa değerler `null` kalır. Protokol ve mevcut raporu insan anotasyonlarıyla puanlama komutları [docs/experiment-protocol.md](docs/experiment-protocol.md) içindedir.

Canlı model deneyleri, kör uzman referans kararları ve insan tarafından anlamsal kaynak değerlendirmesi tamamlanmadan tezde üstünlük veya genellenebilir doğruluk iddiası kurulamaz. Küçük kontrollü örneklerdeki başarı yalnız mekanik doğrulama olarak raporlanır.

## Geliştirme

Backend komutunu bir terminalde çalıştırın. Başka terminalde `cd frontend; npm.cmd run dev` ile Vite arayüzü <http://127.0.0.1:5173> adresinde açılır; `/api` backend'e yönlendirilir. Python model değişikliğinden sonra `PYTHONPATH=backend` ile `scripts/export_schemas.py` sözleşmeleri yeniden üretir.

## V2 veri ve yaşam döngüsü

Dört öneri sözleşmesi ve insan karar şemaları `docs/schemas` altındadır. Eski REVIEW/ESCALATE runları okunabilir; eski rapor v1 olarak korunur. SQLAlchemy yeni workflow/karar/review/olay tablolarını mevcut verileri silmeden oluşturur. Bekleyen analizler süreç kesintisinde FAILED, vaka yeniden incelemeye uygun duruma alınır.

Analist ve reviewer demo kişileri ayrıdır. Override gerekçesi, değerlendirme notu ve MONITOR planı veya ek bilgi listesi backend tarafından doğrulanır. Karar onaylanana kadar ilgili kuyrukta bekler. Kapatma, izleme ve uyum sevki insan onayından sonra uygulanır. İzleme tarihi/olayı kaydedilir; gerçek banka olay aboneliği ve otomatik zamanlayıcı yoktur.

Deney v3: 4 test vakası x 6 koşul x 2 tekrar = 48 kontrollü demo run. V2 raporu tarihsel olarak korunur; protokoller arasında doğrudan kalite karşılaştırması yapılmaz. Yeni MONITOR örnekleri mekanik test içindir. İnsan bilgi toplama/rapor yazma süresi ölçülmedi; gerçek LLM ve çalışan PostgreSQL doğrulaması bu yerel çalıştırmanın dışındadır.
