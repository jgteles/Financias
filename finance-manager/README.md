# Finance Manager

Fundação de uma plataforma multiusuário de gestão financeira pessoal em português brasileiro. Esta fase implementa a arquitetura base e autenticação; integrações bancárias, Open Finance, IA e módulos financeiros completos ficam para etapas posteriores.

## Tecnologias

- Backend: Python 3.12, Django, Django REST Framework, Simple JWT, drf-spectacular, PostgreSQL, Celery e Redis.
- Web: React, Vite, TypeScript, Tailwind CSS, React Router, Axios, TanStack Query, React Hook Form e Zod.
- Mobile: React Native, Expo e TypeScript.
- Infraestrutura: Docker Compose.

## Arquitetura

O projeto utiliza monorepositório. O backend organiza responsabilidades em apps Django independentes, compartilhando settings e serviços comuns. A API começa em `/api/v1/`. O usuário customizado usa o e-mail como identificador de login e mantém o `username` herdado da estrutura do Django.

### Estrutura

```text
finance-manager/
├── backend/
│   ├── apps/users/
│   ├── apps/{banking,accounts,transactions,investments,categories,budgets,analytics,ai_assistant,notifications,automations}/
│   ├── config/
│   ├── Dockerfile
│   ├── manage.py
│   └── requirements.txt
├── frontend/web/
├── mobile/app/
├── packages/shared/
├── infrastructure/docker/
├── docker-compose.yml
├── .env.example
└── README.md
```

## Requisitos

- Docker Engine e Docker Compose.
- Opcional: Node.js 20+ e Python 3.12+ para execução fora do Docker.

## Configuração

Copie as variáveis de exemplo:

```bash
cp .env.example .env
```

Não versionar o `.env`. Gere uma chave segura em ambientes compartilhados e use credenciais próprias. Para testar Pluggy, preencha apenas `PLUGGY_CLIENT_ID` e `PLUGGY_CLIENT_KEY` no `.env`; mantenha `PLUGGY_ENVIRONMENT=sandbox` enquanto estiver validando. `PLUGGY_WEBHOOK_SECRET` é opcional e deve ser configurado quando o webhook estiver protegido por assinatura.

## Executar com Docker

Na raiz do projeto:

```bash
docker compose up --build
```

Serviços:

- Web: http://localhost:5173
- API: http://localhost:8001
- Swagger: http://localhost:8001/api/v1/docs/
- Schema: http://localhost:8001/api/v1/schema/
- PostgreSQL: localhost:5432
- Redis: localhost:6379

O backend executa migrations automaticamente antes de iniciar em desenvolvimento.

## Migrations

```bash
docker compose exec backend python manage.py makemigrations
docker compose exec backend python manage.py migrate
```

## Testes

```bash
docker compose exec backend python manage.py test
```

## Endpoints da fase 1

| Método | Endpoint | Acesso |
|---|---|---|
| POST | `/api/v1/auth/register/` | Público |
| POST | `/api/v1/auth/login/` | Público |
| POST | `/api/v1/auth/refresh/` | Público |
| POST | `/api/v1/auth/logout/` | Autenticado |
| GET/PATCH | `/api/v1/auth/profile/` | Autenticado |
| POST | `/api/v1/auth/password/change/` | Autenticado |
| POST | `/api/v1/banking/connect-token/` | Autenticado |
| GET | `/api/v1/banking/connections/` | Autenticado |
| POST | `/api/v1/banking/connections/complete/` | Autenticado |
| GET/DELETE | `/api/v1/banking/connections/{id}/` (DELETE apaga a conta e seus dados) | Autenticado |
| POST | `/api/v1/banking/connections/{id}/disconnect/` (mantém os dados) | Autenticado |
| POST | `/api/v1/banking/connections/{id}/sync/` | Autenticado |
| POST | `/api/v1/banking/webhooks/pluggy/` | Pluggy/webhook |
| GET | `/api/v1/transactions/` (`account`, `start`, `end`; sem `start`, só as 500 mais recentes; `is_internal_transfer` marca transferências entre duas contas cadastradas, que ficam fora dos totais) | Autenticado |
| PATCH | `/api/v1/transactions/{id}/` (`custom_category`; vazio volta para a categoria do banco) | Autenticado |
| GET | `/api/v1/investments/` (`type`, `asset_class`, `connection`) | Autenticado |
| GET | `/api/v1/investments/summary/` | Autenticado |
| GET | `/api/v1/investments/profitability/` (`period`, `method`, `investment_id`, `asset_class`) | Autenticado |
| GET | `/api/v1/investments/snapshots/` (`period`, `investment_id`, `asset_class`) | Autenticado |
| GET | `/api/v1/investments/{id}/` | Autenticado |
| GET | `/api/v1/investments/{id}/transactions/` | Autenticado |
| POST | `/api/v1/investments/sync/` (`full`) | Autenticado |
| POST | `/api/v1/investments/import/b3/` (`file`, `connection`, `institutions`, `confirm`) | Autenticado |

## Investimentos e rentabilidade

As regras de cálculo, as decisões sobre rendimentos e as limitações dos dados estão em [`backend/apps/investments/README.md`](backend/apps/investments/README.md).

O serviço `celery-beat` consulta a Pluggy às 22:15 e registra os snapshots às 23:30 (America/Manaus). Para executar manualmente:

```bash
docker compose exec backend python manage.py capture_snapshots
```

## Usar como aplicativo no iPhone

