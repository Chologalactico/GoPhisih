#!/usr/bin/env python3
"""
Importa la campaña USB Awareness a GoPhish via API REST.
Uso:
    python setup.py --api-key <TU_API_KEY>
    python setup.py --api-key <TU_API_KEY> --csv mi_lista.csv --delay 5

La API key se obtiene en: https://localhost:3333/settings (pestaña API)
"""

import argparse
import csv
import json
import ssl
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

BASE_DIR   = Path(__file__).parent
API_BASE   = "https://localhost:3333/api"
# URL donde se sirve la página de concientización (contenedor 'awareness')
AWARENESS_URL = "http://localhost:9000"


# ──────────────────────────────────────────────────────────────────────────────

def api_post(endpoint: str, payload: dict, api_key: str) -> dict:
    url  = f"{API_BASE}/{endpoint}/"
    data = json.dumps(payload).encode()
    req  = urllib.request.Request(
        url, data=data, method="POST",
        headers={
            "Content-Type": "application/json",
            "Authorization": api_key,
        },
    )
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode    = ssl.CERT_NONE
    try:
        with urllib.request.urlopen(req, context=ctx) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        print(f"  [ERROR {e.code}] {body}")
        sys.exit(1)


def api_get(endpoint: str, api_key: str) -> list:
    url = f"{API_BASE}/{endpoint}/"
    req = urllib.request.Request(
        url, headers={"Authorization": api_key}
    )
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode    = ssl.CERT_NONE
    with urllib.request.urlopen(req, context=ctx) as resp:
        return json.loads(resp.read())


# ──────────────────────────────────────────────────────────────────────────────

def exists(endpoint: str, name: str, api_key: str) -> bool:
    items = api_get(endpoint, api_key)
    return any(i.get("name") == name for i in items)


def create_landing_page(api_key: str) -> None:
    name = "USB – Portal Académico (fake)"
    if exists("pages", name, api_key):
        print(f"  [SKIP] Landing page '{name}' ya existe.")
        return

    html = (BASE_DIR / "landing_page.html").read_text(encoding="utf-8")
    payload = {
        "name":                name,
        "html":                html,
        "capture_credentials": True,
        "capture_passwords":   True,
        "redirect_url":        AWARENESS_URL,
    }
    result = api_post("pages", payload, api_key)
    print(f"  [OK] Landing page creada → id={result.get('id')}")


def create_email_template(api_key: str) -> None:
    name = "USB – Verificación de identidad"
    if exists("templates", name, api_key):
        print(f"  [SKIP] Plantilla de email '{name}' ya existe.")
        return

    html = (BASE_DIR / "email_template.html").read_text(encoding="utf-8")
    payload = {
        "name":        name,
        "subject":     "[ACCIÓN REQUERIDA] Verificación de identidad – Portal Académico USB",
        "html":        html,
        "text":        (
            "Estimado/a {{.FirstName}},\n\n"
            "Nuestros sistemas han detectado un acceso no autorizado a tu cuenta.\n"
            "Por favor verifica tu identidad en el siguiente enlace:\n\n"
            "{{.URL}}\n\n"
            "El enlace expira en 24 horas.\n\n"
            "Dirección de Tecnología – Universidad de San Buenaventura"
        ),
        "attachments": [],
    }
    result = api_post("templates", payload, api_key)
    print(f"  [OK] Plantilla de email creada → id={result.get('id')}")


