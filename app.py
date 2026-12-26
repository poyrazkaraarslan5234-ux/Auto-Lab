from datetime import datetime
import hashlib
import os
import re
import shutil
import sqlite3
import pandas as pd
import requests
import streamlit as st
import streamlit.components.v1 as components

# --- STREAMLIT SAYFA YAPILANDIRMASI ---
st.set_page_config(
    page_title="AUTO-LAB Search", page_icon="🔎", layout="centered"
)

# --- DİSCORD & WHATSAPP AYARLARI ---
DEFAULT_WEBHOOK = "https://discord.com/api/webhooks/1548444040037662790/Yo7pYhJbWfSqzjWPVuwGrpQpuGlUYJO4uVIcA3ZRI4zSupvYNsu6m62BIZwDxFaRyDXl"
try:
    DISCORD_WEBHOOK_URL = st.secrets.get("DISCORD_WEBHOOK_URL", DEFAULT_WEBHOOK)
except Exception:
    DISCORD_WEBHOOK_URL = DEFAULT_WEBHOOK

WHATSAPP_NUMARASI = "905510305139"

def discorda_mesaj_gonder(mesaj):
    if not DISCORD_WEBHOOK_URL or not DISCORD_WEBHOOK_URL.startswith("http"):
        return
    try:
        zaman_damgasi = datetime.now().strftime("%d.%m.%Y - %H:%M:%S")
        formatli_mesaj = f"🕒 `[{zaman_damgasi}]`\n{mesaj}"
        requests.post(
            DISCORD_WEBHOOK_URL, json={"content": formatli_mesaj}, timeout=5
        )
    except Exception:
        pass

# --- OTOMATİK VERİTABANI YEDEKLEME VE TABLOLAR ---
def yedekle_db():
    yedek_klasoru = "yedekler"
    if not os.path.exists(yedek_klasoru):
        os.makedirs(yedek_klasoru)
    db_adi = "autolab_pro.db"
    if os.path.exists(db_adi):
        zaman = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        hedef = os.path.join(yedek_klasoru, f"autolab_yedek_{zaman}.db")
        shutil.copy(db_adi, hedef)

if "yedek_alindi" not in st.session_state:
    yedekle_db()
    st.session_state["yedek_alindi"] = True

