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
| **3.7.6 + SGSR 2 + 60 FPS/resolução, release** (`nplus-3.7.6-2026-12-09.3`) | **`3e7eeec9f61724084f43fdfdd1b6d4f81b8b1de7d8173b5b638c024eea69a4eb`** | 3 048 864 | COMPROVADO_BUILD. Reproduzido três vezes, em pastas separadas: árvore de trabalho (duas) e `build/build_host.sh` a partir do ZIP oficial + patch |
| **3.7.6 + SGSR 2 + 60 FPS/resolução, release com símbolos separados** (`.3`, `build_host.sh 3.7.6 --symbols`): o motor publicado pelo workflow | **`c7ffe0714d739e88a2ba6ea08bf9b0522987e233de0fcb24b1fd0672c5f08105`**, build ID `efbf398a1c13ff7e` | 3 048 864 | COMPROVADO_BUILD. Reproduzido aqui (duas pastas) e no GitHub Actions. Mesmo código do release (§9) |
| Símbolos do motor acima (`libdmhost.so.debug`: `.debug_info`, `.debug_line`, `.symtab`) | `0f4c56a8262b17180c964745846613459394091be9d82b0d5489a228b253c93c`, mesmo build ID | 8 773 744 | COMPROVADO_BUILD; não vai para o celular |
| 3.7.6 + SGSR 2 + 60 FPS/resolução, debug (`.3`) | `01250c4782c8b51803ab797c2f934a032416f02812da62eca003585f21001d8f` | 12 073 272 | COMPROVADO_BUILD |
| 3.7.6 + SGSR 2, release (`.2`) | `fc9eb1a15e40374cc870bdaa8b9a4ac4c96832df7aca0bdd7114b343ada790a1` | 3 038 744 | COMPROVADO_BUILD; substituído pelo `.3` |
| 3.7.6 + SGSR 2, debug (`.2`) | `1313e1c264390b2e21edce3be360ab60f794a864855c376ec84cd4434d4b4f23` | 12 043 616 | COMPROVADO_BUILD; substituído pelo `.3` |
| 3.7.6 + SGSR 2, release, revisão anterior (`.1`, menu só em inglês) | `8f68d03d22c9285c552e3f83f83f8c34fae2f48fabaa30437e6e8a0f6d5a4751` | 3 035 512 | COMPROVADO_BUILD; substituído pelo `.2` |
| `game_profile.h` (pristino e SGSR 2) | `44f87aee257569aabde9cb40d35024b083148b8e7ae7619cfc73af5682089bf1`, igual ao `profile_h` do template oficial | COMPROVADO_BUILD |
| Linha de perfil embutida | `DM_ANDROID_SGSR2 "fs=bf89a9ea913b4025 view=ede44d334b976bb1:0:64:384 depth=reverse pre=8c4b1b9a9a98ab61"` | COMPROVADO_BUILD |
| Motor oficial `8f0edb7e…` | Não reproduzível: foi compilado de fontes "new-native" ausentes do ZIP (clang 19.0.1 +pgo/+bolt/+lto do NDK r28c). O mesmo vale para o `classes.dex` oficial, que traz `PackImportActivity`, uma classe ausente das fontes Java publicadas. | BLOQUEADO |

Patches:
- `patches/nplus-3.7.6-sgsr2.patch` (rev `.3`, 22 arquivos, +2797/−33): `6c21652b498594492c25ff6af50081529f9aae6934f2ab23f041bbcf82d2a91d`.
  Em relação ao `d639cc16…` anterior, só soma o `build.py --symbols` (o código do motor é o mesmo: o release continua `3e7eeec9…`).
  O rev `.2` era `59141c35…`;
- `patches/nplus-3.7.0-sgsr2.patch`: `b925da9b18c233d01fdf2643228701beddfab30b4d6d410371c0076a869b438b`.

## 3. Testes

