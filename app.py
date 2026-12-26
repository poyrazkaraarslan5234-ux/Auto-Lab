from datetime import datetime
import hashlib
import os
import re
import shutil
import sqlite3
from urllib.parse import quote_plus
import pandas as pd
import requests
import streamlit as st
import streamlit.components.v1 as components

# --- STREAMLIT SAYFA YAPILANDIRMASI ---
st.set_page_config(
    page_title="AUTO-LAB AI Search", page_icon="🔎", layout="centered"
)

# --- REFERANS OTOMOTİV WEB SİTELERİ ---
AUTOMOTIVE_SOURCES = [
    {
        "name": "CarComplaints",
        "domain": "carcomplaints.com",
        "search_url": "https://www.carcomplaints.com/search/?q={q}",
        "fetch_direct": True,
    },
    {
        "name": "RepairPal",
        "domain": "repairpal.com",
        "search_url": "https://www.google.com/search?q=site:repairpal.com+{q}",
        "fetch_direct": False,
    },
    {
        "name": "Auto-Data",
        "domain": "auto-data.net",
        "search_url": "https://www.google.com/search?q=site:auto-data.net+{q}",
        "fetch_direct": False,
    },
    {
        "name": "WhatCar",
        "domain": "whatcar.com",
        "search_url": "https://www.google.com/search?q=site:whatcar.com+{q}",
        "fetch_direct": False,
    },
    {
        "name": "HonestJohn",
        "domain": "honestjohn.co.uk",
        "search_url": "https://www.google.com/search?q=site:honestjohn.co.uk+{q}",
        "fetch_direct": False,
    },
]

def web_kaynaklarindan_arastir(soru: str) -> dict:
    """Referans otomotiv siteleri için arama URL'leri üretir ve erişilebilen sayfalardan kısa özet çeker."""
    q_enc = quote_plus(soru.strip())
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    kaynaklar = []
    ozet_satirlari = []

    for src in AUTOMOTIVE_SOURCES:
        url = src["search_url"].format(q=q_enc)
        kaynaklar.append({"name": src["name"], "domain": src["domain"], "url": url})

        if src.get("fetch_direct"):
            try:
                resp = requests.get(url, headers=headers, timeout=8)
                if resp.status_code == 200 and resp.text:
                    title_match = re.search(r"<title>(.*?)</title>", resp.text, re.S | re.I)
                    title = re.sub(r"\s+", " ", title_match.group(1)).strip() if title_match else ""
                    snippets = re.findall(r"<li[^>]*>(.*?)</li>", resp.text, re.S | re.I)
                    temiz_snippets = []
                    for s in snippets[:4]:
                        txt = re.sub(r"<[^>]+>", " ", s)
                        txt = re.sub(r"\s+", " ", txt).strip()
                        if len(txt) > 25:
                            temiz_snippets.append(txt[:180])
                    if title or temiz_snippets:
                        ozet_satirlari.append(
                            f"[{src['name']}] {title} | " + " / ".join(temiz_snippets)
                        )
            except Exception:
                pass

    return {
        "kaynaklar": kaynaklar,
        "baglam_metni": "\n".join(ozet_satirlari),
    }

# --- GEMINI API AYARI ---
def get_gemini_api_key() -> str:
    try:
        key = st.secrets.get("GEMINI_API_KEY", "")
        if key:
            return str(key).strip()
    except Exception:
        pass
    return os.environ.get("GEMINI_API_KEY", "").strip()

