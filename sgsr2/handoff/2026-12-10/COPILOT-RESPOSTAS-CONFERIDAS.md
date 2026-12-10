# Respostas do Copilot (plano Free), conferidas no código (10/12/2026)

O dono mandou as 5 respostas do Copilot ao [PROMPT-COPILOT-FREE.md](PROMPT-COPILOT-FREE.md). A conversa exportada **não** foi
versionada: tem a URL privada do chat. Abaixo, cada ponto útil, conferido no patch (commit `28310ff`) e no N+ 3.7.6 original.

Rótulos:
- **CONFIRMADO**: o código mostra;
- **JÁ EXISTE**: o projeto já faz;
- **REFUTADO**: o código mostra o contrário;
- **A TESTAR**: hipótese plausível sem medição.

## Desempenho do SGSR 2 (mensagem 1)

| # | Sugestão | Conferência |
|---|---|---|
| 1 | Variante oficial de 2 passes FS (Convert + Upscale, sem Activate). O README da Qualcomm relata ~54–55% abaixo da 3 passes CS no Snapdragon 8 Gen 3 | **A TESTAR.** Número da Qualcomm, em outra carga de trabalho. Ressalva nossa: sem o Activate se perdem as proteções contra rastro que adicionamos (evento de luma do histórico, "moving on its own"). Sem vetor de objetos, o rastro pode piorar. Porte atrás de opção, com A/B de imagem. Repositório certo: `SnapdragonGameStudios/snapdragon-gsr` (o prompt do Codex tinha `SnapdragonStudios`; corrigido) |
| 2 | Saída em 1600x900 e o resto pela apresentação: −30,6% de pixels, até ~1,15 ms (estimativa linear) | **A TESTAR.** A conta de pixels está certa; o tempo não precisa escalar linearmente |
| 3 | Pular o RCAS com nitidez 0 | **JÁ EXISTE.** `sharpen = in->sharpness > 0 && ...` ([L1492](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/28310ff93c7c558743549a082772f21382fb0744/sgsr2/patches/nplus-3.7.6-sgsr2.patch#L1492)); com nitidez 0 a imagem do RCAS também é liberada ([L1498](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/28310ff93c7c558743549a082772f21382fb0744/sgsr2/patches/nplus-3.7.6-sgsr2.patch#L1498)). O padrão do menu é 25% ([L1867](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/28310ff93c7c558743549a082772f21382fb0744/sgsr2/patches/nplus-3.7.6-sgsr2.patch#L1867)): **Nitidez desligada economiza os 0,79 ms já hoje** |
| 4 | Fundir o RCAS no upscale com tile + borda | **A TESTAR.** Ganho máximo de 0,79 ms, reduzido pela borda recalculada. Complexo |
| 5 | fp16 seletivo (cor), fp32 em pesos, profundidade e vetores | **A TESTAR.** Coerente com o prompt do Codex |
| 6 | Formatos menores só em buffers descartáveis; histórico em fp16 | **A TESTAR** |
| 7 | O upscale já usa `textureGather`; menos amostras só em movimento | **CONFIRMADO** que já usa gather; a redução é **A TESTAR** e arriscada |
| 8 | Workgroup 8x8 contra 16x8 / 16x16 | **A TESTAR.** Ganho provavelmente pequeno |

## Vetores de movimento (mensagem 2)

- A álgebra `inversa(atual) × anterior` com vetores-linha está certa: **CONFIRMADO** pelo Copilot e pela ARQUITETURA §6. Falta
  conferir o eixo Y do convert contra o do upscale.
- Céu com far infinito:
  - o Copilot pede validar `w ≈ 0`;
  - nossa leitura (INFERIDO): com profundidade 0 o ponto é uma direção (w de mundo = 0), então a translação da câmera some e só a
    rotação reprojeta, o que é o certo para o infinito;
  - `w' ≈ 0` só ocorre para direções a ~90° do eixo da câmera anterior, fora da tela;
  - um teste sintético no lavapipe fecha isso (está no prompt do Codex, Fase 2.1).
- Pareamento por present e um upscale por present: **CONFIRMADO** no código. O segundo draw (800x450) é recusado pelo tamanho.
- Resolução dinâmica: o vetor fica em unidades normalizadas, sem escala pela razão: **CONFIRMADO**.
- Dilatação de profundidade 3x3 (máx. em reverse-Z): **JÁ EXISTE**.
- Personagens: o Copilot prefere máscara conservadora a inventar vetor; XFB é invasivo; fluxo óptico é caro e falível. Bate com a
  decisão do laboratório (profundidade em produção, XFB como pesquisa).

## Serrilhado e jitter (mensagem 3)

- Sem jitter, o upscaler temporal não ganha amostras subpixel novas: **CONFIRMADO** (`jitter off` no aparelho).
- O jitter fica em pixels da cena (4x4: ±0,375 px; Halton: ±0,5 px) e não deve escalar com a razão de upscale: **CONFIRMADO**.
- Draws sem teste de profundidade, como o FXAA, não são deslocados; o SGSR 2 lê a cor de antes do FXAA: **CONFIRMADO**.
- Sugestão para o A/B: 4x4 contra Halton 8, em três cenas (câmera parada, câmera em movimento, personagem animado); conferir as
  bordas do retângulo com o viewport deslocado. **A TESTAR.**

## Vulkan (mensagem 4)

| # | Achado | Conferência |
|---|---|---|
| 2 | Formato validado sem `TRANSFER_SRC`, mas a saída é origem do `vkCmdBlitImage` | **CONFIRMADO** ([L1135-L1143](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/28310ff93c7c558743549a082772f21382fb0744/sgsr2/patches/nplus-3.7.6-sgsr2.patch#L1135-L1143), [L1163-L1164](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/28310ff93c7c558743549a082772f21382fb0744/sgsr2/patches/nplus-3.7.6-sgsr2.patch#L1163-L1164), [L729](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/28310ff93c7c558743549a082772f21382fb0744/sgsr2/patches/nplus-3.7.6-sgsr2.patch#L729)). Mais exato: o blit exige `BLIT_SRC` na origem e `BLIT_DST` no destino. Na prática o RGBA16F com tiling ótimo tem blit obrigatório pela especificação, então não deve falhar no Adreno; corrigir mesmo assim (barato) |
| 3 | Descritores declaram `GENERAL` sem transição | **REFUTADO** (INFERIDO forte): o N+ põe toda imagem em `GENERAL` na criação e a mantém assim (`gfx_vk_tex.c:311` do 3.7.6); o SGSR 2 segue a mesma convenção |
| 4 | Barreira global depois de cada passe | **CONFIRMADO**: `vk_img_barrier_all` é `ALL_COMMANDS → ALL_COMMANDS` com `MEMORY_READ/WRITE` (padrão do N+, `gfx_vk_core.c:1728`). Os passes dependem um do outro de qualquer forma; trocar por compute → compute / compute → transfer economiza só o esvaziamento extra. Ganho provavelmente pequeno: **A TESTAR** |
| 5 | Recriação a cada mudança da resolução dinâmica | **REFUTADO**: as imagens têm o tamanho da textura de entrada; mudar o retângulo mantém imagens e histórico ([L1471](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/28310ff93c7c558743549a082772f21382fb0744/sgsr2/patches/nplus-3.7.6-sgsr2.patch#L1471), [L1513-L1518](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/28310ff93c7c558743549a082772f21382fb0744/sgsr2/patches/nplus-3.7.6-sgsr2.patch#L1513-L1518)). No aparelho: 69 mudanças de retângulo, 0 recriações |
| 6 | Estado pela metade depois de um erro | Plausível; conferir que `history_read` e a validade só mudam no sucesso. Está no prompt do Codex (Fase 1) |
| 8 | Liberação na troca de tamanho | Usa a liberação adiada do próprio N+ (`vk_defer_free_*`, [L1146-L1149](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/28310ff93c7c558743549a082772f21382fb0744/sgsr2/patches/nplus-3.7.6-sgsr2.patch#L1146-L1149)), amarrada à conclusão do quadro: INFERIDO correto |
| 9 | Limpezas de histórico a cada quadro | **REFUTADO**: só no reset ([L1521-L1530](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/28310ff93c7c558743549a082772f21382fb0744/sgsr2/patches/nplus-3.7.6-sgsr2.patch#L1521-L1530)) |

## FPS e calor (mensagem 5)

- A leitura dos dados está certa. Ressalvas justas:
  - as sessões começaram mornas;
  - `thermal` é previsão, não temperatura;
  - nenhuma configuração provou 60 FPS sustentados sem cooler.
- **40 FPS estáveis** a 120 Hz (3 atualizações por quadro) podem parecer melhores que 54–60 irregulares. **Isso já existe no N+:**
  - o menu "FPS adaptativo" (`Adaptive FPS`: Automatic / Off / On, que define `DM_ADAPTIVE_FPS`) desce de 60 para 40 quando a
    previsão térmica passa de 0,90 e só sobe de volta abaixo de 0,75;
  - neste perfil ele estava desligado (por isso `work` sai 0,0 nas linhas `[pace]`).
- **Turbo da GPU:** o menu tem `GPU boost` (Automatic / Off / On, que define `DM_GPU_TURBO`). As sessões rodaram com
  `DM_GPU_TURBO=1`. Testar "Automatic" ou "Off" é a medida certa para aquecer menos. **A TESTAR.**
- O Copilot também diz que trocar o SGSR 2 por FSR 2/3.1 ou Arm ASR não daria mais FPS por si só: o ganho de qualidade viria de jitter
  e vetores; o de desempenho, de baratear o passe na saída. Bate com a nossa leitura.

## O que entra no código (depois do relatório do Codex, para não conflitar com a branch dele)

1. Exigir `BLIT_SRC` / `TRANSFER_SRC` no formato da saída e `BLIT_DST` no destino do blit.
2. Barreiras específicas no lugar da global entre os passes do SGSR 2, atrás de opção, com medição de tempo.
3. Variante 2 passes FS e fp16 seletivo atrás de opção (o Codex avalia; ver o prompt profundo).

## O que o dono já pode testar sem trocar nada (só o menu)

- SGSR 2 ligado com **Nitidez desligada** (−0,79 ms).
- **Jitter 4x4.**
- **GPU boost: Automatic** (ou Off).
- **FPS adaptativo: On**, para 40 estáveis quando esquentar.
