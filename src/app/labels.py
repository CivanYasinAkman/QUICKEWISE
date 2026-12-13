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
