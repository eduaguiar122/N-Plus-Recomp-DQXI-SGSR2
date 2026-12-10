# Codex: auditoria profunda do DQXI S + SGSR 2 no Android

> **Para o dono do projeto:** no Codex (chatgpt.com/codex), com o repositório `eduaguiar122/N-Plus-Recomp-DQXI-SGSR2` conectado, mande
> só esta frase:
>
> `Leia e execute integralmente as instruções do arquivo https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/handoff/2026-12-10/PROMPT-CODEX-AUDITORIA-PROFUNDA.md`
>
> O laboratório `eduaguiar122/DQXI-Android-Lab` é **privado**: conecte-o também ao Codex (configurações do ambiente → repositórios),
> senão ele não abre os links da seção 1 que apontam para lá.
>
> Se ele parar antes do fim, mande: `continue da fase N do PROMPT-CODEX-AUDITORIA-PROFUNDA.md, sem refazer o que já está no relatório`.

---

## 0. Quem você é nesta tarefa e como trabalhar

Você é um auditor sênior de renderização em tempo real no mobile, com foco em Vulkan, GPUs Adreno, upscalers temporais (SGSR 2, FSR 2/3,
Arm ASR, TAAU) e vetores de movimento. Faça uma **auditoria profunda de verdade**, não um resumo:

- Leia o código antes de opinar. Toda afirmação sobre código cita **arquivo e linha, com link**.
- **Não invente medições.** Você não tem o celular. Os únicos números de aparelho são os dos relatórios linkados (seção 2). Todo número
  seu é **ESTIMADO**, com o método da estimativa (contagem de acessos à memória, ALU, tamanho das imagens, banda).
- Marque cada conclusão com um rótulo:
  - `COMPROVADO_CODIGO`: você leu o código;
  - `COMPROVADO_TESTE`: você rodou um teste e ele passou (diga o comando);
  - `COMPROVADO_DEVICE`: só o que já está nos relatórios do aparelho;
  - `ESTIMADO`, `INFERIDO`, `PENDENTE` ou `BLOQUEADO`, este último dizendo o motivo.
- **Não pare no primeiro erro.** Se uma ferramenta faltar, registre `BLOQUEADO`, siga com o resto e diga o que destravaria.
- Prefira **provar com testes** (laboratório lavapipe, imagens sintéticas) a argumentar.
- Toda mudança de comportamento nova entra **atrás de uma opção desligada por padrão** (variável `DM_VK_SGSR2_*` ou item de menu
  desligado). O padrão atual do jogo não muda.
- Responda e escreva o relatório em **português do Brasil**, claro. No fim, inclua um resumo para leigo.

## 1. Links (abra cada um; nada é automático)

**Repositório principal (público):** https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2
- Branch base: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/tree/dqxi/sgsr2-debuggable
- Commits: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/commits/dqxi/sgsr2-debuggable
- Execuções do CI: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/actions

Leia primeiro:
- Resultados até agora: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/handoff/2026-12-10/RESULTADOS.md
- Arquitetura (vetores de movimento §6, jitter §7, memória §9, limites §12): https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/ARQUITETURA.md
- Evidências: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/EVIDENCIAS.md
- Relatório do aparelho (§12.4 a §12.6): https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/reports/2026-12-09/DEBUGGABLE_APK_AND_DEVICE_TEST_AUDIT.md
- Teste de 60 FPS: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/TESTE-60FPS.md

Código:
- Patch do motor (o SGSR 2 inteiro está aqui): https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/patches/nplus-3.7.6-sgsr2.patch
  - Arquivos que ele cria ou muda (em `nxnative/dm/`):
    - `android/gfx_vk_sgsr2.c` e `.h`
    - `android/gfx_vk_sgsr2_frame.c` e `.h`
    - `android/gfx_vk_exec_sgsr2.inc`, `android/gfx_vk_exec.c`, `android/gfx_vk_core.c`, `android/gfx_vk.h`
    - `android/shaders/sgsr2_convert.comp`, `sgsr2_activate.comp`, `sgsr2_upscale.comp`, `sgsr2_rcas.comp`
    - `android/graphics_android.c` (menu), `android/java/org/nx2a/GameMenu.java`, `MenuSections.java`
    - `gfx/nvn/hle_nvn.c`, `host/hle_fpslock.c` (orçamentos da resolução dinâmica), `games/01006C300E9F0000/android.tsv`,
      `android/tools/android_profile.py`, `android/build.py`, `LICENSE.sgsr2.txt`
