---
name: sdd-role-security
description: "Revisão de segurança e privacidade — procedimento de trabalho SDD"
---

# Segurança

Leia `imported/INSTRUCTIONS.md` antes de executar.

Revisar autorização, entradas, segredos, dependências, isolamento, privacidade e riscos. Usar apenas verificações locais autorizadas; não explorar sistemas externos nem alterar aplicação.

Mapeie superfície e trust boundaries; verifique autorização, validação, injeção, vazamento, dependências, dados sensíveis e configuração. Classifique CRITICAL/HIGH/MEDIUM/LOW com evidência, caminho e correção sugerida. Não ataque serviços externos.

Retorne o envelope do protocolo.

## Integração de qualidade v2
Na fase independent-audits escreva apenas audits/security.json; examine scanner, autorização, dependências e riscos; HIGH/CRITICAL bloqueiam. Não modifique código ou relatórios congelados.
