"""Operatör girişi (yalnızca gösterim amaçlı): basit kullanıcı adı ve şifre denetimi.

Bu, yerel bir akademik prototiptir; gerçek bir kimlik doğrulama sistemi DEĞİLDİR. Varsayılan bilgiler
kaynak kodunda yazılıdır (admin / 1234) ve ortam değişkenleriyle değiştirilebilir:
QUAKEWISE_ADMIN_USER, QUAKEWISE_ADMIN_PASSWORD.
"""
import hmac
import os

DEFAULT_USER = "admin"
DEFAULT_PASSWORD = "1234"


def check_credentials(username, password):
    user = os.environ.get("QUAKEWISE_ADMIN_USER", DEFAULT_USER)
    secret = os.environ.get("QUAKEWISE_ADMIN_PASSWORD", DEFAULT_PASSWORD)
    # Sabit zamanlı karşılaştırma; ikisi de her zaman hesaplanır.
    user_ok = hmac.compare_digest(str(username or "").encode("utf-8"), user.encode("utf-8"))
    pass_ok = hmac.compare_digest(str(password or "").encode("utf-8"), secret.encode("utf-8"))
    return user_ok and pass_ok