O site é instalável (PWA): ícone próprio e tela cheia, sem loja. O Vite repassa `/api` ao backend, então site e API saem pelo mesmo endereço.

Para usar fora de casa, o acesso é pelo Tailscale, uma rede privada entre os seus aparelhos. O computador precisa estar ligado, sem suspender e com o Docker rodando.

1. Instale o Tailscale no computador e no iPhone, com a mesma conta.
2. No computador, em um terminal de administrador, rode `tailscale serve --bg 5173`. O comando mostra o endereço `https://<computador>.<rede>.ts.net`.
3. No iPhone, com o Tailscale ligado, abra esse endereço no Safari e use Compartilhar > Adicionar à Tela de Início.

Não use `tailscale funnel`: ele publica o endereço na internet aberta, e este ambiente é de desenvolvimento.

## Publicar na Vercel e no Supabase

O app funciona com o computador desligado: site, API e tarefas na Vercel, banco no Supabase. O Docker continua sendo o ambiente de desenvolvimento e não muda.

| Docker | Nuvem |
|---|---|
| Vite e `/api` pelo proxy | `vercel.json`: site e API no mesmo endereço |
| Celery e Redis | Vercel Queues (`config/jobs.py` e `config/queue_worker.py`) |
| `celery-beat` | Vercel Cron (`config/cron.py`): sincroniza entre 21h e 22h e registra o dia entre 23h e 0h (Manaus) |
| PostgreSQL local | Supabase |

As tarefas continuam com `@shared_task` e `.delay()`; `JOB_BACKEND` escolhe para onde vão. Os serviços e as filas da Vercel estão em beta.

### 1. Supabase

1. Crie um projeto na região South America (São Paulo) e guarde a senha do banco.
2. Em Data API, desative a API. As migrations também retiram o acesso dela às tabelas, como segunda proteção.
3. Em Connect, copie a conexão **Session pooler** (porta 5432) para um arquivo `.env.supabase`, que o Git ignora:

   ```text
   SUPABASE_DB_URL=postgresql://postgres.<projeto>:<senha>@<servidor>.pooler.supabase.com:5432/postgres
   ```

   Se a senha tiver símbolos, use a forma codificada para URL (`@` vira `%40`, por exemplo).
4. Com o Docker ligado, copie os dados. O script recusa um banco que não esteja vazio e não altera o local:

   ```powershell
   powershell -ExecutionPolicy Bypass -File infrastructure\supabase\migrar-dados.ps1
   ```

### 2. Vercel

1. Importe o repositório do GitHub e escolha `finance-manager` como **Root Directory**.
2. Cadastre as variáveis, só no ambiente **Production**, antes do primeiro deploy:

   | Variável | Valor |
   |---|---|
   | `DJANGO_SETTINGS_MODULE` | `config.settings.vercel` |
   | `DATABASE_URL` | conexão **Transaction pooler** do Supabase (porta 6543) |
   | `SECRET_KEY` | texto aleatório novo, com 50 caracteres ou mais |
   | `CRON_SECRET` | outro texto aleatório, só letras e números |
   | `PLUGGY_CLIENT_ID`, `PLUGGY_CLIENT_KEY`, `PLUGGY_ENVIRONMENT` | os mesmos do `.env` |
   | `SIGNUP_ALLOWED_EMAILS` | e-mails que podem criar conta, separados por vírgula |
   | `PLUGGY_WEBHOOK_SECRET` | opcional; sem ele, os avisos da Pluggy são recusados |

3. Faça o deploy. O build de produção aplica as migrations; as prévias não tocam no banco.
4. Entre com a sua conta atual, sincronize uma vez e adicione o novo endereço à Tela de Início.

Depois de migrar, use só um dos dois ambientes para conectar ou remover contas: eles têm bancos separados, mas compartilham as mesmas conexões na Pluggy.

### 3. Backup

O plano gratuito do Supabase não inclui backup. Este comando salva uma cópia em `backups/`, fora do Git, e mantém as 30 mais recentes. A cópia não é criptografada:

```powershell
powershell -ExecutionPolicy Bypass -File infrastructure\supabase\backup.ps1
```

### Segurança em produção

- Cadastro só para os e-mails de `SIGNUP_ALLOWED_EMAILS`. Não há confirmação por e-mail, então retire o endereço da lista depois que a pessoa criar a conta.
- Até 10 tentativas de acesso por hora para cada e-mail e 20 para cada endereço de rede.
- Sem `SECRET_KEY` forte o app não inicia, e a documentação da API fica fechada.

## Execução local sem Docker

Backend:

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Sem `DATABASE_URL`, o backend usa SQLite apenas para desenvolvimento local rápido.

Web:

```bash
cd frontend/web
npm install
npm run dev
```

Mobile:

```bash
cd mobile/app
npm install
npx expo start
```

## Decisões arquiteturais

- Aplicativos Django separados por responsabilidade e configuração central compartilhada.
- E-mail único como login, com token JWT e refresh token com blacklist.
- Erros padronizados pela API e validação em serializers e formulários web.
- Rotas privadas protegidas no React Router.
- Dashboard sem dados financeiros simulados; indicadores não disponíveis são apresentados como estados vazios.
- Nenhuma credencial bancária é armazenada no sistema. A integração Pluggy usa apenas os IDs/configurações do provedor em variáveis de ambiente.
- Segredos por variáveis de ambiente e arquivos `.env` fora do versionamento.
