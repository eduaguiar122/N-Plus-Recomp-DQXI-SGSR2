# Licenças e procedência (SGSR 2 no N+ 3.7.6, DQXI Android)

Matriz arquivo a arquivo do que esta pasta `sgsr2/` contém ou altera. Cada linha diz de onde o arquivo veio, a licença, o que
mudou e que obrigação isso cria. Classe de evidência: COMPROVADO_CODIGO para tudo o que está abaixo (lido nos arquivos);
a conclusão sobre a obra combinada é INFERIDO a partir do aviso do próprio N+ (citado).

## 1. Bases de terceiros

| Componente | Origem fixada | Licença | Como entra aqui |
|---|---|---|---|
| N+ Recomp `nxnative` | ZIP oficial 3.7.6 (`N-Plus-Recomp`), sha256 `435c21c4…`, `SOURCE-MANIFEST` build_id `3.7.6-e1b5e5f9192e` | MIT, "Copyright (c) 2026 seedds" (`nxnative/LICENSE`) | Não vendorizado. `build/build_host.sh` baixa o ZIP, confere o sha256, extrai só `nxnative/` e aplica o patch. |
| N+ Recomp `nxnative` 3.7.0 | ZIP oficial 3.7.0, sha256 `7d330c3b…` | MIT (mesmo aviso) | Só para o patch legado `nplus-3.7.0-sgsr2.patch`. |
| LSFG do N+ (`nxnative/dm/android/lsfg/*`, `gfx_vk_framegen.*`) | Mesmo ZIP | GPL-3.0-or-later (porta em C do Eden e do lsfg-vk; `lsfg/LICENSE.md`) | **Nenhum arquivo alterado pelo patch.** Ver a seção 4: o `libdmhost.so` montado com ele é obra combinada GPL-3.0-or-later. |
| Shaders SGSR 2 da Qualcomm | `SnapdragonGameStudios/adreno-gpu-vulkan-code-sample-framework`, commit `60a13ff4bfa2eb4e5b293babbeccb9be9e4bfc4f`, `samples/sgsr2/shaders/` (contrato de variantes em `snapdragon-gsr/sgsr/v2/README.md`) | BSD-3-Clause, "Copyright (c) 2024, Qualcomm Innovation Center, Inc." | Modificados e embutidos como SPIR-V no host. Texto da licença em `nxnative/dm/LICENSE.sgsr2.txt` (criado pelo patch; aviso de 2023 do SDK). |
| RCAS (nitidez) | `FsrRcasF` de AMD FidelityFX FSR 1.0 (`ffx_fsr1.h`) | MIT, "Copyright (c) 2021 Advanced Micro Devices, Inc." | Reescrito em GLSL em `sgsr2_rcas.comp`, com o aviso MIT completo no cabeçalho. |
| Ferramentas de APK do N+ | `nxnative/dm/android/apk/` do ZIP 3.7.6 | MIT (seedds) | Vendorizadas **sem alteração** em `device/nplus_apk/` com `LICENSE.nxnative`. |
| Peanuts Native | — | componentes GPL-3.0-or-later (`android/NOTICE.md` dele) | **Só consulta.** Nenhuma linha copiada; nada dele está nesta pasta nem no patch. No rev `.3`, o perfil FPSLocker publicado dele serviu só como referência cruzada (REPORTADO) dos endereços dos orçamentos e dos valores do jogo; endereços e números não são obra protegida, e o motor confere a estrutura por conta própria antes de usar. |
| Unreal Engine 4.18 | — | EULA da Epic | **Não usado.** Relatórios citam só caminhos e símbolos; nenhum código. |
| `porter/` do N+ (catálogo, apkupdate de alto nível) | ZIP 3.7.6 | MIT | Não vendorizado; só lido para entender a atualização (`porter/apkupdate.py`, `porter/menu_update.py`). |

## 2. Arquivos do patch `patches/nplus-3.7.6-sgsr2.patch`

sha256 `6c21652b498594492c25ff6af50081529f9aae6934f2ab23f041bbcf82d2a91d` (rev `.3`), 22 arquivos, aplica limpo sobre o `nxnative/` do ZIP 3.7.6.
O rev `.3` não importa código de terceiros: as quatro linhas novas da tabela são mudanças escritas neste projeto sobre arquivos MIT do N+.