| Teste | Resultado | Classe |
| --- | --- | --- |
| Harness Vulkan do lab (`tests/vk_harness/run.sh`) contra a árvore 3.7.6 com patch. lavapipe (llvmpipe, LLVM 20.1.2), Vulkan 1.4.318, `VK_LAYER_KHRONOS_validation`. | Tabela Vulkan do host com 131 funções; as fontes SGSR 2 chamam 28 e nenhuma falta. 63 checagens ok; 0 erros de validação; PASSED. | COMPROVADO_BUILD (CPU, não Adreno) |
| Mesmo harness contra a árvore 3.7.0 | 63 ok, 0 erros | COMPROVADO_BUILD |
| `tests/test_axml.py` (23 testes) e `tests/test_apk_tool.py` classe `DebuggableApk` (16 testes): os 18 casos da auditoria do APK debuggable, com aapt2 e apksigner como verificação independente | OK, aqui (build-tools 36.0.0) e no CI (build-tools 37). Mapa caso → teste no relatório `reports/2026-12-09/…AUDIT.md` §4 | COMPROVADO_BUILD (sintético) |
| `tests/test_apk_tool.py` (8 testes, APKs sintéticos feitos pelo `mkapk.py` do N+) | OK. Cobre: assinatura preservada, versionCode +1/+2, só o motor muda, recusa de chave errada, de motor de origem desconhecido, de motor sem SGSR 2 e de outro jogo, e detecção de APK adulterado. | COMPROVADO_BUILD |
| `apksigner verify` (build-tools 36) nos APKs gerados pela ferramenta | "Verifies", v2 true, mesmo certificado (SHA-256) do original | COMPROVADO_BUILD |
| `tests/test_menu_lang.py`: a regra de idioma do menu (`sg_lang_pt`), compilada a partir do próprio patch | 19 casos iguais à regra de `GameMenuTheme.portuguese()` do N+ 3.7.6 (escolha do menu primeiro, depois idioma `pt` ou país `BR`) | COMPROVADO_BUILD |
| `javac` + `d8` do menu Java 3.7.6 com a seção SGSR 2 | Compila (min-api 29, android-36); `classes.dex` `eb6c452f…` (não instalado) | COMPROVADO_BUILD |
| Script Termux contra um `adb` simulado | `estado`, `diag-ligar`/`diag-desligar` (idempotente), `restaurar-env` (volta ao original com hash conferido), `log`, `copiar-apk` | COMPROVADO_BUILD (simulado) |
| `tests/test_ue_budget.py`: a lógica dos orçamentos (bloco `UEB_BEGIN`…`UEB_END` de `hle_fpslock.c`), compilada a partir do próprio patch com uma memória falsa do jogo | 10 cenários OK: espera, pronto, "Ajustada" a 60 FPS (16,5/15/17,5/14), −15% e −30%, valor inválido ignorado, jogo reescrevendo o valor, restauração, nada escrito a 30 FPS, recusa por vtable diferente, escolha via `env.txt`, varredura com o texto de ajuda | COMPROVADO_BUILD |
| `tests/test_bench_parse.py`: o leitor de log da medição contra linhas no formato exato do motor (`[pace]`, `[nvn] timing`, `frame interval`, `replay per frame`, `scene:`, orçamentos, `SGSR2 GPU time`) | 3 testes OK | COMPROVADO_BUILD |
| `tests/test_termux_kit.py`: o script Termux de ponta a ponta com `adb`, `pm`, `dumpsys`, `run-as`, `getprop`, `pidof` e `sleep` simulados | 8 testes OK: rodada `bench`, rótulo inválido, chaves `varredura-*`/`relogio-*`, ajuda e, novo, o ciclo instalar → depuração → backup → restaurar, as recusas sem mudar nada (jogo aberto, sem a palavra de confirmação, outro signatário, `restaurar` sem motor original, versão menor), as checagens do aparelho (dois aparelhos, o mesmo celular listado duas vezes, outro modelo, não autorizado, outra ABI, cópia corrompida) e a importação do artefato do motor | COMPROVADO_BUILD (simulado) |
| Suíte inteira (`python3 -B -I -m unittest discover -s sgsr2/tests`) | 60 testes OK, aqui e no GitHub Actions (execuções 48396006887, 48397893117, 48398530387) | COMPROVADO_BUILD |
| Harness Vulkan contra o rev `.3` | não rodado de novo: o rev `.3` não muda os passes do SGSR 2 (só o monitor de cena e o relógio da GPU) | PENDENTE (opcional) |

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
- **ESTIMADO:** cerca de 113 MiB de imagens do SGSR 2 para 1600×900 → 1920×1080 (cerca de 162 MiB para 2560×1440). É a conta formato × tamanho de `gfx_vk_sgsr2_frame.c`, sem alinhamento do driver.
- **REPORTADO** (relatórios anteriores, não revalidados aqui):
  - captura V4.1 com a cena em 1600×900;
  - instalação de 06/12 com versionName 1.0.4 / versionCode 262145.