try:
    with sqlite3.connect("autolab_pro.db", timeout=10) as conn:
        cursor = conn.cursor()
        cursor.execute("CREATE TABLE IF NOT EXISTS kullanicilar (id INTEGER PRIMARY KEY AUTOINCREMENT, ad TEXT, soyad TEXT, eposta TEXT, eposta_sifre TEXT, kullanici_adi TEXT UNIQUE, sifre TEXT, is_banned INTEGER DEFAULT 0, islem_hakki INTEGER DEFAULT 20, kayit_tarihi TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
        cursor.execute("CREATE TABLE IF NOT EXISTS giris_loglari (id INTEGER PRIMARY KEY AUTOINCREMENT, kullanici_adi TEXT, islem_tipi TEXT, tarih TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
        cursor.execute("CREATE TABLE IF NOT EXISTS arac_masraflari (id INTEGER PRIMARY KEY AUTOINCREMENT, kullanici TEXT, arac_model TEXT, masraf_turu TEXT, tutar REAL, aciklama TEXT, tarih TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
        conn.commit()
except Exception:
    pass

# ======================================================================================
# --- MODEL BAZLI ARAÇ VERİTABANI (ÖZELLİKLER + KRONİKLER + AVANTAJ + DEZAVANTAJ) ---
# ======================================================================================
CAR_DATABASE = {
    "CIVIC 1.6 IES": {
        "ad": "Honda Civic 1.6 iES (1998-2001 / EK Kasa)",
        "anahtar_kelimeler": ["civic 1.6", "1.6 ies", "ies", "honda civic 2001", "ek kasa"],
        "ozellikler": "1.6L D16Y4/D16V atmosferik benzinli • 120 HP / 145 Nm • 5 ileri manuel veya 4 ileri otomatik • Ön disk/arka kampana (bazı paketlerde disk) • Çift salıncaklı ön süspansiyon.",
        "avantajlar": [
            "Motoru ve mekaniği aşırı dayanıklı, düzenli yağ bakımıyla çok yüksek km görür",
            "Yol tutuşu ve modifiye (coilover, egzoz, jant) kültürü çok güçlü",
            "Türkiye'de ikinci el piyasası hızlı, parça ve usta bolluğu yüksek",
        ],
        "dezavantajlar": [
            "Yalıtım zayıf (yüksek hızda yol ve rüzgar sesi içeri girer)",
            "Yaşı gereği arka çamurluk ve taban sacında paslanma riski",
            "Fren performansı modern araçlara göre sınırlı",
        ],
        "kronikler": [
            "Arka çamurluk ağızlarında çürüme/pas",
            "Distribütör ve ateşleme modülü arızaları",
            "Alt takım burçları ve direksiyon kutusunda boşluk/ses",
            "LPG'li araçlarda supap ayarı ihtiyacı",
        ],
        "puan": 84,
    },
    "CIVIC": {
        "ad": "Honda Civic (Genel / FC5 - FE1 - FD6)",
        "anahtar_kelimeler": ["civic", "fc5", "fd6", "fe1"],
        "ozellikler": "1.5 VTEC Turbo (182 HP) veya 1.6 i-VTEC (125 HP) / LPG • CVT otomatik veya 6 ileri manuel.",
        "avantajlar": [
            "Motor ömrü çok uzun ve sorunsuz",
            "Geniş iç hacim ve yüksek ikinci el değeri",
            "Fabrikasyon LPG (Eco) uyumu yüksek",
        ],
        "dezavantajlar": [
            "CVT şanzıman performans hissiyatı törpüler, yağ bakımı ihmal edilmez",
            "Yalıtım rakiplerine göre orta seviyede",
        ],
        "kronikler": [
            "FC5 kasada C sütunu göçük şikayetleri",
            "Klima kondenseri (gaz kaçağı) arızaları",
            "Multimedya ekranında donma",
        ],
        "puan": 88,
    },
    "DOBLO 1.6": {
        "ad": "Fiat Doblo 1.6 MultiJet",
        "anahtar_kelimeler": ["doblo 1.6", "doblo 2011", "doblo"],
        "ozellikler": "1.6L MultiJet turbo dizel • 105-120 HP / 290-320 Nm • 6 ileri manuel • Bağımsız arka süspansiyon (Bi-link) • Geniş bagaj/taşıma hacmi.",
        "avantajlar": [
            "Torku çok güçlü, yüklü halde bile yokuşta bayılmaz",
            "Parça ucuz, her şehirde ustası var",
            "Aile ve ticari kullanım için çok geniş iç hacim",
        ],
        "dezavantajlar": [
            "Yüksek hızda rüzgar sesi ve yan rüzgardan etkilenme",
            "İç mekan sert plastik ağırlıklı",
            "Kamyonet ruhsatlı modellerde her yıl muayene ve hız sınırı dezavantajı",
        ],
        "kronikler": [
            "DPF ve EGR tıkanıklığı (özellikle şehir içi kullanımda)",
            "Enjektör pulları/kaçakları ve ısıtma bujisi arızaları",
            "Turbo hortumu yırtılması ve yağ terlemesi",
            "Kızdırma beyni ve ön takım burç sesleri",
        ],
        "puan": 83,
    },
    "EGEA": {
        "ad": "Fiat Egea (1.3 / 1.6 MultiJet & 1.4 Fire)",
        "anahtar_kelimeler": ["egea", "tipo"],
        "ozellikler": "1.4 Fire (95 HP), 1.3 MultiJet (95 HP), 1.6 MultiJet (120-130 HP) • Manuel veya DCT otomatik.",
        "avantajlar": [
            "Fiyat/performans ve bakım maliyeti açısından Türkiye'nin en mantıklı araçlarından biri",
            "MultiJet motorlar ekonomik ve uzun ömürlü",
            "İkinci elde çok hızlı alınıp satılır",
        ],
        "dezavantajlar": [
            "1.4 Fire atmosferik motor rampada ve yüklü halde hantal kalır",
            "Yalıtım ve trim kalitesi sınıfının gerisinde",
        ],
        "kronikler": [
            "1.4 Fire motorda yağ eksiltme şikayetleri",
            "1.3 MultiJet'te soğukta zincir sesi ve DPF tıkanıklığı",
            "Multimedya ekranı/geri görüş kamerası donmaları",
            "Ön takım Z-rot ve amortisör takozu sesleri",
        ],
        "puan": 82,
    },
    "CLIO": {
        "ad": "Renault Clio (4 / 5 - 0.9 TCe / 1.0 TCe / 1.5 dCi)",
        "anahtar_kelimeler": ["clio", "clio 4", "clio 5"],
        "ozellikler": "0.9/1.0 TCe turbo benzinli veya 1.5 dCi (K9K) dizel • 5-6 ileri manuel veya EDC/X-Tronic.",
        "avantajlar": [
            "Yakıt tüketimi çok düşük (özellikle 1.5 dCi)",
            "Şehir içi park ve manevra kabiliyeti yüksek",
            "Parça ve servis erişimi kolay",
        ],
        "dezavantajlar": [
            "Arka diz mesafesi ve bagaj hacmi sınırlı",
            "Clio 4'te rüzgar sesi 110 km/s üstünde belirgin",
        ],
        "kronikler": [
            "EDC şanzımanda kavrama ve beyin arızaları",
            "Kapı/fitil rüzgar sesi ve trim tıkırtıları",
            "1.5 dCi'de EGR/DPF tıkanması",
        ],
        "puan": 81,
    },
    "MEGANE": {
        "ad": "Renault Megane (3 / 4 - 1.5 dCi / 1.3 TCe)",
        "anahtar_kelimeler": ["megane", "megane 4", "megane 3"],
        "ozellikler": "1.5 dCi / 1.5 Blue dCi (110-115 HP) veya 1.3 TCe (140 HP) • Manuel veya EDC otomatik.",
        "avantajlar": [
            "1.3 TCe motor hem çok seri hem de verimli",
            "Geniş bagaj (Sedan) ve dengeli konfor",
            "Piyasası çok güçlü",
        ],
        "dezavantajlar": [
            "Arka torsiyon süspansiyon bozuk yolda sert tepki verebilir",
            "R-Link ekranı bazı modellerde yavaş kalabilir",
        ],
        "kronikler": [
            "EDC şanzıman kavrama/volan aşınması",
            "Termostat gövdesi (1.3 TCe) çatlama/su eksiltme riski",
            "Amortisör ve ön takımdan gelen gıcırtılar",
        ],
        "puan": 84,
    },
    "COROLLA": {
        "ad": "Toyota Corolla (1.6 / 1.5 / 1.8 Hybrid / 1.4 D-4D)",
        "anahtar_kelimeler": ["corolla"],
        "ozellikler": "1.5/1.6 atmosferik, 1.8 Hybrid (122-140 HP) veya 1.4 D-4D dizel • e-CVT / Multidrive S / Manuel.",
        "avantajlar": [
            "Sanayiye en az uğrayan modellerden biri",
            "1.8 Hybrid şehir içinde çok düşük yakıt yakar",
            "İkinci el değer kaybı çok düşük",
        ],
        "dezavantajlar": [
            "Yüksek devirde CVT şanzıman motor sesini kabine verir",
            "İç mekan tasarımı ve multimedya rakiplerine göre sade",
        ],
        "kronikler": [
            "1.4 D-4D motorlarda yağ eksiltme (bazı yıllar) ve DPF tıkanıklığı",
            "Fren balatası/disk erken aşınması (yoğun şehir içi kullanımda)",
            "İzolasyon eksikliği (yol sesi)",
        ],
        "puan": 92,
    },
    "GOLF": {
        "ad": "Volkswagen Golf (6 / 7 / 7.5 / 8 - TSI / TDI)",
        "anahtar_kelimeler": ["golf", "golf 7", "golf 8"],
        "ozellikler": "1.0/1.4/1.5 TSI benzinli veya 1.6 TDI dizel • Manuel veya 7 ileri DSG (kuru kavrama).",
        "avantajlar": [
            "Sınıfında referans alınan yalıtım, yol tutuş ve iç malzeme kalitesi",
            "Ergonomik sürüş pozisyonu ve güçlü ikinci el değeri",
        ],
        "dezavantajlar": [
            "DSG kuru kavrama şanzıman yoğun trafikte masraf çıkarabilir",
            "Yetkili servis ve yedek parça fiyatları yüksek",
        ],
        "kronikler": [
            "DSG mekatronik ve kavrama arızası",
            "TSI motorlarda plastik su pompası/termostat kaçağı",
            "Eski nesil 1.4 TSI'de zincir uzaması ve yağ yakma",
            "Golf 8'de dokunmatik multimedya ve sensör yazılım hataları",
        ],
        "puan": 86,
    },
    "PASSAT": {
        "ad": "Volkswagen Passat (B7 / B8 - 1.4/1.5 TSI & 1.6/2.0 TDI)",
        "anahtar_kelimeler": ["passat", "b8", "b7"],
        "ozellikler": "1.4/1.5 TSI (150 HP), 1.6 TDI (120 HP), 2.0 TDI (150-190 HP) • Manuel veya DSG.",
        "avantajlar": [
            "Çok geniş arka diz mesafesi ve bagaj hacmi",
            "Uzun yolda üst düzey konfor ve oturaklılık",
            "Türkiye'de yüksek prestij ve hızlı satış",
        ],
        "dezavantajlar": [
            "Şehir içinde büyük boyut nedeniyle park zorluğu",
            "Bakım ve kaporta parçası pahalı",
        ],
        "kronikler": [
            "DSG kavrama ve mekatronik kart arızası",
            "1.6 TDI'de devridaim/su pompası sızıntısı ve EGR",
            "Cam tavan (sunroof) su tahliye tıkanıklığı ve perde arızası",
            "Trim sesleri (ön göğüs ve kapı içleri)",
        ],
        "puan": 85,
    },
    "POLO": {
        "ad": "Volkswagen Polo (1.0 / 1.2 / 1.4 TSI & 1.6 TDI)",
        "anahtar_kelimeler": ["polo"],
        "ozellikler": "1.0/1.2/1.4 TSI veya 1.4/1.6 TDI • Manuel veya DSG.",
        "avantajlar": [
            "Sağlam kasa hissi ve iyi yol tutuşu",
            "Şehir içi pratik boyut ve kolay satılabilirlik",
        ],
        "dezavantajlar": [
            "Arka yaşam alanı dar",
            "Donanım paketleri genelde boş gelir",
        ],
        "kronikler": [
            "DSG şanzıman titremesi ve mekatronik",
            "1.2 TSI'de zincir/gergi ve buji-bobin sorunları",
            "Su pompası kaçağı",
        ],
        "puan": 82,
    },
    "FOCUS": {
        "ad": "Ford Focus (Mk3 / Mk3.5 / Mk4 - TDCi / EcoBoost / Ti-VCT)",
        "anahtar_kelimeler": ["focus"],
        "ozellikler": "1.5/1.6 TDCi dizel, 1.0 EcoBoost turbo veya 1.5/1.6 Ti-VCT atmosferik • Manuel veya otomatik.",
        "avantajlar": [
            "Sınıfının en iyi sürüş dinamikleri ve direksiyon tepkisi",
            "Bağımsız arka süspansiyon ile güvenli yol tutuşu",
        ],
        "dezavantajlar": [
            "İç hacim ve bagaj rakiplerine göre biraz dar",
            "PowerShift (DPS6) otomatik şanzıman sorunlu olabilir",
        ],
        "kronikler": [
            "1.0 EcoBoost'ta yağ içinde çalışan triger (wet belt) riski",
            "PowerShift şanzımanda kavrama ve TCM modülü arızası",
            "Direksiyon kutusu tıkırtısı",
        ],
        "puan": 80,
    },
    "320I": {
        "ad": "BMW 3 Serisi (F30 / G20 - 320i / 320d)",
        "anahtar_kelimeler": ["320i", "320d", "f30", "g20", "bmw 3"],
        "ozellikler": "Arkadan itiş (RWD) • ZF 8 ileri otomatik şanzıman • 1.6/2.0 turbo benzinli veya 2.0 dizel.",
        "avantajlar": [
            "ZF 8 şanzıman sınıfının en sorunsuz ve hızlı otomatiklerinden biri",
            "Üstün sürüş keyfi ve ağırlık dağılımı",
            "Modifiye ve donanım çeşitliliği yüksek",
        ],
        "dezavantajlar": [
            "Bakım, sigorta ve parça maliyetleri yüksek",
            "İkinci elde yıpranmış/kötü kullanılmış araç sayısı fazla",
        ],
        "kronikler": [
            "F30 N13/N20 motorlarda su eksiltme, yağ sızıntısı ve zincir gergisi",
            "N47 dizelde arkadaki triger zinciri kopma riski",
            "Kapı kolu iç plastiklerinin erimesi",
        ],
        "puan": 81,
    },
    "C200": {
        "ad": "Mercedes-Benz C Serisi (W204 / W205 - C180 / C200)",
        "anahtar_kelimeler": ["c180", "c200", "w204", "w205", "mercedes c"],
        "ozellikler": "1.6/1.5/2.0 benzinli veya 1.6/2.2 dizel • 7G-Tronic / 9G-Tronic otomatik.",
        "avantajlar": [
            "Üst düzey marka prestiji ve güvenlik",
            "Konforlu uzun yol sürüşü",
        ],
        "dezavantajlar": [
            "Yetkili servis ve parça fiyatları çok yüksek",
            "Arka diz mesafesi E sınıfına göre sınırlı",
        ],
        "kronikler": [
            "W204/W205'te cam tavan/sunroof ray kırılması ve rüzgar sesi",
            "Elektronik el freni ve park sensörü hataları",
            "1.6 benzinli motorlarda termostat/su pompası kaçakları",
        ],
        "puan": 83,
    },
    "ASTRA": {
        "ad": "Opel Astra (J / K - 1.3/1.6 CDTI & 1.4 Turbo)",
        "anahtar_kelimeler": ["astra", "astra j", "astra k"],
        "ozellikler": "1.4 Turbo (140 HP) veya 1.3/1.6 CDTI dizel • 6 ileri manuel/otomatik.",
        "avantajlar": [
            "Ağır ve oturaklı şasi hissi",
            "Fiyat/donanım dengesi iyi",
        ],
        "dezavantajlar": [
            "Ağırlığı nedeniyle 1.4 Turbo şehir içinde fazla yakabilir",
            "LPG uyumu hassastır (çelik supap gerekebilir)",
        ],
        "kronikler": [
            "1.4 Turbo'da termostat, genleşme kabı ve su kaçağı",
            "1.6 CDTI'de soğuk çalışmada zincir sesi",
            "Ateşleme bobini ve subap kapağı (PCV) arızaları",
        ],
        "puan": 77,
    },
    "I20": {
        "ad": "Hyundai i20 (1.2 / 1.4 MPI & 1.0 T-GDi)",
        "anahtar_kelimeler": ["i20", "hyundai i20"],
        "ozellikler": "1.2/1.4 atmosferik benzinli veya 1.0 turbo • Manuel, tork konvertörlü otomatik veya DCT.",
        "avantajlar": [
            "Bakım maliyeti düşük, sağlam mekanik",
            "Şehir içi kullanım ve genç sürücüler için ideal",
        ],
        "dezavantajlar": [
            "1.4 otomatik (4/6 ileri) şehir içinde fazla yakar",
            "İç mekanda sert plastik fazla",
        ],
        "kronikler": [
            "Direksiyon kolonundan gelen tıkırtı (MDPS kaplin)",
            "DCT şanzımanlı versiyonlarda ısınma/titreme",
            "Ön takımda amortisör takozu sesi",
        ],
        "puan": 83,
    },
    "LEON": {
        "ad": "Seat Leon (Mk3 / Mk4 - 1.2/1.4/1.5 TSI & 1.6 TDI)",
        "anahtar_kelimeler": ["leon", "seat leon"],
        "ozellikler": "Golf ile aynı MQB platform • TSI benzinli veya TDI dizel • Manuel/DSG.",
        "avantajlar": [
            "Sportif tasarım ve Golf'e göre daha uygun fiyat",
            "Güçlü modifiye ve topluluk desteği",
        ],
        "dezavantajlar": [
            "Yalıtım Golf kadar iyi değil",
            "FR pakette sert süspansiyon konforu azaltır",
        ],
        "kronikler": [
            "DSG mekatronik/kavrama arızası",
            "Su pompası/devridaim kaçağı",
            "Kapı içlerinden gelen trim sesleri",
        ],
        "puan": 84,
    },
    "OCTAVIA": {
        "ad": "Skoda Octavia (1.0/1.5 e-TEC / 1.6 TDI)",
        "anahtar_kelimeler": ["octavia"],
        "ozellikler": "VW MQB platformu • Liftback geniş bagaj (600L+) • TSI/TDI • DSG/Manuel.",
        "avantajlar": [
            "Sınıfındaki en geniş bagaj ve iç hacim",
            "Konforlu ve mantıklı aile aracı",
        ],
        "dezavantajlar": [
            "DSG bakım maliyeti",
            "Multimedya/yazılım (özellikle yeni kasada) bazen hata verir",
        ],
        "kronikler": [
            "DSG kavrama ve mekatronik",
            "Su pompası sızıntısı",
            "Sensör/ekran yazılım donmaları",
        ],
        "puan": 86,
    },
    "DUSTER": {
        "ad": "Dacia Duster (1.5 dCi / 1.3 TCe / 1.0 ECO-G)",
        "anahtar_kelimeler": ["duster"],
        "ozellikler": "4x2 veya 4x4 • Yüksek yerden yükseklik • K9K dizel, 1.3 TCe veya LPG.",
        "avantajlar": [
            "Bozuk yol ve hafif arazide çok başarılı",
            "En ucuz SUV bakım ve parça maliyetleri",
        ],
        "dezavantajlar": [
            "Güvenlik puanları ve yalıtım üst rakiplerden düşük",
            "Yüksek hızda rüzgar sesi ve yan yatma",
        ],
        "kronikler": [
            "Şanzıman/diferansiyel uğultusu (bazı 4x4'lerde)",
            "İç trim sesleri ve basit elektronik aksam sorunları",
            "1.5 dCi'de EGR/DPF",
        ],
        "puan": 79,
    },
    "QASHQAI": {
        "ad": "Nissan Qashqai (1.5 dCi / 1.6 dCi / 1.3 DIG-T)",
        "anahtar_kelimeler": ["qashqai"],
        "ozellikler": "C-SUV • K9K dizel veya 1.3 turbo benzinli • Manuel veya X-Tronic (CVT).",
        "avantajlar": [
            "Yüksek sürüş pozisyonu ve iyi şehir içi ergonomi",
            "1.5 dCi versiyonu çok ekonomik",
        ],
        "dezavantajlar": [
            "Arka diz mesafesi rakiplerine göre dar",
            "X-Tronic CVT şanzıman tamir maliyeti yüksek",
        ],
        "kronikler": [
            "X-Tronic CVT şanzıman arızaları",
            "1.2 DIG-T motorlarda yağ yakma ve zincir sorunu",
            "Akü çabuk bitme şikayetleri",
        ],
        "puan": 80,
    },
}

# ======================================================================================
# --- GENİŞLETİLMİŞ MOTOR VERİTABANI (KRONİK SORUNLAR + AVANTAJLAR) ---
# ======================================================================================
ENGINE_DATABASE = {
    "B58": {
        "ad": "BMW B58 (3.0L Turbo I6 Benzinli)",
        "tanitim": "BMW'nin efsanevi sıralı 6 silindirli motoru, ZF 8 ileri şanzımanla mükemmel uyum sağlar.",
        "avantajlar": [
            "Kapalı deck blok mimarisi sayesinde yüksek tork/basınca dayanıklı",
            "Fabrika çıkışı güvenle 450+ HP'ye kadar chip tuning kaldırabilir",
            "Pürüzsüz, titreşimsiz 6 silindirli çalışma karakteri",
            "300.000 km üzerini düzenli bakımla rahatlıkla görebilir",
        ],
        "sorunlar": [
            "Su pompası / termostat ünitesinde zamanla hafif terlemeler",
            "Yüksek basınç yakıt pompasında (HPFP) nadir arızalar",
            "VANOS sistemi uzun vadede solenoid arızası yapabilir",
        ],
        "bakim_maliyeti": "Orta-Yüksek (yüksek performanslı sentetik yağ gerektirir)",
        "puan": 96, "karar": "GÖNÜL RAHATLIĞIYLA TERCİH EDİLEBİLİR 🟢",
    },
    "N47": {
        "ad": "BMW N47 (2.0L Dizel)",
        "tanitim": "BMW'nin çok satan 2.0 dizel motoru; triger zincirinin şanzıman tarafında (arkada) olmasıyla bilinir.",
        "avantajlar": ["Güçlü tork eğrisi ve iyi yakıt ekonomisi", "Geniş yedek parça ve servis ağı"],
        "sorunlar": [
            "Triger zinciri kopma riski (en kritik sorun, motor sökülerek değişir)",
            "Emme manifoldunda kurum/kir bağlanması",
            "Enjektör conta kaçakları",
        ],
        "bakim_maliyeti": "Yüksek (zincir değişimi motorun sökülmesini gerektirir, işçilik pahalı)",
        "puan": 58, "karar": "DİKKATLİ OLUNMALI / ZİNCİR GEÇMİŞİ MUTLAKA KONTROL EDİLMELİ 🟡",
    },
    "N20": {
        "ad": "BMW N20 (2.0L Turbo Benzinli I4)",
        "tanitim": "B58'den önceki nesil 4 silindirli turbo motor.",
        "avantajlar": ["İyi performans/yakıt tüketimi dengesi", "Kompakt ve hafif"],
        "sorunlar": [
            "Timing zinciri gerdiricisi erken aşınabilir",
            "Buji kuyusuna yağ sızıntısı (valve cover conta)",
            "Turbo aktüatör arızaları",
        ],
        "bakim_maliyeti": "Orta-Yüksek",
        "puan": 65, "karar": "SERVİS GEÇMİŞİ İYİYSE TERCİH EDİLEBİLİR 🟡",
    },
    "K9K": {
        "ad": "Renault/Nissan 1.5 dCi (K9K)",
        "tanitim": "Dünyanın en çok üretilen ve en dayanıklı küçük hacimli dizel motorlarından biri.",
        "avantajlar": [
            "Doğru bakımla neredeyse bitmeyen bir motor",
            "Çok düşük yakıt tüketimi (ortalama 4-5 L/100km)",
            "Parça bulunabilirliği ve işçilik maliyeti çok düşük",
            "Basit mekanik yapı, kolay tamir edilebilir",
        ],
        "sorunlar": [
            "Turbo aşırı yüklenirse erken yıpranabilir (özellikle chip tuning sonrası)",
            "EGR valfi tıkanması (şehir içi kısa mesafe kullanımda)",
            "DPF (partikül filtresi) tıkanması uzun rölanti/şehir içi kullanımda",
        ],
        "bakim_maliyeti": "Düşük",
        "puan": 88, "karar": "GÖNÜL RAHATLIĞIYLA TERCİH EDİLEBİLİR 🟢",
    },
    "MULTIJET": {
        "ad": "Fiat 1.3 / 1.6 MultiJet",
        "tanitim": "Basit mimarisi ve döküm blok yapısıyla aşırı dayanıklı bir dizel aile.",
        "avantajlar": [
            "Türkiye'de parça bolluğu ve ucuz işçilik",
            "Düşük yakıt tüketimi",
            "Her yerde usta bulunabilir, kolay servis",
        ],
        "sorunlar": [
            "1.3 Multijet'te triger zinciri gerdiricisi zamanla ses yapabilir",
            "Enjektör arızaları (özellikle kalitesiz yakıtla)",
            "DPF tıkanıklığı",
        ],
        "bakim_maliyeti": "Düşük",
        "puan": 90, "karar": "KESİNLİKLE TERCİH EDİLEBİLİR 🟢",
    },
    "TSI": {
        "ad": "VW/Audi/Skoda/Seat TSI (1.0 / 1.4 / 1.5 / 2.0 Turbo Benzinli)",
        "tanitim": "VAG grubunun küçük hacimli turbo benzinli motor ailesi (EA211 / EA888).",
        "avantajlar": [
            "İyi performans ve kabul edilebilir yakıt tüketimi dengesi",
            "2.0 TSI (EA888) güçlü ve tuning'e açık",
        ],
        "sorunlar": [
            "Zincirli ilk nesillerde (EA111/EA888 Gen1-2) timing zinciri gerdiricisi arızası ÇOK KRİTİK",
            "Yağ tüketimi (özellikle EA888 Gen1/2)",
            "Su pompası (plastik gövdeli) arızaları",
            "Karbon birikintisi (direkt enjeksiyonlu modellerde emme supaplarında)",
        ],
        "bakim_maliyeti": "Orta-Yüksek",
        "puan": 68, "karar": "ZİNCİR DEĞİŞİM GEÇMİŞİ MUTLAKA SORULMALI 🟡",
    },
    "TDI": {
        "ad": "VW/Audi/Skoda/Seat TDI (1.6 / 2.0 Dizel)",
        "tanitim": "VAG grubunun yaygın common-rail dizel motor ailesi.",
        "avantajlar": [
            "İyi yakıt ekonomisi ve tork",
            "2.0 TDI (EA288/EA189) doğru bakımla uzun ömürlü",
        ],
        "sorunlar": [
            "DPF ve EGR tıkanıklığı (şehir içi kısa mesafede sık görülür)",
            "Enjektör arızaları, yüksek basınç pompası sorunları",
            "Zincirli modellerde triger zinciri uzaması",
        ],
        "bakim_maliyeti": "Orta",
        "puan": 75, "karar": "BAKIM GEÇMİŞİNE BAĞLI, GENEL OLARAK TERCİH EDİLEBİLİR 🟡",
    },
    "ECOBOOST": {
        "ad": "Ford EcoBoost (1.0 / 1.5 / 1.6 Turbo Benzinli)",
        "tanitim": "Ford'un küçük hacimli turbo benzinli motor ailesi.",
        "avantajlar": ["Hacmine göre güçlü performans", "Hafif ve kompakt"],
        "sorunlar": [
            "1.0 EcoBoost'ta triger kayışı yağ içinde (wet belt) — zamanla parçalanıp motoru tıkayabilir",
            "Soğutma suyu silindire sızıntısı (bazı 1.6 EcoBoost modellerinde)",
            "Turbo erken arızası",
        ],
        "bakim_maliyeti": "Orta-Yüksek",
        "puan": 55, "karar": "1.0 ECOBOOST'TA WET BELT DEĞİŞİM GEÇMİŞİ ŞART, YOKSA RİSKLİ 🔴",
    },
    "TDCI": {
        "ad": "Ford TDCi (1.5 / 1.6 / 2.0 Dizel)",
        "tanitim": "Ford'un PSA ile ortak geliştirdiği yaygın dizel motor ailesi.",
        "avantajlar": ["İyi yakıt ekonomisi", "Geniş servis ve parça ağı"],
        "sorunlar": [
            "Triger kayışı/su pompası zamanında değişmezse kopma riski",
            "DPF tıkanıklığı",
            "Enjektör arızaları",
        ],
        "bakim_maliyeti": "Orta",
        "puan": 78, "karar": "PERİYODİK BAKIMLARI DÜZENLİYSE TERCİH EDİLEBİLİR 🟢",
    },
    "CDTI": {
        "ad": "Opel CDTI (1.3 / 1.6 / 2.0 Dizel)",
        "tanitim": "Opel'in (çoğu Fiat/PSA ortaklı) dizel motor ailesi.",
        "avantajlar": ["1.3 CDTI (Fiat ortaklı) oldukça dayanıklı ve ekonomik"],
        "sorunlar": [
            "1.6 CDTI'de triger zinciri gerdiricisi arızaları yaygın",
            "DPF ve EGR tıkanıklığı",
            "Enjektör O-ring kaçakları",
        ],
        "bakim_maliyeti": "Orta",
        "puan": 72, "karar": "MODELE GÖRE DEĞİŞİR, SERVİS GEÇMİŞİ KONTROL EDİLMELİ 🟡",
    },
    "HDI": {
        "ad": "Peugeot/Citroën HDi (1.6 / 2.0 Dizel)",
        "tanitim": "PSA grubunun yaygın common-rail dizel motor ailesi (Ford TDCi ile ortak).",
        "avantajlar": ["İyi yakıt ekonomisi", "Ucuz işçilik ve bol parça"],
        "sorunlar": [
            "Triger kayışı/su pompası zamanında değişmezse ciddi motor hasarı",
            "FAP (DPF) tıkanıklığı ve katkı sıvısı sorunları",
            "Enjektör arızaları",
        ],
        "bakim_maliyeti": "Düşük-Orta",
        "puan": 76, "karar": "BAKIMLI İSE TERCİH EDİLEBİLİR 🟢",
    },
    "CRDI": {
        "ad": "Hyundai/Kia CRDi (1.5 / 1.6 / 2.0 Dizel)",
        "tanitim": "Hyundai-Kia grubunun yaygın dizel motor ailesi.",
        "avantajlar": [
            "Genel olarak dayanıklı ve bakım maliyeti makul",
            "Uzun garanti süreleri",
        ],
        "sorunlar": [
            "DPF tıkanıklığı",
            "Enjektör arızaları",
            "Bazı 1.6 CRDi modellerinde zincir gerdirici sesleri",
        ],
        "bakim_maliyeti": "Orta",
        "puan": 82, "karar": "TERCİH EDİLEBİLİR 🟢",
    },
    "OM651": {
        "ad": "Mercedes OM651 (2.2L Dizel)",
        "tanitim": "Mercedes'in yaygın 4 silindirli common-rail dizel motoru.",
        "avantajlar": ["Sağlam blok yapısı, yüksek kilometre potansiyeli", "Güçlü tork"],
        "sorunlar": [
            "Enjektör somunlarında kırılma riski",
            "Vakum pompası arızaları",
            "DPF/EGR tıkanıklığı",
        ],
        "bakim_maliyeti": "Orta-Yüksek",
        "puan": 80, "karar": "YETKİLİ SERVİS GEÇMİŞİYLE TERCİH EDİLEBİLİR 🟢",
    },
    "D4D": {
        "ad": "Toyota D-4D (1.4 / 2.0 / 2.2 Dizel)",
        "tanitim": "Toyota'nın güvenilir dizel motor ailesi.",
        "avantajlar": [
            "Çok düşük arıza oranı, yüksek km'lere rahatlıkla çıkar",
            "Yeniden satış değeri yüksek",
        ],
        "sorunlar": ["DPF tıkanıklığı", "Parça fiyatları marka primi nedeniyle yüksek"],
        "bakim_maliyeti": "Orta",
        "puan": 93, "karar": "GÖNÜL RAHATLIĞIYLA TERCİH EDİLEBİLİR 🟢",
    },
    "HYBRID": {
        "ad": "Toyota/Lexus Hybrid Sistemi (THS)",
        "tanitim": "Planet dişli tabanlı, kavramasız hibrit güç aktarma sistemi.",
        "avantajlar": [
            "Son derece düşük arıza oranı",
            "Şehir içinde çok düşük yakıt tüketimi",
            "Hibrit batarya genelde 300.000+ km dayanır",
        ],
        "sorunlar": ["Batarya değişimi gerekirse maliyetli olabilir (nadir)", "Otoyolda yakıt avantajı azalır"],
        "bakim_maliyeti": "Düşük",
        "puan": 95, "karar": "GÖNÜL RAHATLIĞIYLA TERCİH EDİLEBİLİR 🟢",
    },
}

BRAND_DATABASE = {
    "TOYOTA": {"avantajlar": ["Sektörün en güvenilir markalarından biri", "Çok yüksek ikinci el değeri", "Düşük arıza oranı"], "dezavantajlar": ["Parça/işçilik marka primi yüksek", "Muhafazakar tasarım"], "guvenilirlik": 93},
    "HONDA": {"avantajlar": ["Dayanıklı ve uzun ömürlü motorlar", "Sportif sürüş karakteri"], "dezavantajlar": ["CVT şanzıman ömrü kontrol edilmeli", "Servis ağı bazı şehirlerde sınırlı"], "guvenilirlik": 88},
    "RENAULT": {"avantajlar": ["Türkiye'de parça/servis avantajı", "Uygun bakım maliyeti", "K9K motoru dayanıklı"], "dezavantajlar": ["Elektronik aksam arızaları", "İç donanım kalitesi bütçe segmentte sınırlı"], "guvenilirlik": 78},
    "VOLKSWAGEN": {"avantajlar": ["Sağlam kasa yapısı ve yol tutuşu", "Kaliteli iç mekan"], "dezavantajlar": ["DSG bakım maliyeti yüksek", "TSI zincir/yağ tüketimi", "Garanti sonrası parça pahalı"], "guvenilirlik": 74},
    "BMW": {"avantajlar": ["Güçlü motor blokları", "Üstün sürüş dinamikleri", "Prestij"], "dezavantajlar": ["Bakım ve parça maliyeti yüksek", "Elektronik aksam arızaları"], "guvenilirlik": 80},
    "MERCEDES": {"avantajlar": ["Sağlam kasa ve güvenlik", "Konforlu süspansiyon", "Prestij"], "dezavantajlar": ["Garanti sonrası bakım maliyeti çok yüksek", "Elektronik arızalar"], "guvenilirlik": 82},
    "FIAT": {"avantajlar": ["Çok düşük parça ve işçilik maliyeti", "Güçlü servis ağı", "MultiJet dayanıklı"], "dezavantajlar": ["Pas/korozyon eğilimi (eski modellerde)", "İç mekan plastik kalitesi"], "guvenilirlik": 76},
    "HYUNDAI": {"avantajlar": ["Uzun fabrika garantisi", "Donanım/fiyat dengesi", "CRDi motorlar dayanıklı"], "dezavantajlar": ["DCT şanzıman arızaları", "Değer kaybı bazı rakiplere göre hızlı"], "guvenilirlik": 83},
    "KIA": {"avantajlar": ["Uzun garanti", "İyi donanım/fiyat oranı"], "dezavantajlar": ["İkinci el değer kaybı", "DCT şanzıman titreşimi"], "guvenilirlik": 83},
    "FORD": {"avantajlar": ["Türkiye'de üretim ve parça ağı", "Sağlam yol tutuşu"], "dezavantajlar": ["1.0 EcoBoost wet-belt riski", "DPS6 çift kavramalı şanzıman sorunları"], "guvenilirlik": 75},
    "OPEL": {"avantajlar": ["Konforlu süspansiyon", "Makul parça fiyatı"], "dezavantajlar": ["Elektronik arızalar", "Bazı dizellerde zincir/enjektör"], "guvenilirlik": 73},
    "PEUGEOT": {"avantajlar": ["Konforlu ve şık iç mekan", "İyi yakıt ekonomisi"], "dezavantajlar": ["Elektronik arızalar (BSI modülü)", "FAP/DPF tıkanıklığı"], "guvenilirlik": 72},
    "AUDI": {"avantajlar": ["Kaliteli iç mekan", "Quattro sistemi güvenilir"], "dezavantajlar": ["Bakım maliyeti çok yüksek", "TSI yağ tüketimi"], "guvenilirlik": 78},
    "DACIA": {"avantajlar": ["En düşük bakım/parça maliyeti", "Basit ve dayanıklı mekanik"], "dezavantajlar": ["Sınırlı donanım ve konfor", "Sert iç plastik"], "guvenilirlik": 80},
    "SKODA": {"avantajlar": ["VW platformunu daha uygun fiyata sunar", "Geniş iç hacim"], "dezavantajlar": ["TSI/TDI ortak sorunları", "DSG bakım maliyeti"], "guvenilirlik": 77},
    "NISSAN": {"avantajlar": ["Dayanıklı dizel motorlar", "İyi SUV donanım/fiyat"], "dezavantajlar": ["CVT şanzıman şikayetleri", "Pas eğilimi"], "guvenilirlik": 77},
}

# --- UZMAN AI SINIFLARI ---
class CarExpertAI:
    @staticmethod
    def arac_analiz_et(sorgu_metni):
        sorgu = sorgu_metni.lower().strip()
        # Uzun anahtar kelimelere öncelik ver (örn. "civic 1.6" önce yakalansın)
        for anahtar, veri in CAR_DATABASE.items():
            for kw in veri["anahtar_kelimeler"]:
                if kw in sorgu:
                    av = "\n".join([f"  ✅ {x}" for x in veri["avantajlar"]])
                    dz = "\n".join([f"  ⚠️ {x}" for x in veri["dezavantajlar"]])
                    kr = "\n".join([f"  🔧 {x}" for x in veri["kronikler"]])
                    return f"""**[ARAÇ ANALİZ RAPORU: {veri['ad']}]**
- **Özellikler:** {veri['ozellikler']}

**✅ AVANTAJLARI:**
{av}

**⚠️ DEZAVANTAJLARI:**
{dz}

**🔧 KRONİK SORUNLARI:**
{kr}

- **Genel Puan:** {veri['puan']} / 100"""
        return None

class EngineExpertAI:
    @staticmethod
    def motor_analiz_et(motor_kodu_veya_adi):
        kod = motor_kodu_veya_adi.upper().strip()
        eslesen_anahtar = None
        alias_map = {
            "1.5 DCI": "K9K", "1.5DCI": "K9K", "DCI": "K9K",
            "MULTIJET": "MULTIJET", "1.3 MULTIJET": "MULTIJET", "1.6 MULTIJET": "MULTIJET",
            "TSI": "TSI", "TFSI": "TSI", "TDI": "TDI", "ECOBOOST": "ECOBOOST",
            "TDCI": "TDCI", "CDTI": "CDTI", "HDI": "HDI", "HDİ": "HDI",
            "CRDI": "CRDI", "CRDİ": "CRDI", "OM651": "OM651", "D4D": "D4D",
            "D-4D": "D4D", "HYBRID": "HYBRID", "HİBRİT": "HYBRID", "HIBRIT": "HYBRID",
        }
        for anahtar in ENGINE_DATABASE:
            if anahtar in kod:
                eslesen_anahtar = anahtar
                break
        if not eslesen_anahtar:
            for alias, hedef in alias_map.items():
                if alias in kod:
                    eslesen_anahtar = hedef
                    break
        if eslesen_anahtar:
            m = ENGINE_DATABASE[eslesen_anahtar]
            avantaj_metni = "\n".join([f"  ✅ {a}" for a in m["avantajlar"]])
            sorun_metni = "\n".join([f"  ⚠️ {s}" for s in m["sorunlar"]])
            return f"""**[ENGINE EXPERT AI - MOTOR RAPORU: {m['ad']}]**
- **Tanıtım:** {m['tanitim']}

**✅ AVANTAJLARI:**
{avantaj_metni}

**⚠️ KRONİK SORUNLARI:**
{sorun_metni}

- **Bakım Maliyeti:** {m['bakim_maliyeti']}
- **Genel Puan:** {m['puan']} / 100
- **Karar:** {m['karar']}"""
        return None

class BrandExpertAI:
    @staticmethod
    def marka_analiz_et(marka):
        anahtar = marka.upper().strip()
        for k in BRAND_DATABASE:
            if k in anahtar:
                veri = BRAND_DATABASE[k]
                avantaj_metni = "\n".join([f"  ✅ {a}" for a in veri["avantajlar"]])
                dezavantaj_metni = "\n".join([f"  ⚠️ {d}" for d in veri["dezavantajlar"]])
                return f"""**[BRAND EXPERT AI - MARKA RAPORU: {k}]**

**✅ AVANTAJLARI:**
{avantaj_metni}

**⚠️ DEZAVANTAJLARI:**
{dezavantaj_metni}

- **Güvenilirlik Puanı:** {veri['guvenilirlik']} / 100"""
        return None

class AutomotiveDiagnosticAI:
    @staticmethod
    def ariza_teshis_et(sikayet_metni):
        sorgu = sikayet_metni.lower().strip()
        if "sabah" in sorgu and ("çalışmıyor" in sorgu or "geç" in sorgu):
            return """**[ARIZA RAPORU]**
- **ARIZA:** Sabahları / soğukta geç çalışma veya çalışmama.
- **OLASI NEDENLER:** Kızdırma/ateşleme bujisi, enjektör kaçağı, zayıf akü.
- **CİDDİYET:** YÜKSEK"""
        elif "p0300" in sorgu or "tekleme" in sorgu or "silkeleme" in sorgu:
            return """**[ARIZA RAPORU]**
- **ARIZA:** Silindir teklemesi / yük altında silkeleme (P0300).
- **OLASI NEDENLER:** Bobin, buji, enjektör tıkanıklığı.
- **CİDDİYET:** YÜKSEK"""
        elif "hararet" in sorgu or "su eksiltiyor" in sorgu or "conta" in sorgu:
            return """**[ARIZA RAPORU]**
- **ARIZA:** Hararet / soğutma suyu eksiltme.
- **OLASI NEDENLER:** Kapak contası, termostat, devridaim veya radyatör kaçağı.
- **CİDDİYET:** KRİTİK - ARACI KULLANMAYIN!"""
        elif "titreşim" in sorgu or ("direksiyon" in sorgu and "titr" in sorgu):
            return """**[ARIZA RAPORU]**
- **ARIZA:** Direksiyon / kaporta titreşimi.
- **OLASI NEDENLER:** Lastik balans, fren diski eğriliği, aks/rot boşluğu.
- **CİDDİYET:** ORTA"""
        elif "duman" in sorgu:
            return """**[ARIZA RAPORU]**
- **ARIZA:** Egzoz dumanı.
- **AÇIKLAMA:** Mavi = yağ yanması, Beyaz (sürekli) = su karışımı/conta, Siyah = zengin yakıt karışımı.
- **CİDDİYET:** YÜKSEK"""
        return None

def akilli_arama(soru: str) -> str:
    sorgu = soru.strip()
    sonuclar = []

    arac_yanit = CarExpertAI.arac_analiz_et(sorgu)
    if arac_yanit:
        sonuclar.append(arac_yanit)

    motor_yanit = EngineExpertAI.motor_analiz_et(sorgu)
    if motor_yanit:
        sonuclar.append(motor_yanit)

    marka_yanit = BrandExpertAI.marka_analiz_et(sorgu)
    if marka_yanit:
        sonuclar.append(marka_yanit)

    ariza_yanit = AutomotiveDiagnosticAI.ariza_teshis_et(sorgu)
    if ariza_yanit:
        sonuclar.append(ariza_yanit)

    # Küresel veritabanları için canlı arama linkleri
    q_enc = requests.utils.quote(sorgu)
    linkler = (
        f"🌐 **Dünya Geneli Ek Kaynaklarda '{sorgu}' Ara:**\n"
        f"- [CarComplaints (Kronik Şikayetler)](https://www.carcomplaints.com/search/?q={q_enc})\n"
        f"- [Auto-Data (Teknik Özellikler)](https://www.google.com/search?q=site:auto-data.net+{q_enc})\n"
        f"- [RepairPal (Maliyet & Sorunlar)](https://www.google.com/search?q=site:repairpal.com+{q_enc})"
    )
    sonuclar.append(linkler)

    if len(sonuclar) == 1:
        sonuclar.insert(
            0,
            f"**[AUTO-LAB BİLGİ BANKASI: '{sorgu}']**\nYerel kayıt bulunamadı. Şu örnekleri deneyebilirsin: `Civic 1.6 iES`, `Doblo 1.6`, `Egea`, `Golf`, `Passat`, `320i`, `Corolla`, `B58`, `K9K`, `P0300`, `hararet`.",
        )

    return "\n\n---\n\n".join(sonuclar)

# --- SADECE ARAMA MOTORU ARAYÜZÜ (CSS) ---
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;600;700&display=swap');
    html, body, [class*="css"] {
        font-family: 'Space Grotesk', sans-serif;
        color: #eef2ff !important;
    }
    .stApp {
        background: radial-gradient(circle at 50% 10%, rgba(0, 243, 255, 0.08), transparent 45%), #0c0d12;
    }
    [data-testid="stSidebar"], header, footer {
        display: none !important;
    }
    .search-hero {
        text-align: center;
        margin-top: 12vh;
        margin-bottom: 1.5rem;
    }
    .search-hero h1 {
        font-size: 2.5rem;
        font-weight: 700;
        color: #00f3ff;
        margin: 0;
    }
    .search-hero p {
        color: #94a3b8;
        margin-top: 0.4rem;
    }
    .stTextInput > div > div > input {
        background-color: #141824 !important;
        border: 1px solid rgba(0, 243, 255, 0.4) !important;
        border-radius: 14px !important;
        padding: 0.9rem 1.1rem !important;
        font-size: 1.05rem !important;
        color: #f8fafc !important;
    }
    .stButton > button, .stFormSubmitButton > button {
        width: 100%;
        height: 3.1rem;
        border-radius: 14px;
        background: #00f3ff;
        color: #090b10 !important;
        font-weight: 700;
        border: none;
    }
    .answer-box {
        margin-top: 1.5rem;
        background: rgba(20, 24, 36, 0.92);
        border: 1px solid rgba(148, 163, 184, 0.2);
        border-left: 3px solid #00f3ff;
        border-radius: 14px;
        padding: 1.3rem 1.5rem;
        line-height: 1.65;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- EKRAN: SADECE TEK ARAMA MOTORU ---
st.markdown(
    """
    <div class="search-hero">
        <h1>AUTO-LAB</h1>
        <p>Araba modeli, motor kodu, marka veya arıza yaz</p>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.form("arama_formu", clear_on_submit=False):
    c1, c2 = st.columns([5, 1])
    with c1:
        soru = st.text_input(
            "Arama",
            placeholder="Örn: Civic 1.6 iES, Doblo 1.6, Golf, 320i, B58, P0300...",
            label_visibility="collapsed",
        )
    with c2:
        ara = st.form_submit_button("Ara")

if (ara or soru) and soru.strip():
    cevap = akilli_arama(soru)
    st.markdown(f'<div class="answer-box">\n\n{cevap}\n\n</div>', unsafe_allow_html=True)