- Patch antigo, para comparar: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/patches/nplus-3.7.0-sgsr2.patch
- Build reprodutível: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/build/build_host.sh
- CI: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/.github/workflows/sgsr2-engine.yml
- Kit do Termux: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/device/dqxi_sgsr2.sh
- Gerador de APK, editor do manifesto e pacote de logs: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/tree/dqxi/sgsr2-debuggable/sgsr2/device
- Testes: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/tree/dqxi/sgsr2-debuggable/sgsr2/tests
- Licenças: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/LICENCAS.md
- Auditorias anteriores do SGSR 2: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/tree/dqxi/sgsr2-debuggable/docs

**Laboratório (privado; vetores de movimento, harness Vulkan, censo):** https://github.com/eduaguiar122/dqxi-android-lab
- Se você não conseguir abrir, registre `BLOQUEADO (sem acesso ao laboratório)` e siga com o repositório principal; a ARQUITETURA.md resume o laboratório.
- Branch da pesquisa: https://github.com/eduaguiar122/dqxi-android-lab/tree/work/dqxi-sgsr2-continuation-2026-12-02
- Branch dos relatórios de 60 FPS: https://github.com/eduaguiar122/dqxi-android-lab/tree/work/dqxi-60fps-resolucao-2026-12-09
- Decisão de arquitetura do velocity: https://github.com/eduaguiar122/dqxi-android-lab/blob/work/dqxi-sgsr2-continuation-2026-12-02/docs/audits/dqxi-motion-vector-architecture-decision.md
- Velocity nativo da UE4.18: https://github.com/eduaguiar122/dqxi-android-lab/blob/work/dqxi-sgsr2-continuation-2026-12-02/docs/audits/dqxi-native-velocity-audit.md
- Contrato de entradas do SGSR 2: https://github.com/eduaguiar122/dqxi-android-lab/blob/work/dqxi-sgsr2-continuation-2026-12-02/docs/audits/dqxi-sgsr2-input-contract-audit.md
- Mapa de passes e shaders: https://github.com/eduaguiar122/dqxi-android-lab/blob/work/dqxi-sgsr2-continuation-2026-12-02/docs/audits/dqxi-pipeline-shader-semantic-map.md
- Mapa NVN → Vulkan do host: https://github.com/eduaguiar122/dqxi-android-lab/blob/work/dqxi-sgsr2-continuation-2026-12-02/docs/audits/dqxi-nvn-vulkan-host-map.md
- UE4.18 Mobile/Deferred e velocity: https://github.com/eduaguiar122/dqxi-android-lab/blob/work/dqxi-sgsr2-continuation-2026-12-02/reports/dqxi-ue418-mobile-deferred-velocity-audit-2026-12-06.md
- Máscara reativa p34/p36: https://github.com/eduaguiar122/dqxi-android-lab/blob/work/dqxi-sgsr2-continuation-2026-12-02/reports/dqxi-reactive-mask-p34-p36-static-audit-2026-12-06.md
- Cache temporal por transform feedback: https://github.com/eduaguiar122/dqxi-android-lab/blob/work/dqxi-sgsr2-continuation-2026-12-02/reports/dqxi-xfb-temporal-cache-harness-2026-12-04.md
- Censo DGF `.20` (identidade dos draws): https://github.com/eduaguiar122/dqxi-android-lab/blob/work/dqxi-sgsr2-continuation-2026-12-02/reports/dqxi-dgf20-auditoria-2026-12-04.md
- Harness Vulkan do SGSR 2 (lavapipe + validação, `imglab`): https://github.com/eduaguiar122/dqxi-android-lab/tree/work/dqxi-sgsr2-continuation-2026-12-02/tests/vk_harness
- Harnesses de velocity e XFB:
  - https://github.com/eduaguiar122/dqxi-android-lab/tree/work/dqxi-sgsr2-continuation-2026-12-02/tests/velocity_harness
  - https://github.com/eduaguiar122/dqxi-android-lab/tree/work/dqxi-sgsr2-continuation-2026-12-02/tests/xfb_temporal_cache
  - https://github.com/eduaguiar122/dqxi-android-lab/tree/work/dqxi-sgsr2-continuation-2026-12-02/tests/xfb_harness
- Patches da linha nx2android (histórico das ideias: jitter, cor antes do FXAA, kernel suave, histórico): https://github.com/eduaguiar122/dqxi-android-lab/tree/work/dqxi-sgsr2-continuation-2026-12-02/patches

