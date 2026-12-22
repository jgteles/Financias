# Copia os dados do banco local (Docker) para um projeto NOVO do Supabase.
# Lê SUPABASE_DB_URL do arquivo .env.supabase (session pooler, porta 5432). O banco local não muda.
# O PowerShell envia cada comando com CR no fim; o ' #' final o transforma em comentário.
$ErrorActionPreference = 'Stop'
$root = Resolve-Path (Join-Path $PSScriptRoot '..\..')
Set-Location $root
. (Join-Path $PSScriptRoot 'ler-conexao.ps1')

$env:TARGET_URL = Read-SupabaseUrl $root
$env:DATABASE_URL = $env:TARGET_URL
try {
    $sql = 'psql "$TARGET_URL" -v ON_ERROR_STOP=1 -Atc "select count(*) from information_schema.tables where table_schema = ''public''" #'
    $tables = ($sql | docker compose exec -T -e TARGET_URL postgres sh) | Select-Object -Last 1
    if ($LASTEXITCODE -ne 0) { throw 'Não foi possível conectar ao Supabase. Confira o .env.supabase.' }
    if ($tables.Trim() -ne '0') { throw "O banco de destino já tem $($tables.Trim()) tabelas. Nada foi copiado; use um projeto vazio." }

    Write-Host 'Copiando os dados...'
    $copy = 'set -e; f=$(mktemp); trap "rm -f $f" EXIT; pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc --no-owner --no-privileges -f "$f"; pg_restore --no-owner --no-privileges --exit-on-error --single-transaction -d "$TARGET_URL" "$f" #'
    $copy | docker compose exec -T -e TARGET_URL postgres sh
    if ($LASTEXITCODE -ne 0) { throw 'A cópia falhou e foi desfeita. Nada ficou pela metade no Supabase.' }

    Write-Host 'Fechando a API pública do Supabase e conferindo as migrations...'
    docker compose exec -T -e DATABASE_URL backend python manage.py createcachetable django_cache
    if ($LASTEXITCODE -ne 0) { throw 'Os dados foram copiados, mas a tabela de tentativas não foi criada.' }
    docker compose exec -T -e DATABASE_URL backend python manage.py migrate --noinput
    if ($LASTEXITCODE -ne 0) { throw 'Os dados foram copiados, mas a API pública pode estar aberta. Rode a etapa de migrations de novo.' }

    Write-Host 'Comparando as quantidades...'
    $count = 'q="select ''usuarios'', count(*) from users_user union all select ''contas'', count(*) from accounts_bankaccount union all select ''movimentacoes'', count(*) from transactions_banktransaction union all select ''investimentos'', count(*) from investments_investment"; echo "local:"; psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -At -F ": " -c "$q"; echo "supabase:"; psql "$TARGET_URL" -At -F ": " -c "$q" #'
    $count | docker compose exec -T -e TARGET_URL postgres sh
    Write-Host 'Pronto.'
}
finally {
    Remove-Item Env:TARGET_URL, Env:DATABASE_URL -ErrorAction SilentlyContinue
}
