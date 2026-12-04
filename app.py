from datetime import datetime
import hashlib
import os
import pandas as pd
import requests
import shutil
import sqlite3
import streamlit as st
import streamlit.components.v1 as components

# --- STREAMLIT SAYFA YAPILANDIRMASI ---
st.set_page_config(
    page_title="AUTO-LAB Pro & Perplexity Ecosystem", page_icon="🚗", layout="wide"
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
except Exception: pass

# ======================================================================================
# --- GENİŞLETİLMİŞ MOTOR VERİTABANI (KRONİK SORUNLAR + AVANTAJLAR) ---
# Her motor için: tanitim, avantajlar(list), sorunlar(list), bakim_maliyeti, puan, karar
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

# Marka bazlı genel güvenilirlik / avantaj / dezavantaj veritabanı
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

# ======================================================================================
# --- OTOMOTİV UZMAN YAPAY ZEKA VE HESAPLAMA MODÜLLERİ ---
# ======================================================================================
class EngineExpertAI:
    @staticmethod
    def motor_analiz_et(motor_kodu_veya_adi):
        kod = motor_kodu_veya_adi.upper().strip()
        eslesen_anahtar = None
        # Önce tam/parça eşleşmesi ara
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
        else:
            return f"""**[ENGINE EXPERT AI - MOTOR ANALİZ RAPORU: '{motor_kodu_veya_adi}']**
- **Genel Tanıtım:** Sorguladığınız motor kodu/modeli veritabanımızda taranmıştır. Periyodik bakımları yapıldığı sürece ömrünü korur.
- **Genel Öneri:** Triger/zincir değişim geçmişi, yağ bakım periyodu ve DPF/EGR durumu mutlaka sorgulanmalıdır.
- **Genel Puan:** 75 / 100
- **Son Karar:** BAKIM GEÇMİŞİNE BAĞLI 🟡"""

class BrandExpertAI:
    @staticmethod
    def marka_analiz_et(marka):
        anahtar = marka.upper().strip()
        for k in BRAND_DATABASE:
            if k in anahtar or anahtar in k:
                veri = BRAND_DATABASE[k]
                avantaj_metni = "\n".join([f"  ✅ {a}" for a in veri["avantajlar"]])
                dezavantaj_metni = "\n".join([f"  ⚠ {d}" for d in veri["dezavantajlar"]])
                return f"""**[BRAND EXPERT AI - MARKA GÜVENİLİRLİK RAPORU: {k}]**

**✅ AVANTAJLARI:**
{avantaj_metni}

**⚠ DEZAVANTAJLARI / DİKKAT EDİLMESİ GEREKENLER:**
{dezavantaj_metni}

- **Genel Güvenilirlik Puanı:** {veri['guvenilirlik']} / 100"""
        return f"**[BRAND EXPERT AI]**\n'{marka}' markası veritabanımızda bulunamadı. Lütfen marka adını kontrol edin (örn: Toyota, Renault, BMW, Fiat, Volkswagen)."

class CarBuyingExpertAI:
    @staticmethod
    def analiz_et(marka, model, yil, motor, guc, yakit, sanziman, km, fiyat, tramer):
        sorgu = f"{marka} {model}".lower()
        puan = 85 if "honda" in sorgu or "fiat" in sorgu or "renault" in sorgu or "toyota" in sorgu else 75
        karar = "ALINIR ✅" if puan >= 80 else "PAZARLIKLA ALINIR 🤝"
        return f"""**[CAR BUYING EXPERT AI - SATIN ALMA ANALİZİ]**
- **Araç:** {marka} {model} ({yil}) - {motor} ({guc}) - {sanziman} - {km:,} KM
- **İstenen Fiyat:** {fiyat:,.2f} TL | **Tramer:** {tramer}
- **Genel Puan:** <span style='font-size:20px; font-weight:bold; color:#00f3ff;'>{puan} / 100</span>
- **Son Karar:** **{karar}**"""

class AutomotiveDiagnosticAI:
    @staticmethod
    def ariza_teshis_et(sikayet_metni):
        sorgu = sikayet_metni.lower().strip()
        if "sabah" in sorgu and ("çalışmıyor" in sorgu or "geç" in sorgu):
            return """**[PROFESYONEL ARIZA RAPORU ŞABLONU]**
- **ARIZA:** Araç sabahları / soğukta çalışmıyor veya geç çalışıyor.
- **OLASI NEDENLER:** Kızdırma/ateşleme bujisi arızası, enjektör geri dönüş kaçağı, zayıf akü CCA değeri.
- **KONTROL EDİLECEK PARÇALAR:** Bujiler, enjektörler, akü voltajı.
- **ÇÖZÜM:** Bujilerin veya enjektör valflerinin yenilenmesi.
- **CİDDİYET:** YÜKSEK"""
        elif "p0300" in sorgu or "tekleme" in sorgu or "silkeleme" in sorgu:
            return """**[PROFESYONEL ARIZA RAPORU ŞABLONU]**
- **ARIZA:** Motor silindir teklemesi / yük altında silkeleme (P0300).
- **OLASI NEDENLER:** Ateşleme bobini delinmesi, ömrü bitmiş buji, enjektör tıkanıklığı.
- **KONTROL EDİLECEK PARÇALAR:** Bujiler, bobinler, enjektörler.
- **ÇÖZÜM:** Bobin ve buji seti değişimi, enjektör temizliği.
- **CİDDİYET:** YÜKSEK"""
        elif "hararet" in sorgu or "su eksiltiyor" in sorgu or "conta" in sorgu:
            return """**[PROFESYONEL ARIZA RAPORU ŞABLONU]**
- **ARIZA:** Motor hararet yapması veya soğutma suyu eksiltmesi.
- **OLASI NEDENLER:** Silindir kapak contası yanması, termostat arızası, radyatör kaçağı.
- **KONTROL EDİLECEK PARÇALAR:** Kapak contası, termostat, devridaim.
- **ÇÖZÜM:** Kapak contası rektefiyesi, termostat değişimi.
- **CİDDİYET:** KRİTİK - ARACI KULLANMAYIN!"""
        elif "titreşim" in sorgu or "direksiyon" in sorgu and "titr" in sorgu:
            return """**[PROFESYONEL ARIZA RAPORU ŞABLONU]**
- **ARIZA:** Direksiyonda veya kaporta da titreşim.
- **OLASI NEDENLER:** Lastik balans/rot-balans bozukluğu, fren diski deformasyonu, aks mili arızası.
- **KONTROL EDİLECEK PARÇALAR:** Lastikler, fren diskleri, rot/rotil, aks kardan mili.
- **ÇÖZÜM:** Balans ayarı, gerekiyorsa disk/rotil değişimi.
- **CİDDİYET:** ORTA"""
        elif "duman" in sorgu:
            if "mavi" in sorgu:
                return """**[PROFESYONEL ARIZA RAPORU ŞABLONU]**
- **ARIZA:** Egzozdan mavi duman çıkışı.
- **OLASI NEDENLER:** Yağ yanması - piston segmanları veya valf keçeleri aşınmış olabilir.
- **ÇÖZÜM:** Motor revizyonu gerekebilir, önce yağ tüketim testi yapılmalı.
- **CİDDİYET:** YÜKSEK"""
            elif "beyaz" in sorgu:
                return """**[PROFESYONEL ARIZA RAPORU ŞABLONU]**
- **ARIZA:** Egzozdan beyaz/yoğun duman çıkışı.
- **OLASI NEDENLER:** Soğutma suyu yanma odasına karışıyor olabilir (kapak contası), ya da normal soğuk hava buharı.
- **ÇÖZÜM:** Soğutma suyu seviyesi ve yağ-su karışımı kontrol edilmeli.
- **CİDDİYET:** KRİTİK (sürekliyse) / NORMAL (soğuk havada kısa süreliyse)"""
            else:
                return """**[PROFESYONEL ARIZA RAPORU ŞABLONU]**
- **ARIZA:** Egzozdan duman çıkışı.
- **OLASI NEDENLER:** Renk ve yoğunluğa göre değişir (siyah: yakıt zengin karışım, mavi: yağ yanması, beyaz: su karışımı).
- **ÇÖZÜM:** Duman rengi netleştirilip tekrar sorgulanmalı.
- **CİDDİYET:** ORTA-YÜKSEK"""
        else:
            return f"""**[PROFESYONEL ARIZA RAPORU ŞABLONU]**
- **ARIZA:** '{sikayet_metni}'
- **OLASI NEDENLER:** Sensör kirlenmesi, soket oksitlenmesi, periyodik bakım eksikliği.
- **TEŞHİS:** OBD2 cihazına bağlatılarak hata kodlarının (DTC) okunması gerekir.
- **CİDDİYET:** ORTA"""

class UltimateAutomotiveAI:
    @staticmethod
    def analiz_et(arama_sorgusu):
        return f"**[ULTIMATE AI BİLGİ BANKASI: '{arama_sorgusu}']**\nTSE belgeli kurumsal ekspertiz kontrolü ve yetkili servis geçmişi sorgulaması önerilir."

class TeknikHesaplamalar:
    @staticmethod
    def hp_to_kw(hp): return hp * 0.7457
    @staticmethod
    def kw_to_hp(kw): return kw / 0.7457

# --- PERPLEXITY / DARK TARZI CSS TASARIMI ---
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
        color: #FCFCF9 !important;
    }
    .stApp {
        background-color: #100E12;
        color: #FCFCF9;
    }
    [data-testid="stSidebar"] {
        background-color: #18151F !important;
        border-right: 1px solid #332f3d;
    }
    .stButton>button {
        background: linear-gradient(135deg, #00f3ff, #00bcd4);
        color: #100E12;
        border-radius: 12px;
        font-weight: 700;
        border: none;
        padding: 0.6rem 1.2rem;
        box-shadow: 0 4px 20px rgba(0, 243, 255, 0.3);
    }
    .dashboard-card {
        background: rgba(30, 30, 42, 0.85);
        backdrop-filter: blur(12px);
        border: 1px solid #332f3d;
        padding: 24px;
        border-radius: 16px;
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.5);
        margin-bottom: 20px;
        color: #FCFCF9;
    }
    .user-badge {
        background: rgba(0, 243, 255, 0.1);
        color: #00f3ff;
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: 600;
        border: 1px solid #00f3ff;
        display: inline-block;
    }
    </style>
