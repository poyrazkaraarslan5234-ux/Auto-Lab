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
            "Zincirli ilk nesillerde (EA111/EA888 Gen1-2) timing zinciri gerdiricisi arızası ÇOK KRİTİK (motor hasarına yol açabilir)",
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
            "Dizelgate (emisyon yazılımı) sonrası bazı modellerde performans/yakıt tüketimi değişkenliği",
        ],
        "bakim_maliyeti": "Orta",
        "puan": 75, "karar": "BAKIM GEÇMİŞİNE BAĞLI, GENEL OLARAK TERCİH EDİLEBİLİR 🟡",
    },
    "ECOBOOST": {
        "ad": "Ford EcoBoost (1.0 / 1.5 / 1.6 Turbo Benzinli)",
        "tanitim": "Ford'un küçük hacimli turbo benzinli motor ailesi.",
        "avantajlar": ["Hacmine göre güçlü performans", "Hafif ve kompakt"],
        "sorunlar": [
            "1.0 EcoBoost'ta triger kayışı yağ içinde (wet belt) — zamanla parçalanıp motor bloğunu tıkayabilir, EN KRİTİK SORUN",
            "Soğutma suyu silindire sızıntısı (bazı 1.6 EcoBoost modellerinde)",
            "Turbo erken arızası",
        ],
        "bakim_maliyeti": "Orta-Yüksek (wet belt değişimi pahalı ve zamanında yapılmazsa motor gider)",
        "puan": 55, "karar": "1.0 ECOBOOST'TA WET BELT DEĞİŞİM GEÇMİŞİ ŞART, YOKSA RİSKLİ 🔴",
    },
    "TDCI": {
        "ad": "Ford TDCi (1.5 / 1.6 / 2.0 Dizel)",
        "tanitim": "Ford'un PSA ile ortak geliştirdiği yaygın dizel motor ailesi.",
        "avantajlar": ["İyi yakıt ekonomisi", "Geniş servis ve parça ağı"],
        "sorunlar": [
            "Triger kayışı su pompasıyla birlikte döner, zamanında değişmezse kopma riski",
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
            "Uzun garanti süreleri (Hyundai/Kia fabrika garantisi)",
        ],
        "sorunlar": [
            "DPF tıkanıklığı (şehir içi kullanımda)",
            "Enjektör arızaları",
            "Bazı 1.6 CRDi modellerinde zincir gerdirici sesleri",
        ],
        "bakim_maliyeti": "Orta",
        "puan": 82, "karar": "TERCİH EDİLEBİLİR 🟢",
    },
    "OM651": {
        "ad": "Mercedes OM651 (2.2L Dizel)",
        "tanitim": "Mercedes'in yaygın 4 silindirli common-rail dizel motoru (C/E/Vito/Sprinter).",
        "avantajlar": ["Sağlam blok yapısı, yüksek kilometre potansiyeli", "Güçlü tork"],
        "sorunlar": [
            "Enjektör somunlarında (kafa) kırılma riski (yanlış işçilikte)",
            "Vakum pompası arızaları",
            "DPF/EGR tıkanıklığı",
        ],
        "bakim_maliyeti": "Orta-Yüksek",
        "puan": 80, "karar": "YETKİLİ SERVİS GEÇMİŞİYLE TERCİH EDİLEBİLİR 🟢",
    },
    "D4D": {
        "ad": "Toyota D-4D (1.4 / 2.0 / 2.2 Dizel)",
        "tanitim": "Toyota'nın efsanevi güvenilirlikteki dizel motor ailesi.",
        "avantajlar": [
            "Otomotiv sektöründe güvenilirlik standardı kabul edilir",
            "Çok düşük arıza oranı, yüksek km'lere rahatlıkla çıkar",
            "Yeniden satış değeri yüksek",
        ],
        "sorunlar": ["DPF tıkanıklığı (şehir içi kullanımda)", "Parça fiyatları marka primi nedeniyle biraz yüksek"],
        "bakim_maliyeti": "Orta (parça pahalı ama arıza az)",
        "puan": 93, "karar": "GÖNÜL RAHATLIĞIYLA TERCİH EDİLEBİLİR 🟢",
    },
    "HYBRID": {
        "ad": "Toyota/Lexus Hybrid Sistemi (THS)",
        "tanitim": "Planet dişli tabanlı, kavramasız hibrit güç aktarma sistemi.",
        "avantajlar": [
            "Son derece düşük arıza oranı, 20+ yıl saha tecrübesi var",
            "Şehir içinde çok düşük yakıt tüketimi",
            "Hibrit batarya genelde 300.000+ km dayanır",
            "Fren balata/disk ömrü rejeneratif fren sayesinde uzun",
        ],
        "sorunlar": ["Batarya değişimi gerekirse maliyetli olabilir (ama nadir)", "Otoyolda yakıt avantajı şehir içine göre azalır"],
        "bakim_maliyeti": "Düşük",
        "puan": 95, "karar": "GÖNÜL RAHATLIĞIYLA TERCİH EDİLEBİLİR 🟢",
    },
}

