# DQXI S + SGSR 2 no Android: resultados até 10/12/2026

Aparelho: Galaxy S24 Ultra (Snapdragon 8 Gen 3, Adreno 750), Android 17. Port: DRAGON QUEST XI S feito pelo N+ (versão 1.0.3).
Motor: N+ 3.7.6 com o patch SGSR 2 (hook `nplus-3.7.6-2026-12-09.3`). Branch: [`dqxi/sgsr2-debuggable`](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/tree/dqxi/sgsr2-debuggable).
Detalhes e provas: [relatório §12](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/reports/2026-12-09/DEBUGGABLE_APK_AND_DEVICE_TEST_AUDIT.md), [EVIDENCIAS.md](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/EVIDENCIAS.md).

## O que já foi provado no aparelho (COMPROVADO_DEVICE)

| Etapa | Resultado |
|---|---|
| APK debuggable | Gerado no próprio celular com a chave original do criador do N+ (a chave não sai do aparelho); instalado por cima, `run-as` funciona |
| Backup | Pasta privada do jogo copiada (56 itens, 39 MB, sha256 conferido) antes dos testes |
| SGSR 2 | Liga pelo menu, 0 falhas; 1600x900 → 1920x1080; o dono achou a imagem mais bonita, ainda com serrilhado (jitter estava desligado) |
| Custo do SGSR 2 | ~5,4 ms com a cena em 1600x900; ~4,35 ms com a cena em 960x540. Fixos na saída 1080p: upscale 2,95 ms + RCAS 0,79 ms |
| Orçamentos de resolução dinâmica a 60 FPS | "Ajustada ao FPS" leva o jogo a reduzir a cena (1376x776 sem SGSR 2; 960x540, o piso, com SGSR 2) |

## FPS (linhas `[pace]`, 5 sessões seguidas, todas sem o cooler)

| Configuração | Frio | Quente (headroom térmico ≥ 0,92) |
|---|---|---|
| Original, SGSR 2 ligado | 51–57 fps | 33 fps |
| Original, SGSR 2 desligado | 60 fps (GPU 15 ms) | 39 fps (GPU 23 ms) |
| Ajustada ao FPS, SGSR 2 desligado | 60 fps | 54–58 fps |
| Ajustada ao FPS, SGSR 2 ligado | 56–59 fps | 54 fps |

Causa da queda: após ~1,5–2 min o Android corta o relógio da GPU (o mesmo quadro passa de 15 para 23 ms, mesmo com
`DM_GPU_TURBO=1`); a 120 Hz isso vira 40 fps. "Ajustada ao FPS" segura 54–60. Com o SGSR 2 a cena chega ao piso e os ~3,75 ms fixos
na saída impedem os 60.

## Pendente

1. Medir com o cooler GameSir FX5 (nenhum teste foi feito com ele); Jitter ligado e Nitidez desligada.
2. Baratear os passes `upscale` e RCAS do SGSR 2 no Adreno (variante 2 passes, fp16, tamanho de workgroup, nitidez opcional ou fundida).
3. Medir também a CPU (`work` sai 0,0 porque a taxa adaptativa está desligada no perfil).
4. Números finais com o APK não-debuggable; `restaurar` no fim.

Auditoria profunda (vetores de movimento, otimização e reconstrução): [PROMPT-CODEX-AUDITORIA-PROFUNDA.md](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/handoff/2026-12-10/PROMPT-CODEX-AUDITORIA-PROFUNDA.md).
Copilot Free em 5 mensagens: [PROMPT-COPILOT-FREE.md](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/handoff/2026-12-10/PROMPT-COPILOT-FREE.md).
Pedidos curtos anteriores: [Copilot (plano Free)](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/handoff/2026-12-10/PROMPT-COPILOT.md) e [Codex](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/handoff/2026-12-10/PROMPT-CODEX.md).

Auditoria do Codex juntada à branch (merge `97a4b51`; o CI reproduziu os quatro SHA-256 do relatório):
[CODEX_DEEP_AUDIT.md](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/reports/2026-12-10/CODEX_DEEP_AUDIT.md).
Resultado do censo dos vetores (10/12): **o jogo não grava vetores de movimento**: [VETORES_RESULTADO.md](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/reports/2026-12-10/VETORES_RESULTADO.md).
Auditoria profunda pedida ao Codex (tudo o que falta, cruzando com as versões posteriores da UE): [PROMPT-CODEX-VETORES-SGSR2.md](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/handoff/2026-12-10/PROMPT-CODEX-VETORES-SGSR2.md).
Teste feito, motor `.5`, vetores de movimento do jogo:
[TESTE-VETORES.md](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/handoff/2026-12-10/TESTE-VETORES.md).
Captura Vulkan no próprio celular (GFXReconstruct, sem PC):
[CAPTURA-GFXR.md](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/handoff/2026-12-10/CAPTURA-GFXR.md).
Rodadas de desempenho do `.4`, adiadas: [TESTE-MOTOR-4.md](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/handoff/2026-12-10/TESTE-MOTOR-4.md).