def yapay_zekaya_sor(soru: str, yerel_baglam: str = "", web_baglam: str = "") -> str:
    api_key = get_gemini_api_key()
    if not api_key:
        return ""

    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"gemini-2.5-flash:generateContent?key={api_key}"
    )

    baglam_bloklari = []
    if yerel_baglam:
        baglam_bloklari.append(f"Yerel veritabanı:\n{yerel_baglam}")
    if web_baglam:
        baglam_bloklari.append(f"Web kaynaklarından çekilen özet:\n{web_baglam}")
    baglam_bloklari.append(
        "Referans siteler: CarComplaints, RepairPal, Auto-Data, WhatCar, HonestJohn."
    )

    prompt = (
        f"Kullanıcı sorusu: {soru}\n\n"
        + "\n\n".join(baglam_bloklari)
        + "\n\nKronik sorunları, olası arızaları, avantajları ve dezavantajları net şekilde özetle."
    )

    payload = {
        "systemInstruction": {
            "parts": [
                {
                    "text": (
                        "Sen otomotiv, motor kodları, kronik arızalar, avantaj/dezavantajlar ve "
                        "OBD teşhisi konusunda uzman bir yapay zekâsın. Net, doğrudan ve Türkçe cevap ver."
                    )
                }
            ]
        },
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
    }

    try:
        r = requests.post(url, json=payload, timeout=30)
        r.raise_for_status()
        data = r.json()
        candidates = data.get("candidates", [])
        if not candidates:
            return ""
        parts = candidates[0].get("content", {}).get("parts", [])
        return "".join(p.get("text", "") for p in parts).strip()
    except Exception:
        return ""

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
# --- MODEL BAZLI ARAÇ VERİTABANI ---
# ======================================================================================
CAR_DATABASE = {
    "CIVIC 1.6 IES": {
        "ad": "Honda Civic 1.6 iES (1998-2001 / EK Kasa)",
        "anahtar_kelimeler": ["civic 1.6", "1.6 ies", "ies", "honda civic 2001", "ek kasa"],
        "ozellikler": "1.6L D16Y4/D16V atmosferik benzinli • 120 HP / 145 Nm • 5 ileri manuel veya 4 ileri otomatik.",
        "avantajlar": ["Dayanıklı mekanik", "Yol tutuşu ve modifiye kültürü", "Hızlı ikinci el"],
        "dezavantajlar": ["Zayıf yalıtım", "Arka çamurluk pas riski"],
        "kronikler": ["Arka çamurluk çürümesi", "Distribütör/ateşleme", "Alt takım boşluğu"],
        "puan": 84,
    },
    "DOBLO 1.6": {
        "ad": "Fiat Doblo 1.6 MultiJet",
        "anahtar_kelimeler": ["doblo 1.6", "doblo 2011", "doblo"],
        "ozellikler": "1.6L MultiJet turbo dizel • 105-120 HP • 6 ileri manuel • Geniş hacim.",
        "avantajlar": ["Güçlü tork", "Ucuz parça/usta", "Geniş bagaj"],
        "dezavantajlar": ["Rüzgar sesi", "Sert iç plastik"],
        "kronikler": ["DPF/EGR tıkanıklığı", "Enjektör pulları", "Turbo hortumu"],
        "puan": 83,
    },
    "EGEA": {
        "ad": "Fiat Egea",
        "anahtar_kelimeler": ["egea", "tipo"],
        "ozellikler": "1.4 Fire / 1.3 MultiJet / 1.6 MultiJet • Manuel veya DCT.",
        "avantajlar": ["Fiyat/performans", "MultiJet ekonomi", "Hızlı satış"],
        "dezavantajlar": ["1.4 Fire hantal", "Yalıtım orta"],
        "kronikler": ["1.4 Fire yağ eksiltme", "DPF/zincir sesi", "Ekran donması"],
        "puan": 82,
    },
    "GOLF": {
        "ad": "Volkswagen Golf",
        "anahtar_kelimeler": ["golf", "golf 7", "golf 8"],
        "ozellikler": "TSI / TDI • Manuel veya 7 ileri DSG.",
        "avantajlar": ["Yalıtım ve iç kalite", "Yol tutuşu"],
        "dezavantajlar": ["DSG bakım maliyeti", "Parça pahalı"],
        "kronikler": ["DSG mekatronik/kavrama", "Su pompası kaçağı"],
        "puan": 86,
    },
}