**Fontes externas, para comparar e portar.** Confirme você mesmo o link, a licença e a versão de cada uma:
- N+ Recomp (motor base, MIT): https://github.com/sinxzinho97/N-Plus-Recomp (release v3.7.6, o ZIP de hash fixo usado em `build_host.sh`)
- Snapdragon Game Super Resolution (SGSR 1 e 2, variantes 3 passes CS, 2 passes CS e 2 passes FS; BSD-3): https://github.com/SnapdragonGameStudios/snapdragon-gsr
- AMD FidelityFX FSR 2 / FSR 3.1 upscaler (MIT): https://github.com/GPUOpen-LibrariesAndSDKs/FidelityFX-SDK
- Arm Accuracy Super Resolution (derivado do FSR 2, otimizado para mobile, MIT): https://github.com/arm/accuracy-super-resolution
- Fork privado da UE 4.18 do dono (só se você tiver acesso; **somente leitura**):
  https://github.com/eduaguiar122/UnrealEngine-4.18-DQXI-SGSR2/tree/dqxi-sgsr2-dev. **Nunca copie código da Unreal** para os
  repositórios públicos (EULA da Epic). Cite só nomes de arquivos, funções e CVars.

## 2. O que já se sabe (fatos com rótulo)

**Aparelho:** Galaxy S24 Ultra (SM8650, Adreno 750), Android 17, tela de 120 Hz LTPO (o log mostra o refresh alternando entre 8,32 ms e
16,6 ms). **Jogo:** DRAGON QUEST XI S, Unreal Engine 4.18, port Android 1.0.3 gerado pelo N+. A swapchain é 1080x2340 pré-rotacionada
(janela 2340x1080). A saída do jogo é 1920x1080 e a cena é 1600x900.

**Ordem do quadro** (COMPROVADO_DEVICE em logs anteriores):
1. base pass e iluminação;
2. `s2.p55` tonemap;
3. `s2.p56` AA de borda pós-tonemap (provavelmente FXAA);
4. `s2.p57` upscale do jogo para a saída (fs `bf89a9ea913b4025`);
5. HUD.

Não há velocity nativo, nem jitter, nem TAA nos quadros observados: nenhum alvo `R16G16` nos slots 0–1 em 66 passes, e
`ViewToClip[2][0..1] = 0` em 16 Views. Os slots 2–5 do base pass são PENDENTE.

**O que o SGSR 2 faz hoje** (COMPROVADO_CODIGO, ARQUITETURA.md):
- Substitui o draw do `s2.p57` e usa a cor de antes do FXAA.
- Profundidade reverse-Z 1600x900.
- Câmera lida do UBO do fs `ede44d334b976bb1` (WorldToClip no byte 64, ViewToClip no byte 384).
- **Só a variante de 3 passes em compute**: convert → activate → upscale, mais RCAS separado.
- `velocity` nulo: a imagem de velocity fica zerada e o convert reprojeta cada pixel **só pela câmera**, com
  `clip_to_prev_clip = inversa(WorldToClip atual) × WorldToClip anterior`.
  - Objetos e personagens que se mexem sozinhos não têm vetor. O activate corta o histórico ali, o que evita rastro mas perde detalhe.
- Jitter de subpixel existe (deslocamento do viewport dos draws de cena, padrão 4x4 ou Halton 8/16/32), mas está **desligado por
  padrão**. A sessão do aparelho rodou com `jitter off`.
- O jogo desenha o mesmo shader de upscale duas vezes por quadro. O segundo draw (800x450) é ignorado por "depth size differs".
- Memória: cerca de 113 MiB a 1080p (INFERIDO, §9).

**Custo medido no aparelho** (COMPROVADO_DEVICE; timestamps de GPU com a barreira depois de cada passe; mediana):

| Cena | convert | activate | upscale | RCAS | Total |
|---|---|---|---|---|---|
| 1600x900 → 1920x1080 | 0,64 ms | 1,00 ms | 3,00 ms | 0,79 ms | ≈ 5,4 ms |
| 960x540 → 1920x1080 | 0,24 ms | 0,37 ms | 2,95 ms | 0,79 ms | ≈ 4,35 ms |

Os passes no tamanho da saída (**upscale + RCAS ≈ 3,75 ms**) são custo fixo. O orçamento a 60 FPS é 16,7 ms.

**FPS e calor** (COMPROVADO_DEVICE, linhas `[pace]`, 5 sessões seguidas, **todas sem o cooler GameSir FX5**; nenhum teste com cooler
foi feito):