| Arquivo (`nxnative/dm/…`) | Tipo | Origem | Licença resultante | Mudança |
|---|---|---|---|---|
| `LICENSE.sgsr2.txt` | novo | texto da licença do SDK Qualcomm | BSD-3-Clause (aviso) | Cópia do aviso exigida pela cláusula 2 da BSD-3. |
| `android/shaders/sgsr2_convert.comp` | novo | Qualcomm 60a13ff, `sgsr2_convert` | BSD-3-Clause (aviso mantido) | Profundidade reversa (`depth_reversed`) e `input_size_inverse` (retângulo menor que a textura). |
| `android/shaders/sgsr2_activate.comp` | novo | Qualcomm 60a13ff, `sgsr2_activate` | BSD-3-Clause (aviso mantido) | Resolução dinâmica (`alloc_size_rcp`, `prev_render_size`), jitter anterior (`prev_jitter_offset`), teste de mudança tolerante ao jitter. |
| `android/shaders/sgsr2_upscale.comp` | novo | Qualcomm 60a13ff, `sgsr2_upscale` | BSD-3-Clause (aviso mantido) | Resolução dinâmica e modos de diagnóstico 1–4 (`debug_mode`), que nunca entram no histórico. |
| `android/shaders/sgsr2_rcas.comp` | novo | AMD FSR 1.0 `FsrRcasF` | MIT (AMD) | Passo de compute separado, escala linear 0–1. |
| `android/gfx_vk_sgsr2.h`, `android/gfx_vk_sgsr2.c` | novos | escritos neste projeto | MIT (como o resto do `nxnative`) | Pipelines, samplers como a referência da Qualcomm (`sgsr2_context.cpp` em 60a13ff, consultado, não copiado), bloco std140 de 176 bytes com `_Static_assert`. |
| `android/gfx_vk_sgsr2_frame.h`, `android/gfx_vk_sgsr2_frame.c` | novos | escritos neste projeto | MIT | `vk_sgsr2_frame_inputs_t`, imagens persistentes, histórico ping-pong, barreiras, timestamps, `vk_sgsr2_clip_to_prev`. |
| `android/gfx_vk_exec_sgsr2.inc` | novo | escrito neste projeto | MIT | Gancho no replay: escolha das entradas, câmera, cortes, jitter, identidade Vulkan (`sg_ident`), blit no alvo do jogo. |
| `android/gfx_vk.h`, `android/gfx_vk_exec.c` | alterados | N+ 3.7.6 | MIT | Declarações e três pontos de gancho: `#include` do `.inc`, jitter no viewport (`set_dynamic`), `sg_try_upscale`/`sg_note_draw` em `prepare_draw`. |
| `android/graphics_android.c` | alterado | N+ 3.7.6 | MIT | Seção "SGSR 2 (temporal upscaler)" no menu nativo, textos PT-BR conforme o idioma do menu, e as chaves em `graphics.settings`. |
| `android/java/org/nx2a/MenuSections.java`, `GameMenu.java` | alterados | N+ 3.7.6 | MIT | Seção no painel Java e textos PT-BR. **Opcional**: a entrega padrão não troca o `classes.dex` (seção 5). |
| `android/tools/android_profile.py` | alterado | N+ 3.7.6 | MIT | Lê a coluna `sgsr2` do perfil do jogo. |
| `android/gfx_vk_core.c`, `android/gfx_null.c` | alterados (rev `.3`) | N+ 3.7.6 | MIT | `dm_gpu_tick_num()`: timestamps da GPU no relógio do perfil do jogo (`DM_GAME_GPU_TICK_NUM`), com `DM_GPU_TICK_RATE` para teste. |
| `gfx/nvn/hle_nvn.c` | alterado (rev `.3`) | N+ 3.7.6 | MIT | `nvnDeviceGetTimestampInNanoseconds` usa o mesmo relógio. |
| `host/hle_fpslock.c` | alterado (rev `.3`) | N+ 3.7.6 | MIT | Bloco `UEB_BEGIN`…`UEB_END`: orçamentos da resolução dinâmica do UE com portão por build id, vtable e faixa; varredura só leitura. |
| `android/gfx_vk_exec_sgsr2.inc`, `android/graphics_android.c` (rev `.3`) | alterados | este projeto / N+ 3.7.6 | MIT | Monitor da resolução da cena; página "60 FPS e resolução" e chave `ue_budget=`. |
| `android/build.py` | alterado | N+ 3.7.6 | MIT | Opção `--symbols` (com `--release`): mesmas flags do release mais `-g`, mapeamento de caminhos também nos `.S`, e `llvm-objcopy --only-keep-debug` antes do strip. |
| `games/01006C300E9F0000/android.tsv` | alterado | N+ 3.7.6 | MIT | Linha `sgsr2 fs=bf89a9ea913b4025 view=ede44d334b976bb1:0:64:384 depth=reverse pre=8c4b1b9a9a98ab61` (vira `DM_ANDROID_SGSR2`). Só chaves de shader e offsets medidos, nenhum dado do jogo. |