def load_csv(csv_path: Path) -> list[dict]:
    users = []
    with csv_path.open(encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            # Acepta encabezados con o sin espacios
            users.append({
                "first_name": row.get("First Name", "").strip(),
                "last_name":  row.get("Last Name",  "").strip(),
                "email":      row.get("Email",       "").strip(),
                "position":   row.get("Position",    "").strip(),
            })
    return [u for u in users if u["email"]]  # descarta filas sin email


def create_group(csv_path: Path, api_key: str) -> None:
    group_name = f"USB Awareness – {csv_path.stem}"

    if exists("groups", group_name, api_key):
        print(f"  [SKIP] Grupo '{group_name}' ya existe.")
        return

    targets = load_csv(csv_path)
    if not targets:
        print(f"  [WARN] El CSV no tiene usuarios válidos, se omite el grupo.")
        return

    payload = {"name": group_name, "targets": targets}
    result  = api_post("groups", payload, api_key)
    count   = len(result.get("targets", []))
    print(f"  [OK] Grupo '{group_name}' creado → {count} usuario(s) importado(s)")

    print("\n  Usuarios importados:")
    for t in result.get("targets", []):
        print(f"    · {t['first_name']} {t['last_name']} <{t['email']}> — {t['position']}")


def create_sending_profile(api_key: str) -> None:
    name = "MailHog Local"
    if exists("smtp", name, api_key):
        print(f"  [SKIP] Sending profile '{name}' ya existe.")
        return

    payload = {
        "name":               name,
        "host":               "mailhog:1025",
        "from_address":       "Soporte TI USB <soporte.ti@usbogota.edu.co>",
        "ignore_cert_errors": True,
        "headers":            [],
    }
    result = api_post("smtp", payload, api_key)
    print(f"  [OK] Sending profile creado → id={result.get('id')}")


def create_campaign(group_name: str, delay_minutes: int, api_key: str) -> None:
    name = "USB Awareness – Concientizacion"
    campaigns = api_get("campaigns", api_key)
    if any(c.get("name") == name for c in campaigns):
        print(f"  [SKIP] Campaña '{name}' ya existe.")
        return

    launch_dt  = datetime.now(timezone.utc) + timedelta(minutes=delay_minutes)
    launch_str = launch_dt.strftime("%Y-%m-%dT%H:%M:%S+00:00")

    payload = {
        "name":         name,
        "template":     {"name": "USB – Verificación de identidad"},
        "landing_page": {"name": "USB – Portal Académico (fake)"},
        "url":          "http://localhost:8080",
        "smtp":         {"name": "MailHog Local"},
        "launch_date":  launch_str,
        "groups":       [{"name": group_name}],
    }
    result = api_post("campaigns", payload, api_key)
    print(f"  [OK] Campaña creada → id={result.get('id')}")
    print(f"  [OK] Lanzamiento programado → {launch_dt.strftime('%d/%m/%Y %H:%M:%S')} UTC")
    print(f"  [OK] Correos visibles en   → http://localhost:8025")


# ──────────────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Importa la campaña USB Awareness a GoPhish."
    )
    parser.add_argument(
        "--api-key", required=True,
        help="API key de GoPhish (Settings → API Key)",
    )
    parser.add_argument(
        "--csv",
        default=str(BASE_DIR / "usuarios_prueba.csv"),
        help="Ruta al CSV de usuarios (default: usuarios_prueba.csv)",
    )
    parser.add_argument(
        "--delay",
        type=int,
        default=2,
        help="Minutos hasta el lanzamiento de la campaña (default: 2)",
    )
    args = parser.parse_args()

    print("\n═══════════════════════════════════════════════")
    print("  GoPhish – Importador de campana USB Awareness")
    print("═══════════════════════════════════════════════\n")

    print("1/5  Creando landing page (Portal USB falso)...")
    create_landing_page(args.api_key)

    print("2/5  Creando plantilla de email...")
    create_email_template(args.api_key)

    group_name = None
    csv_path   = Path(args.csv)
    if csv_path.exists():
        print(f"3/5  Importando usuarios desde '{csv_path.name}'...")
        group_name = f"USB Awareness – {csv_path.stem}"
        create_group(csv_path, args.api_key)
    else:
        print(f"3/5  [WARN] CSV no encontrado en '{csv_path}', se omite el grupo.")

    print("4/5  Creando sending profile (MailHog)...")
    create_sending_profile(args.api_key)

    if group_name:
        print(f"5/5  Creando campana (lanza en {args.delay} min)...")
        create_campaign(group_name, args.delay, args.api_key)
    else:
        print("5/5  [SKIP] Campana omitida (no hay grupo de usuarios).")

    print("\n" + "=" * 47)
    print("  Setup completo. Accesos:")
    print("  - Panel GoPhish  : https://localhost:3333")
    print("  - Bandeja correos: http://localhost:8025")
    print("  - Landing page   : http://localhost:8080")
    print(f"  - Awareness page : {AWARENESS_URL}")
    print("=" * 47 + "\n")


if __name__ == "__main__":
    main()
