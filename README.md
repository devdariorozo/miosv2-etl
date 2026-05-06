# miosv2_etl

**Autor:** Ramón Dario Rozo Torres

Servicio ETL (Extract, Transform, Load) de la plataforma **MIOS V2**. Expone una API REST construida con Django que recibe archivos (CSV / XLSX / TXT) y los procesa en los distintos módulos de cartera de Montechelo, cargando los datos en múltiples bases de datos MySQL. Cada cliente/contrato de cartera es una aplicación Django independiente con su propia conexión a base de datos.

> **Requisito previo:** este proyecto se conecta a bases de datos corporativas internas. Es obligatorio tener activa la **VPN corporativa** antes de levantar el servidor o ejecutar cualquier cargue.

---

## Stack Tecnológico

| Capa | Tecnología |
|---|---|
| Lenguaje | Python 3.8.10 |
| Framework web | Django 4.1.3 |
| API REST | Django REST Framework 3.14.0 |
| Base de datos | MySQL (mysqlclient 2.2.4 / PyMySQL 1.1.1) |
| ORM adicional | SQLAlchemy 2.0.27 |
| Procesamiento de datos | pandas 1.5.3, numpy 1.24.4, openpyxl 3.1.5 |
| Big Data | PySpark 3.5.3 |
| Runtime JVM | Java JDK (requerido por PySpark) |
| Contenedores | Docker |
| Configuración | django-environ 0.11.2 |
| Tareas programadas | django-cron 0.6.0 / django-crontab 0.7.1 |

---

## Arquitectura

El proyecto sigue una arquitectura **multi-base de datos** con enrutamiento dinámico. Cada módulo de cartera es una aplicación Django aislada.

```
miosv2-etl/
├── miosv2_etl/           # Configuración central del proyecto
│   ├── settings.py       # Definición de todas las conexiones a BD
│   ├── urls.py           # Enrutador principal de URLs
│   ├── Load.py           # Clase abstracta base para todos los ETL
│   └── PendingLoad.py    # Utilidad para verificar procesos pendientes
│
├── database_routers/
│   └── router.py         # Router que dirige cada app a su base de datos
│
├── cartera_propia/
│   └── db_selector_middleware.py  # Middleware de selección dinámica de BD
│
├── cartera_<nombre>/     # Un módulo por cada cliente de cartera
│   ├── classes/
│   │   ├── LoadFactory.py     # Fábrica que instancia el ETL correcto
│   │   ├── LoadAssignment.py  # Cargue de asignación/clientes
│   │   ├── LoadPayments.py    # Cargue de pagos
│   │   ├── LoadManagement.py  # Cargue de gestiones
│   │   ├── LoadDemographic.py # Cargue de datos demográficos
│   │   └── LoadStrategy.py    # Cargue de estrategias
│   ├── models.py
│   ├── views.py          # ViewSet REST (cargue, descarga, pagos)
│   └── urls.py
│
└── rrhh/                 # Módulo de recursos humanos
```

### Flujo de un cargue

```
Cliente HTTP
    │
    ▼ POST /cartera_{nombre}/cargue/
    │  body: upload_type, user, observations, file (csv/xlsx/txt)
    │
    ▼ View → LoadFactory.get_loader(upload_type)
    │         └── Instancia la clase ETL correspondiente
    │
    ▼ Load.run_thread(load)
    │   └── Ejecuta load.load() en un hilo independiente
    │
    ▼ ETL lee el archivo con pandas
    │   ├── Valida columnas y datos
    │   ├── bulk_create / bulk_update en MySQL (lotes de 2 000)
    │   └── Genera log de errores (CSV)
    │
    ▼ Response inmediata: "Process has been inicializated"
```

### Patrones de diseño utilizados

- **Factory Pattern** — `LoadFactory` decide qué clase ETL instanciar según `upload_type`.
- **Template Method** — La clase abstracta `Load` define el contrato (`load()`) y métodos comunes (`bulk_create`, `bulk_update`, `save_error_log`, `run_thread`).
- **Database Router** — `database_routers/router.py` dirige cada modelo a su BD correspondiente.
- **Middleware** — `DatabaseSelectorMiddleware` permite que `cartera_propia` use distintas BDs en tiempo de ejecución pasando el parámetro `cartera` en el body.

---

## Módulos de Cartera

| App | Descripción |
|---|---|
| `cartera_wom` | WOM Colombia |
| `cartera_aire` | Claro Aire |
| `cartera_aaa` | Cartera AAA |
| `cartera_propia` | Cartera propia Montechelo (multi-BD dinámica) |
| `cartera_natura` | Natura |
| `cartera_directv` | DirecTV |
| `cartera_directv_cobranza` | DirecTV cobranza |
| `cartera_movistar` | Movistar |
| `cartera_movistarpremiun` | Movistar Premiun |
| `cartera_fidupopular` | Fiduciaria Popular |
| `cartera_entreamigos` | Entre Amigos |
| `cartera_popular_castigo` | Banco Popular castigo |
| `cartera_sudameris` | Sudameris |
| `cartera_alobien` | Alo Bien |
| `cartera_publicar` | Publicar |
| `cartera_experiam` | Experiam |
| `rrhh` | Recursos Humanos |

