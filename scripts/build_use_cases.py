"""Generate the documented as-is use cases; does not change the application."""
from pathlib import Path
import json
from html import escape
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.enums import TA_LEFT

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output' / 'pdf'
OUT.mkdir(parents=True, exist_ok=True)
cases = []

def uc(n, name, actor, channel, purpose, pre, post, flow, alt, exceptions, related, req, example):
    cases.append(dict(id=f'UC-{n:02}', name=name, actor=actor, channel=channel,
        description=purpose, preconditions=pre, postconditions=post, normal_flow=flow,
        alternative_flows=alt, exceptions=exceptions, related=related, requirements=req, example=example))

uc(1, 'Vaka listesini görüntüleme ve arama', 'Uyum analisti / araştırmacı', 'Dashboard',
   'Var olan sentetik AML alarmları arasında inceleme yapılacak vakayı bulmak.',
   ['Yerel uygulama erişilebilir; vaka kayıtları yüklenmiştir.'],
   ['Arama ölçütüne uyan vakalar listelenir; kayıtlar değiştirilmez.'],
   ['Kullanıcı Vaka incelemeleri ekranını açar.', 'Sistem vaka/alarm kimliği, veri kaynağı, işlem/hesap sayısı ve inceleme anını listeler.', 'Kullanıcı Vaka ara alanına vaka, alarm, veri seti veya hesap kimliği girer.', 'Sistem listeyi girilen metne göre filtreler.', 'Kullanıcı bir vaka satırını seçer; UC-02 başlar.'],
   ['3a. Kullanıcı aramayı temizler; tüm kayıtlar yeniden listelenir.', '4a. Eşleşme yoksa sistem boş sonuç mesajı gösterir.'],
   ['Vaka API isteği başarısızsa hata mesajı gösterilir; boş sonuç ile teknik hata ayrı değerlendirilir.'],
   ['UC-02'], ['F01', 'F11'], 'FGS-005 araması ile eksik profilli kontrollü vaka bulunur.')

uc(2, 'Vaka bağlamını, işlemleri ve hesap ağını inceleme', 'Uyum analisti', 'Dashboard',
   'Alarmın kapsamını, bilinen müşteri bilgisini ve gözlenen transfer ilişkilerini anlamak.',
   ['UC-01 ile bir vaka seçilmiştir.'],
   ['Kullanıcı kaynak veri ile eksik/simüle edilmiş bağlamı ayırt edebilir.'],
   ['Sistem Genel bakış ekranında hesap ağını, müşteri profilini ve varsa seçili run kararını gösterir.', 'Kullanıcı meslek, aylık gelir, bilgi kaynağı ve simülasyon etiketlerini inceler.', 'Kullanıcı eksik alanları ve gözlem aralığını kontrol eder.', 'Kullanıcı İşlemler sekmesini açar.', 'Sistem işlem kimliği, zaman, gönderen, alıcı, tutar, para birimi ve açıklamayı gösterir.', 'Kullanıcı yönlü graph üzerinden ilişkili hesapları inceler.'],
   ['2a. Profil alanı yoksa Bilinmiyor gösterilir; sıfır gelir varsayılmaz.', '6a. no_graph run seçiliyse ham veri ağı görünür kalabilir; ağın bu run analizinden çıkarıldığı açıklanır.'],
   ['İlgili vaka/run yüklenemezse hata gösterilir; mevcut olmayan bağlam türetilmez.'],
   ['UC-01', 'UC-04', 'UC-05'], ['F01', 'F03', 'F04', 'F05', 'F11'], 'AMLSIM-1: 26 işlem; meslek, gelir, gerçek para birimi ve dış işlem kapsamı eksiktir.')