BRAND_DATABASE = {
    "TOYOTA": {
        "avantajlar": ["Sektörün en güvenilir markalarından biri", "Çok yüksek ikinci el değeri", "Düşük arıza oranı", "Geniş servis ağı"],
        "dezavantajlar": ["Parça/işçilik fiyatları bazı rakiplere göre yüksek", "Tasarım bazı modellerde muhafazakar kalabiliyor"],
        "guvenilirlik": 93,
    },
    "HONDA": {
        "avantajlar": ["Dayanıklı ve uzun ömürlü motorlar", "Sportif sürüş karakteri", "İyi yakıt ekonomisi"],
        "dezavantajlar": ["Bazı modellerde şanzıman (CVT) ömrü tartışmalı", "Servis ağı bazı şehirlerde sınırlı"],
        "guvenilirlik": 88,
    },
    "RENAULT": {
        "avantajlar": ["Türkiye'de üretim/parça/servis avantajı", "Uygun bakım maliyeti", "K9K dizel motoru çok dayanıklı"],
        "dezavantajlar": ["Elektronik aksamda zaman zaman arızalar", "İç donanım kalitesi bütçe segmentte sınırlı"],
        "guvenilirlik": 78,
    },
    "VOLKSWAGEN": {
        "avantajlar": ["Sağlam kasa yapısı ve yol tutuşu", "Kaliteli iç mekan malzemesi", "Geniş model yelpazesi"],
        "dezavantajlar": ["DSG şanzıman bakım maliyeti yüksek", "Turbo benzinli motorlarda zincir/yağ tüketimi sorunları", "Garanti sonrası parça/işçilik pahalı"],
        "guvenilirlik": 74,
    },
    "BMW": {
        "avantajlar": ["Güçlü ve dayanıklı motor blokları (özellikle B5x serisi)", "Üstün sürüş dinamikleri", "Prestij ve marka değeri"],
        "dezavantajlar": ["Bakım ve parça maliyeti yüksek", "Elektronik aksam (iDrive, sensörler) zamanla arızalanabilir", "Yağ tüketimi bazı eski modellerde"],
        "guvenilirlik": 80,
    },
    "MERCEDES": {
        "avantajlar": ["Sağlam kasa ve güvenlik donanımı", "Konforlu süspansiyon", "Prestij"],
        "dezavantajlar": ["Garanti sonrası bakım maliyeti çok yüksek", "Bazı modellerde elektronik arızalar", "Hava süspansiyonu pahalı tamir gerektirebilir"],
        "guvenilirlik": 82,
    },
    "FIAT": {
        "avantajlar": ["Çok düşük parça ve işçilik maliyeti", "Türkiye'de güçlü servis ağı", "MultiJet dizel motoru dayanıklı"],
        "dezavantajlar": ["Pas/korozyon eğilimi bazı eski modellerde", "İç mekan malzeme kalitesi sınırlı"],
        "guvenilirlik": 76,
    },
    "HYUNDAI": {
        "avantajlar": ["Uzun fabrika garantisi", "Modern donanım/fiyat dengesi", "CRDi motorlar dayanıklı"],
        "dezavantajlar": ["İkinci el değer kaybı bazı rakiplere göre hızlı olabilir", "Bazı modellerde DCT şanzıman arızaları"],
        "guvenilirlik": 83,
    },
    "KIA": {
        "avantajlar": ["Uzun garanti (bazı modellerde 7 yıl)", "İyi donanım/fiyat oranı", "Hyundai ile paylaşılan dayanıklı motorlar"],
        "dezavantajlar": ["İkinci el değer kaybı", "Bazı modellerde şanzıman titreşimi (DCT)"],
        "guvenilirlik": 83,
    },
    "FORD": {
        "avantajlar": ["Türkiye'de üretim (Ford Otosan) ve güçlü parça ağı", "Ticari araçlarda (Transit) sektör lideri dayanıklılık"],
        "dezavantajlar": ["1.0 EcoBoost wet-belt riski", "Bazı modellerde DPS6 çift kavramalı şanzıman sorunları"],
        "guvenilirlik": 75,
    },
    "OPEL": {
        "avantajlar": ["Konforlu süspansiyon ayarı", "Makul fiyatlı yedek parça"],
        "dezavantajlar": ["Elektronik aksam arızaları", "Bazı dizel motorlarda triger/enjektör sorunları"],
        "guvenilirlik": 73,
    },
    "PEUGEOT": {
        "avantajlar": ["Konforlu ve şık iç mekan", "İyi yakıt ekonomisi"],
        "dezavantajlar": ["Elektronik arızalar (BSI modülü) yaygın şikayet", "FAP/DPF tıkanıklığı"],
        "guvenilirlik": 72,
    },
    "AUDI": {
        "avantajlar": ["Kaliteli iç mekan ve teknoloji donanımı", "Quattro dört çeker sistemi güvenilir"],
        "dezavantajlar": ["Garanti sonrası bakım maliyeti çok yüksek", "TSI motorlarda yağ tüketimi/zincir sorunları"],
        "guvenilirlik": 78,
    },
    "DACIA": {
        "avantajlar": ["Piyasanın en düşük bakım/parça maliyeti", "Basit ve dayanıklı mekanik (Renault ile ortak motorlar)", "Yüksek fiyat/performans"],
        "dezavantajlar": ["Donanım ve konfor seviyesi sınırlı", "İç mekan malzeme kalitesi mütevazı"],
        "guvenilirlik": 80,
    },
    "SKODA": {
        "avantajlar": ["VW platformunun avantajlarını daha uygun fiyata sunar", "Geniş iç hacim"],
        "dezavantajlar": ["VW grubu ortak motor sorunlarını (TSI/TDI) paylaşır", "DSG bakım maliyeti"],
        "guvenilirlik": 77,
    },
    "NISSAN": {
        "avantajlar": ["Dayanıklı dizel motorlar (K9K ortaklığı)", "SUV modellerinde iyi donanım/fiyat"],
        "dezavantajlar": ["CVT şanzımanlarda ömür/performans şikayetleri", "Bazı modellerde pas eğilimi"],
        "guvenilirlik": 77,
    },
}