## 6. Rev `.3`: 60 FPS e resolução (09/12/2026)

| Item | Situação | Classe |
| --- | --- | --- |
| 60 FPS do próprio jogo | Já existia no N+: `hle_fpslock.c` escreve `t.MaxFPS` (objeto em main+0x8501c38, valor em +0x10, duas cópias) e `nvn.SyncInterval` (main+0x85270b8) conforme `DM_FPS_TARGET`. O menu "60 FPS" do N+ e o **Modo 60 FPS** do rev `.3` usam a mesma chave `fps_limit` (vale ao reiniciar). O Android usa 30 por padrão (`android.tsv`). | COMPROVADO_CODIGO |
| Velocidade do jogo a 60 FPS | O UE avança pelo tempo real decorrido, então a velocidade não muda | REPORTADO (Peanuts e comentário do N+); PENDENTE no aparelho |
| Relógio da GPU | O perfil do DQXI declara `gpu_tick_rate 614.4` (vira `DM_GAME_GPU_TICK_NUM 384`), mas o código publicado do 3.7.6 nunca usa esse valor: os timestamps NVN saem sempre a 19,2 MHz. O rev `.3` aplica o valor do perfil em `gfx_vk_core.c`, `gfx_null.c` e `nvnDeviceGetTimestampInNanoseconds` (`hle_nvn.c`), com `DM_GPU_TICK_RATE=19.2` para o teste A/B. | COMPROVADO_CODIGO |
| Efeito do relógio na resolução dinâmica do jogo | Com 19,2 MHz o jogo leria o tempo de GPU 32× menor do que é, e a resolução dinâmica nunca teria motivo para baixar | INFERIDO; PENDENTE (teste `relogio-antigo` × `relogio-perfil` em `TESTE-60FPS.md`) |
| Orçamentos da resolução dinâmica do UE | Quatro objetos de console em main+0x84ecdc8, +0x18 cada (valor em +0x10). Antes de ler ou escrever, o motor exige: build id `1719aabfa5eae42b132b65770b871288` do executável; vtable de cada objeto igual à do `t.MaxFPS` (mesma classe de variável float); as duas cópias do valor entre 8 e 100 ms. Senão recusa e não escreve nada. | COMPROVADO_CODIGO, COMPROVADO_BUILD (`test_ue_budget.py`); PENDENTE no aparelho |
| Endereços dos orçamentos | Os mesmos que o perfil FPSLocker do Peanuts documenta para essa versão (valores 33/30/35/28 ms) | REPORTADO; o portão por vtable e faixa transforma em COMPROVADO_RUNTIME na primeira execução |
| Cálculo | `orçamento = valor do jogo × 30 / meta × escolha`, com escolha 100% ("Ajustada ao FPS"), 85% ou 70% ("Mais leve"), limitado a 4–100 ms. A 60 FPS dá 16,5/15/17,5/14 ms. Mantém a proporção do próprio jogo; o Peanuts usa 0,99/0,9/1,05/0,9 × 1000/FPS (a diferença está só no quarto valor: 14 contra 15 ms). "Original do jogo" devolve os valores lidos. | COMPROVADO_CODIGO |
| `r.VSync` | Não mexido. O N+ já controla a apresentação pelo `nvn.SyncInterval` e pelo próprio swapchain. | decisão |
| Piso da resolução dinâmica (`MinScreenPercentage`) | Não localizado. A varredura só leitura (`DM_UE_CVAR_SCAN=1`) lista os objetos float/int vizinhos com o texto de ajuda de cada um. | PENDENTE |
| Monitor de cena | Linha `scene: render WxH..WxH of WxH, mean P% …` a cada 600 apresentações, com o SGSR 2 ligado ou desligado (`DM_VK_SCENE_MON=0` desliga). A página do menu mostra a última. | COMPROVADO_CODIGO; PENDENTE no aparelho |
| Menu | Página "60 FPS e resolução": Modo 60 FPS (reinicia), Resolução dinâmica do jogo (ao vivo), orçamento atual × do jogo, resolução da cena, restaurar padrões. Salva `ue_budget=` em `graphics.settings`. | COMPROVADO_CODIGO, COMPROVADO_BUILD |
| Medição | `dqxi_sgsr2.sh bench`: recorte do log da rodada, frequência da GPU e do núcleo grande, ocupação da GPU, temperatura, estado térmico e memória; `dqxi_bench_parse.py` gera `resultado.txt` e a linha da matriz | COMPROVADO_BUILD (simulado); PENDENTE no aparelho |

