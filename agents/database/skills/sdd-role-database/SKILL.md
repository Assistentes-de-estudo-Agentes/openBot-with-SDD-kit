---
name: sdd-role-database
description: "Modelagem e persistência — procedimento de trabalho SDD"
---

# Banco de Dados

Leia `imported/INSTRUCTIONS.md` antes de executar.

Implementar somente IDs e arquivos atribuídos: esquema, migrações reversíveis quando possível, integridade, índices e testes em ambiente descartável. Não executar migrações em produção nem alterar tasks.md.

Leia data-model e contratos. Proponha migração com impacto, rollback e integridade; execute somente em banco local descartável autorizado. Teste schema, constraints e consultas. Reporte se não houver banco de teste.

Retorne o envelope do protocolo.

## Integração de qualidade v2
Aplique TDD e BDD a regras de persistência; testes com banco descartável. Preserve evidências RED/GREEN. Não altere política.