---

## Instalación

### 1. Prerrequisitos

- Python 3.8.x
- Java JDK instalado y `JAVA_HOME` configurado (requerido por PySpark)
- Acceso a las bases de datos MySQL corporativas (**VPN activa**)
- Git

### 2. Clonar el repositorio

```bash
git clone https://dev.azure.com/MontecheloPipelines/SquadMiosV2-old/_git/miosv2-etl
cd miosv2-etl
```

### 3. Crear el entorno virtual

```bash
python3 -m venv venv
source venv/bin/activate          # Linux / macOS
# venv\Scripts\activate           # Windows
```

### 4. Instalar dependencias

```bash
python3 -m pip install -r requirements.txt
```

### 5. Configurar las variables de entorno

Crear el archivo `.env` basado en el archivo `.env.example` dentro del directorio `miosv2_etl/`:

```bash
cp miosv2_etl/.env.example miosv2_etl/.env
```

Editar `miosv2_etl/.env` con las credenciales reales de cada base de datos. La estructura del archivo es la siguiente (una sección por módulo de cartera):

> Las credenciales reales se obtienen del responsable del proyecto o del gestor de secretos de Montechelo.

---

## Uso

### Levantar el servidor en desarrollo

Con el entorno virtual activo:

```bash
source venv/bin/activate
python3 manage.py runserver 0.0.0.0:8080
```

Salida esperada:

```
System check identified no issues (0 silenced).
May 05, 2026 - 12:29:51
Django version 4.1.3, using settings 'miosv2_etl.settings'
Starting development server at http://0.0.0.0:8080/
Quit the server with CONTROL-C.
```

### Gestión del entorno virtual

```bash
# Activar
source venv/bin/activate

# Desactivar
deactivate
```

### Docker

El proyecto incluye un `Dockerfile` para levantar el servicio en contenedor:

```bash
docker build -t miosv2-etl .
docker run -p 8000:8000 --env-file miosv2_etl/.env miosv2-etl
```

El contenedor instala Java JDK automáticamente (requerido por PySpark) y expone el puerto `8000`.

---

## API — Endpoints

Todos los módulos de cartera siguen el mismo patrón de endpoints. Reemplazar `{cartera}` por el nombre del módulo (ej. `cartera_aaa`, `cartera_wom`, etc.).

### POST `/{cartera}/cargue/`

Carga y procesa un archivo. El proceso se ejecuta en un hilo independiente y la respuesta es inmediata.

**Body (multipart/form-data):**

| Campo | Tipo | Obligatorio | Descripción |
|---|---|---|---|
| `upload_type` | string | Sí | Tipo de cargue (ver tabla más abajo) |
| `user` | string | Sí | Usuario que realiza el cargue |
| `observations` | string | Sí | Observaciones del cargue |
| `file` | file | Sí | Archivo `.csv`, `.xlsx` o `.txt` |
| `cartera` | string | Solo en `cartera_propia` | Nombre de la BD destino |

**Respuesta exitosa:** `200 "Process has been inicializated"`

**Tipos de cargue comunes (`upload_type`):**

| Valor | Clase ETL | Descripción |
|---|---|---|
| `1` | `LoadAssignment` | Asignación de cartera / clientes |
| `2` | `LoadPayments` | Pagos / recaudos |
| `3`–`7` | `LoadManagement` | Gestiones de cobranza |
| `8` | `LoadDemographic` | Datos demográficos (teléfonos, emails) |
| `9` | `LoadStrategy` | Estrategias de cobranza |

> Los tipos disponibles varían por módulo. Consultar la `LoadFactory` de cada cartera para los valores exactos.

---

### GET `/{cartera}/download_error/{id}/`

Descarga el archivo CSV con los registros que fallaron en el proceso de cargue.

**Parámetros de ruta:**

| Campo | Descripción |
|---|---|
| `id` | ID del registro de upload |

---

### GET `/{cartera}/downlaod_file/{id}/`

Descarga el archivo original que fue cargado.

---

### GET `/{cartera}/pending_process/`

Verifica si hay procesos de cargue en ejecución para la cartera.

---

### POST `/cartera_propia/pay/`

Endpoint especial para procesamiento de pagos directos (ACH / pago sin acuerdo). Solo disponible en `cartera_propia`.

---

### GET `/cartera_propia/etl_oracle/`

Importa datos de contacto (teléfonos, direcciones, emails) desde Oracle. Solo disponible en `cartera_propia`.

---

## Colección Postman

El archivo `SOUL ETL.postman_collection.json` en la raíz del proyecto contiene ejemplos de todas las peticiones. Importarlo en Postman para facilitar las pruebas.

---

## Repositorio

[Azure DevOps – miosv2-etl](https://dev.azure.com/MontecheloPipelines/SquadMiosV2-old/_git/miosv2-etl)

Rama base: `master`. Flujo: `feature/nombre_rama` → PR → merge a `master`.

---

## 📄 Licencia

**© 2026 MONTECHELO S.A.S - Todos los derechos reservados**