| Configuração | Frio | Quente (`thermal` ≥ 0,92) |
|---|---|---|
| Original (1600x900), SGSR 2 ligado | 51–57 fps, GPU 16–18 ms | 33 fps, GPU 27–30 ms |
| Original, SGSR 2 desligado | 60 fps, GPU 15 ms | 39 fps, GPU 23 ms |
| Ajustada ao FPS (orçamentos 16,5/15/17,5/14 ms), SGSR 2 desligado | 60 fps | 54–58 fps (cena 1376x776) |
| Ajustada ao FPS, SGSR 2 ligado | 56–59 fps | 54 fps (cena 960x540) |

- `thermal` é o `AThermal_getThermalHeadroom(10 s)`: 1,0 é o limiar do throttling severo.
- Depois de ~1,5–2 min o sistema corta o relógio da GPU, e o mesmo quadro fica 53–55% mais lento. Isso acontece **mesmo com
  `DM_GPU_TURBO=1`**.
- A 120 Hz, 23 ms viram 40 fps (3 atualizações por quadro).
- Com o SGSR 2 ligado e a cena já em 960x540, o FPS fica em 54. 960x540 é o menor tamanho visto (60% por eixo); um relatório antigo
  dizia que o piso era 1280x720 (REPORTADO). Reconcilie essas duas informações.
- `work p50=0.0` nas linhas `[pace]`: o trabalho de CPU só é registrado quando a taxa adaptativa está ligada, e ela está desligada
  neste perfil. **Não se sabe se a CPU também limita.**

**Qualidade relatada pelo dono:** com o SGSR 2 a imagem ficou "mais bonita", mas ainda com serrilhado. Isso foi com jitter desligado
e a cena em 1600x900. Não há A/B visual das outras configurações.

**Dados brutos:** os logs do aparelho **não** estão no repositório (privacidade). Use só os agregados dos relatórios. Se precisar de
mais, escreva no protocolo de teste (Fase 8) o que o dono deve coletar com o kit (`bash dqxi_sgsr2.sh pacote`).

## 3. Regras invioláveis

1. Nunca suba nem peça: APK, chave de assinatura, `prod.keys`, firmware, ROM/NSP/XCI, saves, logcat, `Lossless.dll` ou outra
   DLL/EXE/PAK proprietária, capturas RenderDoc com conteúdo do jogo, número de série, IP, e-mail ou outro dado pessoal.
2. Nenhum código da Unreal Engine em repositório público.
3. Nenhum endereço de memória novo sem portão: build ID do executável, versão do jogo, vtable/estrutura e faixa plausível dos valores,
   como já faz `hle_fpslock.c`.
4. Não instale nada no aparelho, não desinstale o app, não troque a chave de assinatura, não apague saves e não mexa no `env.txt`.
   Você não tem o aparelho: tudo o que for de aparelho vira **protocolo para o dono**.
5. Não habilite por padrão nada não validado no aparelho. O padrão de hoje continua sendo o padrão.
6. Não mascare falha de teste, não pule testes e não marque como "testado no aparelho" o que só rodou no laboratório.
7. Licenças: SGSR (BSD-3), N+ (MIT), FSR/Arm ASR (MIT). Ao portar código, mantenha os avisos de copyright e atualize `LICENCAS.md`.
   Nada GPL dentro do motor sem análise explícita.
8. Git: crie a branch `codex/auditoria-profunda-sgsr2-2026-12` a partir de `dqxi/sgsr2-debuggable`. Faça commits pequenos e
   descritivos. Não faça push em outras branches, não faça merge e não reescreva histórico.

## 4. Ambiente (verifique antes de começar)

1. Liste o que existe no seu sandbox: `python3`, `gcc`/`clang`, `glslangValidator` ou `glslc`, `spirv-val`, `spirv-opt`, `spirv-cross`,
   Mesa lavapipe (`mesa-vulkan-drivers`), `vulkan-validationlayers`, `vulkaninfo`, Android NDK r27c, `aapt2` e `apksigner`.
2. Se a rede permitir, instale o que faltar **no sandbox** (apt/pip). Se não permitir, registre `BLOQUEADO` e continue.
3. Reproduza o CI:
   - `PYTHONDONTWRITEBYTECODE=1 python3 -B -I -m unittest discover -s sgsr2/tests -p 'test_*.py' -v`;
   - se o NDK estiver disponível, `bash sgsr2/build/build_host.sh 3.7.6`, que baixa o ZIP oficial do N+ 3.7.6 com hash conferido e
     aplica o patch.
   Registre quais testes passaram, quais pularam e por quê.
