# Setup do Comboio: Kanban, lotes, GitHub Actions e aviso no WhatsApp

Instrução para um agente montar, num projeto, a organização de trabalho por cards (Plane ou GitHub Projects), quadro Kanban, lotes paralelos, CI no PR, deploy conferido em `alpha` (e, se houver, em produção) e aviso no WhatsApp pelo WAHA.

Os arquivos prontos estão em [`files/`](files/): copie para o projeto e troque os placeholders.

## 0. Como usar

### Primeiro: qual Kanban?

Antes de ler o projeto ou instrumentar qualquer coisa, pergunte ao dono qual quadro o projeto usa. A resposta decide os scripts, os secrets e onde os cards vivem, e vai para o `.comboio.yml` na raiz do projeto.

| Quadro | Adaptador | Onde o card vive |
|---|---|---|
| **Plane** | `scripts/kanban/plane.sh` | Só no Plane (`LIMP-12`). GitHub fica com código, PR e CI; a aba Issues pode ser desligada |
| **GitHub Projects** | `scripts/kanban/github-projects.sh` | Issue do repositório (`#12`) num Project v2 |
| Zenvia, Aha, outro | ainda não existe | Pare e avise o dono: escrever o adaptador é um lote próprio (as operações estão no cabeçalho de `scripts/kanban-mover.sh`) |

Grave a escolha:

```yaml
# .comboio.yml (copie de files/.comboio.yml)
kanban: plane            # ou github-projects
modo: laboratorio        # ou cliente (seção "Escolha o modo")
plane_url: https://plane.exemplo.dev
plane_workspace: slug
plane_projeto: LIMP      # identificador do projeto no Plane
```

Com Plane, o resto deste guia vale trocando: issue → card, milestone → módulo, branch `issue-NN` → `limp-nn`, `Issue: #N` → `Plane: LIMP-N`, `PROJECT_TOKEN` → `PLANE_API_KEY`. O quadro se cria com `ferramentas/plane.py` (seção 2). O `files/AGENTS.md` já está escrito para os dois.

### Depois

Antes de criar qualquer coisa:

1. Leia o projeto de destino: README, `AGENTS.md`/`CLAUDE.md`, workflows, forma de deploy, `package.json`.
2. Confira o que já existe no GitHub, porque o dono pode ter adiantado coisas pela interface:
   - o quadro: `gh project list --owner OWNER` (GitHub Projects) ou os projetos do workspace no Plane (pode já haver um);
   - milestones, branches, secrets e variáveis (`gh secret list`, `gh variable list`);
   - runners do repositório (`gh api repos/OWNER/REPO/actions/runners`).
3. Pergunte ao dono o que falta na tabela, numa rodada só, com recomendação em cada pergunta.
4. Mapeie todos os lotes (seção 4) e planeje o lote 0, a própria instrumentação.
5. Apresente o plano técnico e espere o "pode implementar".

