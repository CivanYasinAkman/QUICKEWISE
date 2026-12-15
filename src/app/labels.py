"""Arayüzde görünen Türkçe metinler (iş mantığından ayrı tutulur)."""

DAMAGE_SHORT = {0: "0 · Yok", 1: "1 · Hafif", 2: "2 · Orta", 3: "3 · Ağır"}
DAMAGE_CITIZEN = {
    0: "Belirgin görünür hasar işareti yok (binanın güvenli olduğu anlamına gelmez)",
    1: "Hafif görünür hasar işareti",
    2: "Orta düzeyde görünür hasar işareti",
    3: "Ağır görünür hasar işareti",
}
SENSOR_OPERATOR = {"ANOMALY": "Anomali", "NO_ANOMALY": "Anomali yok",
                   "UNKNOWN": "Bilinmiyor", "INVALID": "Geçersiz"}
SENSOR_CITIZEN = {
    "ANOMALY": "Sensör uyarısı: olağan dışı titreşim kaydı (ek inceleme gerekir)",
    "NO_ANOMALY": "Olağan dışı titreşim gözlenmedi; güvenlik durumu bilinmiyor",
    "INVALID": "Sensör verisi geçersiz, değerlendirilemedi",
    "UNKNOWN": "Sensör verisi yok veya yetersiz",
}
NO_SENSOR_RECORD = "Sensör kaydı yok"
NO_PHOTO_RECORD = "Fotoğraf raporu yok"
REVIEW = {
    "HIGH_PRIORITY_REVIEW": "Yüksek öncelikli inceleme",
    "CONFLICTING_EVIDENCE": "Çelişkili kanıt: yüksek öncelikli inceleme",
    "REVIEW_REQUIRED": "İnceleme gerekli",
    "SENSOR_DATA_QUALITY_REVIEW": "Sensör veri kalitesi incelemesi",
    "NO_ANOMALY_OBSERVED": "Anomali gözlenmedi (güvenlik bilinmiyor)",
    "IMAGE_ONLY": "Yalnız görüntü değerlendirmesi",
    "WAITING_FOR_EVIDENCE": "Kanıt bekleniyor",
}
NEEDS_REVIEW = {"HIGH_PRIORITY_REVIEW", "CONFLICTING_EVIDENCE", "REVIEW_REQUIRED",
                "SENSOR_DATA_QUALITY_REVIEW"}
MISSION = {
    "NO_REPORT": "Rapor yok", "NOT_ACTIONABLE": "Beklemede (kanıt yetersiz)",
    "WAITING": "Ekip bekliyor", "EN_ROUTE": "Yolda", "STRANDED": "Rota yok, bekliyor",
    "ON_SITE": "Sahada", "COMPLETE": "Tamamlandı",
}
TEAM_STATE = {"AVAILABLE": "Müsait", "TRAVELING": "Yolda", "STRANDED": "Rota yok, bekliyor",
              "ON_SITE": "Sahada"}
EVENT = {"PHOTO_REPORT": "Fotoğraf raporu", "SENSOR_REPORT": "Sensör raporu",
         "ROAD_CLOSURE": "Yol kapandı", "ROAD_REOPEN": "Yol açıldı", "ASSIGN": "Ekip atandı",
         "ARRIVE": "Ekip vardı", "COMPLETE": "Görev bitti", "REPLAN": "Rota yenilendi",
         "STRANDED": "Rota yok"}
SOURCE = {"MODEL_PREDICTION": "Görüntü modeli tahmini", "SYNTHETIC_STRESS_TEST": "Sentetik stres testi",
          "SYNTHETIC_SENSOR": "Sentetik sensör"}

CITIZEN_BANNER = ("Bu ekran resmî bir yapısal güvenlik değerlendirmesi değildir. Yalnızca "
                  "ulaşmış ön bilgileri gösterir. “Kayıt yok”, hasar olmadığı anlamına gelmez.")
NO_RECORD = "Kayıt yok"
STATUS_REVIEW = "Ek inceleme gerekli"
STATUS_PRELIMINARY = "Ön değerlendirme"


def normalize(text):
    """Türkçe İ/I farkını gözeterek büyük/küçük harf duyarsız karşılaştırma için."""
    return str(text).replace("İ", "i").replace("I", "ı").lower().strip()