4. Monte uma árvore de trabalho: o ZIP do N+ 3.7.6 + `nplus-3.7.6-sgsr2.patch` aplicado.
   - Compile os 4 shaders para SPIR-V e rode `spirv-val`.
   - Se der, adapte o harness `tests/vk_harness` do laboratório (escrito para a linha nx2android) aos arquivos `gfx_vk_sgsr2*.c` do
     3.7.6. É a base dos seus testes de correção e de imagem.

## 5. Fase 1: auditoria geral (completa, mas sem perder tempo com estilo)

Para cada achado: id, severidade (crítico / alto / médio / baixo), arquivo e linha com link, evidência, consequência e correção sugerida.
Corrija na sua branch o que for seguro e testável.

1. **Correção Vulkan do SGSR 2:**
   - barreiras e layouts entre os passes e com o render pass do jogo;
   - acesso à memória (`srcAccessMask`/`dstAccessMask`, estágios);
   - vida útil de descritores, imagens e views (recriação, resize, troca de tamanho de saída, o segundo draw 800x450);
   - quadros em voo, *query pools* do timing, comportamento em pausa ou segundo plano (o app suspende a GPU);
   - erros que deixam estado pela metade.
2. **Portões de entrada (fail-closed):**
   - `real_game_frame`, `same_scene_inputs_valid`;
   - convenção de profundidade (exatamente uma);
   - `camera_reprojection_valid`;
   - corte de câmera (limiar de ¼ da tela);
   - mudança de retângulo da cena (69 mudanças numa sessão, 0 cortes);
   - reset do histórico.
3. **Concorrência:** estado global do SGSR 2 entre a thread do menu e a do replay (`vk_sgsr2_set` vale na hora); o censo DGF tinha um
   problema em `g_unimpl_ever`: veja se algo parecido existe aqui.
4. **`hle_fpslock.c` e orçamentos:** portões do endereço, restauração ("Original do jogo" devolve os valores lidos), o caso em que o jogo
   reescreve os valores, e a preferência 0/100/85/70.
5. **Menu e configurações:** persistência em `graphics.settings`, textos PT-BR (`sg_pt()`), estados ("Active", "Waiting",
   "Unavailable", "Off").
6. **Instrumentação:** `vk_sgsr2_timing_last`, as linhas `[pace]`, `scene:`, `SGSR2 ident`. Proponha registrar o trabalho de CPU
   (`work`) mesmo com a taxa adaptativa desligada, em `perf_android.c` do N+ (via o patch). Isso é essencial para separar CPU de GPU.
7. **Kit, APK e CI:** segurança do `dqxi_sgsr2.sh`, do `dqxi_sgsr2_apk.py`, do `axml_edit.py` e do `dqxi_pacote.py`. Nunca apagar dados,
   nunca expor a chave, erros sempre com mensagem, entradas não confiáveis tratadas. Cobertura de testes e reprodutibilidade do CI.
8. **Documentação contra código:** contradições entre ARQUITETURA.md, EVIDENCIAS.md, os relatórios e o código; rótulos errados.

## 6. Fase 2: vetores de movimento (prioridade máxima, profundo)

### 6.1 Auditar a reprojeção por câmera atual (a produção de hoje)

Leia `sgsr2_convert.comp`, `vk_sgsr2_clip_to_prev` e a montagem de `vk_sgsr2_frame_inputs_t`, e prove ou refute cada ponto, de
preferência com teste:

1. **Matemática:**
   - a ordem da multiplicação com a convenção de vetores-linha da UE;
   - a inversão da WorldToClip;
   - o uso de WorldToClip contra ViewToClip, incluindo o que acontece com a translação pré-view da UE (o "PreViewTranslation" das
     matrizes "Translated");
   - a precisão em fp32 em mundos grandes.
2. **Reverse-Z e far infinito:** o céu (profundidade 0), o near de 3 unidades e pixels de profundidade muito pequena.
3. **Pareamento temporal:**
   - as matrizes "anteriores" são mesmo as do quadro do jogo anterior, e não as de um present repetido, do segundo draw ou de um
     quadro de menu?
   - com 60 FPS forçado num jogo de 30, há quadros com a mesma câmera?
4. **Retângulo da cena:** cena dinâmica (960x540 a 1600x900) dentro de uma textura 1600x900; conversão de coordenadas para a saída;
   bordas (o *clamp* já testado no laboratório).