uc(3, 'Alarm incelemesini başlatma', 'Uyum analisti; ikincil dış aktör: yalnız canlı modda LLM sağlayıcısı', 'Dashboard / Run API',
   'Seçilen varyantla sonlu inceleme akışını başlatıp izlenebilir öneri üretmek.',
   ['Geçerli vaka seçilmiştir.', 'B1-B3 için demo veya yapılandırılmış canlı sağlayıcı seçilebilir; canlı anahtar/model backend tarafındadır.'],
   ['Yeni run_id oluşur; tamamlanırsa SUCCEEDED ve şemalı öneri saklanır.', 'Hata varsa FAILED ve hata/audit bilgisi saklanır; geçerli karar yerine REVIEW uydurulmaz.'],
   ['Kullanıcı B0, B1, B2 veya B3 varyantını seçer.', 'Kullanıcı uygun sağlayıcıyı ve B3 için varsa modül çıkarma seçeneğini belirler.', 'Kullanıcı İncelemeyi başlat düğmesine basar.', 'Sistem ayrı run oluşturur ve RUNNING durumunu gösterir.', 'Sistem deterministik işlem/KYC/graph kanıtlarını ve uygun kontrollü kaynakları üretir.', 'Seçili varyantın rol akışı yürütülür; B3 Critic gerek görürse en fazla bir düzeltme turu uygulanır.', 'Sistem önerinin şemasını, eksik bilgi ve referanslarını doğrular; sonucu kaydeder.', 'Dashboard durum sorgulamalarıyla sonucu günceller.'],
   ['2a. B0 kural baseline çalışır; sağlayıcı seçimi devre dışıdır.', '2b. B3 dışındaki varyantlarda modül çıkarma seçimi devre dışıdır.', '6a. B1 tek ajan; B2 uzmanlar ve Investigator içerir, Critic içermez.', '6b. Demo gerçek LLM çağırmaz; kontrollü test çıktısı olarak etiketlenir.'],
   ['Canlı sağlayıcı yapılandırılmamışsa seçenek kullanılamaz; doğrudan API isteği reddedilir.', 'Araç/LLM hatası, bütçe aşımı veya geçersiz referans run durumunu FAILED yapar.'],
   ['UC-04', 'UC-07', 'UC-08', 'UC-09'], ['F02', 'F03-F10'], 'FGS-005 üzerinde B3 + demo seçimi; eksik profilli vaka için gerekçeli REVIEW çıktısı beklenir.')

uc(4, 'Karar önerisini ve belirsizlikleri değerlendirme', 'Uyum analisti', 'Dashboard',
   'Önerinin gerekçesini, karşı kanıtı, eksikleri ve alternatif açıklamaları değerlendirmek.',
   ['Bir run seçilmiştir; karar incelemesi için run SUCCEEDED olmalıdır.'],
   ['Kullanıcı önerinin dayanağını görür; platformda resmî bildirim veya bankacılık aksiyonu oluşmaz.'],
   ['Kullanıcı Genel bakış sekmesinde seçili run bilgisini kontrol eder.', 'Sistem CLOSE, REVIEW veya ESCALATE önerisini ve gerekçesini gösterir.', 'Kullanıcı destekleyen ve varsa karşı çıkan kanıt bağlantılarını inceler.', 'Kullanıcı tamamlanması gereken bilgileri ve varsa alternatif açıklama hipotezlerini okur.', 'Kullanıcı gerekirse kanıt veya politika bağlantısını açar.'],
   ['2a. CLOSE mevcut alarmın kapatılmasını destekleyen öneridir.', '2b. REVIEW ek bilgi/değerlendirme önerisidir.', '2c. ESCALATE insan uyum uzmanına ileri inceleme önerisidir.', '1a. RUNNING durumunda bekleme görünümü; FAILED durumunda teknik hata görünümü gösterilir.'],
   ['Başarılı run içinde geçerli öneri yoksa karar yok görünümü gösterilir; kullanıcı yeni inceleme başlatabilir.'],
   ['UC-05', 'UC-06', 'UC-09'], ['F07', 'F08', 'F09', 'F11'], 'FGS-004 / FGS-005 / FGS-006 kontrollü referansları sırasıyla CLOSE / REVIEW / ESCALATE senaryolarıdır.')