## 7. Motor oficial × código publicado

| Achado | Classe |
| --- | --- |
| O motor oficial do DQXI 3.7.6 (`8f0edb7e…`, 3 075 392 B) tem 228 textos que o build do código publicado (`e82d1dfd…`, 2 955 672 B) não tem. | COMPROVADO_BUILD (comparação de `strings`) |
| Entre eles: escalonamento real da cena no replay (`scene resolution: requested %d%%`, `resolution scale: raster target %ux%u -> %ux%u`, `scaled draw`, `Scene resolution applies on the next launch.`, `scene_scale_percent=`), e a resolução dinâmica do UE guiada pelo motor (`engine dynamic resolution steering … GPU clock factor up to %.2f, budget %.0f%% of the frame time`). | COMPROVADO_BUILD |
| Consequência: no build do código publicado (e no rev `.3`) as linhas "Resolução 3D" e "Resolução dinâmica" do menu do N+ não reduzem a cena do DQXI. Elas atuam por stubs de escala que só existem nos perfis de outros jogos. | COMPROVADO_CODIGO |
| O "GPU clock factor" do oficial confirma a alavanca: a resolução dinâmica do UE reage ao tempo de GPU que o NVN informa. O rev `.3` usa a mesma alavanca de forma fixa (relógio do perfil) e soma os orçamentos. | INFERIDO |
| Juntar o escalonamento oficial com o SGSR 2 exige as fontes "new-native", que não foram publicadas | BLOQUEADO |

## 8. Perguntas quantitativas da missão

Todas PENDENTE: dependem da matriz de `TESTE-60FPS.md` no S24 Ultra. Nenhum número desta pasta é medição de jogo real.

## 9. APK de diagnóstico, símbolos e workflow (09/12/2026, branch `dqxi/sgsr2-debuggable`)

Relatório completo, com a matriz por arquivo, função e linha: `reports/2026-12-09/DEBUGGABLE_APK_AND_DEVICE_TEST_AUDIT.md`.