5. **Jitter:** se o jitter do viewport entra na reprojeção ou é removido do vetor; a escala do vetor em pixels da cena contra pixels da
   saída.
6. **Dilatação de profundidade** (profundidade mais próxima num 3x3, como no SGSR 2 e no FSR 2): existe? Está certa nas bordas de
   objetos finos?
7. **Formato e codificação do vetor:** RGBA16F, faixa, precisão, e o formato que o upscale espera (`velocity_is_qcom_encoded`).

**Teste obrigatório:** no lavapipe, cenas sintéticas com profundidade e câmera conhecidas (translação, rotação, zoom de FOV, céu, borda
de objeto). Compare o vetor do convert com o vetor analítico: erro máximo e médio em pixels. Inclua cena dinâmica e retângulo parcial.

### 6.2 Opções para o movimento de objetos e personagens

Avalie cada opção com uma matriz: viabilidade hoje, custo estimado no Adreno 750 (ms e memória), ganho de qualidade, risco de vetor
errado (um vetor errado é pior que nenhum), se muda o jogo, a evidência de aparelho que falta e o próximo passo mínimo.

1. **Cache temporal de `gl_Position` por transform feedback (XFB):** trilha principal do laboratório.
   - O bloqueio é a identidade estável do draw entre quadros (o censo `.20` mostrou que o replay não tem identidade de objeto nem
     geração dos vértices).
   - Proponha uma chave de identidade robusta. Opções: hash do buffer de vértices/índices + pipeline + bindings, ordinal dentro do passe,
     geração do recurso. Diga como validá-la passivamente no aparelho, sem mudar a imagem.
   - Estime o custo do XFB nos 69–133 draws da cena.
2. **Velocity nativo da UE4.18 / TAA da engine (opção 2′):**
   - Ligar isso muda o jogo e depende de prova de que os shaders foram cozidos (E1), de como ligar (E2) e do efeito (E3).
   - Diga o que dá para provar offline, só com leitura dos dados de shader, sem subir conteúdo proprietário.
   - Explique a diferença entre SP_SWITCH (Deferred, SM5) e SP_SWITCH_FORWARD (Mobile) para essa opção.
3. **Saída extra de velocity nos shaders do jogo (sidecar):** confirme ou refute que não traz vantagem sobre o XFB.
4. **Estimativa de movimento na GPU (fluxo óptico / block matching)** sobre a cor e a profundidade da cena em baixa resolução:
   - por exemplo, hierárquico em 1/4 ou 1/8 da cena, só onde o activate detecta movimento que a câmera não explica;
   - híbrido: vetor da câmera + vetor residual;
   - custo estimado, qualidade em superfícies sem textura e partículas, latência, risco de artefatos.
   - Esta é a única opção que não depende da identidade dos draws: **avalie com cuidado** e faça um protótipo no laboratório se for
     promissora.
5. **Máscaras reativas e de transparência:**
   - o caminho p34/p36 do relatório do laboratório;
   - `opaque_color` não usado;
   - partículas e UI dentro da cena.
   Diga o que dá para ganhar sem vetores novos.
6. **Melhorar o activate** (o detector de "histórico inválido"): limiares, kernel suave, proteção de personagens, e o efeito disso
   no serrilhado e no rastro.

Entregue uma **recomendação ordenada** e implemente, atrás de opção desligada, **o primeiro passo** da melhor opção que dê para testar no
laboratório. Para o aparelho, entregue só o protocolo.

## 7. Fase 3: otimização do SGSR 2 no Adreno 750 (prioridade máxima, profundo)

Meta: **upscale + RCAS de ~3,75 ms para bem menos**, sem perder qualidade visível, para o SGSR 2 caber a 60 FPS com folga para o calor.

1. **Análise por passe:**
   - leituras e escritas de memória por pixel;
   - formatos (YCoCg em R32_UINT, 3x RGBA16F, luma R32_UINT, histórico RGBA16F);
   - amostragens e instruções;
   - tamanho do workgroup;
   - barreiras.
   Calcule a banda por quadro em 1080p e compare com a do Adreno 750 (ESTIMADO, com a fonte do número de banda).
2. **Variantes oficiais da Qualcomm:**
   - compare a 3 passes CS em uso com a **2 passes CS** e a **2 passes FS** do repositório oficial;
   - a FS pode usar a memória de tile (GMEM) do Adreno, que o compute não usa;
   - porte a mais promissora atrás de `DM_VK_SGSR2_VARIANT`, com teste no lavapipe.