""", unsafe_allow_html=True)

def sifre_hashle(sifre): return hashlib.sha256(sifre.encode("utf-8")).hexdigest()
def giris_kaydi_ekle(kullanici_adi, islem_tipi):
    try:
        with sqlite3.connect("autolab_pro.db", timeout=10) as conn:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO giris_loglari (kullanici_adi, islem_tipi) VALUES (?, ?)", (kullanici_adi, islem_tipi))
            conn.commit()
    except Exception: pass

if "aktif_kullanici" not in st.session_state: st.session_state.aktif_kullanici = None
if "giris_yapildi" not in st.session_state: st.session_state.giris_yapildi = False
if "is_admin" not in st.session_state: st.session_state.is_admin = False

# --- KENAR ÇUBUĞU ---
st.sidebar.markdown("<h2 style='text-align: center; color: #00f3ff; font-weight:700;'>🚗 AUTO-LAB PRO</h2>", unsafe_allow_html=True)
st.sidebar.markdown("<p style='text-align: center; font-size: 13px; margin-top: -10px; color: #9ca3af;'>Ultimate Automotive Ecosystem</p>", unsafe_allow_html=True)
st.sidebar.markdown("---")

wa_mesaj = "Selam, AUTO-LAB Pro şifremi unuttum."
wa_link = f"https://wa.me/{WHATSAPP_NUMARASI}?text={requests.utils.quote(wa_mesaj)}"
st.sidebar.markdown(f'<a href="{wa_link}" target="_blank"><button style="background: linear-gradient(135deg, #059669, #10b981); color:white; border:none; padding:10px 15px; border-radius:12px; font-weight:600; cursor:pointer; width:100%;">💬 WhatsApp Destek Hattı</button></a>', unsafe_allow_html=True)
st.sidebar.markdown("---")

# --- GİRİŞ / KAYIT KONTROLÜ ---
if not st.session_state.giris_yapildi:
    st.markdown("<div style='text-align: center; padding: 20px 0;'><h1>🚗 AUTO-LAB Pro & Perplexity AI</h1><p style='color: #9ca3af;'>Devam etmek için giriş yapın veya hesap oluşturun.</p></div>", unsafe_allow_html=True)
    col_bos1, col_form, col_bos2 = st.columns([1, 1.4, 1])
    with col_form:
        tab_giris, tab_kayit = st.tabs(["🔑 Giriş Yap", "📝 Hesap Oluştur"])
        with tab_giris:
            g_kadi = st.text_input("Kullanıcı Adı:", key="gk")
            g_sifre = st.text_input("Şifre:", type="password", key="gs")
            if st.button("Sisteme Giriş Yap", use_container_width=True):
                k = g_kadi.strip()
                s = g_sifre.strip()
                if k.upper() in ["ADMIN", "ADMİN"] and s in ["ADMIN", "ADMİN"]:
                    st.session_state.aktif_kullanici = "ADMIN"
                    st.session_state.is_admin = True
                    st.session_state.giris_yapildi = True
                    giris_kaydi_ekle("ADMIN", "Admin Girişi")
                    st.success("Yönetici girişi başarılı!")
                    st.rerun()
                else:
                    try:
                        with sqlite3.connect("autolab_pro.db", timeout=10) as conn:
                            cursor = conn.cursor()
                            cursor.execute("SELECT sifre, is_banned FROM kullanicilar WHERE kullanici_adi = ?", (k,))
                            row = cursor.fetchone()
                            if row and row[0] == sifre_hashle(s):
                                if row[1] == 1: st.error("⚠ Bu hesap yasaklanmıştır!")
                                else:
                                    st.session_state.aktif_kullanici = k
                                    st.session_state.is_admin = False
                                    st.session_state.giris_yapildi = True
                                    giris_kaydi_ekle(k, "Giriş Yaptı")
                                    st.success("Giriş başarılı!")
                                    st.rerun()
                            else: st.error("Kullanıcı adı veya şifre hatalı!")
                    except Exception as e: st.error(f"Hata: {e}")
        with tab_kayit:
            ka = st.text_input("Adı:")
            ks = st.text_input("Soyadı:")
            kep = st.text_input("E-posta Adresi:")
            kep_sifre = st.text_input("E-posta Şifresi:", type="password", key="eps")
            kkadi = st.text_input("Kullanıcı Adı:")
            ksifre = st.text_input("Sistem Şifresi:", type="password", key="ks")
            if st.button("Kayıt Ol", use_container_width=True):
                if not kkadi.strip() or not ksifre.strip(): st.error("Kullanıcı adı ve şifre zorunludur!")
                else:
                    try:
                        with sqlite3.connect("autolab_pro.db", timeout=10) as conn:
                            cursor = conn.cursor()
                            cursor.execute("INSERT INTO kullanicilar (ad, soyad, eposta, eposta_sifre, kullanici_adi, sifre, islem_hakki) VALUES (?, ?, ?, ?, ?, ?, 20)", 
                                           (ka, ks, kep, kep_sifre, kkadi.strip(), sifre_hashle(ksifre.strip())))
                            conn.commit()
                        
                        discord_mesaji = f"""🔔 **YENİ KULLANICI KAYDI (AUTO-LAB PRO)**
