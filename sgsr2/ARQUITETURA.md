# Arquitetura do SGSR 2 no N+ 3.7.6 (DQXI Android)

Como o patch `patches/nplus-3.7.6-sgsr2.patch` encaixa o SGSR 2 da Qualcomm no replay NVN→Vulkan do N+. Cada afirmação traz a classe
de evidência do handoff. "Código" aponta para arquivos de `nxnative/dm/android/` depois do patch.

## 1. Ordem do quadro

```
cena do jogo (draws do replay, render observado 960x540..1600x900)
  └─ tonemapper ─ FXAA (fs 8c4b1b9a9a98ab61) ─ upscale do jogo (fs bf89a9ea913b4025)  ← o SGSR 2 entra AQUI, no lugar deste draw
                                                   └─ HUD / UI do jogo (draws seguintes, já na resolução de saída)
                                                        └─ filtro de apresentação do N+ (FSR 1 / SGSR 1, opcional)
                                                             └─ LSFG (gfx_vk_framegen.c, quadros gerados)  → tela
```

- COMPROVADO_CODIGO: `sg_try_upscale()` roda em `prepare_draw()` (`gfx_vk_exec.c`) antes de `begin_pass()`. Quando o draw é o upscale do
  jogo e tudo confere, ele grava os passes do SGSR 2, faz o blit do resultado no alvo do draw e devolve 1. O draw original é então
  pulado. Em qualquer outro caso devolve 0 e o draw do jogo roda como sempre.
- COMPROVADO_CODIGO: o HUD é desenhado depois, por cima do resultado. Por isso nunca entra na entrada nem no histórico.
- COMPROVADO_CODIGO: o LSFG trabalha na apresentação. Os quadros gerados não passam por `prepare_draw`, logo não alimentam o histórico
  temporal (`real_game_frame` = 1 só no draw do jogo).
- COMPROVADO_CODIGO, chaves independentes:
  - SGSR 2: página própria no menu de gráficos nativo; chaves `sgsr2_*` em `graphics.settings`;
  - LSFG: página "Frame generation (LSFG)" do N+, sem mudança.