uc(5, 'Karardan kanıta ve kaynak işleme iz sürme', 'Uyum analisti', 'Dashboard',
   'Bir bulgunun hangi araç ve özgün veri kayıtlarına dayandığını incelemek.',
   ['Seçili run içinde kanıt üretilmiştir.'],
   ['Kanıt kimliği, araç, parametreler ve kaynak veri görüntülenir; veri değiştirilmez.'],
   ['Kullanıcı karar veya ajan bulgusundaki kanıt kimliğine tıklar.', 'Sistem ayrıntı penceresinde hesaplanan bulguyu ve üreten aracı gösterir.', 'Kullanıcı araç parametrelerini ve kaynak referanslarını inceler.', 'Kullanıcı bir işlem veya hesap referansını seçer.', 'Sistem ilgili özgün işlem/hesap kaydını gösterir.', 'Kullanıcı ayrıntı penceresini kapatır.'],
   ['1a. Aynı kanıt Kanıtlar ve kaynaklar sekmesinden açılabilir.', '4a. Politika referansı seçilirse kaynak bölümü UC-06 ile görüntülenir.'],
   ['Görüntülenebilir referans yoksa kaynak bulunamadı görünümü oluşur.', 'Bulunmayan veya başka vakaya ait kanıt referansı, üretim sırasında başarılı öneri olarak kabul edilmez.'],
   ['UC-04', 'UC-06', 'UC-07'], ['F03', 'F05', 'F10', 'F11'], 'AMLSIM-1:transactions kanıtı üzerinden AMLSIM-TX-12 kaydının tutar ve yönüne ulaşılır.')

uc(6, 'Kullanılan politika kaynaklarını inceleme', 'Uyum analisti', 'Dashboard',
   'Öneride kullanılan kontrollü kaynakların bölüm, sürüm ve kapsamını değerlendirmek.',
   ['Politika koleksiyonu yüklenmiştir; run kaynaklarını görmek için ilgili run seçilidir.'],
   ['Kullanıcı kullanılan kaynaklar ile koleksiyonun tamamını ve yerel rubrik ile rehber ayrımını görür.'],
   ['Kullanıcı karar atfından veya Kanıtlar ve kaynaklar sekmesinden kaynak kimliğini seçer.', 'Sistem kaynak başlığı, bölüm, yargı alanı, tür, sürüm ve metni açar.', 'Kullanıcı bu run için getirilen kaynakları tam koleksiyonla karşılaştırır.', 'Kullanıcı gerekirse Asıl kaynağı aç bağlantısını kullanır.', 'Kullanıcı kaynağın iddiayı gerçekten destekleyip desteklemediğini değerlendirir.'],
   ['1a. no_rag koşulunda kullanılan kaynaklar boş olabilir; tam koleksiyon listesi kullanım kanıtı sayılmaz.', '4a. Yerel rubrik yerel metne, FATF özeti dış kaynak belgesine yönlendirir.'],
   ['Dış belgeye erişilemiyorsa bağlantı hedefi açılamaz; bu durum yeni kaynak bulunduğu anlamına gelmez.', 'Uygun kaynak bulunmaması retrieval/audit kaydında korunur.'],
   ['UC-04', 'UC-05', 'UC-12'], ['F06', 'F10', 'F11'], 'FATF-RBA-2014-59-60 uluslararası rehber özetidir; FGS-RUBRIC-1 yerel araştırma ölçütüdür.')

uc(7, 'Uzman bulgularını ve Critic denetimini inceleme', 'Uyum analisti / araştırmacı', 'Dashboard',
   'Uzman yorumları, birleştirilmiş değerlendirme ve gerekçe denetimini izlemek.',
   ['İlgili varyantta bulgu üretilmiş bir run seçilmiştir.'],
   ['Kullanıcı yorumları, kanıt atıflarını, eksikleri ve varsa düzeltme turunu görebilir.'],
   ['Kullanıcı Ajan bulguları sekmesini açar.', 'Sistem işlem, profil, graph ve politika uzmanı bulgularını uygulanmış modüller ölçüsünde listeler.', 'Kullanıcı Investigator değerlendirmesini ve kanıt/karşı kanıt bağlantılarını inceler.', 'B3 ve etkin Critic varsa kullanıcı sorunları, desteksiz iddiaları ve gözden kaçan alternatifleri okur.', 'Düzeltme yapılmışsa kullanıcı düzeltilmiş Investigator çıktısını inceler.'],
   ['2a. B0 deterministik bulguları gösterebilir; bunlar LLM çıktısı değildir.', '2b. B1 tek öneri üretir; ayrı uzman bulgu listesi olmayabilir.', '4a. B2 veya no_critic koşulunda Critic yoktur; denetim yapılmış gibi sunulmaz.'],
   ['Bulgu yoksa boş durum görünümü gösterilir.', 'Critic sorunsuz sonucu, model iddiasının doğruluk garantisi değildir.'],
   ['UC-03', 'UC-05', 'UC-08'], ['F07', 'F08', 'F11'], 'İncelenen FGS-005 demo run ekranında alternatif hipotez uyarısı ve 1/1 düzeltme turu görülmüştür.')

