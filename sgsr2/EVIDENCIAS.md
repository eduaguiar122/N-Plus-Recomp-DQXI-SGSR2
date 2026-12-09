# Evidências — SGSR 2 no N+ Recomp (DQXI S), 09/12/2026

Classes: COMPROVADO_CODIGO · COMPROVADO_BUILD · COMPROVADO_MANIFESTO · COMPROVADO_RUNTIME · COMPROVADO_DEVICE · REPORTADO · INFERIDO · PENDENTE · BLOQUEADO.

Ambiente de build: Linux x86-64; Android NDK r27c (27.2.12479018); Python 3; glslc do NDK (`--target-env=vulkan1.1 -O`, pelo `build.py` do N+). Nenhum aparelho Android esteve conectado nesta sessão, por isso nada abaixo é COMPROVADO_RUNTIME nem COMPROVADO_DEVICE.

## 1. Fontes de entrada

| Item | Valor | Classe |
| --- | --- | --- |
| N+ 3.7.6, ZIP Windows oficial | `435c21c4c413f0c47077e53d8728d28e00c509ce2a6f5d7e78daab676a2ecf77`, 646 857 967 bytes. Confere com o `SHA256SUMS.txt` do repositório público (tag v3.7.6). | COMPROVADO_MANIFESTO |
| N+ 3.7.6 `SOURCE-MANIFEST.json` | build_id `3.7.6-e1b5e5f9192e`, `windows_base_sha256` = ZIP 3.7.0 (`7d330c3b…`), APK `e1b5e5f9…` | COMPROVADO_MANIFESTO |
| N+ 3.7.0, ZIP Windows oficial | `7d330c3b780a0c844e2fef2215913bd739e33214234d395a262cfd84b8c80136` | COMPROVADO_MANIFESTO |
| 3.7.0 → 3.7.6 nos arquivos que o patch toca | Só `gfx_vk_exec.c` mudou (uma correção de resolve MSAA, 6 linhas). Os patches 3.7.0 e 3.7.6 aplicam limpo na árvore 3.7.6. | COMPROVADO_CODIGO |
| Template oficial DQXI 3.7.6 | `libdmhost.so` `8f0edb7e…` (3 075 392 B), `classes.dex` `2d7b0816…`, `profile_h` `44f87aee…` (catalog.json) | COMPROVADO_MANIFESTO |
| Motores aceitos para o DQXI (catalog 3.7.6, `compatible_data_hosts`) | `0ab08b2f…`, `3227f755…` (3.7.0), `3c438fb4…`, `79a8516c…`, `8f0edb7e…` (3.7.6) | COMPROVADO_MANIFESTO |
| DQXI 1.0.3 com o perfil antigo | O próprio N+ mantém o motor `cd1217d6…` (`porter/menu_update.py`). A ferramenta recusa esse caso. | COMPROVADO_CODIGO |

## 2. Builds

| Build | SHA-256 | Tamanho | Classe |
| --- | --- | --- | --- |
| 3.7.6 pristino, release (r27c, O2) | `e82d1dfd2074aec0dbe07233cd1174747f27e0e6bb4fb53fe06316b792d59a73` | 2 955 672 | COMPROVADO_BUILD |
| **3.7.6 + SGSR 2, release** (`nplus-3.7.6-2026-12-09.2`) | **`fc9eb1a15e40374cc870bdaa8b9a4ac4c96832df7aca0bdd7114b343ada790a1`** | 3 038 744 | COMPROVADO_BUILD. Reproduzido duas vezes, em pastas separadas: árvore de trabalho e `build/build_host.sh` a partir do ZIP |
| 3.7.6 + SGSR 2, debug (`.2`) | `1313e1c264390b2e21edce3be360ab60f794a864855c376ec84cd4434d4b4f23` | 12 043 616 | COMPROVADO_BUILD |
| 3.7.6 + SGSR 2, release, revisão anterior (`.1`, menu só em inglês) | `8f68d03d22c9285c552e3f83f83f8c34fae2f48fabaa30437e6e8a0f6d5a4751` | 3 035 512 | COMPROVADO_BUILD; substituído pelo `.2` |
| `game_profile.h` (pristino e SGSR 2) | `44f87aee257569aabde9cb40d35024b083148b8e7ae7619cfc73af5682089bf1`, igual ao `profile_h` do template oficial | COMPROVADO_BUILD |
| Linha de perfil embutida | `DM_ANDROID_SGSR2 "fs=bf89a9ea913b4025 view=ede44d334b976bb1:0:64:384 depth=reverse pre=8c4b1b9a9a98ab61"` | COMPROVADO_BUILD |
| Motor oficial `8f0edb7e…` | Não reproduzível: foi compilado de fontes "new-native" ausentes do ZIP (clang 19.0.1 +pgo/+bolt/+lto do NDK r28c). O mesmo vale para o `classes.dex` oficial, que traz `PackImportActivity`, uma classe ausente das fontes Java publicadas. | BLOQUEADO |

Patches:
- `patches/nplus-3.7.6-sgsr2.patch`: `59141c35cb14da3273d16c459d5bcb5902dfcf5897426ac0ec06c42a0e12e6ee`;
- `patches/nplus-3.7.0-sgsr2.patch`: `b925da9b18c233d01fdf2643228701beddfab30b4d6d410371c0076a869b438b`.

## 3. Testes