# ---------- Yardım penceresi ----------
HELP_TITLE = "Yardım · Harita ve ekran nasıl okunur?"
HELP_MAP_TITLE = "Haritadaki semboller"
HELP_SYMBOLS = [
    ("no_report", "Boş, kesikli kare", "Bina için henüz rapor ulaşmadı (“kayıt yok”; hasar olmadığı anlamına gelmez)."),
    ("p1", "Mavi kare", "Öncelik 1: düşük inceleme önceliği."),
    ("p2", "Sarı kare", "Öncelik 2: orta inceleme önceliği."),
    ("p3", "Kırmızı kare", "Öncelik 3: yüksek inceleme önceliği."),
    ("active", "Kalın çerçeveli kare", "Bir ekip bu binaya gidiyor veya binada çalışıyor."),
    ("done", "Soluk kare ve yeşil tik", "Müdahale (inceleme) tamamlandı."),
    ("conflict", "Karede “?”", "Çelişkili kanıt: görüntü ve sensör aynı yönü göstermiyor; yine de yüksek öncelikle incelenir."),
    ("team", "Siyah üçgen (T01…T05)", "Müdahale ekibi. Hareket ederken yol boyunca ilerler."),
    ("stranded", "Turuncu üçgen", "Ekibin rotası kapalı yollar yüzünden kesildi; yol açılana kadar bekliyor."),
    ("center", "Siyah elmas", "Koordinasyon merkezi: ekipler buradan yola çıkar."),
    ("road", "Gri çizgi", "Açık yol (kalın: ana yol, ince: mahalle ve erişim yolları). Küçük gri noktalar kavşaktır."),
    ("closed", "Kırmızı kesikli çizgi, ✕", "Kapalı yol. Ekipler bu yolu kullanamaz; zamanı gelince açılır."),
    ("selected", "Mavi halka", "Seçili bina (haritadan ya da tablodan seçilir)."),
]
HELP_USE_TITLE = "Nasıl kullanılır?"
HELP_USE = [
    "Üstte senaryo (S1–S6) ve atama politikası (FCFS, NEAREST_TEAM, QUAKEWISE) seçilir; seçim değişince koşu başa döner.",
    "▶ Başlat koşuyu oynatır, ⏸ Duraklat durdurur; ⏭ Adım bir sonraki olaya atlar; ↺ Sıfırla baştan başlatır. Hız seçicisi saniyede kaç simülasyon dakikası geçeceğini belirler.",
    "Binalar sekmesinde bir satıra ya da haritada bir binaya tıklayınca ikisi birlikte seçilir; fareyi binanın üstüne getirmek özet bilgi gösterir.",
    "Ekipler sekmesi ekiplerin durumunu, Olay günlüğü ne zaman ne olduğunu, Özet sekmesi koşu bitince performans göstergelerini (KPI) verir.",
    "Vatandaş sorgusu sekmesi yalnızca o ana kadar ulaşmış kayıtları gösterir; doluluk, ekip ve öncelik bilgisi içermez.",
]
HELP_NOTE_TITLE = "Dikkat"
HELP_NOTES = [
    "Bu bir akademik simülasyondur; resmî bir yapısal güvenlik değerlendirmesi değildir ve gerçek müdahale emri üretmez.",
    "Senaryo sentetiktir: mahalleler, binalar ve yollar gerçek bir yeri temsil etmez. Harita şematik bir ağ çizimidir, gerçek harita değildir.",
    "Görüntü sınıfları, model tarafından önceden üretilmiş tahminlerdir; sensör verisi ve yol olayları simülasyon varsayımıdır.",
    "“Tahmini kişi” sayısı daire sayısı ve ortalama kişi varsayımına dayanır; sayılmış bir değer değildir.",
]


# ---------- Ağ paylaşımı / vatandaş istemcisi ----------
CONNECT_TITLE = "QUAKEWISE · Operatöre bağlan"
CONNECT_HEADING = "Operatörün adresini girin"
CONNECT_HELP = ("Operatör uygulamasının üst kısmında “Vatandaş bağlantı adresi” yazar (örn. 192.168.1.20:8765). "
                "Aynı Wi-Fi ağında olmanız gerekir. Bağlanınca operatörün başlattığı simülasyonun vatandaş "
                "ekranını canlı görürsünüz; bu ekrandan veri girilemez ve simülasyon başlatılamaz.")
CONNECT_FAIL = "Operatör uygulaması açık mı ve aynı ağda mısınız? Adresi kontrol edin."
CITIZEN_FOOTER = ("Veriler: sentetik senaryo; görüntü sınıfları model tahmini; sensör verisi sentetik. "
                  "Bu ekran operatörün çalıştırdığı simülasyonu gösterir.")


# ---------- Operatör girişi ----------
LOGIN_TITLE = "QUAKEWISE · Operatör girişi"
LOGIN_HEADING = "Operatör girişi"
LOGIN_FAIL = "Kullanıcı adı veya şifre hatalı."
LOGIN_NOTE = ("Yalnızca giriş yapan operatör simülasyonu başlatabilir. Bu, gösterim amaçlı basit bir "
              "denetimdir; gerçek bir kimlik doğrulama sistemi değildir.")
NETWORK_LABEL = "Vatandaş bağlantı adresi"
NETWORK_OFF = "Ağ paylaşımı kapalı (vatandaşlar bağlanamaz)"
NETWORK_INFO_TITLE = "Vatandaş bağlantısı"
NETWORK_INFO_HELP = ("Vatandaş uygulamasını açan kişiler, aşağıdaki adreslerden biriyle bu bilgisayara bağlanır "
                     "(aynı Wi-Fi ağında olmanız gerekir). Hangisinin çalıştığı ağdan ağa değişir; çalışmazsa "
                     "sıradakini deneyin. Bu bilgisayarın güvenlik duvarı izin istediğinde “İzin ver” deyin.")


# ---------- Rol seçimi (başlatıcı) ----------
ROLE_TITLE = "QUAKEWISE · Rol seçimi"
ROLE_HEADING = "Hangi rolle devam etmek istersiniz?"
ROLE_NOTE = ("Bu, yerel bir masaüstü prototipidir. Operatör girişi gösterim amaçlı basit bir denetimdir; "
             "vatandaş tarafı yalnızca operatörün paylaştığı ekranı görür ve hiçbir şey gönderemez.")
ROLES = {
    "operator": ("Operatör olarak devam et",
                 "Kullanıcı adı ve şifre ister. Simülasyonu yönetir; harita, bina ve ekip tablolarını, olay "
                 "günlüğünü ve KPI özetini görür. Vatandaşlar bu bilgisayara ağdan bağlanır."),
    "citizen": ("Vatandaş olarak devam et",
                "Operatörün adresine bağlanır. Mahalle ve bina arayarak yalnızca ulaşmış ön bilgileri görür; "
                "operatör verisi, ekip bilgisi ve doluluk tahmini görünmez."),
}