3. **Meia precisão:**
   - `float16_t`/`mediump`, `VK_KHR_shader_float16_int8` e `storageInputOutput16`; confira o suporte do Adreno 750 pelos dados
     públicos do `vulkaninfo` (gpuinfo.org) e diga a fonte;
   - onde fp16 é seguro (cor, pesos) e onde não é (profundidade, posição, vetores grandes).
4. **Workgroup e ocupação:**
   - 8x8 contra 16x16 contra 32x8;
   - wave de 64/128 no Adreno;
   - uso de registradores;
   - `textureGather` contra `imageLoad`;
   - leituras compartilhadas em memória `shared`.
5. **RCAS:**
   - fundir a nitidez no upscale;
   - rodar em fp16;
   - aplicar só na saída final;
   - ou deixar desligado no modo "desempenho".
   Medida de referência: desligar economiza 0,79 ms e cerca de 15,8 MiB.
6. **Menos passes e barreiras:** fundir convert + activate; evitar *clears* desnecessários; reduzir formatos (RGBA16F →
   R11G11B10F / RGBA8 onde der).
7. **Tamanho da saída:**
   - o custo fixo escala com os pixels de saída;
   - avalie reconstruir para 1600x900 ou 1728x972 e deixar o draw do jogo ou o compositor fazer o resto até 1920x1080, contra
     reconstruir direto para 1080p;
   - qualidade contra custo.
8. **Política adaptativa:**
   - trocar para uma variante mais barata (ou para um upscale espacial tipo SGSR 1/FSR 1, < 1 ms) quando `thermal` passar de ~0,85,
     com histerese;
   - integrar com `g_headroom` do `perf_android.c`.
9. Para cada item:
   - ganho ESTIMADO em ms (método);
   - risco de qualidade;
   - implementação atrás de opção desligada;
   - teste de correção no lavapipe e comparação de imagem contra a variante atual (PSNR/SSIM ou o `imglab`, com imagens
     **sintéticas**);
   - linha do protocolo de aparelho.

## 8. Fase 4: "resolução interna menor + reconstrução melhor" (a pergunta do dono)

O dono perguntou se dá para melhorar o par "baixar a resolução interna e ampliar com qualidade", talvez como "um FSR mais avançado".
Responda com profundidade e números:

1. **Cadeia atual:** a UE renderiza a cena em 960x540–1600x900 dentro de uma textura 1600x900; o SGSR 2 substitui o upscale do jogo para
   1920x1080. Diga onde a qualidade se perde hoje (sem jitter, sem vetor de objetos, FXAA antes ou depois, nitidez) e onde o custo vai.
2. **Comparação de algoritmos** para este caso (Adreno 750, só vetor de câmera hoje, 60 FPS):
   - SGSR 2 (3 passes, 2 passes CS, 2 passes FS);
   - FSR 2.2 / FSR 3.1 upscaler;
   - **Arm ASR** (mobile, derivado do FSR 2, com presets de qualidade);
   - TAAU estilo UE4;
   - espaciais (SGSR 1, FSR 1 EASU + RCAS);
   - upscalers com rede neural (FSR 4, DLSS, XeSS, soluções de NPU): diga por que são ou não viáveis aqui (hardware, licença, API).
   Para cada um: custo ESTIMADO a 1080p, qualidade esperada **com e sem** vetores de objetos, licença, esforço de porte.
3. **Ponto central:** o teto de qualidade de um upscaler temporal depende de jitter, vetores de movimento e máscaras, não só da "marca"
   do algoritmo. Diga quanto do ganho viria de trocar o algoritmo e quanto de dar entradas melhores ao SGSR 2 que já existe.
4. **Jitter:**
   - correção do jitter pelo viewport com o pós-processamento da UE (FXAA `s2.p56`, bloom, DOF, sombras e reflexos em tela);
   - padrão de fases ideal para cada razão de escala (regra do FSR 2: fases ≈ 8 × razão²);
   - risco de tremor com a câmera parada;
   - o que o laboratório já viu (`imglab`: bordas ~¼ melhores parado, personagem ~1/10 pior).
5. **Razão de escala e piso:**
   - qual escala dá a melhor relação qualidade/custo: 1,2x (1600x900), 1,5x (1280x720), 2x (960x540);
   - como o piso da resolução dinâmica e os orçamentos (16,5/15/17,5/14 ms) interagem com o custo fixo do SGSR 2;
   - se vale descontar o custo do SGSR 2 do orçamento que a UE enxerga (os passes entram no mesmo envio e a UE mede o tempo total);
   - a varredura `DM_UE_CVAR_SCAN` para achar o `MinScreenPercentage` com portão.