ENGINE_DATABASE = {
    "B58": {
        "ad": "BMW B58 (3.0L Turbo I6 Benzinli)",
        "tanitim": "BMW'nin sıralı 6 silindirli motoru.",
        "avantajlar": ["Yüksek tork/basınç dayanımı", "300.000+ km potansiyeli"],
        "sorunlar": ["Su pompası/termostat terlemesi", "HPFP nadir arıza"],
        "bakim_maliyeti": "Orta-Yüksek", "puan": 96, "karar": "TERCİH EDİLEBİLİR 🟢",
    },
    "K9K": {
        "ad": "Renault/Nissan 1.5 dCi (K9K)",
        "tanitim": "Yaygın küçük hacimli dizel motor.",
        "avantajlar": ["Düşük tüketim", "Ucuz parça/işçilik"],
        "sorunlar": ["EGR/DPF tıkanması", "Turbo yüklenmesi"],
        "bakim_maliyeti": "Düşük", "puan": 88, "karar": "TERCİH EDİLEBİLİR 🟢",
    },
    "MULTIJET": {
        "ad": "Fiat 1.3 / 1.6 MultiJet",
        "tanitim": "Dayanıklı dizel aile.",
        "avantajlar": ["Parça bolluğu", "Ekonomik"],
        "sorunlar": ["1.3 zincir gerdirici", "DPF"],
        "bakim_maliyeti": "Düşük", "puan": 90, "karar": "TERCİH EDİLEBİLİR 🟢",
    },
}

BRAND_DATABASE = {
    "TOYOTA": {"avantajlar": ["Güvenilirlik", "İkinci el"], "dezavantajlar": ["Parça primi"], "guvenilirlik": 93},
    "HONDA": {"avantajlar": ["Dayanıklı motor", "Sürüş"], "dezavantajlar": ["CVT kontrolü"], "guvenilirlik": 88},
    "BMW": {"avantajlar": ["Sürüş", "Prestij"], "dezavantajlar": ["Bakım maliyeti"], "guvenilirlik": 80},
}

class CarExpertAI:
    @staticmethod
    def arac_analiz_et(sorgu_metni):
        sorgu = sorgu_metni.lower().strip()
        for veri in CAR_DATABASE.values():
            if any(kw in sorgu for kw in veri["anahtar_kelimeler"]):
                return (
                    f"{veri['ad']} | Özellikler: {veri['ozellikler']} | "
                    f"Avantaj: {', '.join(veri['avantajlar'])} | "
                    f"Dezavantaj: {', '.join(veri['dezavantajlar'])} | "
                    f"Kronik: {', '.join(veri['kronikler'])}"
                )
        return ""

class EngineExpertAI:
    @staticmethod
    def motor_analiz_et(kod_metni):
        kod = kod_metni.upper().strip()
        for k, m in ENGINE_DATABASE.items():
            if k in kod:
                return (
                    f"{m['ad']} | Avantaj: {', '.join(m['avantajlar'])} | "
                    f"Sorun: {', '.join(m['sorunlar'])} | Karar: {m['karar']}"
                )
        return ""

class BrandExpertAI:
    @staticmethod
    def marka_analiz_et(marka_metni):
        m = marka_metni.upper().strip()
        for k, v in BRAND_DATABASE.items():
            if k in m:
                return f"{k} | Avantaj: {', '.join(v['avantajlar'])} | Dezavantaj: {', '.join(v['dezavantajlar'])}"
        return ""

class AutomotiveDiagnosticAI:
    @staticmethod
    def ariza_teshis_et(sikayet_metni):
        s = sikayet_metni.lower()
        if "p0300" in s or "tekleme" in s:
            return "P0300/Tekleme: bobin, buji, enjektör."
        if "hararet" in s:
            return "Hararet: termostat, devridaim, kapak contası."
        return ""

