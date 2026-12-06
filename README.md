# OpenBot Spec Kit v3.0

**Autonomous Software Engineering Framework** — desenvolvimento de software orientado por especificações, com uma equipe de agentes de IA, orquestração persistente e auditorias independentes.

![Versão](https://img.shields.io/badge/vers%C3%A3o-3.0-0f766e) ![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB) ![Agentes](https://img.shields.io/badge/agentes-23-334155) ![Status](https://img.shields.io/badge/status-valida%C3%A7%C3%A3o%20local-yellow)

> **Estado do projeto:** versão 3.0 com motor executável e testes locais. A importação e a colaboração ponta a ponta no OpenBot ainda precisam ser validadas. Não é uma versão certificada para produção.

## O que é o projeto?

O OpenBot Spec Kit integra a metodologia do [GitHub Spec Kit](https://github.com/github/spec-kit) ao ambiente multiagente do [OpenBot (Nightly Labs)](https://github.com/nightly-labs/openbot). A proposta é permitir que uma pessoa descreva o software que deseja construir e acompanhe uma equipe especializada por meio de um único interlocutor: o **Orquestrador**.

A equipe transforma ideias em requisitos verificáveis, planeja a arquitetura, implementa funcionalidades, executa testes, audita evidências e prepara uma entrega local. O usuário mantém o controle das decisões e aprovações. Não é necessário conhecer todos os comandos de programação para iniciar, mas a operação exige ambiente técnico funcional e revisão humana.

Projeto independente, não oficial, baseado no snapshot Spec Kit `1.4.9.dev0` (commit `be0c8d65066b576ddf734ea7a58db0b45c0e0b0f`). Não substitui a CLI Specify original.

## Recursos

- 23 agentes, 25 skills e um canal de equipe, com instruções em português.
- Constitution, Specify, Clarify, Plan, Tasks, Analyze, Checklist, Implement e Converge.
- TDD, BDD, testes de regressão, cobertura, mutation testing e matriz de rastreabilidade.
- Auditorias independentes de requisitos, código, testes e segurança; especialistas adicionais conforme a política aprovada.
- Quality gates executáveis que verificam relatórios, métricas, pareceres e integridade das evidências.
- Motor Python/SQLite: estados, jobs, aprovações vinculadas a hashes, recuperação e histórico.
- Grafo de dependências, worktrees opcionais, limites de jobs/tokens declarados e dashboard HTML local.
- Ponte opcional com Specify CLI, comparação de snapshots upstream e verificador independente para CI.

## Arquitetura

```mermaid
flowchart TD
    U[Usuário] <-->|Ideias e aprovações| O[Orquestrador OpenBot]
    O <--> M[Motor Python + SQLite]
    M --> S[Especificações e planejamento]
    S --> I[Implementação TDD / BDD]
    I --> A[Testes e auditorias independentes]
    A --> G{Quality Gate}
    G -->|FAIL| I
    G -->|PASS| D[DevOps e aprovação humana]
    D --> L[Entrega local]
    L -. Autorização separada .-> C[CI protegido / publicação]
```

O motor determina as fases e valida transições. O Orquestrador continua responsável pelo transporte de mensagens nativas do OpenBot; não há daemon ou plugin de despacho automático incorporado. A execução é sequencial por padrão.

## Requisitos do computador

### Obrigatórios

| Ferramenta | Finalidade |
| --- | --- |
| [OpenBot](https://github.com/nightly-labs/openbot) | Ambiente dos agentes com suporte a importação ZIP, comunicação e arquivos compartilhados. |
| Provedor de IA compatível com execução de código | Modelos configurados no OpenBot, com acesso a terminal e arquivos. Credenciais são configuradas pelo usuário. |
| [Python 3.11 ou superior](https://www.python.org/downloads/) | Bootstrap, motor de workflows, testes e quality gates. |
| [Git](https://git-scm.com/downloads) | Repositório, versionamento, snapshots e worktrees. |
| Pasta de trabalho compartilhada | Caminho acessível a todos os agentes no host do OpenBot. |

No terminal do mesmo ambiente em que os agentes executam comandos, confira:

```bash
python --version
git --version
```

Em alguns sistemas, use `python3 --version` ou, no Windows, `py -3 --version`. A instalação local do Python não ajuda se o OpenBot estiver executando em outro servidor ou contêiner sem acesso ao executável. O motor e o gate usam a biblioteca padrão do Python; SQLite é acessado pelo módulo `sqlite3`.

### Conforme a tecnologia do software

| Ferramenta | Quando usar |
| --- | --- |
| Node.js/npm, SDKs e compiladores | Conforme a linguagem e o framework escolhidos. |
| pytest e coverage.py | Exemplos de testes e cobertura para Python. |
| Stryker ou motor de mutação compatível | Mutation testing; o gate exige relatório completo no formato aceito. |
| Playwright e navegadores | Testes E2E de aplicações web, quando aplicáveis. |
| axe-core | Acessibilidade web, quando aplicável. |
| k6 ou ferramenta equivalente | Desempenho e carga em ambiente autorizado. |
| Scanner de segurança adequado | Verificação obrigatória de segurança conforme a stack. |
| uv ou pip | Opcional, para instalar a CLI Specify original. |
| Docker/VM e CI independente | Isolamento e controle externo; recomendados para uso com código não confiável. |

Não é necessário instalar todos os exemplos para começar. Arquiteto, QA e Test Auditor definem a política e os comandos reais antes da implementação. O pacote não instala ferramentas externas automaticamente. Não há requisito mínimo de RAM/CPU medido; depende da stack, dos modelos e do modo de execução. O consumo do provedor de IA pode ser cobrado separadamente.

## Instalação rápida

1. Instale e configure o OpenBot, o provedor de IA, Python e Git. Verifique o acesso ao terminal e à pasta compartilhada.
2. Obtenha `OpenBot-Spec-Kit-v3.zip` (ZIP de importação, não o ZIP do repositório). O mantenedor deve disponibilizá-lo na release do GitHub.
3. No OpenBot, acesse **Server Settings → Import**. Se a origem for solicitada, use a opção ZIP de agentes Grok Bot, conforme o formato documentado do importador.
4. Selecione o ZIP sem descompactar e confirme os 23 agentes e o canal. Se a interface for diferente, consulte a documentação da sua versão do OpenBot.
5. Abra **SDD 01 — Orquestrador** e envie:

```text
TESTE DA EQUIPE
```

Aguarde a verificação de IDs, comunicação, Python, Git, pasta compartilhada e autotestes. Se houver `BLOCKED` ou falha, resolva antes de criar um projeto. A configuração depende do host; não há garantia de compatibilidade com toda versão do OpenBot.

> **Migração:** pause a equipe v1/v2, faça backup dos agentes, projetos e estado, e importe em uma equipe limpa. Não reutilize aprovações antigas nem edite o SQLite manualmente.

## Primeiro projeto

Envie ao Orquestrador:

```text
NOVO PROJETO:
Quero uma lista de tarefas simples, com criação, conclusão e exclusão de tarefas.
Use dados fictícios e uma pasta compartilhada exclusiva para o projeto.
Conduza o fluxo v3 com o perfil Standard de qualidade.
Explique as decisões em português, solicite minhas aprovações e mostre evidências reais dos testes.
Não publique nem faça deploy sem autorização separada.
```

O Orquestrador deve confirmar a raiz do projeto, preparar o repositório e executar o bootstrap. Depois, leia e aprove os artefatos de cada fase. Não envie todas as aprovações antecipadamente.

| Comando no chat | Ação |
| --- | --- |
| `TESTE DA EQUIPE` | Verifica ambiente e comunicação. |
| `NOVO PROJETO:` | Inicia um novo projeto. |
| `NOVA FEATURE:` | Solicita nova funcionalidade. |
| `CORRIGIR BUG:` | Inicia correção com evidências e regressão. |
| `STATUS` / `HISTÓRICO` | Mostra fase, jobs e eventos. |
| `QUALIDADE` / `DASHBOARD` | Verifica evidências e gera relatório HTML local. |
| `PAUSAR` / `CONTINUAR` | Suspende novas ações e retoma o fluxo (não mata processos ativos). |
| `REVISAR SPEC:` | Solicita revisão da especificação; outras fases seguem `REVISAR <fase>:`. |
| `APROVAR CONSTITUTION` | Aprova princípios do projeto. |
| `APROVAR SPEC` | Aprova requisitos e critérios de aceitação. |
| `APROVAR PLAN` | Aprova arquitetura e plano técnico. |
| `APROVAR IMPLEMENT` | Autoriza implementação após revisar tarefas e política de qualidade. |
| `APROVAR DELIVERY` | Autoriza conclusão local após gate válido. Não autoriza publicação. |

## A equipe

| Grupo | Agentes |
| --- | --- |
| Coordenação e requisitos | 01 Orquestrador, 02 Governança, 03 Product Owner, 04 Analista, 05 Arquiteto, 06 Planejador |
| Engenharia | 07 Tech Lead, 08 Frontend, 09 Backend, 10 Banco de Dados |
| Validação e entrega | 11 Revisor, 12 QA, 13 Segurança, 14 Auditor, 15 DevOps |
| Qualidade especializada | 16 Test Auditor, 17 E2E, 18 Performance, 19 Red Team defensivo, 20 Regressão, 21 Database Auditor, 22 UX/Acessibilidade, 23 Quality Gate Manager |

Nem todos os especialistas precisam atuar em todo projeto. A política aprovada determina quais verificações condicionais se aplicam.

## Política de qualidade

| Critério | Standard | Strict |
| --- | ---: | ---: |
| Cobertura de linhas | 80% | 90% |
| Cobertura de ramificações | 70% | 85% |
| Mutantes eliminados | 70% | 85% |
| Testes obrigatórios aprovados | 100% | 100% |
| Requisitos rastreados | 100% | 100% |
| Achados HIGH/CRITICAL permitidos | 0 | 0 |

São pisos de projeto, não resultados medidos. Testes unitários, aceitação, regressão, cobertura, mutação, segurança e build são obrigatórios. E2E, desempenho, Red Team, banco e acessibilidade são condicionais; exclusões N/A exigem motivo e aprovação prévia. O gate exige relatórios compatíveis: JUnit XML, JSON de cobertura com branches e JSON completo de mutação no schema Stryker (ou conversor revisado).

`run` aprovado significa `PENDING_AUDITS`; somente `verify` com `PASS` e evidências válidas permite avançar para entrega. Alterações de código, política ou evidência podem invalidar a aprovação. Nenhum agente deve aprovar sozinho seu próprio trabalho.

## Estrutura do repositório

```text
agents/                       # agentes e skills importáveis
  orchestrator/files/spec-kit-core/
    bootstrap.py
    payload/openbot/
      framework-v3/           # motor, dashboard, tools, CI, autotestes
      quality-tools/          # gate, contrato, exemplos e testes
openbot-import.json           # manifesto de importação
upstream/                     # snapshot original e hash
docs/                         # contrato, validação e resultados
README.md
```

Após o bootstrap, os componentes são instalados sob `.specify/` no projeto do usuário. O estado ativo é SQLite, não o `state.json` das versões antigas. Uma feature ativa por repositório por vez.

## Desenvolvimento e validação local

Na raiz do repositório completo, execute (ajuste o comando Python se necessário):

```bash
python agents/orchestrator/files/spec-kit-core/payload/openbot/framework-v3/selftest.py
python agents/orchestrator/files/spec-kit-core/payload/openbot/framework-v3/benchmark.py
python agents/orchestrator/files/spec-kit-core/payload/openbot/quality-tools/selftest.py
```

Na entrega v3, a suíte do motor passou 9/9 casos, e o microbenchmark detectou 4/4 mutações reais em uma pequena função. A suíte completa do gate v2 não foi concluída (timeout após três casos confirmados); o teste integrado v3 chamou o gate real com parte das evidências sintéticas. Esses resultados não medem a qualidade dos modelos nem comprovam execução real da equipe. Consulte [o relatório de validação](docs/VALIDACAO.md) e [o contrato do motor](docs/FRAMEWORK.md).

## Segurança e limitações

- Ainda não validado de ponta a ponta no OpenBot real; CLI Specify opcional, ferramentas externas e CI remoto não foram testados nesta entrega.
- O motor não fornece sandbox, autenticação criptográfica nem proteção de permissões; agentes com igual acesso podem modificar o estado e evidências. Worktrees isolam edições, não processos ou credenciais.
- Utilize dados fictícios, ambiente isolado e privilégios mínimos. Não exponha tokens nem credenciais de produção. Red Team apenas em ambientes de teste próprios e autorizados.
- Limites padrão de 150 jobs, 2 milhões de tokens declarados e três ciclos de implementação por aprovação não garantem limite financeiro.
- O modelo de GitHub Actions exige configuração administrativa e falha deliberadamente até estar configurado. Proteja branches e mantenha controlador, política aprovada e evidências em ambiente independente. Não execute código não confiável em runner privilegiado.
- Dashboard é HTML estático; paralelismo automático, registry próprio de extensões e Canvas nativo não estão implementados.
- Push, pull request e deploy exigem autorização distinta. `COMPLETE` significa conclusão local.

## Roadmap e contribuições

A prioridade é estabilizar a v3 antes de ampliar o escopo: validar importação e comunicação reais, executar projetos de referência, testar ferramentas externas, medir qualidade/custo e reforçar recuperação e isolamento. Modos Lite/Standard/Full de equipe são apenas ideias futuras; não confundir com os presets de qualidade existentes.

Ao reportar problemas, informe versão do OpenBot, sistema/host, comando, fase, resultado esperado e observado, com logs sem dados sensíveis. Proponha alterações acompanhadas de testes reproduzíveis.

## Licença e atribuição

O código e os templates copiados do GitHub Spec Kit preservam a licença MIT original. O OpenBot possui licença própria; verifique a licença vigente, inclusive para uso comercial. O pacote não inclui código-fonte do OpenBot. A licença das contribuições novas precisa ser definida pelo mantenedor antes da distribuição; este README não concede licença adicional.

Referências: [Spec Kit](https://github.com/github/spec-kit) · [Integração generic](https://github.github.com/spec-kit/integrations/generic.html) · [OpenBot](https://github.com/nightly-labs/openbot) · [Formato de importação](https://github.com/nightly-labs/openbot/blob/main/resources/agent-import/grok-bot/SKILL.md).
