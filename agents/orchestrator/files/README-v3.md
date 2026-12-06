# OpenBot Spec Kit v3.0

**Autonomous Software Engineering Framework** — equipe de 23 agentes para desenvolvimento orientado por especificações, com orquestração determinística, testes, auditoria independente e aprovação humana.

Baseado no [GitHub Spec Kit](https://github.com/github/spec-kit) 1.4.9.dev0 (snapshot fornecido, commit `be0c8d65066b576ddf734ea7a58db0b45c0e0b0f`) e no [OpenBot da Nightly Labs](https://github.com/nightly-labs/openbot). Projeto independente, não oficial. A metodologia original permanece; o motor v3 complementa a integração, não substitui a CLI Specify.

## Instalação rápida

1. Instale OpenBot com um provedor de IA que execute comandos e arquivos; instale Python 3.11+ e Git. Configure a pasta compartilhada e o provedor. Não compartilhe segredos no chat.
2. Se migra da v2, pause a equipe, arquive projetos, estado e agentes. Importe `OpenBot-Spec-Kit-v3.zip` em uma equipe limpa (Server Settings → Import; opção ZIP de agentes Grok Bot se solicitada). Não descompacte o ZIP de importação. Confirme os 23 agentes.
3. Abra **SDD 01 — Orquestrador** e envie `TESTE DA EQUIPE`. Aguarde os resultados reais. Depois envie `NOVO PROJETO: Quero criar uma lista de tarefas. Conduza todo o fluxo v3 e solicite minhas aprovações.`
4. Leia o contrato FRAMEWORK.md e QUALITY.md instalados pelo bootstrap. Aprove constitution, spec, plan, implementação e entrega após revisar os documentos. Para novos projetos, Python/Git e ferramentas da stack precisam estar acessíveis aos agentes.

## Ferramentas no PC

| Ferramenta | Para quê |
|---|---|
| OpenBot atualizado + provedor de código funcional | Comunicação e execução dos agentes |
| Python 3.11+ | Motor SQLite, bootstrap, gate, testes locais |
| Git | Versionamento, fingerprints, worktrees |
| uv ou pip (opcional) | Instalação da CLI original Specify |
| Node.js/npm, compiladores, SDKs | Conforme tecnologia do projeto |
| pytest, coverage.py, Stryker/motor compatível, Playwright, axe-core, k6, scanners | Conforme política e stack |
| Docker/VM/runner isolado e GitHub Actions ou CI equivalente | Opcional local; recomendado para segurança e entregas protegidas |

Motor e gate não exigem pacotes Python adicionais. As ferramentas externas não são instaladas automaticamente.

## Arquitetura

```mermaid
flowchart TD
    U[Humano] --> O[Orquestrador OpenBot]
    O <--> E[Motor Python e SQLite]
    E --> P[Constitution / Specify / Plan / Tasks]
    E --> D[Implementação e especialistas]
    E --> Q[QA / Auditorias / Convergence]
    Q --> G[Quality gate executável]
    G -->|FAIL| E
    G -->|PASS| V[DevOps e aprovação final]
    V --> C[CI independente configurado pelo administrador]
```

**23 agentes:** Orquestrador, Governança, Product Owner, Analista, Arquiteto, Planejador, Tech Lead, Frontend, Backend, Banco de Dados, Revisor, QA, Segurança, Auditor, DevOps, Test Auditor, E2E, Performance, Red Team defensivo, Regressão, Database Auditor, UX/Acessibilidade e Quality Gate Manager. 25 skills preservadas; o motor está integrado às instruções do Orquestrador. Especialistas condicionais são acionados pela política aprovada.

## Novidades v3

- Máquina de estados SQLite, reserva de jobs, validação de remetentes informados pelo OpenBot, controle de duplicidade, retomada explícita e checkpoints.
- Aprovações ligadas a hashes dos artefatos, política e grafo; scope freeze durante implementação (checkbox de tarefa pode mudar).
- DAG para dependências e escopos, subdelegação sequencial a especialistas e ferramenta Git worktree opcional.
- Quality gates v2 preservados: TDD, BDD, rastreabilidade, métricas, relatórios, pareceres e bloqueios; engine chama verify na verificação, entrega e aprovação final.
- CI checker independente e exemplo de GitHub Actions deliberadamente bloqueado até configurar dependências/evidências. Não há proteção de branch automática.
- Presets locais standard (80/70/70) e strict (90/85/85), limites de jobs/tokens declarados, histórico e dashboard HTML local.
- Ponte opcional à CLI Specify para integração generic e consultas de extensões/presets/bundles; diff de snapshots ZIP upstream. Não é um adaptador de workflow CLI oficial.
- Suíte de autotestes e microbenchmark de mutação real de código de exemplo.

## Comandos do chat

`TESTE DA EQUIPE`, `NOVO PROJETO:`, `NOVA FEATURE:`, `CORRIGIR BUG:`, `STATUS`, `QUALIDADE`, `HISTÓRICO`, `DASHBOARD`, `PAUSAR`, `CONTINUAR`, `REVISAR <fase>:`, `APROVAR CONSTITUTION`, `APROVAR SPEC`, `APROVAR PLAN`, `APROVAR IMPLEMENT`, `APROVAR DELIVERY`.

A entrega é local. Push, PR, deploy e outras ações externas exigem autorização distinta e controles adequados.

## Desenvolvimento e validação

O código executável fica em `agents/orchestrator/files/spec-kit-core/payload/openbot/framework-v3/`. Execute:

```bash
python agents/orchestrator/files/spec-kit-core/payload/openbot/framework-v3/selftest.py
python agents/orchestrator/files/spec-kit-core/payload/openbot/framework-v3/benchmark.py
python agents/orchestrator/files/spec-kit-core/payload/openbot/quality-tools/selftest.py
```

O primeiro teste integrado usa assertions reais e fixtures sintéticas de coverage/mutation e auditorias. O benchmark é uma função de exemplo, não comparação de IA. Consulte o relatório de validação para casos executados nesta entrega. O OpenBot real, integração nativa CLI, scanners externos e CI remoto não foram testados aqui.

## Segurança e limites

O motor impede transições inválidas quando usado corretamente; não é sandbox, autenticação criptográfica, servidor de orquestração ou proteção contra agentes com mesmas permissões. Para produção use cópia confiável do motor/gate fora do candidato, DB separado, identidade humana externa, CI efêmero sem segredos, branch protection e armazenamento de evidência independente. Worktrees não isolam acesso a arquivos/credenciais. Tokens declarados não garantem custo máximo. Não há registry próprio de extensões, Canvas pré-criado ou execução paralela automática. A CLI generic não despacha workflows nem registra overrides de presets no generic. Leia FRAMEWORK.md para integração e recuperação.

## Licença e atribuição

As cópias do GitHub Spec Kit preservam a licença MIT incluída. Consulte a licença vigente do OpenBot separadamente, especialmente para uso comercial. Este pacote não define licença para redistribuição das contribuições novas sem decisão do mantenedor. Não contém credenciais nem código do OpenBot.

## Referências
- https://github.com/github/spec-kit
- https://github.github.com/spec-kit/integrations/generic.html
- https://github.com/nightly-labs/openbot/blob/main/resources/agent-import/grok-bot/SKILL.md
- https://github.com/nightly-labs/openbot/blob/main/docs/architecture/agents.md