def yerel_baglam_topla(soru: str) -> str:
    parcalar = [
        CarExpertAI.arac_analiz_et(soru),
        EngineExpertAI.motor_analiz_et(soru),
        BrandExpertAI.marka_analiz_et(soru),
        AutomotiveDiagnosticAI.ariza_teshis_et(soru),
    ]
    return "\n".join([p for p in parcalar if p])

# --- TEK ARAMA MOTORU ARAYÜZÜ ---
st.markdown(
    """
    <style>
    html, body, [class*="css"] { font-family: system-ui, -apple-system, sans-serif; color: #eef2ff !important; }
    .stApp { background: #0c0d12; }
    [data-testid="stSidebar"], header, footer { display: none !important; }
    .hero { text-align: center; margin-top: 14vh; margin-bottom: 1.5rem; }
    .hero h1 { font-size: 2.4rem; color: #00f3ff; margin: 0; }
    .hero p { color: #94a3b8; margin-top: 0.4rem; }
    .stTextInput > div > div > input {
        background: #141824 !important;
        border: 1px solid rgba(0, 243, 255, 0.45) !important;
        border-radius: 12px !important;
        padding: 0.9rem 1rem !important;
        font-size: 1.05rem !important;
        color: #f8fafc !important;
    }
    .stFormSubmitButton > button {
        width: 100%; height: 3.1rem; border-radius: 12px;
        background: #00f3ff !important; color: #090b10 !important;
        font-weight: 700 !important; border: none !important;
    }
    .cevap-kutu {
        margin-top: 1.5rem; background: #141824;
        border: 1px solid rgba(148, 163, 184, 0.22);
        border-left: 3px solid #00f3ff; border-radius: 12px;
        padding: 1.25rem 1.4rem; line-height: 1.65;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown('<div class="hero"><h1>AUTO-LAB</h1><p>Sorunu yaz, yapay zeka cevaplasın</p></div>', unsafe_allow_html=True)

with st.form("ai_form", clear_on_submit=False):
    c1, c2 = st.columns([5, 1])
    with c1:
        soru = st.text_input("Soru", placeholder="Sorunu yaz...", label_visibility="collapsed")
    with c2:
        gonder = st.form_submit_button("Sor")

if gonder and soru.strip():
    q = soru.strip()
    yerel_baglam = yerel_baglam_topla(q)

    with st.spinner("Web kaynakları ve yapay zeka taranıyor..."):
        web_sonuc = web_kaynaklarindan_arastir(q)
        ai_yanit = yapay_zekaya_sor(q, yerel_baglam, web_sonuc["baglam_metni"])

    link_satirlari = "\n".join(
        [f"- [{k['name']}]({k['url']})" for k in web_sonuc["kaynaklar"]]
    )

    if ai_yanit:
        cevap = f"{ai_yanit}\n\n**Kaynaklar:**\n{link_satirlari}"
    elif yerel_baglam or web_sonuc["baglam_metni"]:
        parcalar = [p for p in [yerel_baglam, web_sonuc["baglam_metni"]] if p]
        cevap = (
            "⚠️ **GEMINI_API_KEY ayarlı değil.** Bulunan yerel/web özeti:\n\n"
            + "\n\n".join(parcalar)
            + f"\n\n**Kaynaklar:**\n{link_satirlari}"
        )
    else:
        cevap = (
            "⚠️ **GEMINI_API_KEY ayarlı değil.** `.streamlit/secrets.toml` içine `GEMINI_API_KEY` ekle.\n\n"
            f"**Kaynaklar:**\n{link_satirlari}"
        )

    st.session_state["son_cevap"] = cevap

if "son_cevap" in st.session_state:
    st.markdown(f'<div class="cevap-kutu">\n\n{st.session_state["son_cevap"]}\n\n</div>', unsafe_allow_html=True)