| Placeholder | O que é |
|---|---|
| `OWNER/REPO` | repositório no GitHub |
| `QUADRO_AQUI` | descrição do quadro no `AGENTS.md` (Plane: projeto e URL; GitHub: Project #N) |
| `.comboio.yml` | `kanban`, `modo` e os dados do quadro escolhido |
| `NOME_DO_PRODUTO` | nome usado no aviso e no `AGENTS.md` |
| `CAMINHO_DO_CLONE` | pasta do app no servidor, relativa ao `$HOME` do runner |
| `ALPHA_URL` | variável do repositório com o endereço publicado |
| `PROD_URL`, `CAMINHO_DO_CLONE_PROD` | só no modo com produção: endereço e clone de produção |
| `WAHA_URL`, `WAHA_SESSION` | variáveis: endereço do WAHA e sessão (padrão `default`) |
| épicos | blocos de trabalho, na ordem |
| avisos | número que recebe o WhatsApp |

### Escolha o modo (primeira pergunta ao dono)

| Modo | Quando | O que instalar |
|---|---|---|
| **Laboratório** | Um ambiente só; quebrar não é problema | Tudo menos `pr-producao.yml`, `deploy-producao.yml`, `issues-da-release.sh` e `conferir-aprovados.sh` |
| **Cliente** | Há gente usando: nada vai direto para produção | Tudo, mais a seção "Produção" abaixo |

Na Vercel, a "Production Branch" é `alpha` no modo laboratório e `main` no modo cliente.

### Produção (só no modo cliente)

- `alpha` é onde se testa; `main` é produção e só recebe PR vindo de `alpha`.
- O quadro ganha a coluna **Aprovado**, entre Homologação e Finalizado. Aqui Finalizado significa "em produção".
- O dono testa em `alpha` e aprova: a coordenadora move com `scripts/kanban-mover.sh NN Aprovado "Homologação"`. A issue continua aberta.
- Publicar, só por ordem do dono: `gh pr create --base main --head alpha`, e o merge **sempre com merge commit** (`gh pr merge --merge`), nunca squash ou rebase.
- A publicação leva tudo que está em `alpha`. Se um card do intervalo não estiver Aprovado, a trava (`conferir-aprovados.sh`) falha: aprove, corrija ou reverta antes.
- Card aprovado que receber novo PR volta à mão para Fazendo. A trava só olha a coluna.
- Commit direto em `alpha`, sem issue, passa pela trava sem ser visto.
- Depois de publicar, o `deploy-producao.yml` move os cards para Finalizado, fecha as issues e avisa.
- Proteja `main` exigindo o check "Liberar para produção". Se o plano do GitHub não impuser a proteção, a regra é: nunca mesclar com CI vermelho.
- Vercel: a prévia de `alpha` precisa de um endereço fixo (domínio ligado à branch) e acessível sem login, senão a conferência de versão falha.

### Pedidos ao dono

São do dono, nunca do agente: criar e colar tokens, cadastrar secrets, instalar o runner, configurar hospedagem e WAHA, ligar automações do Project e qualquer comando com `sudo`.

- **Um passo por vez.** Peça um passo, espere o "feito", confira você mesmo e só então peça o próximo.
- **Diga sempre onde rodar:** qual programa (PowerShell do Windows, terminal do servidor, navegador numa URL) e, se importar, em que pasta.
- **Marque o pedido com emojis** (ex.: 🙋‍♂️✨), para ele se destacar do relato.
- **Secrets:** peça um por vez e entregue o comando que manda o valor direto ao destino. `gh secret set NOME --repo OWNER/REPO` pede o valor sem eco. Nunca peça segredo no chat nem grave em arquivo, commit, issue ou log. Confira com `gh secret list`, que só mostra nomes.

## 1. Épicos e títulos das issues

- Épico = milestone, com título `Épico N: Nome` e descrição que diz de que depende e quais cards disputam os mesmos arquivos.
- A instrumentação é o **Épico 0** (lote 0): não depende de nada e bloqueia os demais. A issue dela serve de issue de teste da seção 8.
- Toda issue de épico tem o título prefixado `N.M Título`: `N` é o épico, `M` a ordem de entrada nele.
- O dono abre a issue com o texto que quiser. O coordenador coloca a milestone e só acrescenta o prefixo, sem reescrever o título.
- Agrupe as issues em épicos pela possibilidade de trabalho em paralelo: o que disputa os mesmos arquivos ou o mesmo contrato de dados fica em sequência.

Regras de numeração:

1. Antes de numerar, liste os títulos já usados na milestone, abertas e fechadas.
2. Use o maior `M` + 1. Número não se reaproveita nem se reordena.
3. Numere uma issue por vez, a partir de uma sessão só. (Numerar várias de uma vez já gerou dois `6.2`.)
4. Prefixo de épico novo exige criar a milestone no mesmo passo.
5. Issue solta, sem épico, fica sem prefixo.

```
gh api repos/OWNER/REPO/milestones -f title="Épico N: Nome" -f description="Depende de ... Cards em paralelo: ..."
gh issue list --repo OWNER/REPO --state all --milestone "Épico N: Nome" --json number,title
gh issue edit NN --repo OWNER/REPO --milestone "Épico N: Nome" --title "N.M Título original"
```

## 2. Quadro Kanban

### Plane

Os estados são os mesmos em todo projeto (Backlog, Pronto, Fazendo, PR ABERTO, Homologação, Aprovado, Finalizado, Descartado) e os épicos são **módulos**. Na máquina do dono, que alcança o Plane:

```
export PLANE_URL=https://plane.exemplo.dev PLANE_WORKSPACE=slug PLANE_API_KEY=...
ferramentas/plane.py criar-projeto LIMP "Nome do Produto"
# Vindo do GitHub Projects: leva só os cards abertos, com épico (milestone → módulo) e link de origem.
ferramentas/plane.py migrar LIMP --repo OWNER/REPO --project OWNER/N            # simulação
ferramentas/plane.py migrar LIMP --repo OWNER/REPO --project OWNER/N --aplicar
# Só depois do PR com os scripts novos em alpha: fecha as issues migradas, desliga a aba Issues, fecha o Project.
ferramentas/plane.py fechar-github LIMP --repo OWNER/REPO --project OWNER/N --aplicar
```

- Use um usuário bot (ex.: `comboio`) no workspace e a chave dele em `PLANE_API_KEY`: os movimentos das Actions aparecem separados dos do dono, e revogar não quebra os scripts pessoais.
- Plane só na rede de casa ou na tailnet: o runner do GitHub não o alcança. Crie a variável `KANBAN_RUNNER` = `["self-hosted","homelab"]` para os jobs de quadro rodarem no runner self-hosted.
- A API pública do Plane não tem estimativas: o `Size` do GitHub vira label `tamanho:M`.

### GitHub Projects

Toda tarefa é uma issue e toda issue é um card. Campo `Status`, nesta ordem:

| Coluna | Significa | Quem move | Issue |
|---|---|---|---|
| Backlog | Entrou no quadro, indefinida | Automação ao adicionar | Aberta |
| Pronto | Grill feito, escopo fechado, sem branch | Coordenador | Aberta |
| Fazendo | Sessão trabalhando | Action no push de `issue-NN` | Aberta |
| PR ABERTO | PR contra `alpha` aberto, esperando merge | Action ao abrir o PR | Aberta |
| Homologação | No ar, pronta para teste | Action, depois do deploy conferido | Aberta |
| Finalizado | Aprovada pelo dono | Automação ao fechar a issue | Fechada |

- Dono aprovou: o coordenador fecha a issue.
- Reprovou: volta para Fazendo, ajusta, novo PR, volta para Homologação.
- Nenhuma automação regride card.
- Para descartar uma issue, tire o card do quadro antes de fechar.
- Depois de mover um card, reconfira o status: as automações nativas também mexem nele.
- PR e commit nunca usam `Closes`, `Fixes` ou `Resolves #N`. Escreva `Issue: #N`.

Criar as colunas: um quadro novo vem com Backlog, Ready, In progress, In review e Done. Troque as opções com `updateProjectV2Field` (`singleSelectOptions` com as 6 colunas). **Isso apaga o status de todos os cards:** liste-os antes e reponha cada um depois.

Automações nativas (o dono liga na interface, em `https://github.com/users/OWNER/projects/N/workflows`):

| Automação | Estado |
|---|---|
| Auto-add to project (`is:issue`) | ligada |
| Item added to project | ligada → Backlog |
| Item closed | ligada → Finalizado (depois de trocar as colunas, ela aponta para "Done", que sumiu) |
| Pull request merged | desligada: move antes do deploy |
| Auto-close issue | desligada |
| Pull request linked to issue | desligada: disputa com a Action de PR ABERTO |

A API mostra se cada automação está ligada, mas não a coluna de destino: essa só se confirma no teste da seção 8.

```
gh auth refresh -s project
scripts/kanban-mover.sh NN Pronto "Backlog"
```

## 3. Papéis e fluxo de cada issue

Dois níveis: uma sessão coordenadora e uma sessão por issue, cada uma com worktree e branch `issue-NN` próprios.

1. A coordenadora mantém o quadro, numera as issues e puxa do Backlog na ordem dos épicos.
2. Um card só começa quando todas as dependências ("Blocked by" ou a descrição do épico) estão mergeadas em `alpha`.
3. Antes do briefing, confere no remoto (`git fetch`, `git log`, `git ls-tree`) onde está o código de que a issue depende. Nunca de memória.
4. A sessão lê a issue e os comentários, faz o grill (perguntas até fechar escopo e definição de pronto), registra o resultado na issue e para.
5. Pergunta "posso começar a implementar?". Resposta ao grill não é autorização.
6. PR, merge e publicação só com ordem explícita do dono.
7. Relato de sessão não é prova: confira o resultado antes de dizer que terminou.

A branch nasce pelo script, porque o GitHub só liga a branch à issue na criação. Como o script faz checkout, rode-o dentro de um worktree novo:

```
git fetch origin && git worktree add --detach .worktrees/issue-NN origin/alpha && cd .worktrees/issue-NN && scripts/new-issue-branch.sh NN
```

Acrescente `.worktrees/` ao `.gitignore`. No lote 0 o script ainda não existe em `alpha`: crie a branch com a mesma mutation `createLinkedBranch` que ele usa.

PR sempre com base explícita: `gh pr create --base alpha`.

Modelo de briefing:

```
Trabalhe a issue <URL>. Leia a issue e todos os comentários.
Antes de perguntar: git fetch, leia o código em origin/alpha e os docs do projeto.
Faça o grill. Pronto = escopo e definição de pronto fechados e registrados na issue.
Pare e pergunte "posso começar a implementar?". Não codifique, não abra PR e não faça merge sem ordem.
```

## 4. Lotes

Um lote é um conjunto de issues sem dependência pendente entre si, trabalhado ao mesmo tempo. O que faz o paralelo funcionar é combinar por escrito, antes do código, o que as issues dividem.

### Montar

1. Escolha cards com dependências já mergeadas.
2. Liste os arquivos prováveis de cada um, conferidos no código de `origin/alpha`, e marque os cruzamentos (contrato de dados, layout, estado compartilhado, numeração de migrations).
3. Para cada cruzamento, decida a interface comum (assinatura e regras), quem cria o arquivo e a ordem de merge sugerida.
4. Card que só existe sobre o resultado de outro fica para o lote seguinte, ou nasce da branch dele (`new-issue-branch.sh NN issue-MM`).

Apresente o mapa de todos os lotes antes de começar o primeiro.

### Rodar

1. Uma sessão por issue, todas com o briefing da seção 3.
2. Os grills podem correr juntos. A coordenadora cruza as respostas antes de autorizar.
3. O resultado do grill de cada issue do lote leva a seção de coordenação:

```
## Resultado do grill: escopo e definição de pronto

Base conferida: `origin/alpha` em <commit> (v<versão>).

### Escopo
### Decisões
### Premissas técnicas
### Coordenação (lote N)
- Ponto comum: `<assinatura>` em `<arquivo>`, com <regras>. Acertado com #AA e #BB.
- Quem fizer o primeiro merge cria o arquivo; os demais reaproveitam.
- Arquivos disputados: ... Quem fizer merge por último atualiza a branch.
- Muda o contrato de dados: sim/não.
### Definição de pronto
```

### Fechar

1. Um merge por vez. Cada PR define a versão (`npm version <v> --no-git-tag-version`) e acrescenta `## <v> — AAAA-MM-DD` no `CHANGELOG.md`. O `pr-ci.yml` recusa PR sem versão nova ou sem essa seção.
2. Espere o "Deploy alpha" terminar antes do próximo merge.
3. As branches restantes atualizam a partir de `alpha` e rodam os checks de novo: é aqui que aparecem os conflitos entre trabalhos corretos isoladamente.
4. O dono testa em Homologação; aprovadas, o coordenador fecha.

Versão: cada card sobe o número do meio; correção sobe o último. Projeto sem versão começa em `0.1.0` e segue em 0.x até o dono declarar o 1.0.0.

## 5. Arquivos

Copie de [`files/`](files/) para a raiz do projeto:

| Arquivo | O que faz |
|---|---|
| `.comboio.yml` | qual quadro, modo e dados do quadro |
| `scripts/comboio.sh` | lê o `.comboio.yml` e traduz branch ↔ card |
| `scripts/new-issue-branch.sh` | cria a branch do card (`limp-12` ou `issue-12`, esta ligada à issue) e faz checkout |
| `scripts/kanban-mover.sh` | opera o card no quadro configurado: move (nunca para trás), `--status`, `--titulo`, `--link`, `--comentar`, `--fechar`; `--dry-run` testa sem mover |
| `scripts/kanban/plane.sh`, `scripts/kanban/github-projects.sh` | os adaptadores; copie só o do quadro escolhido |
| `deploy/conferir-versao.sh` | espera `ALPHA_URL/version.json` servir esta versão e este commit |
| `deploy/avisar-whatsapp.sh` | aviso pelo WAHA; sai sempre com 0 |
| `.github/workflows/kanban-fazendo.yml` | push em branch de card → Fazendo |
| `.github/workflows/kanban-pr-aberto.yml` | PR contra `alpha` → PR ABERTO, liga o PR ao card e comenta |
| `.github/workflows/pr-ci.yml` | typecheck, testes, build, `version.json`, shellcheck, versão nova + CHANGELOG |
| `.github/workflows/deploy-alpha.yml` | publica, confere, move para Homologação e avisa |
| `.github/workflows/pr-producao.yml` | modo cliente: PR `alpha` → `main` só passa com cards aprovados |
| `.github/workflows/deploy-producao.yml` | modo cliente: publica, confere, finaliza os cards e avisa |
| `scripts/issues-da-release.sh` | modo cliente: lista os cards de uma publicação |
| `scripts/conferir-aprovados.sh` | modo cliente: a trava de produção |
| `AGENTS.md` | o fluxo para as próximas sessões; acrescente um `CLAUDE.md` com `@AGENTS.md` |

- Marque os scripts como executáveis. No Windows: `git update-index --chmod=+x scripts/*.sh deploy/*.sh`.
- Os scripts precisam de `gh`, `jq` e `curl` na máquina de quem os roda (no Windows: `winget install jqlang.jq` e reabrir o terminal).
- O adaptador `github-projects.sh` consulta um Project de usuário (`user(login:)`); em organização, troque por `organization(login:)`.
- O CI supõe projeto Node com `.nvmrc` e scripts `typecheck`, `test` e `build`. Adapte à stack.

### /version.json

O build publica `/version.json` com `{"version": "...", "commit": "..."}`. Em Vite, um plugin no `vite.config.ts`:

```ts
/// <reference types="node" />
import { execSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { defineConfig, type Plugin } from 'vite';

function versionJson(): Plugin {
  return {
    name: 'version-json',
    apply: 'build',
    generateBundle() {
      const { version } = JSON.parse(readFileSync(new URL('./package.json', import.meta.url), 'utf8')) as { version?: string };
      let commit: string | undefined;
      try { commit = execSync('git rev-parse HEAD', { stdio: ['ignore', 'pipe', 'ignore'] }).toString().trim(); } catch { /* sem git: confere só a versão */ }
      this.emitFile({ type: 'asset', fileName: 'version.json', source: JSON.stringify({ version, commit }) });
    },
  };
}

export default defineConfig({ plugins: [versionJson()] });
```

Confira se o servidor entrega `version.json` como arquivo, e não o `index.html` do fallback de SPA.

### Secrets e variáveis

| Tipo | Nome | Para quê |
|---|---|---|
| secret | `PLANE_API_KEY` | Plane: chave do usuário bot no workspace |
| variável | `KANBAN_RUNNER` | runner dos jobs de quadro, em JSON: `["self-hosted","homelab"]` se o quadro só existe na rede de casa; sem a variável, `ubuntu-latest` |
| secret | `PROJECT_TOKEN` | GitHub Projects: PAT clássico com `project` (e `repo` se o repositório for privado): o `GITHUB_TOKEN` não edita Project de usuário |
| secret | `WAHA_API_KEY` | chave da API do WAHA (`WAHA_API_KEY` do container) |
| secret | `WAHA_TO` | número que recebe o aviso, com DDI, ou o `chatId` pronto (`<número>@c.us`) |
| variável | `ALPHA_URL` | endereço publicado |
| variável | `PROD_URL` | endereço de produção (modo cliente) |
| variável | `WAHA_URL` | endereço do WAHA visto pelo runner self-hosted |
| variável | `WAHA_SESSION` | sessão do WAHA (padrão `default`) |

## 6. Deploy no homelab: runner self-hosted

Quando `alpha` roda num servidor de casa, fora do alcance dos runners do GitHub, o deploy usa um runner self-hosted instalado nele (labels `self-hosted, homelab`). O job `publicar` roda o script de deploy do próprio projeto no clone, que precisa estar na branch `alpha`.

Se a hospedagem publica sozinha a cada push (Vercel, Netlify), apague o passo "Publicar" e troque `runs-on` por `ubuntu-latest`: o job só confere a versão.

Runner de usuário é por repositório: cada projeto ganha o seu, numa pasta própria. Passos do dono, um de cada vez:

1. Token de registro (PowerShell do Windows; vale uma hora): `$tok = gh api -X POST repos/OWNER/REPO/actions/runners/registration-token -q .token`
2. Baixar e registrar (mesmo PowerShell; entra no servidor por SSH): baixa `actions-runner-linux-x64-<versão>.tar.gz` de `github.com/actions/runner/releases` para `~/<pasta-do-runner>` e roda `./config.sh --unattended --url https://github.com/OWNER/REPO --token $tok --name <nome> --labels homelab`.
3. Serviço (pede a senha de sudo do servidor): `ssh -t <servidor> "cd ~/<pasta-do-runner> && sudo ./svc.sh install <usuário> && sudo ./svc.sh start"`.
4. Conferir: `gh api repos/OWNER/REPO/actions/runners` mostra o runner `online`.

Repositório público com runner self-hosted:

- O runner só aparece em workflows de `push` em `alpha`, nunca em `pull_request`.
- PR de fork exige aprovação para todos: `gh api -X PUT repos/OWNER/REPO/actions/permissions/fork-pr-contributor-approval -f approval_policy=all_external_contributors`.

## 7. Aviso no WhatsApp (WAHA)

[WAHA](https://waha.devlike.pro) é uma API de WhatsApp self-hosted. O aviso usa `POST $WAHA_URL/api/sendText` com o cabeçalho `X-Api-Key` e o corpo `{"session": "...", "chatId": "<número>@c.us", "text": "..."}`.

- O WAHA costuma ficar na rede de casa, então o job `aviso-whatsapp` roda no runner self-hosted. Se o servidor estiver fora do ar, o aviso de falha também não sai: o vermelho fica só no Actions.
- Número brasileiro: alguns (o nono dígito, cadastros antigos) só recebem no `chatId` que o WAHA devolve em `GET $WAHA_URL/api/contacts/check-exists?phone=<número>&session=<sessão>`. Guarde esse `chatId` em `WAHA_TO`.
- A sessão precisa estar `WORKING`: confira em `GET $WAHA_URL/api/sessions` (com a mesma chave).
- O aviso nunca derruba o pipeline. "Aceito pelo WAHA" não é "entregue": o dono confere no celular.
- O texto sai pelo número conectado ao WAHA: não mande dado sensível.
- Não envie teste sem autorização. Para ver o texto sem enviar:

```
deploy/avisar-whatsapp.sh --dry-run "texto"
```

## 8. Ordem de implantação

1. Branch `alpha` a partir da padrão. A **padrão continua sendo `main`** (ver Armadilhas).
2. `.comboio.yml` (seção 0). Quadro, colunas, automações e épicos (milestones ou módulos); card do lote 0 numerado `0.1`.
3. `PLANE_API_KEY` + `KANBAN_RUNNER` ou `PROJECT_TOKEN`, `new-issue-branch.sh`, `kanban-mover.sh` e `kanban-fazendo.yml`.
4. `AGENTS.md` com as seções 1 a 4: é o que faz as próximas sessões seguirem o fluxo.
5. CI do PR e `kanban-pr-aberto.yml`.
6. `/version.json`, runner, deploy conferido e movimento para Homologação.
7. Aviso no WhatsApp.

## 9. Pronto quando

Com o card do lote 0 como teste (Plane: no lugar de "issue aberta/fechada", confira a coluna e o link do PR no card):

- [ ] entra em Backlog, recebe milestone e prefixo `N.M`;
- [ ] o push de `issue-NN` move para Fazendo e a branch aparece em Development;
- [ ] abrir o PR move para PR ABERTO e roda o CI;
- [ ] o merge publica e depois move para Homologação, com a issue **ainda aberta**;
- [ ] fechar a issue move para Finalizado (modo laboratório);
- [ ] modo cliente: o PR para `main` falha com card em Homologação e passa com Aprovado; o merge publica, finaliza o card e fecha a issue;
- [ ] a mensagem chega no WhatsApp (conferida no celular);
- [ ] sem os secrets do WhatsApp, o aviso só gera alerta.

## 10. Armadilhas

- **Branch padrão:** a branch `issue-NN` nasce ligada à issue, e o GitHub trata o PR dela como "fecha a issue" (`closingIssuesReferences`). Merge na branch padrão fecha a issue, e o card pula Homologação direto para Finalizado. Mantenha `main` como padrão e abra todo PR com `--base alpha`. Se acontecer: reabra a issue e mova o card para Homologação.
- **Trocar as colunas** do quadro apaga o status de todos os cards. Reponha.
- **O quadro pode já existir:** o GitHub cria um ao ligar Projects pela interface. Liste antes de criar.
- **`gh project`** tem limite padrão baixo em `item-list` e esconde erros de API atrás de `unknown owner type`: prefira `gh api graphql`.
- **Escopo `project`:** o `gh auth refresh -s project` tem que rodar na mesma máquina e conta do agente; confira com `gh auth status`.
- Workflows de push e PR valem a partir do arquivo presente na branch: branches antigas não ganham o comportamento novo.
- A proteção de branch pode não ser imposta no plano usado: não mescle com CI vermelho.
- O CI roda no PR; o push em `alpha` não testa. Evite commit direto.
- O deploy conferido compara o commit, não só a versão.
- Instalar runner ou mexer em `sudo` no servidor é passo do dono: o agente prepara os comandos, não executa.
