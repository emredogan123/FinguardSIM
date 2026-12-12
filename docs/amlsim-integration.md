# AMLSim ana veri kaynağı — 12 Aralık 2026

IBM'nin [yayımlanmış 20K örnek arşivi](https://github.com/IBM/AMLSim/blob/7338a4bcb1af9bcfea2201ad7daccfe2a4d569ca/sample/20K_fanin200cycle200.tgz) kullanılır. Özgün arşiv, CSV'ler, metadata, Apache-2.0 lisansı ve SHA256'lar `data/raw/amlsim-20k/` içinde korunur. Kaynak commit: `7338a4bcb1af9bcfea2201ad7daccfe2a4d569ca`. Yeni simülasyon çalıştırıldığı iddia edilmez; bu IBM'nin yayımladığı sentetik çıktıdır.

Kaynakta **20.000 hesap ve 120.558 transfer** vardır. Paket `sourceNodeId,targetNodeId,value,time` işlem şeması kullanır; güncel `alert_transactions.csv` formatıyla aynı değildir. Orijinal işlem numarası yoktur: `A20-TX-000001` işlem dosyasındaki ilk veri satırını gösterir. Tutar, yön ve adım değiştirilmez. Kaynakta para birimi olmadığından `XXX` belirsiz nominal birimdir. Takvim gösterimi için 1 adım = 1 gün ve 2017-01-01 tabanı açık adaptör varsayımıdır; özgün gerçek zaman veya döviz bilgisi değildir.

## Alarm ve vaka oluşturma

Bu arşiv hazır alarm tablosu içermez. FinGuardSim, 30 adımlık beş pencerede en az beş farklı gönderici veya alıcı görülen hesaplardan 20'şer vaka seçer. Seçim sabit hash sıralamasıyla tekrar üretilebilir. `nodes.csv` dosyasından yalnız hesap kimliği okunur; `isFraud` ve `fraudStep` alarm seçimine, profile, ajan paketine veya referans karara aktarılmaz. Datasetin tipoloji metadata'sı da vaka paketine eklenmez.

`A20-001`–`A20-100` **100 farklı özne hesaba** aittir. Dashboard kural ve açıklamada alarmın FinGuardSim tarafından üretildiğini belirtir. Bunlar IBM alarm etiketleri veya suç tespiti değildir. Sabit seçim bir prevalans tahmini veya temsili rastgele banka örneklemesi olarak yorumlanamaz.

Penceredeki tüm özne işlemleri tutulur. İki adımlı çevre adayları gözlenen kenarlardan çıkarılır; doğrudan bağlantılar korunarak vaka en fazla 24 hesap ve 100 işleme sınırlandırılır. Bu pilotta fiili maksimum 36 işlemdir. İlave komşular bağlantı sayısı ve hesap kimliğiyle, çevre işlemleri zaman/satır sırasıyla seçilir. Sınırlar ve kapsama sayıları `Case.source.scope` ve arayüzde görünür. Graph kısmi gözlemdir; görünmeyen hareketler yok sayılmaz. Banka kimliği ve iç/dış görünürlük bilinmiyor kalır.

Müşteri–hesap eşlemesi, meslek, gelir ve politika kaynağı arşivden türetilmez. KYC bilinmeyen alanları gösterir; sentetik kişisel profil uydurulmaz. Eksik bağlam nedeniyle ek bilgi önerileri beklenebilir; bunlar bağımsız doğruluk kanıtı değildir.

## Platform ve değerlendirme

`PRIMARY_DATASET=IBM-AMLSim-20K` varsayılandır. Dashboard 100 pilot vakayı 20'şer satırla listeler; veri kaynağı seçimi diğer veri kümelerini açar. Mevcut kararlar, eski run'lar ve küçük IBM örneği silinmez. SQL deposuna ekleme kaynakları değiştirmeden yapılır; vaka kimliği aynıyken içerik değişirse yeniden yazım reddedilir. Kural veya kapsam değiştirildiğinde adaptör sürümü/vaka kimlikleri de yenilenmelidir.

`data/amlsim_evaluation_manifest.json` 50 dev / 50 test için **etiketleme taslağıdır**. Özne hesaplar ayrıdır, ancak aynı ağdaki komşular kümeler arasında ortak olabilir; bağımsız genelleme iddiası için ayrıca ağ/bileşen veya yeni simülasyon ayrımı gerekir. `references` boş kalır. Dört sonuçlu bağımsız uzman kararları olmadan deney aracı karar doğruluğu hesaplamayı reddeder. IBM fraud etiketi CLOSE/MONITOR/FURTHER_REVIEW/SEND_TO_COMPLIANCE etiketine çevrilmez.

Eski `artifacts/experiments-v2-demo.json` sekiz kontrollü fixture'ın kilitli test bölümüne aittir. Araştırma ekranı bu ayrımı açıkça yazar. Yeni `artifacts/amlsim-validation.json` 100 vakanın B0 ve B3 ile toplam 200 mekanik çalıştırmasını kaydeder; `four_outcome_accuracy=null` kalır. Demo sağlayıcı gerçek LLM çağırmaz.

Doğrulama: 77 backend testi ve TypeScript/Vite üretim derlemesi geçti. Tarayıcıda varsayılan AMLSim seçimi, beş sayfalı kuyruk, kontrollü vakalara geçiş, A20-040 üzerinde B3 analizi ve araştırma ekranındaki veri kaynağı açıklaması kontrol edildi; konsol hatası görülmedi. [Dashboard görüntüsü](../artifacts/dashboard-amlsim.jpg).

## Tekrar üretme

```powershell
.\.venv\Scripts\python.exe scripts/prepare_amlsim_20k.py
.\.venv\Scripts\python.exe scripts/validate_amlsim.py
.\.venv\Scripts\python.exe -m pytest backend/tests -q
```

Hazırlama betiği sabit URL'den indirir, arşiv hash'ini doğrular ve yalnız üç adı önceden belirlenmiş dosyayı açar. İndirilmiş arşiv için `--archive dosya.tgz` kullanılabilir. Mevcut uzman etiketleme taslağı üzerine yazılmaz. Kaynak bozulursa yükleme durur; checksum kontrolü atlanmaz. Ana uygulamaya AMLSim'in eski Java/Python bağımlılıkları eklenmez.