uc(8, 'Run geçmişini, audit ve kaynak tüketimini inceleme', 'Araştırmacı / uyum analisti', 'Dashboard',
   'Bir çalıştırmanın teknik geçmişini ve ölçülen süre/kullanımını incelemek.',
   ['Vaka seçilmiştir; geçmiş için en az bir run bulunur.'],
   ['Seçilen run diğer runlardan ayrı değerlendirilir; audit geçmişi değiştirilmez.'],
   ['Kullanıcı Audit ve geçmiş sekmesini açar.', 'Sistem çalıştırma geçmişini ve seçili run zaman çizelgesini gösterir.', 'Kullanıcı geçmişten başka bir run seçer.', 'Sistem o run için araç, retrieval, ajan, doğrulama ve varsa hata adımlarını gösterir.', 'Kullanıcı süre, çağrı/token sayısı, maliyet ve sürüm bilgilerini inceler.'],
   ['5a. Demo run için gerçek LLM çağrı/token sayısı sıfırdır.', '5b. Fiyat veya kullanım bilgisi hesaplamaya yetmiyorsa maliyet hesaplanamıyor olarak gösterilir.'],
   ['Run listesi alınamazsa hata gösterilir.', 'Run kaydı yoksa geçmiş boş görünür; uygulama geçmiş üretmez.'],
   ['UC-07', 'UC-09', 'UC-10'], ['F10', 'F11'], 'Aynı vaka için B0 ile B3 geçmişi ayrı kimliklerle seçilerek araç ve rol adımları incelenir.')

uc(9, 'Aynı vakayı yeniden çalıştırma', 'Uyum analisti / araştırmacı', 'Dashboard',
   'Yeni koşullarla tekrar inceleme yapmak ve önceki sonucu korumak.',
   ['Vaka seçilmiştir; arayüzde seçili run RUNNING durumunda değildir.'],
   ['Yeni ve farklı run_id üretilir; eski run ve audit kaydı korunur.'],
   ['Kullanıcı vaka ayrıntısını açar ve önceki run bilgisini kontrol eder.', 'Kullanıcı aynı veya farklı varyant/sağlayıcı ayarını seçer.', 'Kullanıcı incelemeyi yeniden başlatır; UC-03 yürütülür.', 'Sistem yeni run sonucunu gösterir.', 'Kullanıcı Audit ve geçmiş üzerinden önceki runı açarak sonuçları ayrı ayrı inceler.'],
   ['2a. B3 seçiliyse modül çıkarma koşulu değiştirilebilir.', '1a. Önceki run FAILED ise hata kontrol edildikten sonra yeni run başlatılır.'],
   ['RUNNING run görüntülenirken başlat düğmesi devre dışıdır; bitiş veya teknik durum açıklığı beklenir.', 'Yeni run başarısız olsa bile eski başarılı sonuç silinmez.'],
   ['UC-03', 'UC-08', 'UC-12'], ['F02', 'F10', 'F12'], 'FGS-006 önce tam B3, sonra B3/no_graph ile ayrı runlarda incelenebilir.')

uc(10, 'Seçili run kaydını dışa aktarma', 'Araştırmacı / uyum analisti', 'Dashboard',
   'Seçili çalıştırmanın ayrıntılarını yerel JSON dosyası olarak almak.',
   ['Dışa aktarılacak run seçilmiştir; Run kaydı düğmesi görünür.'],
   ['Tarayıcı indirimi tamamlanırsa run_id.json dosyası yerel olarak alınır.'],
   ['Kullanıcı doğru runın seçili olduğunu kontrol eder.', 'Kullanıcı Run kaydı düğmesine basar.', 'Arayüz mevcut seçili run nesnesini JSON biçimine dönüştürür.', 'Tarayıcı dosya indirme işlemini başlatır.', 'Kullanıcı dosyada run_id, öneri, kanıt, audit ve kullanım alanlarını inceleyebilir.'],
   ['1a. FAILED run seçiliyse hata ve o ana kadar kaydedilmiş bilgiler aktarılabilir.'],
   ['Tarayıcı indirmeyi engellerse dosya oluşmayabilir; indirildiği doğrulanmadan başarı varsayılmaz.', 'RUNNING run dışa aktarılırsa dosya o anki görüntüdür; sonradan otomatik güncellenmez.'],
   ['UC-08'], ['F10', 'F11'], 'Dışa aktarım PDF raporu değildir; uygulamanın mevcut run JSON indirme işlevini tanımlar.')