# --- UZMAN AI SINIFLARI ---
class EngineExpertAI:
    @staticmethod
    def motor_analiz_et(motor_kodu_veya_adi):
        kod = motor_kodu_veya_adi.upper().strip()
        eslesen_anahtar = None
        alias_map = {
            "1.5 DCI": "K9K", "1.5DCI": "K9K", "DCI": "K9K",
            "MULTIJET": "MULTIJET", "1.3 MULTIJET": "MULTIJET", "1.6 MULTIJET": "MULTIJET",
            "TSI": "TSI", "TFSI": "TSI",
            "TDI": "TDI",
            "ECOBOOST": "ECOBOOST",
            "TDCI": "TDCI",
            "CDTI": "CDTI",
            "HDI": "HDI", "HDİ": "HDI",
            "CRDI": "CRDI", "CRDİ": "CRDI",
            "OM651": "OM651",
            "D4D": "D4D", "D-4D": "D4D",
            "HYBRID": "HYBRID", "HİBRİT": "HYBRID", "HIBRIT": "HYBRID",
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
            sorun_metni = "\n".join([f"  ⚠ {s}" for s in m["sorunlar"]])
            return f"""**[ENGINE EXPERT AI - MOTOR ANALİZ RAPORU: {m['ad']}]**
- **Genel Tanıtım:** {m['tanitim']}

**✅ AVANTAJLARI:**
{avantaj_metni}

**⚠ KRONİK SORUNLARI:**
{sorun_metni}

- **Bakım Maliyeti:** {m['bakim_maliyeti']}
- **Genel Puan:** {m['puan']} / 100
- **Son Karar:** {m['karar']}"""
        return None

class BrandExpertAI:
    @staticmethod
    def marka_analiz_et(marka):
        anahtar = marka.upper().strip()
        for k in BRAND_DATABASE:
            if k in anahtar:
                veri = BRAND_DATABASE[k]
                avantaj_metni = "\n".join([f"  ✅ {a}" for a in veri["avantajlar"]])
                dezavantaj_metni = "\n".join([f"  ⚠ {d}" for d in veri["dezavantajlar"]])
                return f"""**[BRAND EXPERT AI - MARKA GÜVENİLİRLİK RAPORU: {k}]**

**✅ AVANTAJLARI:**
{avantaj_metni}

**⚠ DEZAVANTAJLARI / DİKKAT EDİLMESİ GEREKENLER:**
{dezavantaj_metni}

- **Genel Güvenilirlik Puanı:** {veri['guvenilirlik']} / 100"""
        return None

class AutomotiveDiagnosticAI:
    @staticmethod
    def ariza_teshis_et(sikayet_metni):
        sorgu = sikayet_metni.lower().strip()
        if "sabah" in sorgu and ("çalışmıyor" in sorgu or "geç" in sorgu):
            return """**[PROFESYONEL ARIZA RAPORU]**
- **ARIZA:** Araç sabahları / soğukta çalışmıyor veya geç çalışıyor.
- **OLASI NEDENLER:** Kızdırma/ateşleme bujisi arızası, enjektör geri dönüş kaçağı, zayıf akü CCA değeri.
- **KONTROL EDİLECEK PARÇALAR:** Bujiler, enjektörler, akü voltajı.
- **ÇÖZÜM:** Bujilerin veya enjektör valflerinin yenilenmesi.
- **CİDDİYET:** YÜKSEK"""
        elif "p0300" in sorgu or "tekleme" in sorgu or "silkeleme" in sorgu:
            return """**[PROFESYONEL ARIZA RAPORU]**
- **ARIZA:** Motor silindir teklemesi / yük altında silkeleme (P0300).
- **OLASI NEDENLER:** Ateşleme bobini delinmesi, ömrü bitmiş buji, enjektör tıkanıklığı.
- **KONTROL EDİLECEK PARÇALAR:** Bujiler, bobinler, enjektörler.
- **ÇÖZÜM:** Bobin ve buji seti değişimi, enjektör temizliği.
- **CİDDİYET:** YÜKSEK"""
        elif "hararet" in sorgu or "su eksiltiyor" in sorgu or "conta" in sorgu:
            return """**[PROFESYONEL ARIZA RAPORU]**
- **ARIZA:** Motor hararet yapması veya soğutma suyu eksiltmesi.
- **OLASI NEDENLER:** Silindir kapak contası yanması, termostat arızası, radyatör kaçağı.
- **KONTROL EDİLECEK PARÇALAR:** Kapak contası, termostat, devridaim.
- **ÇÖZÜM:** Kapak contası rektefiyesi, termostat değişimi.
- **CİDDİYET:** KRİTİK - ARACI KULLANMAYIN!"""
        elif "titreşim" in sorgu or ("direksiyon" in sorgu and "titr" in sorgu):
            return """**[PROFESYONEL ARIZA RAPORU]**
- **ARIZA:** Direksiyonda veya kaportada titreşim.
- **OLASI NEDENLER:** Lastik balans/rot-balans bozukluğu, fren diski deformasyonu, aks mili arızası.
- **KONTROL EDİLECEK PARÇALAR:** Lastikler, fren diskleri, rot/rotil, aks.
- **ÇÖZÜM:** Balans ayarı, gerekiyorsa disk/rotil değişimi.
- **CİDDİYET:** ORTA"""
        elif "duman" in sorgu:
            if "mavi" in sorgu:
                return """**[PROFESYONEL ARIZA RAPORU]**
- **ARIZA:** Egzozdan mavi duman çıkışı.
- **OLASI NEDENLER:** Yağ yanması - piston segmanları veya valf keçeleri aşınmış olabilir.
- **ÇÖZÜM:** Yağ tüketim testi ve gerekirse motor revizyonu.
- **CİDDİYET:** YÜKSEK"""
            elif "beyaz" in sorgu:
                return """**[PROFESYONEL ARIZA RAPORU]**
- **ARIZA:** Egzozdan beyaz/yoğun duman çıkışı.
- **OLASI NEDENLER:** Soğutma suyu yanma odasına karışıyor olabilir (kapak contası) veya soğuk hava buharı.
- **ÇÖZÜM:** Soğutma suyu seviyesi ve yağ-su karışımı kontrol edilmeli.
- **CİDDİYET:** KRİTİK (sürekliyse) / NORMAL (soğuk havada kısa süreliyse)"""
            else:
                return """**[PROFESYONEL ARIZA RAPORU]**
- **ARIZA:** Egzozdan duman çıkışı.
- **OLASI NEDENLER:** Siyah: zengin karışım, Mavi: yağ yanması, Beyaz: su karışımı.
- **ÇÖZÜM:** Duman rengi netleştirilip tekrar kontrol edilmeli.
- **CİDDİYET:** ORTA-YÜKSEK"""
        return None

def akilli_arama(soru: str) -> str:
    sorgu = soru.strip()
    sonuclar = []

    # 1. Motor veritabanı
    motor_yanit = EngineExpertAI.motor_analiz_et(sorgu)
    if motor_yanit:
        sonuclar.append(motor_yanit)

    # 2. Marka veritabanı
    marka_yanit = BrandExpertAI.marka_analiz_et(sorgu)
    if marka_yanit:
        sonuclar.append(marka_yanit)

    # 3. Arıza teşhis
    ariza_yanit = AutomotiveDiagnosticAI.ariza_teshis_et(sorgu)
    if ariza_yanit:
        sonuclar.append(ariza_yanit)

    # 4. CarComplaints direkt arama linki
    cc_url = f"https://www.carcomplaints.com/search/?q={requests.utils.quote(sorgu)}"
    sonuclar.append(f"🔗 **CarComplaints.com'da Ara:** [{sorgu} için tüm kronik şikayetleri gör]({cc_url})")

    if len(sonuclar) == 1:
        sonuclar.insert(
            0,
            f"**[AUTO-LAB BİLGİ BANKASI: '{sorgu}']**\nYerel motor/marka/arıza eşleşmesi bulunamadı. Motor kodu (`B58`, `K9K`, `TSI`, `MultiJet`), marka (`Toyota`, `BMW`, `Fiat`) veya şikayet (`P0300`, `hararet`, `sabah çalışmıyor`, `mavi duman`) yazabilirsin.",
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
        <p>Motor kodu, marka, arıza veya soru yaz</p>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.form("arama_formu", clear_on_submit=False):
    c1, c2 = st.columns([5, 1])
    with c1:
        soru = st.text_input(
            "Arama",
            placeholder="Örn: B58, Toyota, K9K, P0300, hararet...",
            label_visibility="collapsed",
        )
    with c2:
        ara = st.form_submit_button("Ara")

if (ara or soru) and soru.strip():
    cevap = akilli_arama(soru)
    st.markdown(f'<div class="answer-box">\n\n{cevap}\n\n</div>', unsafe_allow_html=True)
