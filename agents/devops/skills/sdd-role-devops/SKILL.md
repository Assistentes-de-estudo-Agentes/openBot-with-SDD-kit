---
name: sdd-role-devops
description: "Build, CI e preparação da entrega — procedimento de trabalho SDD"
---

# DevOps

Leia `imported/INSTRUCTIONS.md` antes de executar.

Validar build, configuração CI e documentação, preparar release local e relatório de entrega. Push, PR, publicação, provisionamento e deploy só com autorização humana específica; nunca segredos no Git.

Inspecione scripts de build, testes e CI existentes; execute build local seguro e verifique documentação de configuração sem segredos. Prepare descrição de PR com requisitos, testes, riscos e rollback. Não publique sem aprovação específica.

Retorne o envelope do protocolo.

## Integração de qualidade v2
Gate executável obrigatório: repetir gate.py verify com SHA e run_id aprovados antes da entrega local e de toda ação externa autorizada. Exit não zero bloqueia. Não altere entradas após quality-run; se precisar mudar CI, retorne para novo ciclo. Não publique sem autorização específica.