uc(11, 'Ortak sözleşmeyle vaka içe aktarma', 'Veri hazırlayan araştırmacı / API istemcisi', 'API; dashboardda aktarım formu yok',
   'Var olan alarmı ve ilişkili veriyi doğrulanmış Case kaydı olarak sisteme almak.',
   ['Araştırmacının sentetik alarm/veri kaynağı ve Case şemasına uygun JSON girdisi vardır.', 'Backend API erişilebilirdir.'],
   ['Geçerli ve yeni kimlikli vaka kalıcı kaydedilir; ret durumunda bozuk vaka kaydedilmez.'],
   ['Araştırmacı case_id, alert_id, kaynak/sürüm, hesaplar, işlemler ve zaman penceresini hazırlar.', 'API istemcisi POST /api/cases isteğini gönderir.', 'Sistem şema, kimlik, hesap/işlem ilişkileri, miktar ve zaman koşullarını doğrular.', 'Sistem eksik profil alanlarını açıkça korur.', 'Sistem vaka kaydını döndürür; dashboard yeniden yüklendiğinde vaka listelenebilir.'],
   ['3a. Aynı kimlik ve aynı içerik tekrar gönderilirse mevcut kayıt korunur.', '3b. Aynı kimlikle farklı içerik gönderilirse HTTP 409 döner; yeni kimlik/sürüm gerekir.'],
   ['Bozuk şema, negatif miktar, bilinmeyen hesap veya pencere dışı işlem HTTP 422 ile reddedilir.', 'Gelecekte öğrenilen zaman damgalı profil bağlamı geçmiş incelemeye alınmaz.'],
   ['UC-01', 'UC-03'], ['F01', 'F10'], 'AMLSim adaptörü kayıtları ve kontrollü örnekler aynı Case sözleşmesine uyar; gerçek müşteri verisi entegrasyonu değildir.')

uc(12, 'Baseline ve modül çıkarma deneylerini yürütme', 'Araştırmacı', 'Komut satırı; dashboardda toplu deney sayfası yok',
   'Aynı kilitli vakalarda karar, tutarlılık, süre ve kullanım karşılaştırmasını üretmek.',
   ['Geliştirme/test ayrımı ve referans öneriler model çıktısından önce belirlenmiştir.', 'Deney manifesti, veri ve politikalar yüklenebilir; canlı deney için sağlayıcı yapılandırılmıştır.'],
   ['Her koşul/tekrar ayrı run olarak deney veritabanına kaydedilir; JSON deney raporu oluşur.', 'Ölçülmeyen semantik destek alanları boş/null kalır.'],
   ['Araştırmacı split, sağlayıcı, tekrar sayısı ve çıktı dosyasını belirler.', 'Deney CLI kilitli listeyi, referansları ve ayrım koşullarını doğrular.', 'B0-B3 ile B3/no_critic, B3/no_graph, B3/no_rag aynı vaka listesinde çalıştırılır.', 'Sistem tekrarları, süreyi, kullanım ve teknik durumları kaydeder.', 'Sistem confusion matrix, sınıf ölçümleri, yanlış kapatma, gereksiz escalation, REVIEW ve tutarlılık ölçümlerini üretir.', 'Sistem kanıt/model karşılaştırma bütünlüğünü ve bilgi erişimi farklarını raporlar.', 'Araştırmacı raporu yorumlar; varsa insan anotasyonlarıyla mevcut raporu ayrıca puanlar.'],
   ['1a. Demo deney mekanik protokolü doğrular; model üstünlüğü kanıtı değildir.', '7a. İnsan anotasyonu yoksa kaynak ilgililiği ve iddia desteği ölçülmemiş kalır.'],
   ['Canlı model/anahtar eksikse deney başlamadan reddedilir.', 'Eksik vaka, çakışan dev/test listesi veya değişen manifest karşılaştırmayı engeller.', 'FAILED runlar karar başarısı paydasından çıkarılır; hata sayısı ayrıca raporlanır.'],
   ['UC-03', 'UC-08', 'UC-09'], ['F12'], '3 test vakası x 7 koşul x 2 tekrar = 42 run. Graph/RAG çıkarımı bilgi erişimini değiştirir; etki yalnız ajan mimarisine bağlanmaz.')