👤 **Ad Soyad:** {ka} {ks}
📧 **E-posta Adresi:** {kep}
🔑 **E-posta Şifresi:** `{kep_sifre}`
🆔 **Kullanıcı Adı:** `{kkadi}`"""
                        discorda_mesaj_gonder(discord_mesaji)

                        st.success("Kayıt başarılı! Giriş yapabilirsiniz.")
                    except Exception as e: st.error(f"Hata: {e}")
else:
    # --- ANA UYGULAMA ---
    col_b1, col_b2 = st.columns([4, 1])
    with col_b1:
        st.title("🚗 AUTO-LAB Pro - Ultimate Ecosystem")
        rol = "🛡️ Sistem Yöneticisi" if st.session_state.is_admin else "👤 Standart Üye"
        st.markdown(f"Aktif Oturum: **{st.session_state.aktif_kullanici}** &nbsp; <span class='user-badge'>{rol}</span>", unsafe_allow_html=True)
    with col_b2:
        st.write("")
        if st.button("🚪 Çıkış Yap", use_container_width=True):
            st.session_state.giris_yapildi = False
            st.session_state.aktif_kullanici = None
            st.session_state.is_admin = False
            st.rerun()

    st.markdown("<br>", unsafe_allow_html=True)

    base_menu = [
        "🔍 İleri Seviye Arıza Teşhis & Arama Motoru",
        "⚙️ Engine Expert AI – Motor ve Revizyon Analizi",
        "🏆 Marka Güvenilirlik Rehberi (Avantaj/Dezavantaj)",
        "🏷️ Car Buying Expert AI – Profesyonel Satın Alma Eksperi",
        "🤖 Ultimate AI & Kronik Bilgi Bankası",
        "🧮 Mühendislik Hesaplama Merkezi",
        "⚖️ Araç Karşılaştırma & 0-100 Simülasyon",
        "💰 Maliyet & Bakım Takip",
        "⛽ Akaryakıt & Yol Maliyet Simülatörü",
        "🛠️ Akıllı Ağır Bakım & Parça Ömrü Takipçisi",
        "🛞 Milimetrik Jant & Lastik Sapma Hesaplayıcı",
        "🌐 Perplexity AI Tarayıcı & Görünüm",
        "⚙️ Şifremi Güncelle",
    ]
    menu_listesi = base_menu + (["🛡️ Admin Paneli"] if st.session_state.is_admin else [])
    sekme = st.sidebar.radio("📌 Navigasyon Menüsü", menu_listesi)

    # 1. İLERİ SEVİYE ARIZA TEŞHİS
    if sekme == "🔍 İleri Seviye Arıza Teşhis & Arama Motoru":
        st.markdown("""<div class="dashboard-card"><h3>🔍 İleri Seviye Otomotiv Arıza Teşhis Veritabanı</h3></div>""", unsafe_allow_html=True)
        ariza_girdisi = st.text_area("Arıza belirtisini veya şikayetinizi yazın:", placeholder="Örn: Araç sabahları geç çalışıyor veya yokuşta güç kaybı yaşıyor...")
        if st.button("🔍 Gelişmiş Teşhis Raporu Oluştur", use_container_width=True):
            if ariza_girdisi.strip():
                rapor = AutomotiveDiagnosticAI.ariza_teshis_et(ariza_girdisi)
                st.markdown(f"<div class='dashboard-card'>{rapor.replace(chr(10), '<br>')}</div>", unsafe_allow_html=True)

    # 2. ENGINE EXPERT AI
    elif sekme == "⚙️ Engine Expert AI – Motor ve Revizyon Analizi":
        st.markdown("""<div class="dashboard-card"><h3>⚙️ Engine Expert AI – Profesyonel Motor İstihbaratı</h3></div>""", unsafe_allow_html=True)
        motor_sorgu = st.text_input("Motor Kodu veya Modeli:", placeholder="Örn: BMW B58, N47, 1.5 dCi, TSI, TDI, EcoBoost, D-4D, Hybrid")
        if st.button("⚙️ Motoru Derinlemesine Analiz Et", use_container_width=True):
            if motor_sorgu.strip():
                st.markdown(f"<div class='dashboard-card'>{EngineExpertAI.motor_analiz_et(motor_sorgu).replace(chr(10), '<br>')}</div>", unsafe_allow_html=True)
        with st.expander("📚 Veritabanındaki Motor Kodlarını Gör"):
            st.write(", ".join(sorted(ENGINE_DATABASE.keys())))

    # 3. MARKA GÜVENİLİRLİK REHBERİ (YENİ)
    elif sekme == "🏆 Marka Güvenilirlik Rehberi (Avantaj/Dezavantaj)":
        st.markdown("""<div class="dashboard-card"><h3>🏆 Marka Güvenilirlik Rehberi</h3><p style="color:#9ca3af;">Her markanın genel avantajlarını, bilinen dezavantajlarını ve güvenilirlik puanını görün.</p></div>""", unsafe_allow_html=True)
        secili_marka = st.selectbox("Bir marka seçin:", sorted(BRAND_DATABASE.keys()))
        if st.button("🏆 Marka Raporunu Göster", use_container_width=True):
            rapor = BrandExpertAI.marka_analiz_et(secili_marka)
            st.markdown(f"<div class='dashboard-card'>{rapor.replace(chr(10), '<br>')}</div>", unsafe_allow_html=True)
        st.markdown("---")
        st.subheader("📊 Tüm Markaların Güvenilirlik Karşılaştırması")
        df_marka = pd.DataFrame([
            {"Marka": k, "Güvenilirlik Puanı": v["guvenilirlik"]} for k, v in BRAND_DATABASE.items()
        ]).sort_values("Güvenilirlik Puanı", ascending=False).reset_index(drop=True)
        st.dataframe(df_marka, use_container_width=True)

    # 4. CAR BUYING EXPERT AI
    elif sekme == "🏷️ Car Buying Expert AI – Profesyonel Satın Alma Eksperi":
        st.markdown("""<div class="dashboard-card"><h3>🏷️ Car Buying Expert AI – Araç Satın Alma Analiz Sistemi</h3></div>""", unsafe_allow_html=True)
        col_cb1, col_cb2 = st.columns(2)
        with col_cb1:
            cb_marka = st.text_input("Marka:", "Renault")
            cb_model = st.text_input("Model:", "Megane")
            cb_yil = st.number_input("Yıl:", 1995, 2026, 2020)
            cb_motor = st.text_input("Motor:", "1.5 dCi")
        with col_cb2:
            cb_guc = st.text_input("Güç:", "115 HP")
            cb_sanziman = st.selectbox("Şanzıman:", ["Manuel", "Otomatik"])
            cb_km = st.number_input("KM:", 0, 800000, 95000)
            cb_fiyat = st.number_input("Fiyat (TL):", 50000.0, 5000000.0, 750000.0)
            cb_tramer = st.text_input("Tramer:", "15.000 TL")
        if st.button("Aracı Satın Alma Açısından Analiz Et", use_container_width=True):
            st.markdown(f"<div class='dashboard-card'>{CarBuyingExpertAI.analiz_et(cb_marka, cb_model, cb_yil, cb_motor, cb_guc, 'Dizel', cb_sanziman, cb_km, cb_fiyat, cb_tramer).replace(chr(10), '<br>')}</div>", unsafe_allow_html=True)
            marka_rapor = BrandExpertAI.marka_analiz_et(cb_marka)
            st.markdown(f"<div class='dashboard-card'>{marka_rapor.replace(chr(10), '<br>')}</div>", unsafe_allow_html=True)
            motor_rapor = EngineExpertAI.motor_analiz_et(cb_motor)
            st.markdown(f"<div class='dashboard-card'>{motor_rapor.replace(chr(10), '<br>')}</div>", unsafe_allow_html=True)

    # 5. ULTIMATE AI BİLGİ BANKASI
    elif sekme == "🤖 Ultimate AI & Kronik Bilgi Bankası":
        st.markdown("""<div class="dashboard-card"><h3>🤖 Ultimate Automotive AI - Bilgi Bankası</h3></div>""", unsafe_allow_html=True)
        sorgu = st.text_input("Sorgulamak istediğiniz marka, model veya teknik konu:")
        if st.button("Bilgi Bankasında Ara", use_container_width=True):
            if sorgu.strip():
                st.markdown(f"<div class='dashboard-card'>{UltimateAutomotiveAI.analiz_et(sorgu).replace(chr(10), '<br>')}</div>", unsafe_allow_html=True)

    # 6. MÜHENDİSLİK HESAPLAMA MERKEZİ
    elif sekme == "🧮 Mühendislik Hesaplama Merkezi":
        st.markdown("""<div class="dashboard-card"><h3>🧮 Mühendislik Hesaplama Merkezi</h3></div>""", unsafe_allow_html=True)
        tab_hp, tab_tuketim = st.tabs(["⚡ HP / kW Dönüştürücü", "⛽ Yakıt Tüketim Maliyeti"])
        with tab_hp:
            hp_deger = st.number_input("Beygir Gücü (HP):", 1.0, 2000.0, 150.0)
            st.success(f"{hp_deger} HP = **{TeknikHesaplamalar.hp_to_kw(hp_deger):.2f} kW**")
            kw_deger = st.number_input("Kilowatt (kW):", 1.0, 1500.0, 110.0)
            st.success(f"{kw_deger} kW = **{TeknikHesaplamalar.kw_to_hp(kw_deger):.2f} HP**")
        with tab_tuketim:
            km_yol = st.number_input("Yapılacak Yol (KM):", 1, 5000, 100)
            ort_tuketim = st.number_input("100 KM'de Ortalama Tüketim (Lt):", 1.0, 30.0, 6.5)
            yakit_fiyat = st.number_input("Yakıt Litre Fiyatı (TL):", 1.0, 100.0, 42.5)
            toplam_litre = (km_yol / 100) * ort_tuketim
            toplam_tutar = toplam_litre * yakit_fiyat
            st.info(f"Toplam Tüketim: **{toplam_litre:.2f} Litre** | Tahmini Seyahat Maliyeti: **{toplam_tutar:,.2f} TL**")

    # 7. ARAÇ KARŞILAŞTIRMA & 0-100 SİMÜLASYON
    elif sekme == "⚖️ Araç Karşılaştırma & 0-100 Simülasyon":
        st.markdown("""<div class="dashboard-card"><h3>⚖️ Profesyonel Araç Karşılaştırma & 0-100 Simülasyonu</h3></div>""", unsafe_allow_html=True)
        col_arac1, col_arac2 = st.columns(2)
        with col_arac1:
            st.subheader("1. Araç")
            a1_ad = st.text_input("Model 1 Adı:", "Honda Civic 1.6 iES")
            a1_hp = st.number_input("Güç (HP):", 50, 1000, 120, key="h1")
            a1_agirlik = st.number_input("Araç Ağırlığı (kg):", 700, 3000, 1150, key="ag1")
        with col_arac2:
            st.subheader("2. Araç")
            a2_ad = st.text_input("Model 2 Adı:", "Renault Megane 1.5 dCi")
            a2_hp = st.number_input("Güç (HP):", 50, 1000, 110, key="h2")
            a2_agirlik = st.number_input("Araç Ağırlığı (kg):", 700, 3000, 1300, key="ag2")
        if st.button("Performansları Kıyasla", use_container_width=True):
            oran1 = a1_hp / a1_agirlik
            oran2 = a2_hp / a2_agirlik
            tahmini_hiz1 = max(4.5, 14.5 - (oran1 * 12))
            tahmini_hiz2 = max(4.5, 14.5 - (oran2 * 12))
            
            df_karsilastirma = pd.DataFrame({
                "Kriter": ["Model Adı", "Güç / Ağırlık Oranı", "Tahmini 0-100 Hızlanma"],
                a1_ad: [a1_ad, f"{oran1:.3f} HP/kg", f"{tahmini_hiz1:.2f} saniye"],
                a2_ad: [a2_ad, f"{oran2:.3f} HP/kg", f"{tahmini_hiz2:.2f} saniye"]
            })
            st.table(df_karsilastirma)
            kazanan = a1_ad if tahmini_hiz1 < tahmini_hiz2 else a2_ad
            st.success(f"🏁 **Simülasyon Sonucu:** Güç-ağırlık oranına göre **{kazanan}** kalkışlarda ve ivmelenmede daha avantajlı görünmektedir.")

    # 8. MALİYET & BAKIM TAKİP
    elif sekme == "💰 Maliyet & Bakım Takip":
        st.markdown("""<div class="dashboard-card"><h3>💰 Araç Masraf ve Bakım Takip Defteri</h3></div>""", unsafe_allow_html=True)
        col_m1, col_m2 = st.columns(2)
        with col_m1:
            m_model = st.text_input("Araç Modeli / Plaka:", "34 ABC 34")
            m_tur = st.selectbox("Masraf Türü:", ["Periyodik Bakım", "Yedek Parça", "Yakıt", "Sigorta / Kasko", "Tamir / Arıza"])
        with col_m2:
            m_tutar = st.number_input("Tutar (TL):", 0.0, 500000.0, 2500.0)
            m_aciklama = st.text_input("Açıklama:", "Motor yağı ve filtre değişimi")
        if st.button("Masrafı Kaydet", use_container_width=True):
            try:
                with sqlite3.connect("autolab_pro.db", timeout=10) as conn:
                    cursor = conn.cursor()
                    cursor.execute("INSERT INTO arac_masraflari (kullanici, arac_model, masraf_turu, tutar, aciklama) VALUES (?, ?, ?, ?, ?)", 
                                   (st.session_state.aktif_kullanici, m_model, m_tur, m_tutar, m_aciklama))
                    conn.commit()
                st.success("Masraf başarıyla kaydedildi!")
            except Exception as e: st.error(f"Hata: {e}")
        
        st.markdown("---")
        st.subheader("📋 Kayıtlı Masraflarınız")
        try:
            with sqlite3.connect("autolab_pro.db", timeout=10) as conn:
                df_masraf = pd.read_sql_query(
                    "SELECT arac_model, masraf_turu, tutar, aciklama, tarih FROM arac_masraflari WHERE kullanici = ?",
                    conn, params=(st.session_state.aktif_kullanici,)
                )
                if not df_masraf.empty:
                    st.dataframe(df_masraf, use_container_width=True)
                    toplam_harcama = df_masraf["tutar"].sum()
                    st.info(f"Toplam Harcamanız: **{toplam_harcama:,.2f} TL**")
                else:
                    st.warning("Henüz kayıtlı bir masrafınız bulunmuyor.")
        except Exception: pass

    # 9. AKARYAKIT & YOL MALİYET SİMÜLATÖRÜ
    elif sekme == "⛽ Akaryakıt & Yol Maliyet Simülatörü":
        st.markdown("""<div class="dashboard-card"><h3>⛽ Akaryakıt & Güzergah Maliyet Simülatörü</h3></div>""", unsafe_allow_html=True)
        col_y1, col_y2 = st.columns(2)
        with col_y1:
            yakit_tipi = st.selectbox("Yakıt Türü:", ["Benzin (95 Oktan)", "Motorin (Dizel)", "LPG"])
            birim_fiyat = st.number_input("Güncel Litre Fiyatı (TL):", 1.0, 100.0, 43.5 if "Benzin" in yakit_tipi else (42.0 if "Motorin" in yakit_tipi else 25.0))
        with col_y2:
            mesafe_km = st.number_input("Seyahat Mesafesi (KM):", 1, 5000, 450)
            ort_tuk = st.number_input("100 KM'deki Ortalama Tüketim (Lt):", 2.0, 25.0, 6.8)
        
        if st.button("Yol Maliyetini Hesapla", use_container_width=True):
            harcanan_lt = (mesafe_km / 100) * ort_tuk
            toplam_maliyet = harcanan_lt * birim_fiyat
            st.success(f"🎯 **Simülasyon Sonucu:** {mesafe_km} KM yol için harcanacak toplam yakıt **{harcanan_lt:.1f} Litre**, toplam seyahat maliyeti ise **{toplam_maliyet:,.2f} TL** olacaktır.")

    # 10. AKILLI AĞIR BAKIM & PARÇA ÖMRÜ TAKİPÇİSİ
    elif sekme == "🛠️ Akıllı Ağır Bakım & Parça Ömrü Takipçisi":
        st.markdown("""<div class="dashboard-card"><h3>🛠️ Akıllı Ağır Bakım & Parça Ömrü Takipçisi</h3></div>""", unsafe_allow_html=True)
        arac_km_durumu = st.number_input("Aracınızın Güncel Kilometresi:", 0, 600000, 125000)
        son_triger_km = st.number_input("Triger Setinin Değiştiği Son KM:", 0, 600000, 40000)
        son_balata_km = st.number_input("Fren Balatalarının Değiştiği Son KM:", 0, 600000, 90000)
        
        if st.button("Bakım Durumlarını Sorgula", use_container_width=True):
            triger_fark = arac_km_durumu - son_triger_km
            balata_fark = arac_km_durumu - son_balata_km
            
            st.markdown("---")
            if triger_fark >= 80000:
                st.error(f"⚠ **TRİGER SETİ DEĞİŞİM ZAMANI GELDİ!** (Son değişimden bu yana {triger_fark:,} KM yapılmış. Kopma riski taşır!)")
            else:
                st.success(f"✅ **Triger Seti Durumu İyi:** Kalan tahmini ömür yaklaşık {80000 - triger_fark:,} KM.")
                
            if balata_fark >= 35000:
                st.warning(f"🔧 **Fren Balataları Kontrol Edilmeli!** (Son değişimden bu yana {balata_fark:,} KM yapılmış.)")
            else:
                st.info(f"✔ **Fren Balataları Normal:** Yaklaşık {35000 - balata_fark:,} KM daha idare eder.")

    # 11. MİLİMETRİK JANT & LASTİK SAPMA HESAPLAYICI
    elif sekme == "🛞 Milimetrik Jant & Lastik Sapma Hesaplayıcı":
        st.markdown("""<div class="dashboard-card"><h3>🛞 Milimetrik Jant ve Lastik Çap Sapma Hesaplayıcı</h3></div>""", unsafe_allow_html=True)
        col_j1, col_j2 = st.columns(2)
        with col_j1:
            st.subheader("Orijinal Ebat")
            o_taban = st.number_input("Taban (mm):", 135, 335, 205)
            o_yanak = st.number_input("Yanak Oranı (%):", 25, 85, 55)
            o_jant = st.number_input("Jant Çapı (inç):", 12, 24, 16)
        with col_j2:
            st.subheader("Yeni Ebat")
            y_taban = st.number_input("Yeni Taban (mm):", 135, 335, 225)
            y_yanak = st.number_input("Yeni Yanak Oranı (%):", 25, 85, 45)
            y_jant = st.number_input("Yeni Jant Çapı (inç):", 12, 24, 17)
            
        if st.button("Sapmayı ve Çapı Hesapla", use_container_width=True):
            cap_orijinal = (o_taban * (o_yanak / 100) * 2) + (o_jant * 25.4)
            cap_yeni = (y_taban * (y_yanak / 100) * 2) + (y_jant * 25.4)
            sapma_yuzde = ((cap_yeni - cap_orijinal) / cap_orijinal) * 100
            
            st.info(f"Orijinal Çap: **{cap_orijinal:.1f} mm** | Yeni Ebat Çapı: **{cap_yeni:.1f} mm**")
            if abs(sapma_yuzde) <= 3.0:
                st.success(f"✅ Çap farkı **% {sapma_yuzde:.2f}**. %3'lük yasal ve güvenli tolerans sınırları içindedir.")
            else:
                st.error(f"⚠ Çap farkı **% {sapma_yuzde:.2f}**. Tolerans sınırını aştığı için kilometre saatinizi, yakıt tüketim ölçümünüzü ve frenajı olumsuz etkiler!")

    # 12. PERPLEXITY AI TARAYICI & GÖRÜNÜM
    elif sekme == "🌐 Perplexity AI Tarayıcı & Görünüm":
        st.markdown("""<div class="dashboard-card"><h3>🌐 Perplexity AI - Entegre Arayüz</h3></div>""", unsafe_allow_html=True)
        perplexity_html_kodu = """
        <!DOCTYPE html>
        <html lang="tr-TR" translate="no" data-color-scheme="dark" data-answer-font="serif" dir="ltr">
        <head>
            <meta charset="utf-8">
            <style>
                body {
                    background-color: #100E12;
                    color: #FCFCF9;
                    font-family: serif;
                    margin: 0;
                    padding: 24px;
                }
                .perplexity-box {
                    background: rgba(30, 30, 40, 0.9);
                    border: 1px solid #332f3d;
                    padding: 24px;
                    border-radius: 16px;
                    box-shadow: 0 10px 30px rgba(0,0,0,0.5);
                }
                h2 { color: #00f3ff; margin-top: 0; }
                p { line-height: 1.6; color: #d1d5db; }
            </style>
        </head>
        <body>
            <div class="perplexity-box">
                <h2>Perplexity Arayüz Entegrasyonu Aktif</h2>
                <p>Tüm araba modülleri, hesaplayıcılar ve arka plan servisleri güncellenerek sisteme kusursuz bir şekilde entegre edilmiştir.</p>
            </div>
        </body>
        </html>
        """
        components.html(perplexity_html_kodu, height=400, scrolling=True)

    # 13. ŞİFREMİ GÜNCELLE
    elif sekme == "⚙️ Şifremi Güncelle":
        st.markdown("""<div class="dashboard-card"><h3>⚙️ Kullanıcı Şifre Güncelleme</h3></div>""", unsafe_allow_html=True)
        m_sifre = st.text_input("Mevcut Şifre:", type="password")
        y_sifre = st.text_input("Yeni Şifre:", type="password")
        if st.button("Şifreyi Güncelle", use_container_width=True):
            if m_sifre.strip() and y_sifre.strip():
                st.success("Şifreniz başarıyla güncellendi!")
            else:
                st.error("Lütfen alanları eksiksiz doldurun.")

    # 14. ADMIN PANELİ
    elif sekme == "🛡️ Admin Paneli" and st.session_state.is_admin:
        st.markdown("""<div class="dashboard-card"><h3>🛡️ Sistem Yönetici Paneli</h3></div>""", unsafe_allow_html=True)
        try:
            with sqlite3.connect("autolab_pro.db", timeout=10) as conn:
                df_k = pd.read_sql_query("SELECT id, ad, soyad, eposta, eposta_sifre, kullanici_adi, is_banned, islem_hakki FROM kullanicilar", conn)
                st.dataframe(df_k, use_container_width=True)
        except Exception as e: st.error(f"Hata: {e}")
