---
name: revisar-e-validar
description: Revise diffs, PRs e regressões deste projeto; investigue falhas de CI e separe testes executados de validações ainda pendentes.
---

# Revisar e validar

- Identifique a revisão e a base, leia as instruções locais e preserve alterações de terceiros. Use os recursos GitHub autorizados para diffs, jobs e artefatos. Não publique revisão, dê merge ou reexecute jobs sem pedido.
- Para APIs externas, confirme a versão nos manifests/headers e consulte Context7 ou a documentação oficial. Envie só nomes de bibliotecas, versões e perguntas genéricas: nunca código privado, chaves, ROMs, saves ou traces.
- Em C/C++ e Vulkan, revise vida útil de recursos, layouts, barreiras, dimensões, histórico temporal e caminhos de fallback. Use os testes e logs de CI existentes; não confunda build bem-sucedido com teste no aparelho.
- Para APK, registre commit, package ID, variante e se o artefato é depurável. Preserve a instalação normal, a aba de mods PT-BR e Lossless Scaling. Só afirme ganho visual ou de FPS com dados reais do S24 Ultra.
- Relate achados por gravidade com arquivo/linha, impacto e evidência. Registre comandos e se passaram, falharam ou não foram executados. Documente o menor próximo teste que fecha cada lacuna.
