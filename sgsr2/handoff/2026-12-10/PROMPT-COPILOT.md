# Pedido para o GitHub Copilot Chat (plano Free)

> **Versão mais nova:** [PROMPT-COPILOT-FREE.md](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/handoff/2026-12-10/PROMPT-COPILOT-FREE.md), com 5 mensagens curtas e links para as linhas exatas do código. Prefira aquela.

Cole o bloco abaixo no Copilot Chat (github.com/copilot). O plano Free tem poucas mensagens de chat por mês e não tem o agente de
código, por isso o pedido é de leitura, por links, e cabe em poucas respostas. Se ele parar no meio, mande só "continue da parte N".

```text
Você vai auditar um projeto open source, só lendo os arquivos pelos links abaixo (abra cada link; não suponha conteúdo que não leu).
Responda em português do Brasil, curto, em partes numeradas. Não gere PR nem altere nada: só aponte problemas e sugira correções em
trechos pequenos, com o link e a linha.

Projeto: motor N+ 3.7.6 (MIT) com o upscaler temporal Snapdragon Game Super Resolution 2 (SGSR 2, BSD-3) para o port Android de
DRAGON QUEST XI S, num Galaxy S24 Ultra (Adreno 750, Android 17).

Repositório: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2
Branch: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/tree/dqxi/sgsr2-debuggable
Commits da branch: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/commits/dqxi/sgsr2-debuggable
Resultados até agora: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/handoff/2026-12-10/RESULTADOS.md
Evidências: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/EVIDENCIAS.md
Relatório (ver §12.4 a §12.6): https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/reports/2026-12-09/DEBUGGABLE_APK_AND_DEVICE_TEST_AUDIT.md
Arquitetura: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/ARQUITETURA.md
Patch do motor: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/patches/nplus-3.7.6-sgsr2.patch
Kit do Termux: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/device/dqxi_sgsr2.sh
Gerador de APK: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/device/dqxi_sgsr2_apk.py
Editor do manifesto: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/device/axml_edit.py
Pacote de logs: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/device/dqxi_pacote.py
Testes: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/tree/dqxi/sgsr2-debuggable/sgsr2/tests
CI: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/.github/workflows/sgsr2-engine.yml
Licenças: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/LICENCAS.md
Repositório irmão (laboratório): https://github.com/eduaguiar122/dqxi-android-lab/tree/work/dqxi-60fps-resolucao-2026-12-09

Parte 1 - Desempenho do SGSR 2 no Adreno (o mais importante). Leia o patch. Os passes medidos no aparelho: convert 0,24 ms,
activate 0,37 ms, upscale 2,95 ms, RCAS 0,79 ms (saída 1920x1080, cena 960x540). O orçamento é 16,7 ms e o aparelho esquenta e
corta o relógio da GPU. Sugira como baixar upscale + RCAS: variante de 2 passes, meia precisão (fp16), tamanho de workgroup,
leituras de textura, barreiras, fundir o RCAS no upscale. Diga o ganho esperado e o risco de cada um.

Parte 2 - Correção do patch: sincronização Vulkan (barreiras, layouts), recursos que vazam, reset de histórico, jitter.

Parte 3 - Segurança do kit e do gerador de APK: nunca apagar dados do usuário, nunca desinstalar o app, nunca expor a chave de
assinatura, saves, número de série ou IP; erros sempre com mensagem.

Parte 4 - Testes que faltam (os testes usam só dados sintéticos).

Regras: não peça nem sugira subir APK, chaves, prod.keys, firmware, ROM, saves, logcat ou DLL proprietária ao repositório; não sugira
código da Unreal Engine (EULA da Epic); qualquer endereço de memória precisa estar amarrado ao build ID do executável.
Ao final, liste as 5 mudanças de maior valor em ordem.
```