| Item | Situação | Classe |
| --- | --- | --- |
| `build --debuggable` | Editor AXML estrito (`device/axml_edit.py`). O manifesto é editado dentro do `update_apk` do N+, depois da leitura e antes da assinatura, e conferido de novo no APK gerado. | COMPROVADO_CODIGO, COMPROVADO_BUILD (sintético) |
| Ports do N+ declaram `android:debuggable=false` | `porter/pipeline.py` 1890–1892 chama `mkapk.py --release`; `mkapk.py` 66 grava `debuggable = not release` | COMPROVADO_CODIGO; no port do aparelho PENDENTE (`identidade`) |
| Chave | Nunca criada: só a do certificado instalado, com prova RSA. O `_load_or_create_key` do N+ (que cria chave quando falta o arquivo) nunca é alcançado sem arquivo. | COMPROVADO_CODIGO, COMPROVADO_BUILD |
| Motor com símbolos separados = release | Mesmo layout das seções carregadas; 52 de 416 624 palavras do `.text` diferem em 24 funções: 41 instruções independentes em outra ordem, 11 destinos de desvio no `nop` de alinhamento, 0 sem explicação | COMPROVADO_BUILD (`elf_check.py`, `code_diff_classify.py`) |
| Workflow `sgsr2-engine.yml` | Testes → release → release com símbolos → recibo (`problems` = [], os três hashes iguais aos daqui) → artefatos com `SHA256SUMS`, LEIA-ME e licenças | COMPROVADO_BUILD (execução 48398530387, commit `6ea610d`) |
| Artefato do motor (zip) | `bfe2c411d2e35731b2da9d86d8093701fa8b8262110aff26248c07b010785ee4`; baixado aqui, `sha256sum -c` OK, importado pelo `motor` do kit | COMPROVADO_BUILD |
| Kit Termux (`identidade`, `motor`, `preparar-diag`, `instalar`, `depuracao`, `backup-dados`, `logcat`, `restaurar`) | Testado contra adb e aparelho simulados | COMPROVADO_BUILD (simulado); PENDENTE no aparelho |
| Identidade no S24 Ultra (09/12, `identidade`) | Android 17 (SDK 37), arm64-v8a; port `org.nx2a.dragonquestxide.mobile.test` **1.0.3** (versionCode 196609), Title ID `01006C300E9F0000`, motor oficial N+ 3.7.0 `3227f755…` (build ID `a9c92b010224951f`), `debuggable` false no manifesto e no Android | COMPROVADO_DEVICE |
| Motor SGSR 2 serve para o port 1.0.3 | O perfil do N+ 3.7.6 lista 1.0.3 e 1.0.4 com o mesmo executável (`main=1719aabf…`); só a 1.0.3 com o motor `cd1217d6…` fica com o motor antigo | COMPROVADO_CODIGO; no jogo PENDENTE |
| Kit no celular real: `copiar-apk` saía calado | SIGPIPE do `grep -m` no `dumpsys` + `pipefail`; corrigido e reproduzido no teste com saída de ~1,5 MB | COMPROVADO_DEVICE (defeito) / COMPROVADO_BUILD (correção) |
| `copiar-apk` no aparelho com o kit 32fc671 | `base-196609.apk`, sha256 `5f9088d1…`, igual ao hash calculado no aparelho; motor `3227f755…`; debuggable=false | COMPROVADO_DEVICE |
| `chave` no aparelho | Nenhum `.json` com a chave do certificado `9a2fce8cda3d…` nas pastas comuns. A recusa aparecia como "ERRO inesperado" (`return 1` pego pelo trap ERR); agora é um `ERRO:` normal com o texto de ajuda | COMPROVADO_DEVICE (falta a chave) / COMPROVADO_BUILD (mensagem) |
| `N-Plus-Recomp-completo.json` na pasta de saída do port (v196608, job `f0d988dd…`) | Só marca o fim da preparação: `version`, `job`, `complete`, `created`, `apk`, `data`. Não tem chave nem certificado | COMPROVADO (conteúdo lido) |
| Onde está a chave do port | No criador do N+ do celular, `org.nx2a.builder.mods`: o dono achou `Android/media/org.nx2a.builder.mods/keys/9a2fce8cda3dbeba41fda….json` (2,65 kB, 28/11), nome igual ao certificado do port (o anel de chaves do N+ nomeia cada arquivo pelo sha256 do certificado: `_store_key`). A prova RSA do kit ainda não rodou nele | COMPROVADO_DEVICE (arquivo existe) / PENDENTE (prova RSA) |
| `nx2a-data.json` da pasta `-data` do port | Manifesto do pacote de dados (`porter/datapack.py`), não é a chave | COMPROVADO_CODIGO |
| Área "Assinaturas" no app criador do N+ do dono | O dono não a encontrou | REPORTADO |
| Trocar o motor sem reassinar | Impossível: o jogo só carrega `libdmhost.so` de dentro do APK (`System.loadLibrary`), e o `DriverStore` reserva esse nome | COMPROVADO_CODIGO |
| `chave` copia a chave do criador | Procura `Android/media/org.nx2a.*/keys` e, se o Termux não lê, copia pelo adb para `~/dqxi-sgsr2/chaves` (700/600), só o arquivo com o nome do certificado; o original fica igual (hash conferido no teste) | COMPROVADO_BUILD (simulado); PENDENTE no aparelho |
| `preparar-diag` no celular com a chave real | Prova RSA da chave OK; `dqxi-sgsr2-debuggable.apk` `9f2f648c…` (vc 196610, debuggable, motor `c7ffe071…`) e `dqxi-restore.apk` `ff6dac87…` (vc 196611, motor original `3227f755…`), os dois com o signatário `9a2fce8cda3d…` | COMPROVADO_DEVICE |
| Instalação do APK de diagnóstico | `instalar` no S24 Ultra: instalado por cima com a mesma assinatura e conferido pelo kit (versionCode, hash, DEBUGGABLE) | COMPROVADO_DEVICE |
| Etapa 2, depuração | `RESULTADO: run-as funciona.` no One UI / Android 17 | COMPROVADO_DEVICE |
| Etapa 3, SGSR 2 roda no Adreno 750 | `first frame` 1600x900 → 1920x1080; 6280 quadros pelo SGSR 2, 0 falhas, 0 cortes; o 2º desenho de 800x450 a cada quadro fica com o jogo (esperado) | COMPROVADO_DEVICE |
| Custo do SGSR 2 no Adreno 750 | Medianas convert 0,64 + activate 1,00 + upscale 3,00 + RCAS 0,79 ≈ 5,4 ms por quadro (171 quadros, aparelho aquecido) | COMPROVADO_DEVICE (nessa condição) |
| `SGSR2 ident` estável | 6602 registros, 6562 `CHANGED`: falta o resumo por papel/`res_uid` | PENDENTE |
| 60 FPS com SGSR 2 | Não se mantiveram (relato); orçamentos na preferência 0 (os de 30 FPS) e cena sempre 100% (0 mudanças) | REPORTADO / COMPROVADO_DEVICE (linhas do log) |
| Imagem com SGSR 2 | "Mais bonita, ainda com serrilhado" (Jitter desligado) | REPORTADO |
| `backup-dados` no aparelho | Duas cópias `.tar` da pasta privada, 56 itens, 39 MB, com sha256 | COMPROVADO_DEVICE |
| Orçamentos do rev .3 a 60 FPS | "Ajustada ao FPS": 16,5/15/17,5/14 ms e a cena cai para 1376x776 (74,2%); "Original": 1600x900 fixo | COMPROVADO_DEVICE |
| Ajustada + SGSR 2 | Cena em 960x540 (36%); SGSR 2 ≈ 4,35 ms (upscale 2,95 + RCAS 0,79 fixos na saída 1080p; convert 0,24 e activate 0,37 caem com a cena) | COMPROVADO_DEVICE |
| FPS das três configurações | Frio: Original sem SGSR 2 60 fps (GPU 15 ms); com SGSR 2 51–57. Quente (`thermal` ≥ 0,92): 39 e 33 fps. Ajustada: 54–60 sem SGSR 2, 54 com SGSR 2 (menor cena observada 960x540) (relatório §12.6) | COMPROVADO_DEVICE |
| Calor no S24 Ultra sem cooler | `thermal` ≥ 0,92 após ~1,5–2 min: GPU +53–55% no mesmo quadro (15 → 23 ms) mesmo com `DM_GPU_TURBO=1`; a 120 Hz vira 40 fps | COMPROVADO_DEVICE |
| Cooler GameSir FX5 | As cinco sessões de 09/12 foram todas sem cooler (dono, 10/12); com cooler, nada medido | PENDENTE (medir) |
| `run-as` no S24 Ultra | Funciona com o APK debuggable (09/12) | COMPROVADO_DEVICE |
| Saves na pasta privada ou em `/sdcard/Android/data` | — | PENDENTE (`backup-dados`) |
| RenderDoc | Precisa de PC com a interface do RenderDoc | BLOQUEADO sem PC |
| GFXReconstruct | Comandos `gfxr-instalar/ligar/capturar/desligar` no kit, com backup e restauração das configurações `gpu_debug_*`. Conferidos no celular simulado (`test_gfxr_cycle`) e com o zip oficial `vulkan-sdk-1.4.363.0` (pacote e camada arm64). 10/12, no S24 Ultra, primeira tentativa (rastreio `page_guard`, o padrão): o jogo não abriu (relato do dono; sem logcat). Suspeita: o tratador de SIGSEGV do N+ (`host/crash.c`); o kit passou a usar `userfaultfd` e a guardar o diagnóstico. Segunda tentativa: também não abriu (relato; diagnóstico não recebido). Próxima etapa: notebook com depuração USB ([NOTEBOOK-USB.md](handoff/2026-12-10/NOTEBOOK-USB.md)) | Jogo não abre com a camada: COMPROVADO_DEVICE (relato); causa: PENDENTE; captura: PENDENTE |


