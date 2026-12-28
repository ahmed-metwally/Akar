"""الدخولُ بـGoogle في نطاق melk — يُضبط من .env، ويُعاد تشغيلُه بلا ضرر.

    python infra/keycloak/identity_providers.py

**لماذا سكربتٌ لا ملفُّ النطاق:** ملفُّ الاستيراد لا يعرف «إن وُجد المفتاح». ومزوّدٌ بلا
مفتاحٍ يُظهر زرّاً يسقط عند النقر — فالسكربتُ يُفعّل المزوّدَ إذا ضُبط مفتاحاه ويُعطّله
إن لم يُضبطا. والمفتاحان يُنشئهما صاحبُ حساب Google وحدَه، فلا يُكتبان هنا ولا في git.

**وGoogle وحدَه** (قرارُ صاحب المشروع، ٢٨ ديسمبر ٢٠٢٦): Facebook لا يضمن البريد، فيعود
إلى رابط التأكيد ولا يختصر شيئاً. ومزوّدٌ آخرُ لاحقاً سطرٌ في `PROVIDERS` وفي `SOCIAL_PROVIDERS`
(web/src/lib/auth.ts).

**وأولُ دخولٍ به هو التسجيل:** يأتي Google بالاسم والبريد، ويطلب Keycloak ما نقص
من ملف المستخدم وحدَه (اسمُ الأب والجدّ والموبايلُ ونوعُ الحساب) في صفحة «راجِع ملفك».
فالحسابُ بأجزائه الأربعة كالتسجيل بالبريد، والبوّابةُ تُنشئ صفَّه كما تُنشئه هناك.

**والبريدُ:** Google يُعطي بريداً مؤكَّداً، فيُصدَّق (`trustEmail`). وحسابٌ قائمٌ بنفس البريد لا يُنشأ ثانيه:
Keycloak يعرض ربطَه بعد إثبات الملكية (تدفّقُ first broker login الافتراضي).
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def load_env():
    path = ROOT / ".env"
    if not path.exists():
        sys.exit("لا يوجد .env في جذر المستودع")
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip())


PROVIDERS = {
    "google": {
        "displayName": "Google",
        "id_var": "GOOGLE_CLIENT_ID",
        "secret_var": "GOOGLE_CLIENT_SECRET",
        "trustEmail": True,
        "config": {"defaultScope": "openid profile email", "guiOrder": "1"},
    },
}


def main():
    load_env()
    issuer = os.environ.get("KEYCLOAK_ISSUER", "http://localhost:8080/realms/melk").rstrip("/")
    base, _, realm = issuer.rpartition("/realms/")
    token = json.load(urllib.request.urlopen(urllib.request.Request(
        f"{base}/realms/master/protocol/openid-connect/token",
        data=urllib.parse.urlencode({
            "grant_type": "password", "client_id": "admin-cli",
            "username": os.environ.get("KEYCLOAK_ADMIN", "admin"),
            "password": os.environ["KEYCLOAK_ADMIN_PASSWORD"],
        }).encode()), timeout=10))["access_token"]
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    def call(method, path, body=None):
        request = urllib.request.Request(
            f"{base}/admin/realms/{realm}{path}", method=method, headers=headers,
            data=json.dumps(body).encode() if body is not None else None)
        try:
            with urllib.request.urlopen(request, timeout=10) as r:
                raw = r.read()
                return r.status, (json.loads(raw) if raw else None)
        except urllib.error.HTTPError as e:
            return e.code, None

    enabled = []
    for alias, spec in PROVIDERS.items():
        client_id = os.environ.get(spec["id_var"], "").strip()
        secret = os.environ.get(spec["secret_var"], "").strip()
        status, current = call("GET", f"/identity-provider/instances/{alias}")
        exists = status == 200
        callback = f"{issuer}/broker/{alias}/endpoint"

        if not (client_id and secret):
            if exists and current.get("enabled"):
                current["enabled"] = False
                call("PUT", f"/identity-provider/instances/{alias}", current)
                print(f"— {spec['displayName']}: عُطِّل (لا {spec['id_var']} و{spec['secret_var']} في .env)")
            else:
                print(f"— {spec['displayName']}: غيرُ مضبوط ({spec['id_var']} و{spec['secret_var']} في .env)")
            continue

        body = {
            **(current or {}),
            "alias": alias,
            "providerId": alias,
            "displayName": spec["displayName"],
            "enabled": True,
            "trustEmail": spec["trustEmail"],
            "firstBrokerLoginFlowAlias": "first broker login",
            "config": {
                **((current or {}).get("config") or {}),
                **spec["config"],
                "clientId": client_id,
                "clientSecret": secret,
                "syncMode": "IMPORT",
            },
        }
        if exists:
            status, _ = call("PUT", f"/identity-provider/instances/{alias}", body)
        else:
            status, _ = call("POST", "/identity-provider/instances", body)
        if status not in (200, 201, 204):
            sys.exit(f"✗ {spec['displayName']}: Keycloak ردّ {status}")
        enabled.append(alias)
        print(f"✓ {spec['displayName']}: مُفعَّل. عنوانُ العودة الذي يُسجَّل عنده:\n    {callback}")

    print()
    print("وفي web/.env.local:")
    print(f"    SOCIAL_PROVIDERS={','.join(enabled)}")


if __name__ == "__main__":
    main()
