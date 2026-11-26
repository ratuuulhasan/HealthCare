$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    $python = Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
    if (-not (Test-Path -LiteralPath $python)) {
        throw 'Create the virtual environment and install requirements.txt as described in README.md.'
    }
    $cluster = Join-Path $PSScriptRoot '.pgdata'
    if ((Test-Path -LiteralPath $cluster) -and (Test-Path -LiteralPath '.env')) {
        $portSetting = Select-String -LiteralPath '.env' -Pattern '^PGPORT=55439$' -Quiet
        $hostSetting = Select-String -LiteralPath '.env' -Pattern '^PGHOST=127\.0\.0\.1$' -Quiet
        if ($portSetting -and $hostSetting) {
            $pg = Get-Command pg_ctl.exe -ErrorAction Stop
            & $pg.Source -D $cluster status *> $null
            if ($LASTEXITCODE -ne 0) {
                & $pg.Source -D $cluster -l (Join-Path $PSScriptRoot '.pglog') -o '-p 55439 -h 127.0.0.1' start
                if ($LASTEXITCODE -ne 0) { throw 'PostgreSQL startup failed. See .pglog.' }
            }
        }
    }
    & $python manage.py migrate
    if ($LASTEXITCODE -ne 0) { throw 'Database migration failed.' }
    & $python manage.py runserver 127.0.0.1:8000
} finally {
    Pop-Location
}
