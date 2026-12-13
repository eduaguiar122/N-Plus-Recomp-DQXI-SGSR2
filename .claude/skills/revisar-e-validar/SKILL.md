---
name: revisar-e-validar
description: Revisa um diff ou PR, executa os testes pertinentes, verifica fontes primárias e documenta o que foi comprovado e o que falta testar neste projeto.
---

# Revisar e validar

1. Leia as instruções do repositório e identifique o commit, o objetivo e os arquivos afetados. Examine o diff antes de sugerir mudanças. Priorize regressões observáveis e anote arquivo, linha, impacto e evidência.
2. Use GitHub para consultar commits, PRs, jobs e artefatos quando necessário. Não publique comentários, não dê merge e não reexecute jobs sem pedido. Use Context7 para consultar documentação pública da versão usada; confirme divergências na documentação oficial. Não envie código privado, ROMs, chaves, saves ou traces ao Context7.
3. Para C/C++/Vulkan, revise tempo de vida de imagens e buffers, layouts, sincronização, dimensões e invalidação do histórico temporal. Verifique os testes existentes e os resultados reais do CI. Não substitua teste de APK no S24 Ultra por teste sintético ou por build bem-sucedido.
4. Ao validar um APK, documente commit, variante e package ID; confirme no APK gerado se é depurável. Preserve a instalação normal, mods PT-BR e Lossless Scaling. Não trate SGSR2 integrado, melhoria de desempenho ou ganho visual como comprovados sem medidas no aparelho.
5. Entregue achados por gravidade, comandos e resultados, e o menor próximo teste necessário. Separe “passou”, “falhou” e “não executado”. Atualize documentação apenas se a mudança ou a solicitação pedir.