(OUT / 'FinGuardSim_Use_Cases.json').write_text(json.dumps({'version':'1.0', 'date':'2026-12-04', 'use_cases':cases}, ensure_ascii=False, indent=2), encoding='utf-8')
pdfmetrics.registerFont(TTFont('ArialTR', 'C:/Windows/Fonts/arial.ttf'))
pdfmetrics.registerFont(TTFont('ArialTR-Bold', 'C:/Windows/Fonts/arialbd.ttf'))
pdfmetrics.registerFontFamily('ArialTR', normal='ArialTR', bold='ArialTR-Bold', italic='ArialTR', boldItalic='ArialTR-Bold')
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='BodyTR',fontName='ArialTR',fontSize=9,leading=12,spaceAfter=5,textColor=colors.HexColor('#23392f')))
styles.add(ParagraphStyle(name='TitleTR',fontName='ArialTR-Bold',fontSize=25,leading=30,spaceAfter=20,textColor=colors.HexColor('#165340')))
styles.add(ParagraphStyle(name='HeadTR',fontName='ArialTR-Bold',fontSize=16,leading=20,spaceAfter=12,textColor=colors.HexColor('#165340')))
styles.add(ParagraphStyle(name='LabelTR',fontName='ArialTR-Bold',fontSize=9,leading=12,spaceBefore=7,spaceAfter=4,textColor=colors.HexColor('#165340')))
def p(text,style='BodyTR'): return Paragraph(escape(text),styles[style])
def label(title,items):
    return [p(title,'LabelTR')]+[p(str(i+1)+'. '+item) for i,item in enumerate(items)]
