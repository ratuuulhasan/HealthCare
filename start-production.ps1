param(
    [ValidateRange(1024, 65535)][int]$Port = 8080,
    [ValidateRange(1, 32)][int]$Threads = 4,
    [switch]$CheckOnly
)
$ErrorActionPreference = 'Stop'
$previousEnvironment = $env:DJANGO_ENV
Push-Location $PSScriptRoot
try {
    $python = Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
    $waitress = Join-Path $PSScriptRoot '.venv/Scripts/waitress-serve.exe'
    if (-not (Test-Path -LiteralPath $python) -or -not (Test-Path -LiteralPath $waitress)) {
        throw 'Install requirements in .venv before starting production.'
    }
    $env:DJANGO_ENV = 'production'
    & $python manage.py check --deploy --fail-level ERROR
    if ($LASTEXITCODE -ne 0) { throw 'Django deployment checks failed.' }
    & $python manage.py migrate --check
    if ($LASTEXITCODE -ne 0) { throw 'Apply reviewed database migrations before starting.' }
    & $python manage.py launch_readiness
    if ($LASTEXITCODE -ne 0) { throw 'Complete production configuration before starting.' }
    if (-not $CheckOnly) {
        & $python manage.py collectstatic --noinput
        if ($LASTEXITCODE -ne 0) { throw 'Static asset collection failed.' }
        # Bind only to loopback; the separately configured TLS proxy handles public traffic.
        & $waitress "--listen=127.0.0.1:$Port" "--threads=$Threads" 'config.wsgi:application'
        if ($LASTEXITCODE -ne 0) { throw 'Application server exited with an error.' }
    }
} finally {
    $env:DJANGO_ENV = $previousEnvironment
    Pop-Location
}
