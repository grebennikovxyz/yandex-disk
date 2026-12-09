import os
import re
import secrets
import httpx

from . import account
from .browser_pairing import Pairing
from .plugin_catalog import catalog


def apply(db, context, fields):
    code = fields["value"].strip()
    if not re.fullmatch("[0-9]{1,32}", code):
        raise ValueError("Проверьте код Яндекса.")
    account.complete_login(context["client"], code, context["verifier"], context["read_only"], None)


session = Pairing(catalog, apply)


def begin_plugin_connection(client_id: str = "", read_only: bool = True) -> dict:
    """Start personal OAuth for a remote browser using the registered Yandex verification-code redirect."""
    client = client_id or os.getenv("YANDEX_DISK_CLIENT_ID") or account.PUBLIC_CLIENT_ID
    if not client or not re.fullmatch("[a-zA-Z0-9_-]{1,128}", client):
        raise ValueError("Укажите публичный Client ID приложения Яндекс Диска.")
    with httpx.Client(trust_env=False, timeout=15) as http:
        info = http.get(f"https://oauth.yandex.ru/client/{client}/info")
        info.raise_for_status()
        if info.json().get("callback") != account.YANDEX_CODE:
            return {"status":"desktop_oauth", "guide":catalog.guide, "command":"yandex-disk-plugin connect",
                    "message":"Для этого Client ID зарегистрирован настольный вход. Откройте команду на компьютере плагина. Для телефона зарегистрируйте Client ID с первым Redirect URI " + account.YANDEX_CODE}
    verifier = secrets.token_urlsafe(64)
    scopes = account.SCOPES if read_only else (*account.SCOPES, "cloud_api:disk.write")
    url, _ = account.authorization_link(client, scopes, verifier, True)
    return session.begin({"client":client, "verifier":verifier, "read_only":read_only}, url)
