# GoPhish – Plataforma de Concientización en Seguridad

Entorno completo de simulación de phishing para capacitación interna, basado en [GoPhish](https://getgophish.com/) y desplegado con Docker Compose. Diseñado como ejemplo para la **Universidad de San Buenaventura**.

---

## Requisitos

| Herramienta | Versión mínima | Para qué se usa |
|---|---|---|
| [Docker Desktop](https://www.docker.com/products/docker-desktop/) | 24+ | Ejecutar todos los servicios |
| Python | 3.8+ | Script de configuración automática |

Puertos que deben estar libres: `3333`, `8080`, `8025`, `9000`

---

## Arquitectura

```
┌────────────────────────────────────────────────────────────────┐
│                        Docker Compose                          │
│                                                                │
│  ┌──────────────┐   ┌──────────────┐   ┌───────────────────┐  │
│  │   GoPhish    │   │   MailHog    │   │  Awareness (nginx)│  │
│  │ :3333  admin │   │ :1025  smtp  │   │  :9000            │  │
│  │ :8080  phish │   │ :8025  webui │   │                   │  │
│  └──────────────┘   └──────────────┘   └───────────────────┘  │
└────────────────────────────────────────────────────────────────┘
```

| Contenedor | Puerto | Descripción |
|---|---|---|
| `gophish` | `3333` | Panel de administración (HTTPS) |
| `gophish` | `8080` | Servidor de phishing que ven los usuarios |
| `mailhog` | `1025` | SMTP local — recibe los correos enviados por GoPhish |
| `mailhog` | `8025` | Web UI para revisar los correos en tiempo real |
| `awareness` | `9000` | Página de concientización post-phishing |

---

## Instalación y primer arranque

### 1. Clonar el repositorio

```bash
git clone https://github.com/Chologalactico/GoPhisih.git
cd GoPhisih
```

### 2. Levantar todos los servicios

```bash
docker compose up -d
```

### 3. Obtener la contraseña inicial de GoPhish

```bash
# Windows
docker compose logs gophish | findstr "password"

# Linux / macOS
docker compose logs gophish | grep "password"
```

Verás una línea como esta:

```
Please login with the username admin and the password a1dd584b0d939c27
```

> La contraseña se genera aleatoriamente en el primer arranque.
> Si reinicias el contenedor **sin borrar el volumen**, la contraseña anterior sigue vigente.

### 4. Verificar que los tres servicios están corriendo

```bash
docker compose ps
```

Los tres contenedores deben aparecer como `Up (healthy)` o `Up`.

---

## Acceso a las interfaces

| Interfaz | URL | Credenciales |
|---|---|---|
| GoPhish Admin | https://localhost:3333 | `admin` / contraseña de los logs |
| MailHog (bandeja) | http://localhost:8025 | Sin credenciales |
| Landing page USB | http://localhost:8080 | — |
| Página de awareness | http://localhost:9000 | — |

> **Advertencia de certificado:** al entrar a `https://localhost:3333` el navegador muestra un aviso de seguridad porque el certificado es autofirmado. Haz clic en **Avanzado → Continuar de todos modos**.

---

## Setup automático con el script

El script `setup.py` configura todo GoPhish en un solo comando: landing page, email template, usuarios, sending profile y campaña.

### 1. Obtener la API Key

- Entra a `https://localhost:3333`
- Haz clic en tu usuario (arriba a la derecha) → **Settings**
- Copia el valor del campo **API Key**

### 2. Ejecutar el script

```bash
cd GoPhisih
python campaigns/usb-awareness/setup.py --api-key TU_API_KEY
```

El script ejecuta 5 pasos en orden:

```
1/5  Landing page    → Portal USB falso con captura de credenciales
2/5  Email template  → Correo "Soporte TI USB – Verificación de identidad"
3/5  Grupo usuarios  → 15 personas importadas desde usuarios_prueba.csv
4/5  Sending profile → MailHog configurado como servidor SMTP
5/5  Campaña         → Todo unido y programado para lanzar en 2 minutos
```

Salida esperada:

```
═══════════════════════════════════════════════
  GoPhish – Importador de campana USB Awareness
═══════════════════════════════════════════════

1/5  Creando landing page (Portal USB falso)...
  [OK] Landing page creada → id=1
2/5  Creando plantilla de email...
  [OK] Plantilla de email creada → id=1
3/5  Importando usuarios desde 'usuarios_prueba.csv'...
  [OK] Grupo 'USB Awareness – usuarios_prueba' creado → 15 usuario(s) importado(s)
4/5  Creando sending profile (MailHog)...
  [OK] Sending profile creado → id=1
5/5  Creando campana (lanza en 2 min)...
  [OK] Campaña creada → id=1
  [OK] Lanzamiento programado → 14/05/2026 23:20:00 UTC
  [OK] Correos visibles en → http://localhost:8025

===============================================
  Setup completo. Accesos:
  - Panel GoPhish  : https://localhost:3333
  - Bandeja correos: http://localhost:8025
  - Landing page   : http://localhost:8080
  - Awareness page : http://localhost:9000
===============================================
```

> Si ejecutas el script más de una vez, detecta automáticamente qué ya existe y lo omite sin duplicar.

### Opciones del script

| Argumento | Default | Descripción |
|---|---|---|
| `--api-key` | *(requerido)* | API Key de GoPhish |
| `--csv` | `usuarios_prueba.csv` | Ruta al CSV de destinatarios |
| `--delay` | `2` | Minutos hasta el lanzamiento de la campaña |

**Ejemplos:**

```bash
# Lanzar en 10 minutos en lugar de 2
python campaigns/usb-awareness/setup.py --api-key TU_API_KEY --delay 10

# Usar un CSV propio con tus usuarios
python campaigns/usb-awareness/setup.py --api-key TU_API_KEY --csv mi_lista.csv
```

---

## Usuarios de prueba (CSV)

El archivo `campaigns/usb-awareness/usuarios_prueba.csv` incluye 15 usuarios de ejemplo con tres roles:

| Rol | Cantidad |
|---|---|
| Estudiantes | 6 |
| Docentes | 3 |
| Administrativos | 4 |
| Directivos / Coordinadores | 2 |

**Formato del CSV** (compatible con GoPhish):

```csv
First Name,Last Name,Email,Position
Juan,García,juan.garcia@usbogota.edu.co,Estudiante – Ingeniería de Sistemas
```

Para usar tu propio listado, respeta estos cuatro encabezados exactos.

---

## Flujo completo de una prueba (end-to-end)

```
[Script] setup.py lanza la campaña
        │
        ▼
[GoPhish] envía los correos a través de MailHog
        │
        ▼
[MailHog] http://localhost:8025 — correos visibles en bandeja
        │
        ▼
[Usuario] abre el correo → GoPhish registra "Email Opened"
        │
        ▼
[Usuario] hace clic en el enlace → GoPhish registra "Clicked Link"
        │
        ▼
[Navegador] carga la landing page → http://localhost:8080
            Portal Académico USB falso
        │
        ▼
[Usuario] ingresa sus credenciales → GoPhish registra "Submitted Data"
        │
        ▼
[Navegador] redirige automáticamente → http://localhost:9000
            Página de concientización con:
            · Explicación de lo que pasó
            · Tips para identificar phishing
            · Estadísticas globales de ciberseguridad
            · Pasos a seguir (cambiar contraseña, activar 2FA)
        │
        ▼
[GoPhish] Dashboard muestra métricas en tiempo real
```

---

## Monitoreo de resultados

En GoPhish: **Campaigns → USB Awareness – Concientizacion**

| Métrica | Qué indica |
|---|---|
| Email Sent | Correo entregado correctamente |
| Email Opened | Usuario abrió el correo (pixel de tracking) |
| Clicked Link | Usuario hizo clic en el enlace de phishing |
| Submitted Data | Usuario ingresó credenciales en la landing page |
| Email Reported | Usuario reportó el correo como sospechoso |

> Los resultados se exportan en CSV desde **Campaigns → Export Results**.

---

## Comandos útiles

```bash
# Levantar todos los servicios
docker compose up -d

# Ver logs en tiempo real (todos los servicios)
docker compose logs -f

# Ver solo logs de GoPhish
docker compose logs -f gophish

# Obtener la contraseña inicial de GoPhish
docker compose logs gophish | grep "password"        # Linux / macOS
docker compose logs gophish | findstr "password"     # Windows

# Detener sin borrar datos
docker compose down

# Detener Y borrar base de datos (reset completo — genera nueva contraseña al reiniciar)
docker compose down -v

# Reiniciar un servicio específico
docker compose restart gophish

# Ver estado de los contenedores
docker compose ps
```

---

## Estructura del proyecto

```
GoPhisih/
├── docker-compose.yml                   ← Orquesta los 3 servicios
├── Dockerfile                           ← Construye la imagen de GoPhish 0.12.1
├── .env                                 ← Puertos, versión y timezone (ajustable)
├── config/
│   └── config.json                      ← Configuración interna de GoPhish
└── campaigns/
    └── usb-awareness/                   ← Campaña de ejemplo para USB
        ├── setup.py                     ← Script de configuración automática (5 pasos)
        ├── usuarios_prueba.csv          ← 15 usuarios de prueba (estudiantes, docentes, admins)
        ├── landing_page.html            ← Portal Académico USB falso
        ├── awareness_page.html          ← Página post-phishing con tips de seguridad
        └── email_template.html          ← Plantilla del correo de phishing
```

---

## Consideraciones de uso ético

> Este entorno es **exclusivamente para capacitación interna y uso educativo**.

- Obtén **autorización escrita** de la Dirección o del área de TI antes de ejecutar cualquier campaña.
- Informa al área de RRHH o jurídica sobre el alcance de la simulación.
- Las credenciales capturadas durante la simulación **no deben almacenarse** más allá del período del reporte.
- Nunca uses este entorno contra personas o sistemas sin su consentimiento explícito.
- La página de awareness deja claro que fue una prueba y qué hacer a continuación.
