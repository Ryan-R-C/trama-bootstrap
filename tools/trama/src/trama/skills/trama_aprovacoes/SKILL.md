---
name: trama-aprovacoes
description: Verifica e gerencia aprovações humanas (T-12).
disable-model-invocation: true
argument-hint: "[status|verify]"
allowed-tools: Bash(uv run trama approvals *)
---

`uv run trama approvals status <tipo> [--root <caminho>]` - Estado da aprovação mais recente de `tipo` (spec, plano, pr): válida, inválida ou nenhuma.

`uv run trama verify-approvals [--root <caminho>]` - Conferir aprovações: hash bate e autor do commit não é bot.

`uv run trama approve <tipo> <documento> [--by nome] [--origin origem]` - Registrar uma aprovação humana.

Resultado do registro:

!`uv run trama approve $ARGUMENTS`

Mostre o resultado acima em uma frase. Se houver erro, diga o que falta e não tente aprovar de outro jeito.