# Salva uma cópia completa do banco do Supabase em backups/ e mantém as 30 mais recentes.
$ErrorActionPreference = 'Stop'
$root = Resolve-Path (Join-Path $PSScriptRoot '..\..')
Set-Location $root
. (Join-Path $PSScriptRoot 'ler-conexao.ps1')

$folder = Join-Path $root 'backups'
New-Item -ItemType Directory -Force $folder | Out-Null
$name = "supabase-$(Get-Date -Format 'yyyy-MM-dd-HHmmss').dump"
$env:TARGET_URL = Read-SupabaseUrl $root
try {
    # O pg_dump precisa ser da mesma versão do servidor ou mais novo.
    docker run --rm -e TARGET_URL -v "${folder}:/backups" postgres:18-alpine sh -c "pg_dump `"`$TARGET_URL`" -n public -Fc --no-owner --no-privileges -f /backups/$name.parcial && mv /backups/$name.parcial /backups/$name"
    if ($LASTEXITCODE -ne 0) { throw 'O backup falhou.' }
}
finally {
    Remove-Item Env:TARGET_URL -ErrorAction SilentlyContinue
    Remove-Item (Join-Path $folder "$name.parcial") -ErrorAction SilentlyContinue
}
Get-ChildItem $folder -Filter 'supabase-*.dump' | Sort-Object Name -Descending | Select-Object -Skip 30 | Remove-Item
Write-Host "Backup salvo em backups\$name"