O patch legado `patches/nplus-3.7.0-sgsr2.patch` (sha256 `b925da9b18c233d01fdf2643228701beddfab30b4d6d410371c0076a869b438b`) tem a mesma
matriz sobre o ZIP 3.7.0, sem as mudanças em Java.

## 3. Arquivos próprios desta pasta

| Arquivo | Origem | Licença | Observação |
|---|---|---|---|
| `device/dqxi_sgsr2_apk.py` | escrito neste projeto | MIT | Só biblioteca padrão do Python; importa as ferramentas vendorizadas. |
| `device/dqxi_sgsr2.sh` | escrito neste projeto | MIT | Script do Termux. |
| `build/build_host.sh`, `build/safe_extract.py` | escritos neste projeto | MIT | Montagem reprodutível. |
| `build/elf_check.py`, `build/code_diff_classify.py`, `build/engine_receipt.py` | escritos neste projeto | MIT | Só biblioteca padrão do Python; o classificador chama o `llvm-objdump`/`llvm-nm` do NDK, sem copiar nada dele. |
| `.github/workflows/sgsr2-engine.yml` | escrito neste projeto | MIT | Usa as actions oficiais `actions/checkout@v4` e `actions/upload-artifact@v4` (MIT, GitHub). |
| `device/axml_edit.py` | escrito neste projeto | MIT | Formato lido da documentação pública do AOSP (`ResourceTypes.h`, citado pelo caminho); nenhum código do AOSP copiado. |
| `tests/axml_fixtures.py`, `tests/test_axml.py` | escritos neste projeto | MIT | Escritor AXML independente para os testes; aapt2 e apksigner do Android SDK são só executados, não vendorizados. |
| `tests/test_apk_tool.py` | escrito neste projeto | MIT | APKs sintéticos feitos por `mkapk.py`; nenhum APK real. |
| `tests/test_menu_lang.py` | escrito neste projeto | MIT | Compila `sg_lang_pt` tirada do patch. |
| `tests/test_ue_budget.py` | escrito neste projeto | MIT | Compila o bloco dos orçamentos tirado do patch, com memória falsa. |
| `device/dqxi_bench_parse.py`, `tests/test_bench_parse.py`, `tests/test_termux_kit.py` | escritos neste projeto | MIT | Leitor de log da medição e testes; só biblioteca padrão do Python. |
| `TESTE-60FPS.md` | escrito neste projeto | MIT | Procedimento de medição. |
| `device/nplus_apk/apksign.py` | N+ 3.7.6 sem mudança | MIT (seedds) | sha256 `9623e827c35cd1a6e2da3ffbc3f8018fd4f187df2aed716933d9b505d837584d` |
| `device/nplus_apk/apkupdate.py` | N+ 3.7.6 sem mudança | MIT (seedds) | sha256 `b08f8a9f0c7dfa613e7a58b71adf925c7a1bd3df81a126d59038320b419c7cd6` |
| `device/nplus_apk/mkapk.py` | N+ 3.7.6 sem mudança | MIT (seedds) | sha256 `7ecd4572236d3b821d9aab19b194eea1bb53f1fdc685955df3411ef7341d3675` |
| `device/nplus_apk/LICENSE.nxnative` | N+ 3.7.6 | MIT | sha256 `a65554a74de59bf4d2210f3d4381c67d6fc6fa78f237f83c85543773319efa7b` |

## 4. O binário `libdmhost.so`

- O `build.py` do N+ compila `android/lsfg/*.c` sempre que o backend é Vulkan (`build.py`, linha 124), e o binário oficial também. Logo o
  `libdmhost.so` com SGSR 2 é, como o oficial, **obra combinada sob GPL-3.0-or-later** (`lsfg/LICENSE.md` do N+). MIT e BSD-3-Clause são
  compatíveis com a GPL-3.0; nada aqui muda essa situação.
- Quem distribuir o binário tem de oferecer o código correspondente: o ZIP público do N+ 3.7.6 mais o patch desta pasta, com
  `build/build_host.sh`, reproduzem o mesmo arquivo (sha256 `3e7eeec9f61724084f43fdfdd1b6d4f81b8b1de7d8173b5b638c024eea69a4eb` na
  montagem release testada do rev `.3`).