6. **Recomendação final:** 2 ou 3 configurações concretas (variante, escala, jitter, nitidez, orçamento) para:
   - 60 FPS **sustentados sem cooler**;
   - 60 FPS com cooler;
   - "máxima qualidade a 40 FPS" (40 é cadência exata a 120 Hz).
   Cada uma com custo ESTIMADO, risco e o teste que a confirma.

## 9. Fase 5: calor e ritmo de quadros

1. Analise a política do `perf_android.c` do N+:
   - `DM_GPU_TURBO=1` mantém a GPU no relógio máximo o tempo todo e pode aquecer mais cedo; compare com os modos `auto` e `need`;
   - ADPF;
   - a taxa adaptativa (desligada neste perfil, com degrau térmico em 0,90);
   - a escolha de 60/120 Hz da janela.
2. Explique os 40 fps "quentes": 3 atualizações a 120 Hz. Diga se travar em 40 fps estáveis, com mais qualidade, é melhor que 54–60
   instáveis, e como o kit mediria isso.
3. Proponha experimentos para o dono, sempre com cooler **e** sem cooler, com o aparelho esfriado antes:
   - cada um muda **uma** variável;
   - nenhum mexe no `env.txt` sem o backup e a restauração do kit (`diag-ligar`/`restaurar-env`).

## 10. Fase 6: ferramentas de medição

O que falta para os próximos testes darem respostas claras? Implemente, com testes, na sua branch. Exemplos:
- `work` de CPU nas linhas `[pace]`;
- linha periódica com o relógio atual da GPU (se o N+ ou o sistema expuserem, de forma segura);
- tempo de GPU por passe do jogo contra o do SGSR 2;
- o `pacote` resumindo FPS por faixa de `thermal`;
- um modo `bench` com duração fixa e marcação de cooler sim/não.

## 11. Entregáveis

Na branch `codex/auditoria-profunda-sgsr2-2026-12`:

1. **Relatório principal:** `sgsr2/reports/2026-12-10/CODEX_DEEP_AUDIT.md`, com:
   1. resumo executivo para leigo (no máximo 15 linhas);
   2. ambiente e o que rodou (comandos e saídas resumidas);
   3. tabela de achados da Fase 1 (id, severidade, link com linha, evidência, correção, status);
   4. Fase 2: auditoria da reprojeção (com os resultados dos testes) e matriz das opções de vetores, com recomendação;
   5. Fase 3: análise por passe, tabela das otimizações (ganho ESTIMADO, risco, status) e o que foi implementado;
   6. Fase 4: comparação de algoritmos e as configurações recomendadas;
   7. Fase 5: calor e ritmo;
   8. **protocolo de teste no aparelho para o dono**, em passos de leigo:
      - comandos do Termux com o kit (`bash dqxi_sgsr2.sh ...`), menus do jogo (N+ → Gráficos avançados → ...);
      - tempo de esfriamento (≥ 10 min), duração (≥ 5 min) e a mesma cena;
      - **cooler sim/não anotado em cada rodada**;
      - `pacote` no fim de cada rodada;
      - o que cada rodada responde;
   9. riscos, limites e o que ficou `PENDENTE`/`BLOQUEADO`.
2. **Código** atrás de opções desligadas, com testes novos em `sgsr2/tests/` ou no harness adaptado. O patch
   `sgsr2/patches/nplus-3.7.6-sgsr2.patch` é atualizado de forma que o `build_host.sh` e o CI continuem passando.
3. **Atualizações** em `EVIDENCIAS.md` e `ARQUITETURA.md`, com os rótulos certos.
4. **Resumo final na resposta do Codex:**
   - o que mudou (commits com link);
   - os 5 ganhos de maior valor em ordem;
   - o que o dono precisa testar primeiro.

## 12. Ordem de prioridade (se o tempo acabar)

1. Ambiente e testes (seção 4).
2. Fase 2.1: correção da reprojeção, com teste.
3. Fase 3: variantes 2 passes, fp16 e RCAS (o maior ganho de ms).
4. Fase 4: configurações recomendadas e jitter.
5. Fase 2.2: opções de vetores de objetos.
6. Fases 1, 5 e 6.

Grave o relatório parcial a cada fase (commit), para que nada se perca se a execução for interrompida.