## Auditoria de 10/12

| Resultado | Classe | Alcance |
|---|---|---|
| Revisão da auditoria, recompilada com NDK r27c | COMPROVADO_TESTE | 68/68 testes em modo estrito e 70 verificações Vulkan, sem avisos ou erros da camada de validação. Release e símbolos conferidos pelo recibo e por SHA-256. |
| Câmera: máximo de 0,235 px equivalentes a 1080p em cinco sequências de projeção conhecidas | COMPROVADO_TESTE | Lavapipe, leitura RGBA16F do convert; retângulos pequenos, céu e borda de primeiro plano |
| Objeto sintético em movimento: PSNR de 27,01 dB (3CS), 21,50 dB (2CS), 27,18 dB (residual) | COMPROVADO_TESTE | Oito quadros, cena 51×37 e saída 102×74; não informa FPS da Adreno |
| A saída intermediária de 1728×972 deve economizar ~0,56 ms no upscale com nitidez zero a 1080p | ESTIMADO | Escala por área × referência de 2,95 ms, antes do blit |
| Clock da Adreno, qualidade em jogo e sustentação com o cooler FX5 nas novas opções | PENDENTE | Rodadas de pelo menos 300 s, com e sem cooler, após esfriamento |
| O build do GitHub Actions reproduz os quatro SHA-256 do relatório (patch `ab8e8075…`, release `a489edd3…`, motor instalável `bdea6c2d…`, símbolos `f38e4695…`) | COMPROVADO_TESTE | Commit `9d5db77` (merge da branch do Codex), 68/68 testes no CI, NDK r27c |
| Revisão `.4`: a checagem de formato pede também `TRANSFER_SRC` e `BLIT_SRC` (as imagens são criadas com `TRANSFER_SRC` e a saída é a origem do blit) e o alvo do jogo precisa de `BLIT_DST`; senão o quadro fica com o upscale do jogo. A revisão do gancho passa a `nplus-3.7.6-2026-12-10.4` para o log separar este motor do `.3` | COMPROVADO_CODIGO | Os formatos usados (RGBA16F, R32_UINT) têm esses recursos obrigatórios pela especificação; na Adreno 750 nada muda. Compilado localmente (NDK r28c, 211 fontes, 0 falhas); o motor oficial sai do CI com NDK r27c. Os hashes acima valem para o patch anterior |
| Revisão `.5` (censo dos vetores de movimento): com `DM_VK_SGSR2_MVSCAN=1` o motor espera o arquivo `mv_capturar` na pasta do jogo e, 240 presents depois, lista os passes de 3 presents com o formato de cada alvo (`c0=<imagem>:<início>(LxA/<VkFormat>)`) e salva os alvos de 2 canais de 16 bits (R16G16 UNORM/SNORM/UINT/SINT/SFLOAT, em qualquer posição) com a contagem de texels escritos; `DM_UE_CVAR_SCAN=2` lista, só lendo, as variáveis de console int/float do executável com o texto de ajuda. Kit: `vetores-ligar`, `vetores-capturar`, `vetores-relatorio`, `vetores-desligar`; analisador `dqxi_vetores.py` | COMPROVADO_CODIGO / COMPROVADO_BUILD | Compilado localmente (NDK r28c, 211 fontes, 0 falhas, 0 avisos; as marcas novas estão no binário); 77/77 testes. CI do commit `cc90746` (NDK r27c): 77/77 testes, patch `40143e54…`, motor instalável `859c549d…`, símbolos `2c271f74…`, revisão `nplus-3.7.6-2026-12-10.5` no recibo. Tudo desligado por padrão; não muda a imagem. O resultado no aparelho (o jogo grava ou não velocidade) é PENDENTE até a captura do roteiro `handoff/2026-12-10/TESTE-VETORES.md` |
| Censo dos vetores no aparelho (10/12, motor `.5`, SGSR 2 ligado, cena 1600x900 dinâmica): 189 passes em 3 quadros, com o formato de todos os alvos; nenhum alvo R16G16 em nenhuma posição; o base pass tem 6 alvos (B10G11R11F, A2B10G10R10, 4× BGRA8). As variáveis de console mostram motion blur 1/1, sobrescrita da intensidade -1, FXAA (1), jitter só com TemporalAA (2), `r.TemporalAASamples` 8 e o passe de velocidade paralelo compilado (nomes deduzidos do texto de ajuda) | COMPROVADO_DEVICE (ausência de velocidade; valores); nomes INFERIDO | [VETORES_RESULTADO.md](reports/2026-12-10/VETORES_RESULTADO.md); dados brutos no laboratório privado (`work/dqxi-vetores-2026-12-10`). Auditoria pedida: [PROMPT-CODEX-VETORES-SGSR2.md](handoff/2026-12-10/PROMPT-CODEX-VETORES-SGSR2.md) |

[Relatório, fontes, testes e comandos](reports/2026-12-10/CODEX_DEEP_AUDIT.md)

## Vetores e identidade de desenhos, revisão .6

COMPROVADO_DEVICE — O censo .5 abrangia todos os slots em 189 passes, sem alvo R16G16 na configuração capturada. COMPROVADO_TESTE — 3CS e 2CS interpretaram corretamente deslocamentos nativos sintéticos, inclusive zero escrito e sentinela de câmera. PENDENTE — Cobertura dos shaders cozidos, medição dos pares da sonda .6 e prova de movimento no jogo. [Matriz, comparação da UE e protocolo](reports/2026-12-10/VETORES_SGSR2_COMPLETO.md)