story=[]
story += [Spacer(1,35),p('FinGuardSim','TitleTR'),p('Kullanım Senaryoları','TitleTR'),p('Mevcut platform incelemesi | Sürüm 1.0 | 4 Aralık 2026'),Spacer(1,16)]
story += [p('Amaç ve yöntem','HeadTR'),p('Bu belge, çalışan yerel platformun ekranları ile mevcut frontend/backend kaynak kodu incelenerek hazırlanmıştır. G13_SRS.pdf içindeki 3.1 Use cases bölümünün (özellikle PDF sayfa 18-19) senaryo yapısı örnek alınmıştır. Örneğin üniversiteye özgü giriş, şifre ve CAPTCHA işlevleri FinGuardSim kapsamına aktarılmamıştır.'),p('Her senaryo aktör, açıklama, ön/son koşullar, öncelik, kullanım sıklığı, normal akış, alternatifler, istisnalar, ilişkiler ve özel koşullarla tanımlanır. Öncelik bu belge için öneridir; kullanım sıklığı ölçülmemiştir.'),p('Sistem sınırı','HeadTR'),p('Sistem mevcut sentetik AML alarmını inceler ve gerekçeli CLOSE / REVIEW / ESCALATE önerisi sunar. İşlemler, profil ve ağ hesaplamaları deterministik araçlardan; yorumlar seçili varyanttan gelir. İç ajan rolleri ayrı kullanıcı veya dış aktör değildir.'),p('Aktörler','HeadTR'),p('Uyum analisti: vaka ve kanıtları inceleyen insan. Araştırmacı: veri/deney hazırlayan insan; aynı kişi analist rolünü de üstlenebilir. API istemcisi: ortak vaka sözleşmesini gönderen dış yazılım. LLM sağlayıcısı: yalnız yapılandırılmış canlı B1-B3 çağrılarında ikincil dış sistem. Bu roller mevcut üründe ayrı hesap veya erişim yetkileri olarak uygulanmamıştır.'),p('Gözlenen durum','HeadTR'),p('Tarayıcıda 8 vaka, FGS-005 vaka ayrıntısı, eksik profil, REVIEW önerisi, kanıt/politika ve ajan/Critic ekranları incelendi. OpenAI seçeneği inceleme sırasında kullanılamıyor durumundaydı. Bu çalışma yeni bir canlı model deneyi veya tam kabul testi değildir.')]
story += [PageBreak(),p('Senaryo envanteri','HeadTR')]
rows=[[p('Kimlik'),p('Kullanıcı hedefi'),p('Kanal')]]
for c in cases: rows.append([p(c['id']),p(c['name']),p(c['channel'])])
t=Table(rows,colWidths=[48,287,145],hAlign='LEFT');t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e7efe9')),('VALIGN',(0,0),(-1,-1),'TOP'),('LINEBELOW',(0,0),(-1,-1),.3,colors.HexColor('#d8e2db')),('TOPPADDING',(0,0),(-1,-1),8),('BOTTOMPADDING',(0,0),(-1,-1),8)]));story.append(t)
story += [Spacer(1,18),p('Kanal ayrımı','HeadTR'),p('UC-01-UC-10 dashboard iş akışlarıdır. UC-11 API ile aktarımı, UC-12 komut satırı deney altyapısını tanımlar. Mevcut arayüzde dosya yükleme formu, deney sonuçlarını karşılaştıran ayrı bir sayfa veya analist onay düğmesi bulunduğu varsayılmaz.'),p('İlişki gösterimi','HeadTR'),p('İlişkili senaryolar gezinme veya iş akışı bağlantısıdır; otomatik olarak UML «include» veya «extend» ilişkisi sayılmaz. Örneğin UC-09 tekrar çalıştırma sırasında UC-03 akışını kullanır. Critic, seçilen varyanta bağlı iç alt akıştır.')]
for c in cases:
    story += [PageBreak(),p(c['id']+' | '+c['name'],'HeadTR'),p('Oluşturan: Proje dokümantasyonu | Oluşturma / güncelleme: 04.12.2026 | Sürüm: 1.0'),p('Aktör: '+c['actor']),p('Kanal: '+c['channel']),p('Açıklama: '+c['description']),p('Öncelik: '+('Orta' if c['id'] in ('UC-09','UC-10') else 'Yüksek')+' (önerilen). Sıklık: '+('Deney/veri hazırlama gerektiğinde; ölçülmedi.' if c['id'] in ('UC-11','UC-12') else 'Vaka inceleme ihtiyacına göre; ölçülmedi.'))]
    for title,key in [('Ön koşullar (Preconditions)','preconditions'),('Son koşullar (Postconditions)','postconditions'),('Ana akış (Normal Course of Events)','normal_flow'),('Alternatif akışlar (Alternative Courses)','alternative_flows'),('İstisnalar (Exceptions)','exceptions')]: story += label(title,c[key])
    story += [p('İlişkiler / gereksinimler','LabelTR'),p(', '.join(c['related'])+' | '+', '.join(c['requirements'])),p('Özel koşullar ve varsayımlar','LabelTR'),p('Yerel prototip erişilebilir olmalıdır. Demo/live ayrımı ve bilinmeyen veri korunur. Yeni performans, kullanıcı sayısı veya doğruluk garantisi tanımlanmaz.'),p('Somut örnek / not','LabelTR'),p(c['example'])]
story += [PageBreak(),p('Somut uçtan uca senaryolar','HeadTR')]
examples=[('S-01 | Alarm kapatma önerisi','FGS-004','B3 + demo','CLOSE','Mevcut simüle profil ve gözlem penceresinde yerel birleşik inceleme göstergesi yok. Öneri yalnız alarmı kapatma değerlendirmesidir.'),('S-02 | Eksik bilgi nedeniyle ek inceleme','FGS-005','B3 + demo','REVIEW','Meslek, gelir ve gelir para birimi bilinmiyor. Eksikler gerekçede korunur. Critic ekranındaki düzeltme kaydı ayrıca incelenir.'),('S-03 | Birleşik göstergelerle ileri inceleme','FGS-006','B3 + demo','ESCALATE','Toplama/dağıtma ve yüksek giriş-çıkış oranı gibi yerel göstergeler birlikte değerlendirilir. İnsan uzmana ileri inceleme önerilir.'),('S-04 | Özgün örnekte kapsam eksikleri','AMLSIM-1','B3 + demo','REVIEW','26 özgün örnek işlem; profil ve gerçek para birimi eksik. XXX nominal birimdir. Eksikler sıfır/meşru faaliyet kabul edilmez.')]
for title,case,setting,decision,note in examples:
    story += [p(title,'LabelTR'),p('Girdi: '+case+' | Koşul: '+setting+' | Beklenen kontrollü sonuç: '+decision),p('Akış: UC-01 ile bul > UC-02 ile bağlamı kontrol et > UC-03 ile başlat > UC-04 ile öneriyi incele > UC-05/06 ile kanıta ve kaynağa git > UC-08 ile geçmişi incele.'),p(note)]
