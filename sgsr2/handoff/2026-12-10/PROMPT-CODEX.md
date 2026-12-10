# Pedido para o Codex (com acesso aos repositórios)

Cole no Codex (chatgpt.com/codex) com o repositório conectado. Ele pode clonar, rodar testes e abrir uma branch própria.

```text
Repositório principal: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2
Branch base: dqxi/sgsr2-debuggable (https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/tree/dqxi/sgsr2-debuggable)
Repositório irmão (só leitura): https://github.com/eduaguiar122/dqxi-android-lab (branch work/dqxi-60fps-resolucao-2026-12-09)
Leia primeiro: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/handoff/2026-12-10/RESULTADOS.md, https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/EVIDENCIAS.md,
https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/ARQUITETURA.md e o relatório https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/reports/2026-12-09/DEBUGGABLE_APK_AND_DEVICE_TEST_AUDIT.md (§12).

Contexto: motor N+ 3.7.6 (MIT) + SGSR 2 (BSD-3) no port Android de DRAGON QUEST XI S; Galaxy S24 Ultra, Adreno 750. Medido no
aparelho: o SGSR 2 custa ~4,35 ms por quadro (upscale 2,95 ms + RCAS 0,79 ms fixos na saída 1920x1080); a 60 FPS o orçamento é
16,7 ms e, quente, o sistema corta o relógio da GPU ~35%. Com "Ajustada ao FPS" a cena cai ao piso (960x540) e o jogo fica em 54 fps.

Tarefa:
1. Crie a branch codex/sgsr2-adreno-perf a partir de dqxi/sgsr2-debuggable. Não mexa em outras branches nem faça merge.
2. Rode os testes: python3 -B -I -m unittest discover -s sgsr2/tests -p 'test_*.py' (sem o SDK do Android alguns pulam; diga quais).
3. Audite sgsr2/patches/nplus-3.7.6-sgsr2.patch (sincronização Vulkan, layouts, histórico, jitter) e proponha, num relatório em
   sgsr2/reports/<data>/, como baratear upscale e RCAS no Adreno: 2 passes, fp16, workgroup, RCAS fundido ou opcional. Implemente
   só o que puder testar no laboratório (lavapipe/imglab do repositório), atrás de uma opção desligada por padrão.
4. Audite sgsr2/device/dqxi_sgsr2.sh, dqxi_sgsr2_apk.py, axml_edit.py e dqxi_pacote.py e adicione testes para o que faltar.
5. Marque cada afirmação como COMPROVADO (teste rodado), INFERIDO ou PENDENTE. Nada de "testado no aparelho": você não tem o aparelho.

Proibido: subir APK, chaves de assinatura, prod.keys, firmware, ROM/NSP/XCI, saves, logcat, DLL/EXE/PAK proprietários, número de
série ou IP do aparelho; código da Unreal Engine; instalar algo no aparelho; desinstalar o app; trocar a chave de assinatura;
habilitar por padrão algo ainda não validado; mascarar falha de teste. Endereços de memória só amarrados ao build ID.
Entregue: commits pequenos na sua branch, o relatório e um resumo do que mudou e do que o dono precisa testar no celular.
```
