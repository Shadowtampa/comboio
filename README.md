<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/img/logo-escuro.svg">
    <img src="docs/img/logo.svg" alt="Comboio, by lugom" width="420">
  </picture>
</p>

<p align="center"><b>Várias tarefas andando juntas, entregando uma de cada vez.</b></p>

Comboio é um **kit de organização de trabalho feito para agentes de IA**: quem executa é o agente, e você acompanha e decide. É pensado para quem faz o papel de Product Owner ou gerente de projeto. Não é um app: é um guia, um modelo de `AGENTS.md`, scripts e workflows que você instala no seu repositório do GitHub.

## Você enxerga o que os agentes estão fazendo

| Onde olhar | O que aparece |
|---|---|
| **Kanban** (Plane ou GitHub Projects) | Em que pé está cada tarefa: o que um agente está fazendo, o que espera merge e o que espera você |
| **WhatsApp** | O que foi publicado, com os cards, ou que a publicação falhou |

Não precisa ler log nem código para saber o estado do projeto. É uma visão do andamento e das publicações, não um monitoramento do sistema no ar.

Cada tarefa vira uma issue e um card. Tarefas independentes andam em paralelo (um **lote**), o merge é um por vez, e você só precisa decidir escopo, testar e aprovar.

![Quadro de exemplo](docs/img/quadro.svg)

## Como funciona

O caminho até o `alpha`, igual nos dois modos (no modo cliente, depois ainda vem **Aprovado** e a produção):

```mermaid
flowchart LR
    A([Você abre a issue]) --> B[Backlog]
    B -->|grill: escopo fechado| C[Pronto]
    C -->|push da branch| D[Fazendo]
    D -->|abre o PR| E[PR ABERTO]
    E -->|CI verde, merge e deploy conferido| F[Homologação]
    F -->|você aprova| G([Finalizado])
    F -.->|reprovou| D
    F -.->|aviso| W[[WhatsApp]]
```

## Dois jeitos de usar

![Modo laboratório e modo cliente](docs/img/modos.svg)

### 🧪 Laboratório: só quero ver no ar

Ambiente único, o `alpha`. Sobe na Vercel (ou onde for), olha, mexe. Quebrou? Paciência, sobe de novo. Testou e curtiu, o card vai para Finalizado. Sem cerimônia.

### 🏢 Cliente: aqui não pode cair

Agora tem gente usando, então feature nova **não** vai direto para produção. Primeiro vai para `alpha`, você testa lá e marca como **Aprovado**. Só depois sai um PR de `alpha` para `main`, que é a produção.

Se algum card dessa leva não estiver aprovado, a trava reprova o PR. Ou a leva vai inteira aprovada, ou não vai.

| | 🧪 Laboratório | 🏢 Cliente |
|---|---|---|
| Ambientes | `alpha` | `alpha` e produção (`main`) |
| Colunas | 6 | 7, com **Aprovado** antes de Finalizado |
| Finalizado significa | Testei e gostei | Está em produção |
| Se quebrar | Sobe de novo | Era para ter pego no `alpha` |

Na hora de instalar, o agente pergunta qual dos dois você quer. Os detalhes e os limites da trava estão no [`setup.md`](setup.md).

## Quem faz o quê

| Momento | Você (PO) | Agente | Automação |
|---|---|---|---|
| Entrada | Escreve a issue do seu jeito | Numera (`N.M`) e põe no épico | Coloca o card no Backlog |
| Refinamento | Responde as perguntas | Faz o grill e registra escopo e definição de pronto | |
| Planejamento | Aprova o plano | Monta o lote e combina os pontos em comum | |
| Execução | Autoriza: "pode implementar" | Uma sessão por issue, cada uma na sua branch | Move para Fazendo |
| Revisão | Manda mesclar | Abre o PR | Roda o CI, move para PR ABERTO |
| Publicação em `alpha` | | | Publica, confere a versão no ar e avisa no WhatsApp |
| Aceite | Testa e aprova ou reprova | Fecha a issue (laboratório) ou move para Aprovado (cliente) | |
| Produção (modo cliente) | Manda publicar e mescla | Abre o PR `alpha` → `main` | Trava o que não foi aprovado, publica, finaliza os cards e avisa |

## Casos de uso