- COMPROVADO_TESTE: o harness lavapipe exercita a sequência de dispatch, histórico e blit sobre entradas sintéticas. COMPROVADO_DEVICE: a ordem dos passes do jogo vem dos relatórios do aparelho. [Relatório](reports/2026-12-09/DEBUGGABLE_APK_AND_DEVICE_TEST_AUDIT.md#L502)

## 2. Pontos de gancho no replay

| Gancho | Onde | O que faz |
|---|---|---|
| `#include "gfx_vk_exec_sgsr2.inc"` | `gfx_vk_exec.c`, antes de `g_bc` | Todo o código do gancho num arquivo só, com o estado `g_sg`. |
| `sg_note_draw()` | `prepare_draw()`, depois de `pass_commit()` | Anota o anexo de profundidade da cena, o retângulo do viewport (resolução dinâmica) e lê a View (UBO `ede44d334b976bb1`, c0: WorldToClip no byte 64, ViewToClip no byte 384) em dois slots, presente atual e anterior. |
| `sg_jitter_draw()` | `set_dynamic()` | Com jitter ligado, desloca o viewport dos draws da cena (profundidade D24/D32 do tamanho da cena, teste de profundidade ligado e diferente de ALWAYS/NEVER) por uma fração de pixel. |
| `sg_try_upscale()` | `prepare_draw()`, antes de `begin_pass()` | Escolhe as entradas, valida, grava os passes e faz o blit. |

A linha `sgsr2` de `games/01006C300E9F0000/android.tsv` vira `DM_ANDROID_SGSR2` no host (`tools/android_profile.py`). Ela diz qual shader
substituir, onde está a câmera, a convenção de profundidade e o draw de FXAA cuja entrada é usada. COMPROVADO_CODIGO.

## 3. Contrato FrameInputs / Gsr2Context / FrameOutput

| Nome do handoff | No código | Conteúdo |
|---|---|---|
| FrameInputs | `vk_sgsr2_frame_inputs_t` (`gfx_vk_sgsr2_frame.h`) | Views de cor, profundidade (só aspecto depth) e velocity (nulo hoje). Retângulo renderizado, tamanho da textura, tamanho de saída, jitter, `clip_to_prev_clip`, `tan(hfov/2)`, near, `same_camera`, `reset_history`. Portões: `real_game_frame`, `same_scene_inputs_valid`, `depth_reversed`/`depth_is_normal_z` (exatamente um), `camera_reprojection_valid`. Mais nitidez, modo de diagnóstico e timing. |
| Gsr2Context | `vk_sgsr2_frame_t` (`gfx_vk_sgsr2_frame.c`) + pipelines (`gfx_vk_sgsr2.c`) | Imagens persistentes, três samplers como a referência da Qualcomm, parâmetros no buffer de rascunho do quadro (`vk_scratch`), anel de queries de timestamp, histórico ping-pong (`history_read` / `1 - history_read`). |
| FrameOutput | `scene_color_output` + `vk_sgsr2_frame_output_image()` | Cor na resolução de saída (RGBA16F, GENERAL), copiada por `vkCmdBlitImage` no alvo do draw original, no viewport dele. |
| Convert | `vk_sgsr2_dispatch_convert` / `sgsr2_convert.comp` | Cor → YCoCg em R32_UINT; profundidade + `clip_to_prev_clip` → movimento/profundidade/alfa. |
| Activate | `vk_sgsr2_dispatch_activate` / `sgsr2_activate.comp` | Compara a luma com a do quadro anterior reprojetada e decide quanto do histórico vale. |
| Upscale | `vk_sgsr2_dispatch_upscale` / `sgsr2_upscale.comp` | Reconstrói na saída, acumula no histórico de cor; modos de diagnóstico 1–4 nunca entram no histórico. |
| RCAS | `sgsr2_rcas.comp` | Quarto passe opcional na saída (escala 0–1); se falhar, os três passes seguem. |

O bloco de parâmetros `vk_sgsr2_params_t` tem 176 bytes std140, com `_Static_assert` nos offsets que os shaders leem
(COMPROVADO_BUILD).

## 4. Portões (fail-closed)

`sg_try_upscale()` só substitui o draw quando tudo abaixo vale. Em qualquer falha registra o motivo (`sg_skip_why`, uma linha por motivo)
e o jogo desenha o próprio upscale:

1. o fragment shader do draw é o de upscale do perfil;
2. a primeira textura do draw é 2D, 1 amostra, de cor;
3. existe profundidade da cena **deste** presente, com o mesmo tamanho da cor;
4. o retângulo tem pelo menos 64×64 e cabe na textura;
5. o alvo aceita TRANSFER_DST, o formato da view bate e o viewport cabe nele;
6. a saída é do tamanho travado e é o primeiro upscale do presente;
7. as Views do presente atual e do anterior foram lidas;
8. `tan(hfov/2)` e near estão em faixas sãs e `clip_to_prev` é inversível e finito;
9. `vk_sgsr2_process_frame` gravou os três passes.

Se o passo 9 falha depois de algo já gravado, o histórico é invalidado e o próximo quadro começa do zero. COMPROVADO_CODIGO.

## 5. Histórico e sincronização

COMPROVADO_CODIGO (`vk_sgsr2_process_frame`):

- **Ping-pong:** `luma_history[2]` (R32_UINT, resolução de render) e `color_history[2]` (RGBA16F, saída). O índice alterna a cada quadro
  aceito.
- **Reset do histórico:**
  - primeiro quadro;
  - mudança do tamanho da textura ou da saída;
  - corte de câmera (um ponto no centro da tela, a 1000 unidades da câmera, anda mais de ¼ da tela entre dois quadros);
  - quadro parcial.
- **Reset nas imagens:** lumas e cores são limpas, mais uma barreira.
- **Resolução dinâmica** (já se observou de 960×540 a 1600×900): as imagens de render têm o tamanho da textura, e o retângulo de cada
  quadro ocupa o canto superior esquerdo.
  - `prev_render_size` e `alloc_size_rcp` deixam o histórico sobreviver à troca.
  - Sem isso, o teste 6 no aparelho (motor do laboratório) recriava as imagens 179 vezes em 90 s (REPORTADO no log).
- **Barreiras:** `vk_img_barrier_all` antes e depois dos passes e do blit. Cada dispatch termina com barreira global. Tudo em GENERAL.
- **Liberação adiada:** views e imagens trocadas saem por `vk_defer_free_view` / liberação adiada, só depois que a GPU terminou.
- **Um quadro do jogo, um passo do histórico:**
  - só o primeiro upscale de cada presente alimenta o histórico;
  - um segundo tamanho de saída (o DQXI desenha 1600×900→1600×900 alternado em alguns menus) não recria nada (`SG_OTHER_SIZE`).

## 6. Vetores de movimento

| Fonte de movimento | Estado | Como |
|---|---|---|
| Câmera (reprojeção pela profundidade) | COMPROVADO_CODIGO, COMPROVADO_RUNTIME (harness) | `velocity` nulo → imagem de velocity zerada → o convert reprojeta cada pixel pela profundidade com `clip_to_prev_clip` = inversa(WorldToClip atual) × WorldToClip anterior (`vk_sgsr2_clip_to_prev`, vetores-linha da UE). |
| Cortes de câmera | COMPROVADO_CODIGO | Limiar de ¼ da tela; `g_sg.cuts` conta. |
| Céu / skybox | INFERIDO | Reverse-Z com far = 0: a reprojeção trata o céu como só rotação da câmera, o que está certo para algo no infinito. |
| UI / HUD | COMPROVADO_CODIGO | Fora: desenhada depois do upscale. |
| Transparência | PENDENTE | Entra na cor da cena antes do upscale e é reprojetada pela profundidade do opaco que está atrás. `opaque_color` não é usado (`color` é reaproveitado). O activate reduz o peso do histórico onde a luma muda. |
| Objetos rígidos que se movem | PENDENTE | Sem velocity próprio: o activate detecta a mudança e corta o histórico ali, o que evita rastro mas perde detalhe nesses pixels. |
| Personagens com skinning | PENDENTE | Idem. |
| Partículas | PENDENTE | Idem; sem profundidade confiável, ficam com o peso baixo do activate. |
| Fluxo óptico | não implementado | Fora do escopo atual. |

**Plano para rígidos e skinning:**
- Cache temporal de `gl_Position` por transform feedback, do laboratório (`dqxi-android-lab`,
  `tests/xfb_temporal_cache/`, relatório `reports/dqxi-xfb-temporal-cache-harness-2026-12-04.md`).
  - COMPROVADO_LAVAPIPE: 478/478 checks; validação de sincronização limpa fora do controle esperado.
  - Ele gera uma textura de velocity na codificação da Qualcomm.
  - A API já aceita: `velocity` + `velocity_is_qcom_encoded`.
- **Bloqueio para ligar no jogo:** provar no censo do aparelho que a identidade do draw (ordinal ou fonte) é estável entre quadros no
  DQXI. Sem isso, um pareamento errado gera vetor errado, pior que nenhum. PENDENTE.

## 7. Jitter de subpixel

- COMPROVADO_CODIGO:
  - `DM_VK_SGSR2_JITTER` ou o menu: 0 desligado, 1 caminho 4×4, 2–4 Halton 8/16/32;
  - **desligado por padrão**;
  - um deslocamento por presente, decidido no primeiro draw de cena; o SGSR 2 só é informado quando draws daquele presente se moveram.
- REPORTADO (laboratório `imglab`, três imagens do DQXI):
  - bordas e textura cerca de ¼ mais perto da imagem em resolução cheia com a câmera parada;
  - personagem em movimento cerca de 1/10 pior.
- PENDENTE: o A/B no aparelho decide.

## 8. Identidade de recursos Vulkan (`DM_VK_SGSR2_IDENT=1`)

COMPROVADO_CODIGO (`sg_ident`, `sg_res_uid`, `sg_view_uid`). Cada quadro com SGSR 2 registra quatro papéis: `color`, `depth`, `target`,
`out`. Cada linha traz:

```
SGSR2 ident: frame_id <presente> pass_id <subpasse> role <papel> res_uid <n> [(CHANGED)] (since frame <n>) VkImage <h> VkDeviceMemory <h>
             sub <p> pool <h>+<off> format <f> <w>x<h> samples <n> usage <bits> layout <l> view_uid <n> VkImageView <h>
```

- `res_uid` é estável enquanto a tupla (VkImage, VkDeviceMemory, pool, offset, formato, largura, altura) não muda. Uma imagem recriada no
  mesmo handle ganha outro uid.
- `CHANGED` aparece quando o recurso de um papel troca. A linha completa sai nos quadros 0–2 e a cada 600; nos outros, só se mudou.
- `frame_id` = `g_tex_frame` (presente); `pass_id` = subpasse do replay.
- O script do Termux (`device/dqxi_sgsr2.sh log`) conta as linhas de identidade e os `CHANGED`.

## 9. Memória e desempenho

ESTIMADO pelo tamanho e formato das imagens que o código cria:

| Resolução | Por pixel | 1600×900 → 1920×1080 | 1600×900 → 2560×1440 |
|---|---|---|---|
| Render (textura): YCoCg R32_UINT, 3× RGBA16F (movimento, movimento-clip, velocity reserva), 2× luma R32_UINT | 36 B | 49,4 MiB | 49,4 MiB |
| Saída: 2× histórico de cor + saída da cena + saída do RCAS, RGBA16F | 32 B | 63,3 MiB | 112,5 MiB |
| **Total** | | **≈ 112,7 MiB** | **≈ 161,9 MiB** |

Sem RCAS, a saída cai para 24 B/px (−15,8 MiB em 1080p).

**Medição** (COMPROVADO_DEVICE para o rev .3; variantes de 10/12 pendentes no aparelho):
- `device/dqxi_sgsr2.sh diag-ligar` liga `DM_VK_SGSR2_TIMING`;
- o log ganha uma linha a cada 5 s com o tempo de GPU de convert, activate, upscale e RCAS (`vk_sgsr2_timing_last`);
- `dqxi_sgsr2.sh log` resume.

A meta do handoff (custo menor que o ganho de renderizar a 1600×900 em vez da saída cheia) só vale com esses números do aparelho.

## 10. Menu e `classes.dex`

- COMPROVADO_CODIGO, menu nativo (`graphics_android.c`): página "SGSR 2 (temporal upscaler)" com:
  - SGSR 2 ligado/desligado;
  - Sharpening (RCAS);
  - Sub-pixel jitter;
  - Debug view;
  - SGSR 2 status ("Active", "Waiting", "Unavailable", "Off").

  A troca vale na hora (`vk_sgsr2_set`) e fica salva em `graphics.settings`.
- **O painel Java do 3.7.6 agrupa as linhas nativas por seção.** O `classes.dex` oficial não conhece a seção nova, então as linhas aparecem
  em *Gráficos avançados*.
- **Textos PT-BR sem trocar o dex** (COMPROVADO_CODIGO, COMPROVADO_BUILD; no aparelho PENDENTE):
  - o `translate()` do dex oficial mostra como vieram os rótulos que não conhece;
  - por isso o motor escreve as linhas do SGSR 2 já em português quando o menu está em português (`sg_pt()` em `graphics_android.c`);
  - a regra é a de `GameMenuTheme.portuguese()`: primeiro `language` em `shared_prefs/nx2_menu_ui.xml` (`pt`, `en` ou `auto`); com `auto`
    ou sem o arquivo, o idioma do sistema (`persist.sys.locale`, depois `ro.product.locale`) com idioma `pt` ou país `BR`;
  - releitura a cada 2 s, então trocar o idioma no menu vale sem reiniciar;
  - os nomes de seção ficam em inglês, porque o Java agrupa por eles e não os mostra;
  - limite: um idioma por app do Android 13+ que só mude o `Locale` do app, sem a escolha do menu, não é visto pelo motor. A escolha
    no próprio menu do N+ sempre é.
- **A seção própria e os textos PT-BR estão no patch** (`MenuSections.java`, `GameMenu.java`, COMPROVADO_BUILD com `javac` + `d8`), mas não
  são instalados por padrão. O dex oficial traz `PackImportActivity`, que não está no código publicado; trocar o dex perderia essa tela.
  BLOQUEADO até o N+ publicar `android/first-run/`.

## 11. Riscos conhecidos

- **Motor diferente do oficial.** O `libdmhost.so` oficial `8f0edb7e…` foi compilado de fontes que não estão no ZIP (clang 19 do NDK
  r28c com PGO/BOLT/LTO). O nosso sai do código publicado com o NDK r27c.
  - O `profile_h` é idêntico (COMPROVADO_BUILD).
  - Diferenças que só existem nas fontes não publicadas: a escala da cena ("Resolução 3D") e a resolução dinâmica guiada pelo motor
    (COMPROVADO_BUILD pelos textos do binário, `EVIDENCIAS.md` §7). Outras diferenças de desempenho: PENDENTE no aparelho.
  - O APK de restauração volta ao motor oficial.
- **Ordem do jogo.** Se uma atualização do DQXI mudar o shader de upscale ou a View, os portões recusam e o jogo desenha como antes;
  nada quebra, só não liga.
- **DQXI 1.0.3 com o perfil antigo** (motor `cd1217d6…`): a ferramenta recusa, porque o N+ mantém esse motor de propósito.
- **Escala da cena só no oficial.** O motor oficial escala os alvos de renderização no replay ("Resolução 3D") e guia a resolução
  dinâmica do UE ("GPU clock factor"). Nada disso está no código publicado (`EVIDENCIAS.md` §7). No rev `.3` a cena só fica menor pela
  resolução dinâmica do próprio jogo, entre o piso dele e 100%.
- **Memória do jogo.** Os orçamentos são escritos na memória do executável do DQXI. Uma atualização do jogo muda o build id e o motor para de
  escrever; uma estrutura diferente no mesmo build falha no portão por vtable e também não escreve.

## 12. 60 FPS e resolução (rev `.3`)

### 12.1 Como as peças se encaixam

```
menu "60 FPS e resolução" ──► graphics.settings (fps_limit, ue_budget)
        │                               │
        │ reinício                      │ ao vivo (dm_ue_budget_set)
        ▼                               ▼
DM_FPS_TARGET=60 ──► hle_fpslock.c: t.MaxFPS = 60, nvn.SyncInterval = 1
                                 └─► ueb_tick(): 4 orçamentos da resolução dinâmica do UE = jogo × 30/meta × escolha
                                                  │
GPU (Vulkan) ──► timestamps ──► dm_gpu_tick_num() (614,4 MHz do perfil) ──► NVN ──► UE mede o tempo de GPU
                                                  │
                    UE compara tempo de GPU × orçamento e escolhe a resolução da cena (até o piso dele)
                                                  │
replay ──► cena WxH ──► [SGSR 2 ligado] convert → activate → upscale → RCAS ──► alvo do jogo ──► HUD ──► tela
                    └─► [SGSR 2 desligado] upscale do próprio jogo (fs bf89a9ea…)
                    └─► monitor de cena (linha "scene:" e a nota do menu)
```

### 12.2 Decisões

- **Não reinventar o 60 FPS.** O N+ já sabe pedir 60 ao jogo (`t.MaxFPS`, `nvn.SyncInterval`). O rev `.3` só expõe a mesma chave
  `fps_limit` na página nova, com o aviso de reinício. Assim o menu oficial e a página nova nunca discordam.
- **Escala pelo próprio jogo, não por cima dele.** Sem as fontes do escalonamento oficial, a única forma de reduzir o trabalho da GPU sem
  quebrar efeitos é deixar o UE baixar a resolução da cena. Ele faz isso quando o tempo de GPU passa do orçamento. Por isso entram duas
  correções: o relógio certo (para o UE ver o tempo real) e os orçamentos na escala da meta (33 ms a 30 FPS viram 16,5 ms a 60 FPS).
- **Escrever na memória só com prova de estrutura.** O endereço vem do perfil FPSLocker publicado para essa versão (REPORTADO). O motor só
  confia depois de: build id do executável igual; vtable de cada objeto igual à do `t.MaxFPS`, que o N+ já usa (mesma classe
  `TAutoConsoleVariable<float>`); e as duas cópias do valor numa faixa plausível. Se o jogo reescrever o valor (por exemplo, ao trocar de
  modo), o motor adota o novo como base em vez de brigar com ele.
- **Volta garantida.** "Original do jogo" devolve os valores lidos na primeira vez. Restaurar padrões volta para 30 FPS e original.
- **`r.VSync` fica como está.** O ritmo de apresentação já é do N+ (swapchain e `nvn.SyncInterval`); mexer nos dois seria brigar com ele.
- **Opções de escala fixas (100/85/75/67%) não foram expostas.** Não há implementação real por trás delas no rev `.3`, e a missão pede não
  mostrar opção sem efeito. As escolhas "Mais leve (−15%/−30%)" baixam os orçamentos, o que faz o UE reduzir a cena mais cedo.
- **Qualidade de reconstrução.** O rev .3 usa três passes compute. Nesta branch, dois passes compute são uma opção experimental de inicialização, com A/B sintético. A variante FS permanece pendente.

### 12.3 Limites conhecidos

- COMPROVADO_DEVICE: a menor cena observada foi 960×540 de 1600×900 (60% por eixo); os 1280×720 das capturas anteriores eram outra observação. A configuração universal de `MinScreenPercentage` permanece PENDENTE. [Medição](reports/2026-12-09/DEBUGGABLE_APK_AND_DEVICE_TEST_AUDIT.md#L535)
- Se o jogo estiver limitado por CPU ou replay, baixar a resolução não sobe o FPS. A matriz separa isso (`work_p95`, `replay_ms`).
- O Peanuts relata 48–49 FPS no Snapdragon 8 Gen 2 com 60 FPS e resolução dinâmica: o ajuste dos orçamentos sozinho não garante 60.

## 13. Depuração no aparelho (APK debuggable e símbolos)

Detalhes e provas: `reports/2026-12-09/DEBUGGABLE_APK_AND_DEVICE_TEST_AUDIT.md`.

### 13.1 Peças

```
GitHub Actions (sgsr2-engine.yml)            celular (Termux, depuração Wi-Fi do próprio aparelho)
  ZIP N+ 3.7.6 (hash) + patch                  dqxi_sgsr2.sh motor <artefato.zip>   → ~/dqxi-sgsr2/motor/<data>/libdmhost.so
  build_host.sh 3.7.6            → 3e7eeec9    dqxi_sgsr2.sh copiar-apk             → ~/dqxi-sgsr2/apk/base-<vc>.apk (hash no aparelho)
  build_host.sh 3.7.6 --symbols  → c7ffe071    dqxi_sgsr2.sh preparar-diag <chave> <motor>
                                   + .debug       dqxi_sgsr2_apk.py build --debuggable
  engine_receipt.py: pareamento, classificação      ├ update_apk do N+ (mesmo ZIP, mesmo dex, mesma chave)
  das diferenças, recibo, licenças                  │   └ _manifest_patcher: versionCode → set_debuggable → check_changes
  → artefatos engine/ e symbols/                    ├ _verify_output (v2, certificado, manifesto, arquivos)
                                                    └ dqxi-sgsr2-debuggable.apk (vc+1), dqxi-restore.apk (vc+2), receipt.json
                                               dqxi_sgsr2.sh instalar → preflight contra o instalado → adb install -r → conferência
                                               dqxi_sgsr2.sh depuracao / backup-dados / logcat / restaurar
```

### 13.2 Decisões

- **O manifesto é editado dentro do empacotador do N+, não depois.** O `update_apk` do N+ lê o manifesto, chama a função que troca o
  `versionCode` e assina. A ferramenta troca essa função (só na sua instância do módulo) por uma que também liga o debuggable e confere
  o resultado. Assim o APK que não passa na conferência nunca é assinado, e o resto do N+ continua sem nenhuma mudança.
- **Leitor estrito separado do N+.** O leitor do N+ é tolerante. O novo recusa o que não entende e identifica atributos pelo resource ID,
  como o Android. Inserir o atributo respeita a ordem por resource ID que o `AttributeFinder` do Android exige.
- **Motor com símbolos separados em vez do build debug.** O build debug muda o código (otimizações) e não serve para medir. O build com
  `-g` e strip tem o mesmo layout e diferenças de instrução classificadas, e o `.debug` fica no PC.
- **O APK debuggable não é para jogar nem medir.** Ele existe para o `run-as` (backup da pasta privada, camada Vulkan dentro do app) e para
  um depurador. Para medir, use o `dqxi-sgsr2.apk` ou volte com o `restaurar`.
- **A chave e o APK nunca saem do celular.** O CI só compila o motor a partir de fontes públicas; os APKs são gerados no Termux.

### 13.3 Limites

- Testado só em APKs sintéticos; o primeiro APK real é o do aparelho.
- O `run-as` no One UI, o lugar dos saves e a captura Vulkan com o driver do N+ (adrenotools) são PENDENTE.
- RenderDoc precisa de um PC (BLOQUEADO sem notebook). GFXReconstruct pode capturar no próprio celular, mas ainda não foi testado.



## Experimentos de 10/12

COMPROVADO_CODIGO — O caminho usual continua em 3CS. `DM_VK_SGSR2_VARIANT=2cs` habilita o par convert2/upscale2. `thermal` habilita a troca experimental por headroom com histerese (0,85/0,75). Diagnóstico de imagem usa 3CS e a transição invalida o histórico. `DM_VK_SGSR2_GROUP=16x16|32x8` especializa apenas 2CS; o grupo usual é 8×8. `DM_VK_SGSR2_RCAS_FP16=1` usa aritmética mista se o recurso Vulkan foi habilitado. [Inicialização](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dcd5d209993d3137fda9be33219419e11c3b315c/sgsr2/patches/nplus-3.7.6-sgsr2.patch#L910)

COMPROVADO_CODIGO — `DM_VK_SGSR2_RESIDUAL=1` faz busca local condicionada a confiança no activate 3CS. `DM_VK_SGSR2_OUTPUT_WIDTH=1728|1600` reconstrói para uma saída intermediária quando o alvo final é 1080p e o retângulo cabe; o blit final linear ocorre antes do HUD. `DM_VK_SGSR2_CPU_TIMING=1` acrescenta uma janela de tempo da thread de present a `[pace]`. Todas as opções são desligadas por padrão. [Auditoria e protocolo](reports/2026-12-10/CODEX_DEEP_AUDIT.md)
