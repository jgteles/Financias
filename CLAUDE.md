# Finance Manager: guia do projeto

App de finanças pessoais em português brasileiro. O código fica em `finance-manager/`: API Django em `backend/`, site React em `frontend/web/`.

As skills de design vêm da coleção web-design de [MengTo/Skills](https://github.com/MengTo/Skills) e ficam em `~/.claude/skills`. A estrutura deste guia segue o `CLAUDE.md` desse repositório.

## O que fazer aqui

- Melhorar as telas do app, que hoje são login, cadastro, painel, contas, gastos e investimentos.
- Criar páginas de divulgação, como uma landing page.
- Manter a API e as regras de cálculo. Leia `backend/apps/investments/README.md` antes de mexer em rentabilidade.

## Contrato do front-end

- React 18, Vite, TypeScript, Ant Design 6 e Recharts. Textos da interface em português.
- As cores ficam em `src/styles.css` e em `src/theme.ts`. Mude os dois juntos.
- O visual atual é escuro, com amarelo `#ffde21` e fonte Hanken Grotesk. Preserve isso, a menos que o usuário peça um redesign.
- O projeto não usa Tailwind, GSAP, Lenis nem Three.js. Traduza os exemplos das skills para o CSS do projeto e pergunte antes de instalar uma dependência.

## Qual skill usar

Escolha a skill mais específica para o pedido. Por página, use uma skill de estrutura, no máximo uma de estilo e um ou dois efeitos. Skills de estilo trazem paletas próprias que brigam entre si e com o visual do app.

| Momento | Skill |
| --- | --- |
| Estrutura e texto de uma landing page | `landing-page` |
| Landing page com o app como prova central | `product-proof-saas` |
| Mostrar o app funcionando dentro da página | `html-demo` |
| Site com muito movimento e direção de arte | `build-awwwards-quality-sites` |
| Página de preços | `pricing-page` |
| Decidir duração, curva e coreografia das animações | `animation-systems` |
| Elementos que aparecem ao rolar | `animation-on-scroll` |
| Título revelado palavra por palavra | `staggered-word-reveal` |
| História do produto que avança com a rolagem | `gsap-scrolltrigger-storytelling` |
| Explicar um processo em etapas | `scroll-progress-timeline` |
| Escrever ou depurar GSAP | `gsap` |
| Cena 3D | `threejs` |
| Estilo escuro próximo ao do app | `framed-tech-dark-border-gradient` |

- Nas telas internas do app, mexa pouco: leitura rápida e consistência vêm antes de efeito. WebGL, cursores animados e rolagem cinematográfica são só para páginas de divulgação.
- `image-to-code` foi escrita para o Codex e começa gerando imagens. Use só se o usuário pedir pelo nome.
- Outras skills da coleção podem ser usadas quando o pedido citar o efeito ou o estilo delas.

## Estilo

- Escreva de forma prática, direta e fácil de percorrer.
- Prefira limites e valores definidos: durações, espaçamento, hierarquia.
- Sem enrolação.

## Segurança

- Não inclua segredos, chaves de API nem tokens. O `.env` não é versionado.
- Não use dados financeiros reais do usuário em telas de exemplo, capturas ou landing pages. Use dados fictícios.
- Não invente depoimentos, clientes nem números de resultado.

## Fluxo sugerido

1. Identifique a skill mais específica e leia o `SKILL.md` dela.
2. Leia a tela e os componentes que vão mudar.
3. Faça mudanças pequenas.
4. Respeite `prefers-reduced-motion` em toda animação e confira a página no celular e no desktop.
5. Rode `npm run build` em `finance-manager/frontend/web`. Se mexeu na API, rode também `docker compose exec backend python manage.py test` em `finance-manager`.

## Git

Trabalhe direto na pasta principal, sem worktree nem branch nova. Commit e push são do usuário.

---

### Run the self-hosted runner setup walkthrough

Source: https://code.claude.com/docs/en/cli-reference

Starts a runner process that registers this machine or container with a self-hosted environment and hosts Claude Code cloud sessions on your infrastructure. `setup` provides a guided operator walkthrough. Requires Claude Code v2.1.224 or later.

```bash
claude self-hosted-runner setup
```

--------------------------------

### Install a private registry package with with-network-secrets

Source: https://code.claude.com/docs/en/cloud-environments

Use this setup script to install a tool from a company registry using a network secret for npm.example.com. The script checks for with-network-secrets first because some sessions start without it. If skipped, ask Claude to run the install command in the session without with-network-secrets.

```bash
#!/bin/bash
if command -v with-network-secrets; then
  with-network-secrets npm install -g @example/cli --registry https://npm.example.com
fi
```

--------------------------------

### Run Setup and SessionStart hooks then exit with --init-only

Source: https://code.claude.com/docs/en/cli-reference

Runs Setup and SessionStart hooks, then exits without starting a conversation.

```bash
claude --init-only
```

--------------------------------

### Update README with installation instructions

Source: https://code.claude.com/docs/en/quickstart

Use this prompt to ask Claude to update the README with installation instructions. It is part of the quickstart workflow for testing common workflows.

```text
update the README with installation instructions
```

--------------------------------

### Install a plugin by name from a marketplace

Source: https://code.claude.com/docs/en/plugins/host-marketplace

Users install a plugin by its entry's name and the top-level name in your marketplace.json. The example installs code-formatter from your-marketplace.

```text
/plugin install code-formatter@your-marketplace
```

--------------------------------

### Install a plugin from a marketplace with project scope

Source: https://code.claude.com/docs/en/plugins/loading

Run this shell command from the project directory to install a plugin that is enabled in `.claude/settings.json` but not yet installed on your machine. Use the plugin's key from `enabledPlugins` as `<name>@<marketplace>`. After installing, run `/reload-plugins` or start a new session to load it.

```shell
claude plugin install <name>@<marketplace> --scope project
```

--------------------------------

### Set proxy variables and run installer on macOS/Linux

Source: https://code.claude.com/docs/en/troubleshoot-install

If you're behind a corporate proxy, set HTTP_PROXY and HTTPS_PROXY to your proxy's address before installing. This example sets both variables, then runs the installer through your proxy.

```bash
export HTTP_PROXY=http://proxy.example.com:8080
export HTTPS_PROXY=http://proxy.example.com:8080
curl -fsSL https://claude.ai/install.sh | bash
```

--------------------------------

### Install ShellCheck with apt in a setup script

Source: https://code.claude.com/docs/en/cloud-environments

Use this Bash setup script to install ShellCheck, which is not pre-installed. Scripts run as root on Ubuntu 24.04, so apt install works. The script must exit zero and finish within five minutes.

```bash
#!/bin/bash
apt update && apt install -y shellcheck
```

--------------------------------

### Start self-hosted runner with --use-anthropic-git-proxy

Source: https://code.claude.com/docs/en/self-hosted-environments-deploy

Run this on the runner host to start the quickstart's runner with the Anthropic git proxy enabled. Requires Claude Code v2.1.267 or later, git 2.32 or later, and --capacity 1 (the default); the runner refuses to start otherwise. At startup it prints 'Registering as opted in to Anthropic-managed git (--use-anthropic-git-proxy)'.

```bash
claude self-hosted-runner --environment-secret-file '/etc/claude/environment-secret' --base-dir '<writable-dir>' --use-anthropic-git-proxy
```

--------------------------------

### startup() usage example

Source: https://code.claude.com/docs/en/agent-sdk/typescript

Call startup() early, for example on application boot, then call .query() on the returned handle once a prompt is ready. This moves subprocess spawn and initialization out of the critical path.

```typescript
import { startup } from "@anthropic-ai/claude-agent-sdk";

// Pay startup cost upfront
const warm = await startup({ options: { maxTurns: 3 } });

// Later, when a prompt is ready, this is immediate
for await (const message of warm.query("What files are here?")) {
  console.log(message);
}
```

--------------------------------

### Enable sandbox with autoAllowBashIfSandboxed and network allowLocalBinding

Source: https://code.claude.com/docs/en/agent-sdk/typescript

Example of using query() with sandbox enabled, autoAllowBashIfSandboxed set to true, and network allowLocalBinding. Wrap the loop in a try block to handle errors when the sandbox can't start.

```typescript
import { query } from "@anthropic-ai/claude-agent-sdk";

try {
  for await (const message of query({
    prompt: "Build and test my project",
    options: {
      sandbox: {
        enabled: true,
        autoAllowBashIfSandboxed: true,
        network: {
          allowLocalBinding: true
        }
      }
    }
  })) {
    if ("result" in message) console.log(message.result);
  }
} catch (error) {
  // A single-shot query() throws after yielding an error result,
  // such as when the sandbox can't start (failIfUnavailable defaults to true).
  console.log(`Session ended with an error: ${error}`);
}
```

--------------------------------

### Example prompt.md with frontmatter limits and allowed tools

Source: https://code.claude.com/docs/en/plugin-evals

Replace the placeholder body with a request one of your skills should handle, phrased as a user would type it. Each run starts in an empty working directory, so include anything the task needs in the prompt or set up the workspace first.

```markdown
---
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
---

Write me a commit message for this change: I renamed getUser to fetchUser and updated the three call sites.
```

--------------------------------

### Install MCP SDK and zod for webhook channel project

Source: https://code.claude.com/docs/en/channels-reference

Create a new project directory and install the MCP SDK and zod, which the permission relay examples import directly. Uses Bun as the runtime.

```bash
mkdir webhook-channel && cd webhook-channel
bun add @modelcontextprotocol/sdk zod
```

--------------------------------

### Set proxy variables and run installer on Windows PowerShell

Source: https://code.claude.com/docs/en/troubleshoot-install

If you're behind a corporate proxy, set HTTP_PROXY and HTTPS_PROXY to your proxy's address before installing. This example sets both variables, then runs the installer through your proxy.

```powershell
$env:HTTP_PROXY = 'http://proxy.example.com:8080'
$env:HTTPS_PROXY = 'http://proxy.example.com:8080'
irm https://claude.ai/install.ps1 | iex
```

--------------------------------

### Install TypeScript language server binary with npm

Source: https://code.claude.com/docs/en/plugins/code-intelligence

Use this npm command to install the TypeScript language server binary. After installation, confirm the binary is on the PATH of the shell you start claude from.

```shell
npm install -g typescript-language-server typescript
```

--------------------------------

### Run Setup hooks with init matcher using --init

Source: https://code.claude.com/docs/en/cli-reference

Runs Setup hooks with the init matcher before the session. Print mode only.

```bash
claude -p --init "query"
```

--------------------------------

### Example project instructions for a payments API project

Source: https://code.claude.com/docs/en/claude-projects

Use as a template for the brief every new thread starts from. Covers the project's goal, branching and PR conventions, required test and lint commands, what to do when dependencies are missing, and actions that need approval.

```text
This project holds p95 latency for the payments API under 200 ms: profiling, query and caching fixes, and the dependency upgrades that come with them, in the payments-api repository.

- Branch from main and open one draft pull request per thread.
- Before you call work done, run `make test` and `make lint` and paste the summary lines in your final message.
- If you can't reach something you need, such as a repository, a secret, an API, or a connector, say exactly what's missing in your first message and stop. Don't substitute, mock, or guess.
- Don't merge, force-push, or change CI configuration without asking me in the thread.
```

--------------------------------

### Add a local marketplace with claude plugin marketplace add

Source: https://code.claude.com/docs/en/plugins/publish

Run in your shell to add a local marketplace that lists the plugin, then install the plugin from it and start a session to confirm it loads.

```shell
claude plugin marketplace add ./path-to-marketplace
```

--------------------------------

### Run the Python weather tool example with pip

Source: https://code.claude.com/docs/en/agent-sdk/custom-tools

Activate the virtual environment where you installed the SDK, then run weather.py from your terminal.

```bash
python weather.py
```

--------------------------------

### Configure plugins with relative and absolute paths

Source: https://code.claude.com/docs/en/agent-sdk/typescript

Example showing how to pass an array of plugin configurations to the `plugins` option. Use relative paths for plugins resolved against `cwd` at session start, or absolute paths for plugins loaded mid-session.

```typescript
plugins: [
  { type: "local", path: "./my-plugin" },
  { type: "local", path: "/absolute/path/to/plugin" }
];
```

--------------------------------

### SetupHookInput

Source: https://code.claude.com/docs/en/agent-sdk/typescript

Hook input for setup events. Contains a trigger field indicating whether the setup is for initialization or maintenance.

```APIDOC
## SetupHookInput

### Description
Hook input for setup events.

### Type Definition
```typescript
type SetupHookInput = BaseHookInput & {
  hook_event_name: "Setup";
  trigger: "init" | "maintenance";
};
```
```

--------------------------------

### Print installation diagnostics with claude doctor

Source: https://code.claude.com/docs/en/cli-reference

Print read-only installation and settings diagnostics from the terminal without starting a session, including install health, settings-file validation errors, and Remote Control eligibility. For the in-session setup checkup that can also apply fixes, run /doctor.

```bash
claude doctor
```

--------------------------------

### Create a project folder

Source: https://code.claude.com/docs/en/agent-sdk/quickstart

Create a new directory for the quickstart. The SDK runs from any folder and has access to files in that directory and its subdirectories by default.

```bash
mkdir my-agent
cd my-agent
```

--------------------------------

### Pin minimumVersion with autoUpdatesChannel stable in ~/.claude/settings.json

Source: https://code.claude.com/docs/en/setup

Set minimumVersion to your current version alongside autoUpdatesChannel "stable" to move a native installation to the stable channel without a downgrade. Background auto-updates and claude update refuse to install any version below the minimum. Run claude --version to get the number at the start of the output.

```json
{
  "autoUpdatesChannel": "stable",
  "minimumVersion": "2.1.323"
}
```

--------------------------------

### Install a plugin from a marketplace in your shell

Source: https://code.claude.com/docs/en/plugins/mods/overview

Run this shell command to install a plugin named `token-chart` from a marketplace named `your-org`.

```shell
claude plugin install token-chart@your-org
```

--------------------------------

### Install httpx with pip

Source: https://code.claude.com/docs/en/agent-sdk/custom-tools

Install the httpx package using pip. Required for Python examples on this page that make HTTP requests.

```bash
pip install httpx
```

--------------------------------

### Install a plugin from the shell with claude plugin install

Source: https://code.claude.com/docs/en/plugins/install

Run in your shell to install a plugin without starting a Claude Code session, for example from a setup script. Installs to user scope by default; pass --scope project or --scope local to change it. Start a new session or run /reload-plugins to load the plugin.

```bash
claude plugin install formatter@your-org --scope project
```

--------------------------------

### Load a plugin directory for one session with claude --plugin-dir

Source: https://code.claude.com/docs/en/plugins/mods/create

Start Claude Code with the --plugin-dir flag to load a plugin directory for one session without installing it. Use this to try the first-mod example.

```bash
claude --plugin-dir ./first-mod
```

--------------------------------

### Install curl and gnupg for apt key verification

Source: https://code.claude.com/docs/en/setup

Fresh Debian and Ubuntu installations may not include curl or gpg. Run this if either command reports 'command not found' during the apt setup.

```bash
sudo apt install curl gnupg
```

--------------------------------

### Share a plugin install link for the code-review plugin

Source: https://code.claude.com/docs/en/vs-code-settings

Opening this `install-plugin` URL launches or focuses VS Code, opens the chat panel, and opens the plugins dialog on the plugin's scope choice. Nothing installs until the person picks a scope; if the marketplace isn't configured, the dialog first asks them to add it. Replace the `plugin` and `marketplace` values with your plugin's.

```text
vscode://anthropic.claude-code/install-plugin?plugin=code-review&marketplace=anthropics/claude-plugins-official
```

--------------------------------

### Ask Claude to plan a personal budget tracker

Source: https://code.claude.com/docs/en/terminal-guide

Use this prompt to have Claude explain things, help you learn, or plan out a project. If you don't have a project yet, Claude can help you start a new one.

```text
I want to build a personal budget tracker. What would I need?
```

--------------------------------

### Install the Agent SDK for Python (uv)

Source: https://code.claude.com/docs/en/agent-sdk/quickstart

Install uv, a fast Python package manager that handles virtual environments automatically. Then initialize a project and add the SDK.

```bash
uv init
uv add claude-agent-sdk
```

--------------------------------

### Install the Agent SDK for TypeScript (new project)

Source: https://code.claude.com/docs/en/agent-sdk/quickstart

Initialize a new Node.js project, set type to module for top-level await, and install the Agent SDK and tsx. npm prints 'added N packages' when the install succeeds.

```bash
npm init -y
npm pkg set type=module
npm install @anthropic-ai/claude-agent-sdk
npm install --save-dev tsx
```

--------------------------------

### Install a Plugin from a Marketplace with claude plugin install

Source: https://code.claude.com/docs/en/plugins/publish

Users install the plugin from the added marketplace by name.

```shell
claude plugin install deploy-helper@your-marketplace
```

--------------------------------

### SDKPluginInstallMessage

Source: https://code.claude.com/docs/en/agent-sdk/typescript

Plugin installation progress event emitted when CLAUDE_CODE_SYNC_PLUGIN_INSTALL is set. The started and completed statuses bracket the overall install, while installed and failed report individual marketplaces and include name.

```APIDOC
## SDKPluginInstallMessage

### Description
Plugin installation progress event. Emitted when `CLAUDE_CODE_SYNC_PLUGIN_INSTALL` is set, so your Agent SDK application can track marketplace plugin installation before the first turn. The `started` and `completed` statuses bracket the overall install. The `installed` and `failed` statuses report individual marketplaces and include `name`.

### Type
```typescript
type SDKPluginInstallMessage = {
  type: "system";
  subtype: "plugin_install";
  status: "started" | "installed" | "failed" | "completed";
  name?: string;
  error?: string;
  uuid: UUID;
  session_id: string;
};
```
```

--------------------------------

### Install the mcp-server-dev plugin

Source: https://code.claude.com/docs/en/mcp

Run this at the Claude Code prompt to install the official mcp-server-dev plugin. If the install fails with a marketplace or plugin not found error, add or update the marketplace and retry.

```text
/plugin install mcp-server-dev@claude-plugins-official
```

--------------------------------

### Set up marketplace directory and copy plugin

Source: https://code.claude.com/docs/en/plugins/create-marketplace

Creates the marketplace directory with a .claude-plugin folder and a plugins folder, then copies your plugin into plugins/. Run from the directory where you want my-marketplace/ created.

```bash
mkdir -p my-marketplace/.claude-plugin my-marketplace/plugins
cp -r my-first-plugin my-marketplace/plugins/
```

--------------------------------

### Start the self-hosted runner with secret file and base directory

Source: https://code.claude.com/docs/en/self-hosted-environments-quickstart

Starts the runner using --environment-secret-file and --base-dir. Replace <writable-dir> with an absolute path the runner can write to or create; without --base-dir it uses /workspace, which only works if that directory exists and is writable or the runner starts as root. Use a directory dedicated to the runner, since it treats <writable-dir>/<repo-owner>/<repo> as its own clone and can reset or overwrite files there.

```bash
claude self-hosted-runner --environment-secret-file '/etc/claude/environment-secret' --base-dir '<writable-dir>'
```

--------------------------------

### Setup hook input JSON with trigger field

Source: https://code.claude.com/docs/en/hooks

Example input received by Setup hooks, including the `trigger` field set to `"init"` or `"maintenance"`. Use this to inspect the payload structure when writing a Setup hook.

```json
{
  "session_id": "abc123",
  "transcript_path": "/Users/.../.claude/projects/.../00893aaf-19fa-41d2-8238-13269b9b3ca0.jsonl",
  "cwd": "/Users/...",
  "hook_event_name": "Setup",
  "trigger": "init"
}
```

--------------------------------

### Install SoX on Linux for voice recording

Source: https://code.claude.com/docs/en/voice-dictation

Run this command when voice mode reports that SoX is needed to record on Linux. The error message shows the install command, for example sudo apt-get install sox.

```bash
sudo apt-get install sox
```

--------------------------------

### Install a code intelligence plugin in Claude Code

Source: https://code.claude.com/docs/en/plugins/code-intelligence

Run claude to start Claude Code, then enter this at its prompt to install the plugin. Replace typescript-lsp with the plugin listed for your language.

```text
/plugin install typescript-lsp@claude-plugins-official
```

--------------------------------

### Run the Python weather tool example with uv

Source: https://code.claude.com/docs/en/agent-sdk/custom-tools

Combine the Python snippet with the tool and server definitions from the weather tool example in weather.py, then run it from your terminal using uv.

```bash
uv run weather.py
```

--------------------------------

### Start PostgreSQL service

Source: https://code.claude.com/docs/en/cloud-environments

PostgreSQL is pre-installed but not running by default. Ask Claude to run this command to start it.

```bash
service postgresql start
```

--------------------------------

### Install plugin with claude plugin install

Source: https://code.claude.com/docs/en/plugins/create-marketplace

Installs the plugin using the install id: the entry's name, an @, and the marketplace name. In a terminal, the command prints ✔ Installed plugin: my-first-plugin@my-marketplace (scope: user).

```bash
claude plugin install my-first-plugin@my-marketplace
```

--------------------------------

### Install httpx with uv

Source: https://code.claude.com/docs/en/agent-sdk/custom-tools

Add the httpx package to a Python project using uv. Required for Python examples on this page that make HTTP requests.

```bash
uv add httpx
```

--------------------------------

### Enable security-guidance plugin for teammates in .claude/settings.json

Source: https://code.claude.com/docs/en/security-guidance

Declare the plugin in the project's checked-in settings to turn it on in local sessions teammates start in the repository. Each teammate must also run the project-scoped install command once per clone.

```json
{
  "enabledPlugins": {
    "security-guidance@claude-plugins-official": true
  }
}
```

--------------------------------

### Run Setup hooks with maintenance matcher using --maintenance

Source: https://code.claude.com/docs/en/cli-reference

Runs Setup hooks with the maintenance matcher before the session. Print mode only.

```bash
claude -p --maintenance "query"
```

--------------------------------

### Start Claude Code with the claude command

Source: https://code.claude.com/docs/en/setup

After installation completes, open a terminal in the project you want to work in and run this command. Claude Code opens an interactive session in your terminal.

```bash
claude
```

--------------------------------

### Install the Agent SDK for Python (pip) on macOS or Linux

Source: https://code.claude.com/docs/en/agent-sdk/quickstart

Create and activate a virtual environment, then install the package on macOS or Linux.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install claude-agent-sdk
```

--------------------------------

### Install a plugin for all project clones with --scope project

Source: https://code.claude.com/docs/en/plugins/cli-reference

Share a plugin with everyone who clones the project by installing with `--scope project` and committing `.claude/settings.json`. Each person must add the marketplace and run the same command in their own clone. Prints `Successfully installed plugin: formatter@my-marketplace (scope: project)`.

```bash
claude plugin install formatter@my-marketplace --scope project
```

--------------------------------

### Install a plugin with claude plugin install

Source: https://code.claude.com/docs/en/plugins/cli-reference

Install a plugin from one of your marketplaces. `i` is an alias for `install`. Most plugins install without a prompt; plugins whose marketplace entry runs an install command or sets a `headersHelper` first print the command and ask `Run this command now? [y/N]`.

```bash
claude plugin install <plugin> [options]
```

--------------------------------

### Start Claude Code with --debug-file and --plugin-dir

Source: https://code.claude.com/docs/en/plugins/mods/troubleshoot

Start Claude Code with --debug to write a debug log, or use --debug-file <path> to choose where it goes. This example writes the log to ./mod-debug.log while loading the mod from ./first-mod.

```bash
claude --debug-file ./mod-debug.log --plugin-dir ./first-mod
```

--------------------------------

### Start Redis service

Source: https://code.claude.com/docs/en/cloud-environments

Redis is pre-installed but not running by default. Ask Claude to run this command to start it.

```bash
service redis-server start
```

--------------------------------

### Allow hosts with sandbox.network.allowedDomains

Source: https://code.claude.com/docs/en/sandbox-setup

List hosts in sandbox.network.allowedDomains in ~/.claude/settings.json to let sandboxed commands connect to them ahead of time. example.com matches only that host, while *.example.com matches subdomains such as www.example.com. Avoid broad hosts such as github.com.

```json
{
  "sandbox": {
    "network": {
      "allowedDomains": ["example.com", "*.example.com"]
    }
  }
}
```

--------------------------------

### Run Python checkpointing example with python

Source: https://code.claude.com/docs/en/agent-sdk/file-checkpointing

Run the Python script from the same directory as your utility file. The agent adds doc comments, then prompts to rewind.

```bash
python try_checkpointing.py
```

--------------------------------

### Install Discord Plugin with /plugin install

Source: https://code.claude.com/docs/en/channels

Run this command at the Claude Code prompt to install the Discord plugin from the official marketplace. If the install fails with a marketplace or plugin not found error, follow the troubleshooting steps in the source.

```text
/plugin install discord@claude-plugins-official
```

--------------------------------

### Add SessionStart hook to .claude/settings.json

Source: https://code.claude.com/docs/en/cloud-environments

Configure a SessionStart hook in your repository's .claude/settings.json to run scripts/install_pkgs.sh on startup and resume events. The matcher limits the hook to startup|resume, and $CLAUDE_PROJECT_DIR resolves to the repository root so the script is found regardless of the session's working directory.

```json
{
  "hooks": {
    "SessionStart": [
      {
        "matcher": "startup|resume",
        "hooks": [
          {
            "type": "command",
            "command": "bash \"$CLAUDE_PROJECT_DIR\"/scripts/install_pkgs.sh"
          }
        ]
      }
    ]
  }
}
```

--------------------------------

### Example repository layout with root and subdirectory REVIEW.md files

Source: https://code.claude.com/docs/en/code-review-customize

Shows a repository with a root REVIEW.md and a subdirectory REVIEW.md under services/billing/. Use this layout to add checks for changes under a specific subdirectory on top of the root file.

```text
your-repo/
├── REVIEW.md            # Root file
├── services/
│   └── billing/
│       └── REVIEW.md    # Adds checks for changes under services/billing/
└── src/
```

--------------------------------

### Add a marketplace with claude plugin marketplace add

Source: https://code.claude.com/docs/en/plugins/publish

Run this command to add a marketplace source so users can install plugins by name. Part of the two-command setup for publishing through your own marketplace.

```bash
claude plugin marketplace add <source>
```

--------------------------------

### Install killed on low-memory Linux servers output

Source: https://code.claude.com/docs/en/troubleshoot-install

Example output when the Linux OOM killer terminates the `claude install` step. The install script reports the cause and exits with code 137; line number and process ID vary by release and run.

```text
Setting up Claude Code...
bash: line 183: 34803 Killed    "$binary_path" install ${TARGET:+"$TARGET"}
Installation was killed before it could finish (exit code 137). This usually means the system ran out of memory.
Claude Code needs roughly 512MB of free memory to install. Free up memory, then run this script again.
```

--------------------------------

### Install Claude Code with WinGet

Source: https://code.claude.com/docs/en/overview

Use this command to install Claude Code via WinGet on Windows. WinGet installations do not auto-update; run `winget upgrade Anthropic.ClaudeCode` periodically to get the latest features and security fixes.

```powershell
winget install Anthropic.ClaudeCode
```

--------------------------------

### Emit claude-code-hint tag from Go CLI

Source: https://code.claude.com/docs/en/plugins/cli-hints

Gate on CLAUDECODE and write a one-line claude-code-hint tag to stderr so Claude Code shows a one-time install prompt for the example-cli plugin in the official marketplace. Replace example-cli with your plugin's name.

```go
if os.Getenv("CLAUDECODE") != "" {
    fmt.Fprintln(os.Stderr,
        `<claude-code-hint v="1" type="plugin" value="example-cli@claude-plugins-official" />`)
}
```

--------------------------------

### git is not installed on this Mac error

Source: https://code.claude.com/docs/en/errors

Shown when a step in Claude Code needs git but only Apple's stand-in at /usr/bin/git is found. Claude Code does not start the stand-in. Run xcode-select --install in Terminal, finish the installation, then retry.

```text
git is not installed on this Mac. To install it, run xcode-select --install, then try again.
```

--------------------------------

### Run /design-sync to start the sync

Source: https://code.claude.com/docs/en/artifacts

Use when syncing a design system that moved from standalone Claude Design. Run it after getting edit access to the artifact; Claude then asks where to sync.

```text
/design-sync
```

--------------------------------

### Run the build-mcp-server skill

Source: https://code.claude.com/docs/en/mcp

Run this at the Claude Code prompt to start the build skill. Claude asks about your use case and scaffolds a remote HTTP or local stdio server.

```text
/mcp-server-dev:build-mcp-server
```

--------------------------------

### Example output of available commands list

Source: https://code.claude.com/docs/en/agent-sdk/skills

This shows the format of the printed list from the system/init message. It mixes built-in commands, bundled skills, user-invocable skills, and .claude/commands/ files.

```text
Available commands: ["clear", "compact", "context", "usage", "code-review", "verify", "security-check", ...]
```

--------------------------------

### Create skill directory for hello skill

Source: https://code.claude.com/docs/en/plugins/create

Run this to create the directory for the plugin's one component, a skill. Each skill is a directory under skills/ that contains a SKILL.md file.

```bash
mkdir -p my-first-plugin/skills/hello
```

--------------------------------

### Create a simple webpage with Claude Code

Source: https://code.claude.com/docs/en/terminal-guide

Use this prompt to have Claude create a project from a description. If Claude asks for permission before creating or changing files, press Enter to choose Yes and approve.

```text
make me a simple webpage that says hello world
```

--------------------------------

### Install plugin with --config to set userConfig values

Source: https://code.claude.com/docs/en/plugins/troubleshooting

Use when installing from the shell, which never prompts for userConfig values. Pass one --config flag per option; when every option is set, the install output carries no 'not yet set' line.

```shell
claude plugin install my-plugin@my-marketplace --config api_url=https://example.com
```

--------------------------------

### ShowOnboardingRolePicker

Source: https://code.claude.com/docs/en/agent-sdk/typescript

Renders a clickable role-picker chip row during Cowork onboarding so the user can pick their role and get a matching plugin installed. Takes no arguments; the role list is defined by the client. The call blocks until the user responds.

```APIDOC
## ShowOnboardingRolePicker

### Description
Renders a clickable role-picker chip row during Cowork onboarding so the user can pick their role and get a matching plugin installed. Takes no arguments; the role list is defined by the client. The call blocks until the user responds.

### Method
Tool call

### Parameters
None.

### Input Type
```typescript
type ShowOnboardingRolePickerInput = {};
```
```

--------------------------------

### Skill directory layout with SKILL.md and supporting files

Source: https://code.claude.com/docs/en/skills

Shows the required SKILL.md plus optional reference.md, examples.md, and scripts/helper.py. Supporting files load only when needed, keeping SKILL.md focused.

```text
my-skill/
├── SKILL.md (required - overview and navigation)
├── reference.md (detailed API docs - loaded when needed)
├── examples.md (usage examples - loaded when needed)
└── scripts/
    └── helper.py (utility script - executed, not loaded)
```

--------------------------------

### Install skill-creator plugin from the official marketplace

Source: https://code.claude.com/docs/en/skills

Run this at the Claude Code prompt to install the skill-creator plugin, which automates the baseline comparison loop for evaluating a skill. If the install fails with a marketplace or plugin not found message, add or refresh the marketplace and retry.

```text
/plugin install skill-creator@claude-plugins-official
```

--------------------------------

### Start lead with pre-approved permissions via --settings

Source: https://code.claude.com/docs/en/agent-teams

Use when starting the lead session so that allowed rules apply to the lead and each split-pane teammate for that session. Claude Code doesn't pass --allowedTools to split-pane teammates, so put the rules under permissions.allow in --settings instead.

```shell
claude --settings '{"permissions":{"allow":["Bash(npm *)"]}}'
```

--------------------------------

### Load a plugin and its local dependency with --plugin-dir

Source: https://code.claude.com/docs/en/plugins/dependencies

Start Claude Code from your shell and load both the dependency and the plugin with --plugin-dir to test them locally. The local copy satisfies the dependency entry, so you don't need to install the dependency from its marketplace.

```bash
claude --plugin-dir ./my-dependency --plugin-dir ./my-plugin
```

--------------------------------

### query() with permission_mode / permissionMode

Source: https://code.claude.com/docs/en/agent-sdk/permissions

Set the permission mode once when starting a query by passing permission_mode (Python) or permissionMode (TypeScript) in the options. This example shows starting a query in the default permission mode.

```APIDOC
## query() with permission_mode / permissionMode

### Description
Set the permission mode once when starting a query by passing `permission_mode` (Python) or `permissionMode` (TypeScript) when creating a query.

### Method
SDK function: `query()`

### Parameters
- **prompt** (string) - Required - The prompt to send to Claude
- **options.permission_mode** (string) - Optional - Python option to set the permission mode
- **options.permissionMode** (string) - Optional - TypeScript option to set the permission mode

### Request Example
```python Python
import asyncio
from claude_agent_sdk import query, ClaudeAgentOptions


async def main():
    async for message in query(
        prompt="Help me refactor this code",
        options=ClaudeAgentOptions(
            permission_mode="default",  # Set the mode here
        ),
    ):
        if hasattr(message, "result"):
            print(message.result)


asyncio.run(main())
```

```typescript TypeScript
import { query } from "@anthropic-ai/claude-agent-sdk";

async function main() {
  for await (const message of query({
    prompt: "Help me refactor this code",
    options: {
      permissionMode: "default" // Set the mode here
    }
  })) {
    if ("result" in message) {
      console.log(message.result);
    }
  }
}

main();
```
```

```APIDOC
## set_permission_mode() / setPermissionMode()

### Description
Change the permission mode dynamically while the session is active. The new mode takes effect immediately for all subsequent tool requests. This lets you start restrictive and loosen permissions as trust builds, for example switching to `acceptEdits` after reviewing Claude's initial approach.

### Method
SDK method: `set_permission_mode()` (Python) / `setPermissionMode()` (TypeScript)

### Parameters
- **mode** (string) - Required - The permission mode to switch to (e.g., `acceptEdits`)

### Request Example
```python Python
import asyncio
from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions


async def main():
    async with ClaudeSDKClient(
        options=ClaudeAgentOptions(
            permission_mode="default",  # Start in default mode
        )
    ) as client:
        await client.query("Help me refactor this code")

        # Change mode dynamically mid-session
        await client.set_permission_mode("acceptEdits")

        # Process messages with the new permission mode
        async for message in client.receive_response():
            if hasattr(message, "result"):
                print(message.result)


asyncio.run(main())
```

```typescript TypeScript
import { query } from "@anthropic-ai/claude-agent-sdk";

async function main() {
  const q = query({
    prompt: "Help me refactor this code",
    options: {
      permissionMode: "default" // Start in default mode
    }
  });

  // Change mode dynamically mid-session
  await q.setPermissionMode("acceptEdits");

  // Process messages with the new permission mode
  for await (const message of q) {
    if ("result" in message) {
      console.log(message.result);
    }
  }
}

main();
```
```

--------------------------------

### Install Claude Code with Homebrew

Source: https://code.claude.com/docs/en/overview

Use this command to install the stable release channel of Claude Code via Homebrew. Homebrew installations do not auto-update; run `brew upgrade claude-code` to get the latest features and security fixes.

```bash
brew install --cask claude-code
```

--------------------------------

### Install bubblewrap and socat for Linux and WSL2 Bash sandboxing

Source: https://code.claude.com/docs/en/sandbox-setup

Install the two programs the Linux sandbox uses on Debian or Ubuntu, then restart Claude Code. On Ubuntu, AppArmor can stop bubblewrap from starting.

```bash
sudo apt-get install bubblewrap socat
```

--------------------------------

### Print the Component inventory of an installed plugin with claude plugin details

Source: https://code.claude.com/docs/en/plugins/security

After you install a plugin, run this in your shell to print the same Component inventory for the installed copy under ~/.claude/plugins/cache/<marketplace>/<plugin>/<version>/.

```shell
claude plugin details <plugin name>
```

--------------------------------

### Add steward block to .claude/skills/steward/SKILL.md front matter

Source: https://code.claude.com/docs/en/pr-steward-setup

Create this file on the default branch if the repository has none. The front matter must start on the file's first line; write each bot as `bot:` followed by its login without `[bot]`. This example lists `renovate[bot]` and sets a $10 spending limit.

```markdown
---
name: steward
description: House rules for PR Steward in this repository
user-invocable: false
disable-model-invocation: true
steward:
  bot_authors: ["bot:renovate"]
  max_usd_per_pr: 10
---
```

--------------------------------

### Start a Permission Rule Real Path with //

Source: https://code.claude.com/docs/en/sandbox-troubleshooting

In a permission rule, start the real path with // so the sandbox enforces the entry. Use this form when adding real paths for deny entries that match, contain, or are inside an allowed path.

```text
Read(//data/you/work/secrets/**)
```

--------------------------------

### Example usage of SandboxSettings with query()

Source: https://code.claude.com/docs/en/agent-sdk/python

Pass sandbox settings to ClaudeAgentOptions to enable sandboxing with auto-approval of Bash commands and local network binding. When failIfUnavailable is True, query() raises an exception if the sandbox cannot start, so wrap the async for loop in a try block.

```python
import asyncio

from claude_agent_sdk import query, ClaudeAgentOptions

sandbox_settings = {
    "enabled": True,
    "autoAllowBashIfSandboxed": True,
    "failIfUnavailable": True,
    "network": {"allowLocalBinding": True},
}


async def main():
    try:
        async for message in query(
            prompt="Build and test my project",
            options=ClaudeAgentOptions(sandbox=sandbox_settings),
        ):
            print(message)
    except Exception as error:
        # query() raises, for example, when failIfUnavailable is set
        # and the sandbox can't start.
        print(f"Session ended with an error: {error}")


asyncio.run(main())
```

--------------------------------

### Install plugin inside Claude Code session

Source: https://code.claude.com/docs/en/plugins/troubleshooting

Type this at the Claude Code prompt after starting a session. Use when /plugin is not recognized at the shell prompt.

```text
/plugin install <plugin>@<marketplace>
```

--------------------------------

### Install a plugin from a marketplace from your shell with claude plugin install

Source: https://code.claude.com/docs/en/plugins/install

Run in your shell without starting a session to add a marketplace and install a plugin. Requires Claude Code v2.1.292 or later. The marketplace is added without a confirmation step and declared in user settings even when --scope project is passed.

```bash
claude plugin install deploy-helper --marketplace your-org/plugins
```

--------------------------------

### Install security-guidance plugin from the official Anthropic marketplace

Source: https://code.claude.com/docs/en/security-guidance

Run this command in a terminal Claude Code session to install the security-guidance plugin. If prompted for a scope, choose user scope so the plugin loads in every new local session on the machine.

```text
/plugin install security-guidance@claude-plugins-official
```

--------------------------------

### Example: define a search tool with tool()

Source: https://code.claude.com/docs/en/agent-sdk/typescript

Defines a read-only, open-world search tool using `tool()` with a Zod input schema and annotations. The handler returns a text content result.

```typescript
import { tool } from "@anthropic-ai/claude-agent-sdk";
import { z } from "zod";

const searchTool = tool(
  "search",
  "Search the web",
  { query: z.string() },
  async ({ query }) => {
    return { content: [{ type: "text", text: `Results for: ${query}` }] };
  },
  { annotations: { readOnlyHint: true, openWorldHint: true } }
);
```

--------------------------------

### Missing shared library error output

Source: https://code.claude.com/docs/en/troubleshoot-install

Example error shown when the installer downloaded the wrong binary variant for the system's libc. Indicates a Linux musl or glibc binary mismatch.

```text
Error loading shared library ld-linux-x86-64.so.2: No such file or directory
```

--------------------------------

### Add Claude Code install directory to PATH in PowerShell

Source: https://code.claude.com/docs/en/terminal-guide

Run these commands in PowerShell if 'claude is not recognized' and the install directory is not in your PATH. After running, close and reopen PowerShell, then try `claude` again.

```powershell
$currentPath = [Environment]::GetEnvironmentVariable('PATH', 'User')
[Environment]::SetEnvironmentVariable('PATH', "$currentPath;$env:USERPROFILE\.local\bin", 'User')
```

--------------------------------

### Start a cloud session to execute a saved plan

Source: https://code.claude.com/docs/en/claude-code-on-the-web

After saving the plan to the repo, committing, and pushing so the cloud VM can clone it, start a cloud session for autonomous execution. The task runs in the cloud while you continue working locally.

```bash
claude --cloud "Execute the migration plan in docs/migration-plan.md"
```

--------------------------------

### Deploy managed-settings.json with managed keys

Source: https://code.claude.com/docs/en/settings-example

Example managed-settings.json showing the shape of managed keys with one plausible value each. Deploy as managed-settings.json or the same JSON through MDM or the claude.ai console; replace the example organization UUID, server URL, and marketplace with your own and delete keys you don't want.

```json
{
  "forceLoginMethod": "claudeai",
  "forceLoginOrgUUID": [
    "xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
  ],
  "availableModels": [
    "opus",
    "sonnet"
  ],
  "enforceAvailableModels": true,
  "permissions": {
    "deny": [
      "Bash(curl *)",
      "Read(./.env)",
      "Read(./secrets/**)"
    ],
    "disableBypassPermissionsMode": "disable"
  },
  "allowManagedPermissionRulesOnly": true,
  "allowedMcpServers": [
    {
      "serverUrl": "https://api.githubcopilot.com/*"
    }
  ],
  "allowManagedMcpServersOnly": true,
  "strictKnownMarketplaces": [
    {
      "source": "github",
      "repo": "acme-corp/approved-plugins"
    }
  ],
  "sandbox": {
    "enabled": true,
    "failIfUnavailable": true,
    "allowUnsandboxedCommands": false,
    "network": {
      "allowedDomains": [
        "registry.npmjs.org",
        "github.com"
      ],
      "allowManagedDomainsOnly": true
    }
  },
  "requiredMinimumVersion": "2.1.150",
  "cleanupPeriodDays": 7,
  "companyAnnouncements": [
    "Welcome to Acme Corp! Review our code guidelines at docs.example.com"
  ]
}
```

--------------------------------

### Add personal preferences via setup script writing ~/.claude/CLAUDE.md

Source: https://code.claude.com/docs/en/cloud-environments

Use in an Anthropic-hosted environment to set user instructions without committing to a shared repo. Put the script on your own environment, not a shared one. After running, /context should list /root/.claude/CLAUDE.md under Memory files.

```bash
#!/bin/bash
mkdir -p ~/.claude
cat > ~/.claude/CLAUDE.md <<'EOF'
Use conventional commit messages.
EOF
```

--------------------------------

### Find Git installation path in PowerShell

Source: https://code.claude.com/docs/en/terminal-guide

Run this to locate the Git executable if it is installed in a non-default location. Use the output to set the CLAUDE_CODE_GIT_BASH_PATH environment variable to the corresponding bin\bash.exe path.

```powershell
Get-Command git | Select-Object Source
```

--------------------------------

### Fix PATH for Bash on Linux

Source: https://code.claude.com/docs/en/terminal-guide

Run this if you see `command not found: claude` after installing on Linux with Bash. It appends the installer's bin directory to your PATH and reloads your shell configuration.

```bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
source ~/.bashrc
```

--------------------------------

### Start a background agent with --bg

Source: https://code.claude.com/docs/en/cli-reference

Starts the session as a background agent and returns immediately, printing the session ID and management commands. Checks workspace trust for the directory before starting and can't be combined with -p/--print.

```bash
claude --bg "investigate the flaky test"
```

--------------------------------

### Example skill directory structure

Source: https://code.claude.com/docs/en/agent-sdk/skills

Shows the directory layout for a skill: a folder under .claude/skills/ containing a SKILL.md file.

```text
.claude/skills/security-check/
└── SKILL.md
```

--------------------------------

### Fetch gateway protocol reference with curl

Source: https://code.claude.com/docs/en/claude-apps-gateway

A running Claude apps gateway serves its protocol reference at GET /protocol, describing endpoints for SSO sign-in, inference, managed settings delivery, model discovery, and telemetry. Run this against any deployed gateway, such as the one the quickstart produces.

```shell
curl https://claude-gateway.internal.example.com/protocol
```

--------------------------------

### Repository layout after setup

Source: https://code.claude.com/docs/en/large-codebases

Shows the resulting monorepo directory structure with root and per-package CLAUDE.md files, .claude/settings.json files, and skills directories.

```text
monorepo/
  CLAUDE.md
  .claude/settings.json                           # deny rules for worktree sessions
  packages/
    api/
      CLAUDE.md
      .claude/settings.json                       # worktree, additionalDirectories, deny rules
      .claude/skills/api-testing/SKILL.md
    web/
      CLAUDE.md
      .claude/skills/component-patterns/SKILL.md
    shared/
      CLAUDE.md
```

--------------------------------

### Install new Python package

Source: https://code.claude.com/docs/en/agent-sdk/migration-guide

Run this command to install the new claude-agent-sdk package.

```bash
pip install claude-agent-sdk
```

--------------------------------

### Check installed tool versions with check-tools

Source: https://code.claude.com/docs/en/cloud-environments

Ask Claude to run check-tools in a cloud session to get versions of most pre-installed tools. It is a shell command on the session VM, not a slash command. For tools it doesn't report, ask Claude to run the tool's own version command.

```shell
check-tools
```

--------------------------------

### Load specific setting sources with --setting-sources

Source: https://code.claude.com/docs/en/cli-reference

Provide a comma-separated list of setting sources (user, project, local) to load.

```bash
claude --setting-sources user,project
```

--------------------------------

### Run the hello skill

Source: https://code.claude.com/docs/en/plugins/create

Once Claude Code starts, run the skill with this command. Claude replies with a greeting.

```text
/my-first-plugin:hello
```

--------------------------------

### Install stable version on Windows CMD

Source: https://code.claude.com/docs/en/setup

Installs the stable release channel using the native installer on Windows CMD. The chosen channel becomes the default for auto-updates.

```batch
curl -fsSL https://claude.ai/install.cmd -o install.cmd && install.cmd stable && del install.cmd
```

--------------------------------

### Enable task-tracking tools with CLAUDE_CODE_ENABLE_TODO_TOOLS=1

Source: https://code.claude.com/docs/en/tools-reference

Export this environment variable before starting Claude Code to provide the task-tracking tools on every model and provider. Example shows setting it inline when launching Claude Code.

```bash
CLAUDE_CODE_ENABLE_TODO_TOOLS=1 claude
```

--------------------------------

### Fix PATH for Zsh on macOS

Source: https://code.claude.com/docs/en/terminal-guide

Run this if you see `command not found: claude` after installing on macOS with Zsh, the default shell. It appends the installer's bin directory to your PATH and reloads your shell configuration.

```bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc
source ~/.zshrc
```

--------------------------------

### Startup line naming the claude.ai Project for usage reports

Source: https://code.claude.com/docs/en/settings-reference

Example startup output shown when a session names a claude.ai Project for usage reports, including the settings file it came from. No startup line appears in any claude -p or SDK run.

```text
This session names claude.ai Project 4b1d7e2a-9c3f-4e8a-b6d1-2f5a7c9e0b13 for usage reports (~/.claude/settings.json)
```

--------------------------------

### Check Claude Code version with claude --version

Source: https://code.claude.com/docs/en/setup

Run after installation to confirm Claude Code is working. A working installation prints a version number such as 2.1.211 (Claude Code); if it fails with command not found or another error, see the installation troubleshooting guide.

```bash
claude --version
```

--------------------------------

### Install Telegram plugin via /plugin install

Source: https://code.claude.com/docs/en/channels

Run this at the Claude Code prompt to install the Telegram plugin from the official marketplace. If the install fails with a marketplace or plugin not found error, follow the corresponding recovery steps before retrying.

```text
/plugin install telegram@claude-plugins-official
```