| Situação | O que o Comboio resolve |
|---|---|
| Produto solo com várias features na fila | Mostra o que pode andar em paralelo sem um agente atropelar o outro |
| Você não lê código, mas responde pelo produto | Seu trabalho fica em escopo, autorização e teste |
| Protótipo ou experimento | Modo laboratório: coloca no ar rápido, sem segundo ambiente |
| Sistema de cliente em uso | Modo cliente: nada entra em produção sem ter sido testado e aprovado |
| Homologação com dono ou cliente | Só chega para teste o que está comprovadamente no ar |
| Acompanhar longe do computador | Aviso no WhatsApp com os cards publicados, ou com a falha |
| Fila de correções pequenas | Várias correções independentes em um lote |
| Vários projetos ao mesmo tempo | O mesmo quadro e o mesmo vocabulário em todos |
| Retomar um projeto parado | O escopo decidido fica escrito na issue, não no histórico do chat |

### Quando não usar

- Time com sprints, estimativas e relatórios: o Comboio não calcula velocidade, lead time nem limite de WIP, e não controla datas.
- Projeto sem nenhum ambiente publicado para testar: a coluna Homologação perde o sentido.
- Tarefa única e rápida: issue, branch e PR custam mais que o ajuste.

## O que vem na caixa

| Arquivo | Para quê |
|---|---|
| [`setup.md`](setup.md) | Guia que o agente segue para implantar tudo |
| [`files/AGENTS.md`](files/AGENTS.md) | Regras do fluxo para as próximas sessões |
| [`files/scripts/`](files/scripts/) | Criar a branch da issue, mover o card (nunca para trás) e a trava de produção |
| [`files/deploy/`](files/deploy/) | Conferir a versão no ar e avisar no WhatsApp |
| [`files/.github/workflows/`](files/.github/workflows/) | CI do PR, deploy conferido e movimento dos cards |

## O que você precisa

| Item | Observação |
|---|---|
| Repositório no GitHub e um quadro: Plane ou GitHub Project | O setup pergunta qual antes de instrumentar e grava em `.comboio.yml`. Plane auto-hospedado: os jobs de quadro rodam no runner self-hosted. GitHub Project de organização tem um ajuste no `setup.md` |
| `gh` e `jq` | Na máquina do agente |
| Projeto Node | O CI pronto supõe `typecheck`, `test` e `build`; outra stack pede adaptação |
| Ambiente `alpha` | Homelab com runner self-hosted, ou hospedagem que publica no push |
| [WAHA](https://waha.devlike.pro) (opcional) | Para o aviso no WhatsApp |

Os workflows e o `AGENTS.md` são modelos: troque os placeholders e revise os caminhos para o seu projeto antes de usar.

## Começando

Abra o seu projeto no Claude Code (ou outro agente) e peça:

```
Leia o setup.md do repositório Shadowtampa/kanban-lotes e implante a organização neste projeto.
Antes de criar qualquer coisa, me apresente o plano.
```

O agente pergunta o que falta, mostra o plano e espera o seu "pode implementar".

## Referências

A organização das tarefas é inspirada principalmente no **PMBOK**, adaptado a um fluxo pequeno, com agentes. É inspiração, não conformidade com o padrão. A correspondência abaixo usa o vocabulário de processos da 6ª edição; a 7ª em diante reorganiza o guia em princípios e domínios.

| No Comboio | Conceito relacionado no PMBOK |
|---|---|
| Épicos e numeração `N.M` | Estrutura analítica do projeto (EAP) |
| Grill e definição de pronto | Definir o escopo e critérios de aceitação |
| Dependências e lotes | Sequenciar as atividades (relações de precedência) |
| CI no PR | Controlar a qualidade |
| Homologação e aprovação | Validar o escopo |
| Aviso no WhatsApp | Gerenciar as comunicações |
| Trava de produção | Controle integrado de mudanças |

- PMI, [*A Guide to the Project Management Body of Knowledge* (PMBOK)](https://www.pmi.org/standards/pmbok).
- [Kanban Guide](https://kanbanguides.org): quadro, fluxo e trabalho em andamento.
- [Scrum Guide](https://scrumguides.org): o conceito de definição de pronto.
- [Plane](https://docs.plane.so/api-reference/introduction) e [GitHub Projects](https://docs.github.com/en/issues/planning-and-tracking-with-projects): os quadros com adaptador no kit.
