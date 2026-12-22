function Read-SupabaseUrl($root) {
    $file = Join-Path $root '.env.supabase'
    if (-not (Test-Path $file)) { throw 'Crie o arquivo .env.supabase com a linha SUPABASE_DB_URL=<conexão do session pooler>.' }
    $line = Get-Content $file | Where-Object { $_ -match '^\s*SUPABASE_DB_URL\s*=' } | Select-Object -First 1
    $url = ($line -replace '^\s*SUPABASE_DB_URL\s*=\s*', '').Trim().Trim('"').Trim("'")
    if ($url -notmatch '^postgres(ql)?://') { throw 'SUPABASE_DB_URL está vazia ou não é uma conexão do Postgres.' }
    # Sem isto, a conexão poderia cair para uma versão sem criptografia.
    if ($url -notmatch 'sslmode=') { $url += $(if ($url.Contains('?')) { '&' } else { '?' }) + 'sslmode=require' }
    return $url
}