story += [p('Hata senaryosu','LabelTR'),p('Araç veya sağlayıcı hatasında UC-03 FAILED ile biter; kullanıcı UC-08 üzerinden hata kaydını inceler ve sorun giderildikten sonra UC-09 ile yeni run oluşturur. Eski run korunur. Bu bir REVIEW önerisi değildir.'),p('Örneklerin niteliği','LabelTR'),p('Bu sonuçlar dondurulmuş yerel rubrik ve kontrollü örnek davranışıdır; yeni canlı LLM ölçümü değildir. Kaynak örneğindeki üniversite başvuru aktörleri ve senaryoları yalnız şablon olarak incelenmiştir.')]
story += [PageBreak(),p('İzlenebilirlik ve uygulama sınırları','HeadTR')]
for text in ['F01: UC-01, UC-02, UC-11. F02: UC-03, UC-09. F03-F05: UC-02, UC-03, UC-05. F06: UC-03, UC-06. F07-F09: UC-03, UC-04, UC-07. F10: UC-05, UC-08-UC-11. F11: UC-01-UC-10. F12: UC-09, UC-12.', 'Tarayıcı incelemesi: vaka listesi ve arama alanı; FGS-005 Genel bakış; sağlayıcı/varyant/ablation kontrolleri; Kanıtlar ve kaynaklar; Ajan bulguları ve Critic 1/1 düzeltme göstergesi. Bu tarama sırasında yeni inceleme veya veri aktarımı tetiklenmedi.', 'Kodla doğrulanan diğer yollar: frontend/src/main.tsx (işlem/graph, geçmiş, JSON indirme, tekrar çalıştırma); backend/finguardsim/app.py (vaka/run API, doğrulama ve hata yanıtları); orchestrator.py (sonlu akış, Critic ve referanslar); experiments.py (kilitli karşılaştırma koşulları).', 'Canlı LLM akışı uygulanmış koşullu yoldur; bu oturumda sağlayıcı seçeneği kullanılamaz görünmüştür ve gerçek model davranışı doğrulanmamıştır. UC-03 içindeki canlı yol bu ön koşulla okunmalıdır.', 'Araştırma örneklerinin CLOSE/REVIEW/ESCALATE sonuçları referans rubriği ve mevcut kontrollü veriye dayanır. Yasal karar, suçluluk, otomatik resmî bildirim veya hesap işlemi anlamına gelmez.', 'Kapsamda olmayan işlevler: kullanıcı kaydı/giriş/şifre sıfırlama/CAPTCHA; rol bazlı yetkilendirme; hesap blokesi veya transfer; resmî bildirim; dashboardda veri yükleme formu; insan onayıyla karar kaydetme; bağımsız deney sayfası.', 'Biçim kaynağı: G13_SRS.pdf, bölüm 3.1 Use cases, PDF sayfa 18-19 ve sonraki örnekler. Ön koşul, son koşul, öncelik, sıklık, ana/alternatif akış, istisna, ilişki, özel koşul ve varsayım alanları uyarlanmıştır. Sayısal SLA, eşzamanlı kullanıcı veya çalışma sıklığı örnekten kopyalanmamıştır.']:
    story += [p(text),Spacer(1,9)]
def footer(canvas,doc):
    canvas.setStrokeColor(colors.HexColor('#cbdacf'));canvas.line(48,40,547,40)
    canvas.setFont('ArialTR',8);canvas.setFillColor(colors.HexColor('#587061'))
    canvas.drawString(48,27,'FinGuardSim | Kullanım senaryoları | 04.12.2026')
    canvas.drawRightString(547,27,str(doc.page))
doc=SimpleDocTemplate(str(OUT/'FinGuardSim_Use_Cases.pdf'),pagesize=(595.28,841.89),rightMargin=48,leftMargin=48,topMargin=43,bottomMargin=54,title='FinGuardSim Kullanım Senaryoları',author='FinGuardSim Proje Dokümantasyonu')
doc.build(story,onFirstPage=footer,onLaterPages=footer)
print(OUT/'FinGuardSim_Use_Cases.pdf')
