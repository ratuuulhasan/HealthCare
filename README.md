# Best Doctor Bangladesh

A server-rendered Django and PostgreSQL rebuild of bestdoctor.com.bd. The directory supports Bengali content, moderated listings, hospital and specialty discovery, chamber schedules and appointment requests. The implementation and outstanding parity work are tracked in [docs/PROGRESS.md](docs/PROGRESS.md).

## Local setup on Windows

For this prepared workspace, open PowerShell here and run `.\start.ps1`. It checks the workspace PostgreSQL instance, applies migrations, and starts Django at http://127.0.0.1:8000/. To prepare another machine, use the steps below.

Install Python 3.13 and PostgreSQL. Create an application database and a database login that owns it. Copy .env.example to .env and configure its PG variables and secret. The current checkout has an isolated development database on 127.0.0.1 port 55439, with credentials in its local .env. Keep .env and .pgdata private.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Visit http://127.0.0.1:8000/. Django admin is at /admin/, the signed-in dashboard is at /dashboard/, and operational management is at /operations/. An administrator can grant granular model permissions to staff through Django groups. Superusers have all permissions. The role field describes a user's directory role. Staff status and Django permissions govern privileged actions.

To restart the isolated development PostgreSQL instance after reboot, from this workspace run:

```powershell
& 'C:\Program Files\PostgreSQL\19\bin\pg_ctl.exe' -D .pgdata -l .pglog -o '-p 55439 -h 127.0.0.1' start
```

## Local data and testing

On an empty development directory, `python manage.py load_reference_demo` loads six screenshot-derived listings and the source artwork. The command refuses to run against a populated directory or with production settings. Blank credentials, review scores and verification badges are never inferred. Console email in development prints activation, reset and newsletter links to the local terminal.

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test tests
python manage.py spectacular --validate --file schema.yml
```

The PostgreSQL test user needs CREATEDB for Django's separate test database. A disposable SQLite smoke environment is available with DEBUG enabled and LOCAL_SQLITE=1. PostgreSQL is the default.

## API

Browse /api/v1/ for public and authenticated resources. Interactive OpenAPI documentation is at /api/docs/ and the schema is at /api/schema/. Private endpoints support signed-in sessions and DRF tokens. Create an authorized token via Django admin or `python manage.py drf_create_token USERNAME`. Send `Authorization: Token <token>` over HTTPS. The doctor list accepts the same query parameters as the HTML directory. Appointments start pending and require a chamber decision.

## Migration and deployment

See [migration instructions](docs/MIGRATION.md), [deployment instructions](docs/DEPLOYMENT.md), [website audit](docs/WEBSITE_AUDIT.md) and [implementation status](docs/PROGRESS.md). The project contains no production merchant configuration.