| Teste | Resultado | Classe |
| --- | --- | --- |
| Harness Vulkan do lab (`tests/vk_harness/run.sh`) contra a árvore 3.7.6 com patch. lavapipe (llvmpipe, LLVM 20.1.2), Vulkan 1.4.318, `VK_LAYER_KHRONOS_validation`. | Tabela Vulkan do host com 131 funções; as fontes SGSR 2 chamam 28 e nenhuma falta. 63 checagens ok; 0 erros de validação; PASSED. | COMPROVADO_BUILD (CPU, não Adreno) |
| Mesmo harness contra a árvore 3.7.0 | 63 ok, 0 erros | COMPROVADO_BUILD |
| `tests/test_apk_tool.py` (8 testes, APKs sintéticos feitos pelo `mkapk.py` do N+) | OK. Cobre: assinatura preservada, versionCode +1/+2, só o motor muda, recusa de chave errada, de motor de origem desconhecido, de motor sem SGSR 2 e de outro jogo, e detecção de APK adulterado. | COMPROVADO_BUILD |
| `apksigner verify` (build-tools 36) nos APKs gerados pela ferramenta | "Verifies", v2 true, mesmo certificado (SHA-256) do original | COMPROVADO_BUILD |
| `tests/test_menu_lang.py`: a regra de idioma do menu (`sg_lang_pt`), compilada a partir do próprio patch | 19 casos iguais à regra de `GameMenuTheme.portuguese()` do N+ 3.7.6 (escolha do menu primeiro, depois idioma `pt` ou país `BR`) | COMPROVADO_BUILD |
| `javac` + `d8` do menu Java 3.7.6 com a seção SGSR 2 | Compila (min-api 29, android-36); `classes.dex` `eb6c452f…` (não instalado) | COMPROVADO_BUILD |
| Script Termux contra um `adb` simulado | `estado`, `diag-ligar`/`diag-desligar` (idempotente), `restaurar-env` (volta ao original com hash conferido), `log`, `copiar-apk` | COMPROVADO_BUILD (simulado) |

## 4. O que o patch faz (COMPROVADO_CODIGO)

**Arquivos novos:**
- `gfx_vk_sgsr2.c`/`.h`: pipelines de compute dos três passes e do RCAS;
- `gfx_vk_sgsr2_frame.c`/`.h`: imagens intermediárias, histórico ping-pong, barreiras e medição de tempo de GPU;
- `gfx_vk_exec_sgsr2.inc`: o gancho no replay;
- `shaders/sgsr2_{convert,activate,upscale,rcas}.comp`;
- `LICENSE.sgsr2.txt`.

**Ganchos em `gfx_vk_exec.c`:**
- antes do primeiro `begin_pass()` de `prepare_draw`: `sg_try_upscale()`, que troca o draw de upscale do jogo (fs `bf89a9ea…`) pelo SGSR 2;
- depois dele: `sg_note_draw()`;
- em `set_dynamic`: jitter opcional do viewport.

**`gfx_vk.h`:** `vkDestroyQueryPool` entra na tabela do loader. O host usa `VK_NO_PROTOTYPES`.

**Perfil:**
- `android_profile.py` aceita a linha `sgsr2` validada (fs, view, depth, pre, jitter, sharp);
- o `android.tsv` do DQXI traz os valores medidos no jogo.

**Menu (`graphics_android.c`):**
- página "SGSR 2 (temporal upscaler)" com SGSR 2 ligado/desligado, nitidez RCAS, jitter, visualização de diagnóstico e situação;
- textos em português quando o menu do N+ está em português: o motor lê a escolha do menu (`shared_prefs/nx2_menu_ui.xml`) e, sem ela, o idioma do sistema (`persist.sys.locale`), como o `GameMenuTheme.portuguese()` faz. Assim os textos saem em PT-BR sem trocar o `classes.dex`. Os nomes de seção continuam em inglês porque o menu Java agrupa por eles;
- salva em `graphics.settings` (`sgsr2=`, `sgsr2_sharp=`, `sgsr2_jitter=`, `sgsr2_debug=`);
- aplica na hora por `vk_sgsr2_set`;
- é independente do LSFG (`vk_fg_set`) e do filtro de apresentação.

**Java 3.7.6 (opcional, não instalado por padrão):** seção própria "SGSR 2" no painel de Gráficos e textos PT-BR (`MenuSections.java`, `GameMenu.java`).

**Identidade (`DM_VK_SGSR2_IDENT=1`):**
- formato da linha: `SGSR2 ident: frame_id … pass_id … role color|depth|target|output res_uid … (CHANGED) (since frame …) VkImage … VkDeviceMemory … sub … pool+off … format … WxH samples … usage … layout … view_uid … VkImageView …`;
- `res_uid` é a chave (VkImage, memória, pool, offset, formato, tamanho);
- o log é completo nos 3 primeiros quadros e a cada 600, e sempre que algo muda.

## 5. Ainda não provado

- **PENDENTE:**
  - execução no Adreno 750: o log `SGSR2: first frame …`, os tempos `SGSR2 GPU time` e as linhas de identidade;
  - comparação visual nativo × SGSR 2: ghosting, cintilação, objetos móveis, troca de cena;
  - memória medida no aparelho;
  - jogo real com a tradução PT-BR ativa e com o LSFG ligado ao mesmo tempo.
- **INFERIDO:** cerca de 113 MiB de imagens do SGSR 2 para 1600×900 → 1920×1080 (cerca de 162 MiB para 2560×1440). É a conta formato × tamanho de `gfx_vk_sgsr2_frame.c`, sem alinhamento do driver.
- **REPORTADO** (relatórios anteriores, não revalidados aqui):
  - captura V4.1 com a cena em 1600×900;
  - instalação de 06/12 com versionName 1.0.4 / versionCode 262145.