- O Git **não guarda** o binário: nenhum `.so`, APK, ZIP de release, `Lossless.dll`, chave, `prod.keys`, firmware, jogo ou save
  entra no Git. O `.so` fica no aparelho, na pasta privada do Drive do dono e, desde 09/12/2026, como **artefato temporário** do GitHub
  Actions (`sgsr2-engine.yml`, 14 dias). Como um repositório público deixa qualquer conta do GitHub baixar esses artefatos, isso conta
  como distribuição. Por isso cada artefato leva os textos das licenças (`LICENSE-GPL-3.0.txt`, `LICENSE-lsfg.md`,
  `LICENSE-nxnative-MIT.txt`, `LICENSE-sgsr2-BSD-3-Clause.txt`, `LICENSE-rcas-AMD-MIT.txt`), tirados da árvore do N+ usada no build.
  O LEIA-ME aponta o código-fonte correspondente: ZIP do N+ 3.7.6 com hash, o patch e o commit, e o comando de build.
  O mesmo vale para os símbolos (`libdmhost.so.debug`).
- Os shaders do LSFG nunca estão em lugar nenhum daqui: o N+ os lê em tempo de execução do `Lossless.dll` do próprio usuário.

## 5. `classes.dex` (painel Java) — BLOQUEADO para reconstrução

O `classes.dex` do modelo 3.7.6 (sha256 `2d7b0816…`) contém `PackImportActivity`, de `android/first-run/`, que não está no ZIP publicado.
Um dex montado só com o código publicado perderia essa tela. Por isso a ferramenta troca **só** o `libdmhost.so` e mantém o `classes.dex`
original, intacto e com a mesma licença. As mudanças Java ficam no patch para quando o N+ publicar essa parte, ou para quem montar o
dex a partir de uma árvore completa.

## 6. Obrigações cumpridas

| Obrigação | Onde |
|---|---|
| BSD-3 cláusula 1 (manter o aviso no código) | Cabeçalhos dos três shaders da Qualcomm, inalterados. |
| BSD-3 cláusula 2 (aviso na distribuição binária) | `nxnative/dm/LICENSE.sgsr2.txt`, criado pelo patch. |
| BSD-3 cláusula 3 (não usar o nome da Qualcomm para endossar) | Nenhum texto daqui afirma endosso; "SGSR" só nomeia o algoritmo. |
| MIT da AMD (manter o aviso) | Cabeçalho de `sgsr2_rcas.comp`. |
| MIT do N+ (manter o aviso) | `device/nplus_apk/LICENSE.nxnative`; o patch não remove nenhum aviso. |
| GPL-3.0-or-later (LSFG) | Arquivos do LSFG intocados; código correspondente reproduzível (seção 4); os artefatos temporários do Actions levam o texto da GPL-3.0 e a indicação do código-fonte correspondente. |
| EULA da Epic | Nenhum código da Unreal; só nomes de símbolos e caminhos. |

## Experimentos da auditoria de 10/12

Os módulos `sgsr2_convert2.comp` e `sgsr2_upscale2.comp` adaptam a variante compute em dois passes da Qualcomm, revisão `d926f074bcb9d714e179f1ce0fcb9ee2eeb5074e`, ao bloco std140, à projeção e ao retângulo dinâmico do host. A cópia do aviso BSD-3 no patch acompanha o binário pelo recibo. O RCAS de precisão mista preserva o cabeçalho MIT da AMD. O teste de movimento residual e o adaptador são código novo. O harness privado é uma dependência externa de teste. [Shaders de origem](https://github.com/SnapdragonStudios/snapdragon-gsr/tree/d926f074bcb9d714e179f1ce0fcb9ee2eeb5074e/sgsr/v2/include/glsl_2_pass_cs)

A sonda de pareamento de desenhos da revisão .6, o resumo numérico e os casos sintéticos R16G16_UNORM são código próprio. O estudo das branches 4.18.3 a 5.8.4 da Unreal está documentado por referências a arquivos e símbolos no fork de acesso restrito. Os termos do projeto continuam aplicáveis à distribuição do motor.

O shader de interpolação da revisão .7 é código novo sob MIT. O agendamento usa o pacer GPL-3.0-or-later já distribuído pelo N+. O motor combinado mantém as licenças e os avisos da seção 4. A interpolação guiada usa os recursos Vulkan produzidos pelo SGSR 2 e dispensa a DLL.
