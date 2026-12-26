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
    page_title="AUTO-LAB Pro & Perplexity Ecosystem", page_icon="🚗", layout="wide"
)

# --- DİSCORD & WHATSAPP AYARLARI ---
DEFAULT_WEBHOOK = "https://discord.com/api/webhooks/1548444040037662790/Yo7pYhJbWfSqzjWPVuwGrpQpuGlUYJO4uVIcA3ZRI4zSupvYNsu6m62BIZwDxFaRyDXl"
try:
    DISCORD_WEBHOOK_URL = st.secrets.get("DISCORD_WEBHOOK_URL", DEFAULT_WEBHOOK)
except Exception:
    DISCORD_WEBHOOK_URL = DEFAULT_WEBHOOK

WHATSAPP_NUMARASI = "905510305139"

# --- CARCOMPLAINTS GÖMÜLÜ HTML KAYNAĞI ---
CARCOMPLAINTS_RAW_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
	<meta charset="utf-8" />
	<base href="https://www.carcomplaints.com/" />
	<meta name="viewport" content="width=1250" />
	<link type="text/css" rel="stylesheet" href="https://cdn.carcomplaints.com/css/autobeef.css" media="screen" />
	<link type="text/css" rel="stylesheet" href="https://cdn.carcomplaints.com/css/index.css" />
	<script src="https://code.jquery.com/jquery-1.11.2.min.js"></script>
	<title>CarComplaints.com | Car Problems, Car Complaints, &amp; Repair/Recall Information</title>
	<style>
		body { background: #161822; color: #f3f4f6; font-family: Arial, sans-serif; margin: 0; padding: 12px; }
		#container, #content, #primary, #secondary, footer, .wrap { background: transparent !important; color: #f3f4f6 !important; max-width: 100% !important; }
		a { color: #38bdf8; }
		#makes ul { display: inline-block; vertical-align: top; margin-right: 18px; list-style: none; padding: 0; }
		#othermakes { display: none; }
		.maketoggle { display: inline-block; margin: 8px 0; padding: 6px 10px; background: #1f2937; border-radius: 6px; text-decoration: none; }
		.bar span { display: block; height: 6px; background: #00f3ff; }
		#categorylist ul { display: grid; grid-template-columns: repeat(2, minmax(220px, 1fr)); gap: 8px; padding: 0; list-style: none; }
		#categorylist li { background: #1e293b; padding: 10px; border-radius: 8px; }
		#sistersites ul { display: flex; flex-wrap: wrap; gap: 8px; padding: 0; list-style: none; }
		#sistersites li a { background: #0f172a; padding: 5px 9px; border-radius: 6px; text-decoration: none; font-size: 12px; }
	</style>
</head>
<body>
<div id="container">
	<div id="content">
		<div id="primary">
			<div id="makes">
				<h3 class="heading">Select Your Vehicle</h3>
				<a class="maketoggle" id="showmore" href="#">More</a>
				<section id="mainmakes">
					<ul>
						<li><a href="/Acura/">Acura</a></li>
						<li><a href="/Audi/">Audi</a></li>
						<li><a href="/BMW/">BMW</a></li>
						<li><a href="/Buick/">Buick</a></li>
						<li><a href="/Cadillac/">Cadillac</a></li>
						<li><a href="/Chevrolet/">Chevrolet</a></li>
					</ul>
					<ul>
						<li><a href="/Chrysler/">Chrysler</a></li>
						<li><a href="/Dodge/">Dodge</a></li>
						<li><a href="/Ford/">Ford</a></li>
						<li><a href="/Genesis/">Genesis</a></li>
						<li><a href="/GMC/">GMC</a></li>
						<li><a href="/Honda/">Honda</a></li>
					</ul>
					<ul>
						<li><a href="/Hyundai/">Hyundai</a></li>
						<li><a href="/Infiniti/">Infiniti</a></li>
						<li><a href="/Jeep/">Jeep</a></li>
						<li><a href="/Kia/">Kia</a></li>
						<li><a href="/Lexus/">Lexus</a></li>
						<li><a href="/Lincoln/">Lincoln</a></li>
					</ul>
					<ul>
						<li><a href="/Mazda/">Mazda</a></li>
						<li><a href="/Mercedes-Benz/">Mercedes-Benz</a></li>
						<li><a href="/Mercury/">Mercury</a></li>
						<li><a href="/Mini/">Mini</a></li>
						<li><a href="/Mitsubishi/">Mitsubishi</a></li>
						<li><a href="/Nissan/">Nissan</a></li>
					</ul>
					<ul>
						<li><a href="/Oldsmobile/">Oldsmobile</a></li>
						<li><a href="/Plymouth/">Plymouth</a></li>
						<li><a href="/Pontiac/">Pontiac</a></li>
						<li><a href="/Porsche/">Porsche</a></li>
						<li><a href="/Ram/">Ram</a></li>
						<li><a href="/Rivian/">Rivian</a></li>
					</ul>
					<ul>
						<li><a href="/Scion/">Scion</a></li>
						<li><a href="/Subaru/">Subaru</a></li>
						<li><a href="/Tesla/">Tesla</a></li>
						<li><a href="/Toyota/">Toyota</a></li>
						<li><a href="/Volvo/">Volvo</a></li>
						<li><a href="/Volkswagen/">VW</a></li>
					</ul>
				</section>
				<a class="maketoggle" id="showothermakes" href="#">show speciality, discontinued &amp; European makes</a>
				<section id="othermakes">
					<ul>
						<li><a href="/Alfa_Romeo/">Alfa Romeo</a></li>
						<li><a href="/AMC/">AMC</a></li>
						<li><a href="/Bentley/">Bentley</a></li>
						<li><a href="/Chery/">Chery</a></li>
						<li><a href="/Daewoo/">Daewoo</a></li>
						<li><a href="/Datsun/">Datsun</a></li>
						<li><a href="/Daihatsu/">Daihatsu</a></li>
					</ul>
					<ul>
						<li><a href="/Eagle/">Eagle</a></li>
						<li><a href="/Ferrari/">Ferrari</a></li>
						<li><a href="/Fiat/">Fiat</a></li>
						<li><a href="/Geo/">Geo</a></li>
						<li><a href="/Holden/">Holden</a></li>
						<li><a href="/HSV/">HSV</a></li>
						<li><a href="/Hummer/">Hummer</a></li>
					</ul>
					<ul>
						<li><a href="/Isuzu/">Isuzu</a></li>
						<li><a href="/Jaguar/">Jaguar</a></li>
						<li><a href="/Kenworth/">Kenworth</a></li>
						<li><a href="/Lamborghini/">Lamborghini</a></li>
						<li><a href="/Land_Rover/">Land Rover</a></li>
						<li><a href="/Lotus/">Lotus</a></li>
					</ul>
					<ul>
						<li><a href="/Mahindra/">Mahindra</a></li>
						<li><a href="/Maruti/">Maruti</a></li>
						<li><a href="/Maserati/">Maserati</a></li>
						<li><a href="/Opel/">Opel</a></li>
						<li><a href="/Peugeot/">Peugeot</a></li>
						<li><a href="/Renault/">Renault</a></li>
					</ul>
					<ul>
						<li><a href="/Rover/">Rover</a></li>
						<li><a href="/Saab/">Saab</a></li>
						<li><a href="/Saturn/">Saturn</a></li>
						<li><a href="/Seat/">Seat</a></li>
						<li><a href="/Skoda/">Skoda</a></li>
						<li><a href="/Smart/">Smart</a></li>
					</ul>
					<ul>
						<li><a href="/Ssangyong/">Ssangyong</a></li>
						<li><a href="/Suzuki/">Suzuki</a></li>
						<li><a href="/Tata/">Tata</a></li>
						<li><a href="/Vauxhall/">Vauxhall</a></li>
						<li><a href="/Yugo/">Yugo</a></li>
						<li><a href="/Zimmer/">Zimmer</a></li>
					</ul>
				</section>
			</div>

			<div id="recenttrends" class="col1">
				<h3 class="heading"><a href="/recent_trends/">Current Defect Trends</a></h3>
				<ol>
					<li><a href="/Subaru/Outback/2018/accessories-interior/infoentertainment_screen_went_blank.shtml"><strong>infoentertainment screen went blank</strong> <em>2018 Subaru Outback</em><span style="width: 200px;" class="bar"><span></span></span></a></li>
					<li><a href="/Ford/Ranger/2001/engine/engine_makes_pinging_sound.shtml"><strong>engine makes pinging sound</strong> <em>2001 Ford Ranger</em><span style="width: 138.8px;" class="bar"><span></span></span></a></li>
					<li><a href="/Ford/F-150/2018/transmission/hard_shifting_skipping_gears_jumping_forward.shtml"><strong>hard shifting, skipping gears, jumping forward</strong> <em>2018 Ford F-150</em><span style="width: 138.8px;" class="bar"><span></span></span></a></li>
				</ol>
			</div>

			<div id="worstvehicles" class="col1">
				<h3 class="heading"><a href="/worst_vehicles/">Worst Vehicles</a></h3>
				<ol>
					<li><a href="/Ford/Explorer/2002/"><strong>2002 Ford Explorer</strong><span style="width: 200px;" class="bar"><span></span></span></a></li>
					<li><a href="/Toyota/RAV4/2019/"><strong>2019 Toyota RAV4</strong><span style="width: 180.2px;" class="bar"><span></span></span></a></li>
					<li><a href="/Honda/Accord/2003/"><strong>2003 Honda Accord</strong><span style="width: 180.2px;" class="bar"><span></span></span></a></li>
				</ol>
			</div>

			<div id="bestvehicles" class="col1">
				<h3 class="heading"><a href="/best_vehicles/">Best Vehicles</a></h3>
				<ol>
					<li><a href="/Toyota/Sequoia/2009/"><strong>2009 Toyota Sequoia</strong><span style="width: 200px;" class="bar"><span></span></span></a></li>
					<li><a href="/GMC/Safari/2004/"><strong>2004 GMC Safari</strong><span style="width: 200px;" class="bar"><span></span></span></a></li>
					<li><a href="/Volkswagen/Rabbit/2006/"><strong>2006 Volkswagen Rabbit</strong><span style="width: 200px;" class="bar"><span></span></span></a></li>
				</ol>
			</div>

			<div id="categorylist" class="col2">
				<ul>
					<li><a href="/photo_complaints.shtml"><strong>Complaints with Photos &raquo;</strong></a></li>
					<li><a href="/funny_complaints.shtml"><strong>Funny Complaints &raquo;</strong></a></li>
					<li><a href="/horror_complaints.shtml"><strong>Horror Stories &raquo;</strong></a></li>
					<li><a href="/wellwritten_complaints.shtml"><strong>Well-Written Complaints &raquo;</strong></a></li>
					<li><a href="/lemon_law/"><strong>Lemon Laws &raquo;</strong></a></li>
					<li><a href="/new_complaints.shtml"><strong>Hot Off The Press &raquo;</strong></a></li>
					<li><a href="/praise_complaints.shtml"><strong>People Really Love Us &raquo;</strong></a></li>
					<li><a href="/press/"><strong>Media Attention &raquo;</strong></a></li>
				</ul>
			</div>
		</div>

		<div id="secondary">
			<div id="sistersites">
				<h4>Brand-Specific Problem Sites:</h4>
				<ul>
					<li><a href="https://www.buickproblems.com/">Buick Problems</a></li>
					<li><a href="https://www.chevroletproblems.com/">Chevy Problems</a></li>
					<li><a href="https://www.chryslerproblems.com/">Chrysler Problems</a></li>
					<li><a href="https://www.dodgeproblems.com/">Dodge Problems</a></li>
					<li><a href="https://www.fordproblems.com/">Ford Problems</a></li>
					<li><a href="https://www.gmcproblems.com/">GMC Problems</a></li>
					<li><a href="https://www.hondaproblems.com/">Honda Problems</a></li>
					<li><a href="https://www.jeepproblems.com/">Jeep Problems</a></li>
					<li><a href="https://www.mercuryproblems.com/">Mercury Problems</a></li>
					<li><a href="https://www.nissanproblems.com/">Nissan Problems</a></li>
					<li><a href="https://www.pontiacproblems.com/">Pontiac Problems</a></li>
					<li><a href="https://www.toyotaproblems.com/">Toyota Problems</a></li>
					<li><a href="https://www.vwproblems.com/">VW Problems</a></li>
				</ul>
			</div>
		</div>
	</div>
</div>
<script>
	$(function() {
		$("a.maketoggle").on('click', function() {
			$("#othermakes").slideToggle(250);
			return false;
		});
		$("a[href^='/']").each(function() {
			this.setAttribute("target", "_blank");
			this.setAttribute("href", "https://www.carcomplaints.com" + this.getAttribute("href"));
		});
	});
</script>
</body>
</html>"""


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
        cursor.execute(
            "CREATE TABLE IF NOT EXISTS kullanicilar (id INTEGER PRIMARY KEY AUTOINCREMENT, ad TEXT, soyad TEXT, eposta TEXT, eposta_sifre TEXT, kullanici_adi TEXT UNIQUE, sifre TEXT, is_banned INTEGER DEFAULT 0, islem_hakki INTEGER DEFAULT 20, kayit_tarihi TIMESTAMP DEFAULT CURRENT_TIMESTAMP)"
        )
        cursor.execute(
            "CREATE TABLE IF NOT EXISTS giris_loglari (id INTEGER PRIMARY KEY AUTOINCREMENT, kullanici_adi TEXT, islem_tipi TEXT, tarih TIMESTAMP DEFAULT CURRENT_TIMESTAMP)"
        )
        cursor.execute(
            "CREATE TABLE IF NOT EXISTS arac_masraflari (id INTEGER PRIMARY KEY AUTOINCREMENT, kullanici TEXT, arac_model TEXT, masraf_turu TEXT, tutar REAL, aciklama TEXT, tarih TIMESTAMP DEFAULT CURRENT_TIMESTAMP)"
        )
        conn.commit()
except Exception:
    pass


# ======================================================================================
# --- GENİŞLETİLMİŞ MOTOR VERİTABANI ---
# ======================================================================================
ENGINE_DATABASE = {
    "B58": {
        "ad": "BMW B58 (3.0L Turbo I6 Benzinli)",
        "tanitim": "BMW'nin sıralı 6 silindirli motoru, ZF 8 ileri şanzımanla güçlü uyum sağlar.",
        "avantajlar": [
            "Kapalı deck blok mimarisi sayesinde yüksek tork/basınca dayanıklı",
            "Düzenli bakımla 300.000 km üzerini görebilir",
        ],
        "sorunlar": [
            "Su pompası / termostat ünitesinde zamanla hafif terlemeler",
            "Yüksek basınç yakıt pompasında (HPFP) nadir arızalar",
        ],
        "bakim_maliyeti": "Orta-Yüksek",
        "puan": 96,
        "karar": "GÖNÜL RAHATLIĞIYLA TERCİH EDİLEBİLİR 🟢",
    },
    "K9K": {
        "ad": "Renault/Nissan 1.5 dCi (K9K)",
        "tanitim": "Dünyanın en yaygın küçük hacimli dizel motorlarından biri.",
        "avantajlar": [
            "Düşük yakıt tüketimi",
            "Parça bulunabilirliği ve işçilik maliyeti düşük",
        ],
        "sorunlar": [
            "EGR ve DPF tıkanıklığı (kısa mesafe kullanımda)",
            "Turbo aşırı yüklenirse erken yıpranabilir",
        ],
        "bakim_maliyeti": "Düşük",
        "puan": 88,
        "karar": "GÖNÜL RAHATLIĞIYLA TERCİH EDİLEBİLİR 🟢",
    },
    "MULTIJET": {
        "ad": "Fiat 1.3 / 1.6 MultiJet",
        "tanitim": "Dayanıklı dizel aile.",
        "avantajlar": ["Parça bolluğu", "Ekonomik tüketim"],
        "sorunlar": ["1.3 MultiJet zincir gerdirici sesi", "DPF tıkanıklığı"],
        "bakim_maliyeti": "Düşük",
        "puan": 90,
        "karar": "KESİNLİKLE TERCİH EDİLEBİLİR 🟢",
    },
}

BRAND_DATABASE = {
    "TOYOTA": {
        "avantajlar": ["Yüksek güvenilirlik", "İkinci el değeri"],
        "dezavantajlar": ["Parça/işçilik marka primi"],
        "guvenilirlik": 93,
    },
    "HONDA": {
        "avantajlar": ["Dayanıklı motorlar", "Sürüş karakteri"],
        "dezavantajlar": ["CVT şanzıman ömrü kontrol edilmeli"],
        "guvenilirlik": 88,
    },
    "FIAT": {
        "avantajlar": ["Düşük bakım maliyeti", "Yaygın servis"],
        "dezavantajlar": ["İç trim malzeme kalitesi"],
        "guvenilirlik": 76,
    },
}


class EngineExpertAI:
    @staticmethod
    def motor_analiz_et(motor_kodu_veya_adi):
        kod = motor_kodu_veya_adi.upper().strip()
        for anahtar, m in ENGINE_DATABASE.items():
            if anahtar in kod:
                avantaj_metni = "\n".join([f"  ✅ {a}" for a in m["avantajlar"]])
                sorun_metni = "\n".join([f"  ⚠ {s}" for s in m["sorunlar"]])
                return (
                    f"**[ENGINE EXPERT AI - {m['ad']}]**\n"
                    f"- **Tanıtım:** {m['tanitim']}\n"
                    f"**✅ AVANTAJLAR:**\n{avantaj_metni}\n"
                    f"**⚠ SORUNLAR:**\n{sorun_metni}\n"
                    f"- **Puan:** {m['puan']}/100 | **Karar:** {m['karar']}"
                )
        return f"**[ENGINE EXPERT AI]** '{motor_kodu_veya_adi}' için bakım geçmişi ve OBD taraması önerilir."


class BrandExpertAI:
    @staticmethod
    def marka_analiz_et(marka):
        anahtar = marka.upper().strip()
        for k, veri in BRAND_DATABASE.items():
            if k in anahtar or anahtar in k:
                return (
                    f"**[BRAND EXPERT AI - {k}]**\n"
                    f"- **Avantajlar:** {', '.join(veri['avantajlar'])}\n"
                    f"- **Dezavantajlar:** {', '.join(veri['dezavantajlar'])}\n"
                    f"- **Güvenilirlik:** {veri['guvenilirlik']}/100"
                )
        return f"**[BRAND EXPERT AI]** '{marka}' markası veritabanında bulunamadı."


class AutomotiveDiagnosticAI:
    @staticmethod
    def ariza_teshis_et(sikayet_metni):
        sorgu = sikayet_metni.lower().strip()
        if "p0300" in sorgu or "tekleme" in sorgu:
            return "Ateşleme bobini, buji ve enjektör basınç kontrolü yapın. (Ciddiyet: YÜKSEK)"
        if "hararet" in sorgu:
            return "Termostat, devridaim ve kapak contası kontrolü yapın. (Ciddiyet: KRİTİK)"
        return f"'{sikayet_metni}' için DTC kodu okuyup canlı sensör verisiyle doğrulayın."


class TeknikHesaplamalar:
    @staticmethod
    def hp_to_kw(hp):
        return hp * 0.7457

    @staticmethod
    def kw_to_hp(kw):
        return kw / 0.7457


# --- CSS TASARIMI ---
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    html, body, [class*="css"] { font-family: 'Inter', sans-serif; color: #FCFCF9 !important; }
    .stApp { background-color: #100E12; color: #FCFCF9; }
    [data-testid="stSidebar"] { background-color: #18151F !important; border-right: 1px solid #332f3d; }
    .stButton>button {
        background: linear-gradient(135deg, #00f3ff, #00bcd4);
        color: #100E12; border-radius: 12px; font-weight: 700; border: none; padding: 0.6rem 1.2rem;
    }
    .dashboard-card {
        background: rgba(30, 30, 42, 0.85); border: 1px solid #332f3d;
        padding: 20px; border-radius: 16px; margin-bottom: 16px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def sifre_hashle(sifre):
    return hashlib.sha256(sifre.encode("utf-8")).hexdigest()


def giris_kaydi_ekle(kullanici_adi, islem_tipi):
    try:
        with sqlite3.connect("autolab_pro.db", timeout=10) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO giris_loglari (kullanici_adi, islem_tipi) VALUES (?, ?)",
                (kullanici_adi, islem_tipi),
            )
            conn.commit()
    except Exception:
        pass


st.session_state.setdefault("aktif_kullanici", None)
st.session_state.setdefault("giris_yapildi", False)
st.session_state.setdefault("is_admin", False)

# --- KENAR ÇUBUĞU ---
st.sidebar.markdown("<h2 style='text-align:center; color:#00f3ff;'>🚗 AUTO-LAB PRO</h2>", unsafe_allow_html=True)
wa_link = f"https://wa.me/{WHATSAPP_NUMARASI}?text={requests.utils.quote('Selam, AUTO-LAB Pro şifremi unuttum.')}"
st.sidebar.markdown(f'<a href="{wa_link}" target="_blank">💬 WhatsApp Destek Hattı</a>', unsafe_allow_html=True)
st.sidebar.markdown("---")

# --- GİRİŞ / KAYIT ---
if not st.session_state.giris_yapildi:
    st.title("🚗 AUTO-LAB Pro & Perplexity AI")
    tab_giris, tab_kayit = st.tabs(["🔑 Giriş Yap", "📝 Hesap Oluştur"])
    with tab_giris:
        g_kadi = st.text_input("Kullanıcı Adı:", key="gk")
        g_sifre = st.text_input("Şifre:", type="password", key="gs")
        if st.button("Sisteme Giriş Yap", use_container_width=True):
            k, s = g_kadi.strip(), g_sifre.strip()
            if k.upper() in ["ADMIN", "ADMİN"] and s in ["ADMIN", "ADMİN"]:
                st.session_state.aktif_kullanici = "ADMIN"
                st.session_state.is_admin = True
                st.session_state.giris_yapildi = True
                giris_kaydi_ekle("ADMIN", "Admin Girişi")
                st.rerun()
            else:
                try:
                    with sqlite3.connect("autolab_pro.db", timeout=10) as conn:
                        row = conn.execute(
                            "SELECT sifre, is_banned FROM kullanicilar WHERE kullanici_adi = ?",
                            (k,),
                        ).fetchone()
                        if row and row[0] == sifre_hashle(s):
                            if row[1] == 1:
                                st.error("⚠ Bu hesap yasaklanmıştır!")
                            else:
                                st.session_state.aktif_kullanici = k
                                st.session_state.is_admin = False
                                st.session_state.giris_yapildi = True
                                giris_kaydi_ekle(k, "Giriş Yaptı")
                                st.rerun()
                        else:
                            st.error("Kullanıcı adı veya şifre hatalı!")
                except Exception as e:
                    st.error(f"Hata: {e}")

    with tab_kayit:
        ka = st.text_input("Adı:")
        ks = st.text_input("Soyadı:")
        kep = st.text_input("E-posta Adresi:")
        kep_sifre = st.text_input("E-posta Şifresi:", type="password", key="eps")
        kkadi = st.text_input("Kullanıcı Adı:")
        ksifre = st.text_input("Sistem Şifresi:", type="password", key="ks")
        if st.button("Kayıt Ol", use_container_width=True):
            if not kkadi.strip() or not ksifre.strip():
                st.error("Kullanıcı adı ve şifre zorunludur!")
            else:
                try:
                    with sqlite3.connect("autolab_pro.db", timeout=10) as conn:
                        conn.execute(
                            "INSERT INTO kullanicilar (ad, soyad, eposta, eposta_sifre, kullanici_adi, sifre, islem_hakki) VALUES (?, ?, ?, ?, ?, ?, 20)",
                            (ka, ks, kep, kep_sifre, kkadi.strip(), sifre_hashle(ksifre.strip())),
                        )
                        conn.commit()
                    discorda_mesaj_gonder(f"🔔 Yeni kayıt: `{kkadi}` ({ka} {ks})")
                    st.success("Kayıt başarılı! Giriş yapabilirsiniz.")
                except Exception as e:
                    st.error(f"Hata: {e}")
else:
    col_b1, col_b2 = st.columns([4, 1])
    with col_b1:
        st.title("🚗 AUTO-LAB Pro - Ultimate Ecosystem")
        rol = "🛡️ Sistem Yöneticisi" if st.session_state.is_admin else "👤 Standart Üye"
        st.markdown(f"Aktif Oturum: **{st.session_state.aktif_kullanici}** ({rol})")
    with col_b2:
        if st.button("Çıkış Yap", use_container_width=True):
            st.session_state.giris_yapildi = False
            st.session_state.aktif_kullanici = None
            st.session_state.is_admin = False
            st.rerun()

    tab_ai, tab_cc, tab_calc = st.tabs(
        ["🧠 Motor & Arıza AI", "📊 CarComplaints Entegrasyonu", "⚙️ Dönüşümler"]
    )

    with tab_ai:
        col1, col2 = st.columns(2)
        with col1:
            motor_q = st.text_input("Motor Kodu / Modeli", value="B58")
            if st.button("Motor Analiz Et"):
                st.markdown(EngineExpertAI.motor_analiz_et(motor_q))
        with col2:
            sikayet_q = st.text_input("Şikayet / DTC Kodu", value="P0300")
            if st.button("Arıza Teşhis Et"):
                st.info(AutomotiveDiagnosticAI.ariza_teshis_et(sikayet_q))

    with tab_cc:
        st.subheader("CarComplaints Marka, Trend ve Şikayet Paneli")
        markalar = re.findall(r'href="/([A-Za-z0-9_-]+)/"', CARCOMPLAINTS_RAW_HTML)
        benzersiz_markalar = sorted(set(m for m in markalar if "_" not in m and len(m) > 1))
        secili_marka = st.selectbox("Hızlı Marka Bağlantısı", benzersiz_markalar)
        st.markdown(f"[🔗 {secili_marka} - CarComplaints Sayfasını Aç](https://www.carcomplaints.com/{secili_marka}/)")

        show_full_html = st.checkbox("Gömülü CarComplaints HTML Panelini Göster", value=True)
        if show_full_html:
            components.html(CARCOMPLAINTS_RAW_HTML, height=780, scrolling=True)

    with tab_calc:
        hp = st.number_input("Beygir Gücü (HP)", min_value=1.0, value=150.0)
        st.write(f"Karşılığı: **{TeknikHesaplamalar.hp_to_kw(hp):.2f} kW**")
