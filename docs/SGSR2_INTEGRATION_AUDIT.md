# N+ Recomp 3.7.0 — auditoria arquitetural para integração direta do SGSR2

Data: 07/12/2026  
Direção aprovada: modificar o próprio N+ Recomp; não criar launcher, GUI ou gerenciador de mods paralelo.

## Decisão executiva

**A integração deve acontecer dentro do host Vulkan Android do N+ Recomp**, preservando o produto e a experiência atuais: GUI/porter, perfis, Mods/RomFS, traduções, seleção de driver, filtros existentes e Lossless Scaling Frame Generation (LSFG).

O componente a adicionar é um novo caminho temporal SGSR2 3-pass compute no host `nxnative/dm/android`, integrado à cadeia de frames já existente. A opção SGSR2 pode aparecer no menu atual `Graphics → Presentation options → Screen scaling filter`, mas não deve ser implementada como apenas mais um fragment shader em `gfx_vk_present_filter.h`: SGSR2 exige color/depth/motion, UBO temporal, buffers de histórico, ping-pong e três compute dispatches.

**Não há ainda implementação nem build SGSR2 neste commit.** Este documento consolida o ponto de integração, os bloqueios reais e as decisões que devem orientar a implementação.

## Evidência e limites da auditoria

Fonte efetivamente inspecionada:
- Arquivo recebido: `NPLUS_370_RENDERER_SOURCE_REVIEW.zip`.
- SHA-256: `6b2c6255a92ea27d27de37045dd5f31c0d42dfe7f97dce2793526d9c8c4cf23d`.
- 390 membros; CRC ZIP sem erros; 389 fontes/configs + manifesto.
- Principais fontes: `nxnative/dm/android/build.py`, `front_android.c`, `graphics_android.c`, `gfx_vk.h`, `gfx_vk_core.c`, `gfx_vk_exec.c`, `gfx_vk_present.c`, `gfx_vk_present_filter.h`, `gfx_vk_tex.c`, `gfx_vk_framegen.c`, `lsfg/*`, `mods_android.c`, `porter/host.py`, `porter/pipeline.py`, `docs/ARCHITECTURE.md`, `docs/GRAPHICS.md`, `docs/MODS.md` e `docs/DRIVERS.md`.

Esse ZIP é um pacote de revisão, não um pacote completo de build. Ele não traz a árvore completa `nxnative/dm/games`, `nxnative/dm/third_party` nem todos os shaders de build. O pacote completo de build inputs está sendo preparado separadamente a partir do Windows ZIP oficial. Não declarar build reproduzível até revisar esse pacote completo.

Comparação já concluída com o snapshot selecionado N+ 3.7.6:
- `build.py`, `gfx_vk.h`, `gfx_vk_core.c`, `gfx_vk_tex.c`, `nvn_obj.h` são byte-idênticos por SHA-256.
- `front_android.c` diverge no caminho de menu.
- `gfx_vk_exec.c` diverge no ajuste de resolve/downsample MSAA.
A base real do trabalho continua sendo o N+ 3.7.0; os fixes da 3.7.6 não devem ser importados sem caso de teste.

## 1. O que devemos preservar do N+

### GUI e pipeline
`docs/ARCHITECTURE.md` documenta as camadas:
- `gui/`: aplicação desktop PySide6;
- `porter/`: pipeline headless/CLI que extrai, reescreve, prepara shaders, compila host, empacota APK/dados e pode instalar;
- `nxnative/`: core compartilhado, NVN/Horizon, ferramentas e runtime Android Vulkan;
- `packaging/`: distribuição do criador.

A integração SGSR2 é uma funcionalidade gráfica do host, não exige criar outra GUI, outro porter ou outro gerenciador.

### Mods, traduções e dados de usuário
`docs/MODS.md` e `mods_android.c` confirmam um gerenciador Android para RomFS/ExeFS, patches IPS/IPSwitch, cheats e mods de recursos. O armazenamento do jogador fica separado em `files/romfs_mods/installed/`; a montagem usa `DM_ROMFS_OVERLAY`. O host é separado dos dados do jogo.

**Decisão:** não tocar em `mods_android.c`, no store Java `RomfsMods`, em `porter/romfs_pack.py` nem nas regras de montagem para integrar SGSR2. O novo host deve continuar a ler os mesmos overlays e preservar os dados de usuário. Traduções RomFS devem continuar funcionando sem reimportação.

A atualização só preserva dados do app se mantiver o mesmo package e assinatura compatível. `porter/host.py` usa a chave de assinatura local; nunca versionar nem compartilhar essa chave.

### Lossless Scaling / LSFG
O N+ já inclui a integração LSFG no renderer Vulkan, com importação da `Lossless.dll` pelo usuário:
- `graphics_android.c` tem seção própria **Frame generation (LSFG)**, seletor de multiplicador, target 60/90 FPS, escala de optical flow e ação **Import Lossless.dll**.
- `gfx_vk_framegen.c` gerencia módulos do DLL, imagens, command buffers e fences.
- `lsfg/lsfg_chain.c` executa a cadeia de compute da interpolação.
- A DLL não é distribuída pelo projeto; a integração existente carrega o arquivo fornecido pelo usuário.

**Decisão:** conservar o LSFG atual e integrar SGSR2 antes dele. Assim, o interpolador recebe a imagem já reconstruída pelo SGSR2. As imagens geradas pelo LSFG não devem passar novamente pelo SGSR2.

## 2. Pipeline atual de build do host

### `nxnative/dm/android/build.py`
O próprio código diz que gera:
- `dmhost`: executável de diagnóstico/headless;
- `libdmhost.so`: biblioteca NativeActivity utilizada pelo APK.

Características observadas:
- target AArch64 Android, API padrão 31;
- NDK default r27c, Clang/LLD;
- links Vulkan/Android/AAudio/nativewindow/mediandk;
- `-Wl,-z,max-page-size=16384`;
- `--release` define `DM_RELEASE=1` e remove símbolos;
- `--lib` compila só a biblioteca;
- globs `android/*.c` e `android/lsfg/*.c` incorporam novos módulos C no build;
- o script compila shaders raiz `dm/android/shaders/*.{vert,frag,comp}` com o `glslc` do próprio NDK e os incorpora em headers C gerados;
- gera avisos de licença para FSR1 e SGSR1 no host.

### Mudanças de build necessárias para SGSR2
1. Acrescentar os três shaders 3-pass Convert, Activate e Upscale na árvore de shaders Android, respeitando o fluxo do `build.py`.
2. Validar explicitamente a compatibilidade da sintaxe GLSL oficial com o `glslc` de NDK r27c; o sample Qualcomm usa um pipeline de build próprio, portanto não presumir que copiar os arquivos e compilar seja suficiente.
3. Gerar e embutir o aviso BSD-3-Clause do SGSR2, como o build atual já faz para FSR1/SGSR1.
4. Criar um módulo C dedicado ao contexto SGSR2 (por exemplo `gfx_vk_sgsr2.c/.h`) e deixar o present path chamar sua API. Evitar transformar `gfx_vk_present_filter.h` num bloco monolítico de compute.
5. Manter o build antigo funcional quando a opção SGSR2 estiver desligada ou quando as capacidades/formats necessários não forem suportados.

### Atualização do APK existente
`porter/host.py` tem um caminho para reconstruir somente `libdmhost.so` e inseri-la no APK instalado, preservando a pasta de dados. Antes disso, ele verifica:
- Title ID e perfil disponível;
- `profile_h` em `nx2a-data.json`;
- `mods/build_src.sha256` para impedir que um host de outro checkout seja aplicado a módulos reescritos por outras fontes;
- NDK e build do host;
- assinatura local do APK.

Esse é o caminho preferencial para preservar o app N+ e seus mods, **desde que as verificações do port atual passem**. Caso contrário, o próprio código exige um novo port a partir dos arquivos originais. Não contornar essas verificações.

### Ambiente de compilação
O N+ 3.7.0 usa NDK r27c. No Android ARM64, `build.py` procura um host-toolchain Linux ARM64 customizado e, se não existir, cai para `linux-x86_64`. Portanto, o caminho mais previsível para a primeira compilação é runner Linux x86-64/GitHub Actions. O build de teste deve produzir `libdmhost.so` como artefato separado; não assinar/instalar automaticamente.

## 3. Como o N+ oferece filtros hoje — e por que SGSR2 é diferente

### Menu
`graphics_android.c`:
- lista Bilinear, Nearest, Bicubic, AMD FSR1 e Snapdragon GSR1;
- lê/grava `present_filter` em `graphics.settings`;
- limita atualmente os códigos aceitos a 0–4;
- o menu constrói o conjunto de escolhas a partir da bitmask `vk_present_filter_modes()`;
- `GRAPHICS_SETTINGS_VERSION` está em 2.

A UI do N+ já fornece o lugar natural para expor **Snapdragon GSR 2 (SGSR2)**, sem uma tela nova. A adição exige ampliar labels, codes, máscara de capacidade, validação de leitura/gravação e valor máximo sem quebrar configurações antigas.

### Implementação de filtros existente
`gfx_vk_present_filter.h`:
- tem quatro pipelines gráficas: bicubic, FSR1 EASU, FSR1 RCAS, SGSR1;
- usa um único binding combined image sampler no fragment stage;
- recebe uma única `VkImageView` de cor;
- executa dynamic rendering + `vkCmdDraw(3)`;
- aplica o filtro em `filter_present()` durante a apresentação.

Isso é suficiente para filtros espaciais de imagem final. Não é suficiente para SGSR2 temporal, que exige múltiplos inputs, UBOs, buffers intermediários, histórico ping-pong e compute dispatch. Portanto, SGSR2 será um novo estágio de processamento integrado ao renderer, não apenas um quinto `VkPipeline` gráfico nesse header.

## 4. Contrato oficial Qualcomm SGSR2 3-pass CS

Fontes oficiais examinadas:
- https://github.com/SnapdragonGameStudios/snapdragon-gsr/tree/main/sgsr/v2
- https://github.com/SnapdragonGameStudios/snapdragon-gsr/blob/main/sgsr/v2/README.md
- https://github.com/SnapdragonGameStudios/adreno-gpu-vulkan-code-sample-framework/tree/main/samples/sgsr2

A sequência é:

1. **Convert** — opaque color, color, depth e velocity; gera YCoCg/luma e MotionDepthAlpha.
2. **Activate** — lê luma/history anterior, MotionDepthAlpha e YCoCg; produz MotionDepthClipAlpha e novo LumaHistory.
3. **Upscale** — lê MotionDepthClipAlpha, YCoCg e PrevHistory; produz SceneColorOutput na resolução de saída e novo HistoryOutput.

O sample Qualcomm também implementa:
- UBO com render/display size, recíprocos, jitter, `clipToPrevClip`, preExposure, FOV, near plane, same-camera e reset;
- ping-pong de luma/history;
- jitter Halton aplicado à câmera antes da cena;
- Convert e Activate com grupos ceil(render/8); Upscale com ceil(display/8);
- output `R16G16B16A16_SFLOAT`, buffers temporais `R32_UINT` e `R16G16B16A16_SFLOAT`.

### Velocity não disponível
O shader oficial `sgsr2_convert.comp` tem fallback: quando a velocity codificada não é válida, reconstrói movimento com depth e `clipToPrevClip`. Portanto, a ausência de um attachment velocity não é um bloqueio absoluto. Mas:
- precisa de depth correta;
- precisa de matrizes de reprojeção corretas;
- não fornece o movimento próprio de objetos dinâmicos/deformáveis que não tenham velocity;
- pode produzir ghosting/disocclusion se a matriz ou convenção de depth estiver errada.

Não preencher velocity artificial com valores inventados. Se não existir velocity, usar a rota de fallback oficial, com matriz válida, e registrar a limitação visual.

## 5. Ponto correto de integração no N+ — não confundir present filter com scene inputs

### O que o present path tem
`gfx_vk_present.c`:
- `mtl_present()` resolve a imagem final `vkimg_t *im` da janela NVN;
- `present_enqueue()` coloca a imagem na fila de apresentação;
- a fila tem até quatro trabalhos pendentes e pode ser processada numa thread separada;
- `present_game_image()` chama `vk_fg_frame(im, crop, ...)` antes de chamar `present_window()`;
- `present_window()` faz crop/aspect-fit, chamada ao filtro final, overlay/menu e present;
- `present_window()` também recebe imagens geradas pelo LSFG.

O caminho atual da apresentação recebe **uma imagem final de cor**. Não recebe depth, velocity, jitter nem camera matrices. Por isso SGSR2 não pode ser implementado somente em `filter_present()`.

### Ordem que queremos
`renderização NVN → identificação/captura dos inputs de cena → SGSR2 (3 compute passes) → LSFG sobre a imagem já upscaled → present filter/conversão de cor → menu/gamepad overlay → swapchain`.

- SGSR2 executa uma vez por frame original, antes de LSFG.
- Frames gerados pelo LSFG não entram novamente no SGSR2.
- O overlay Android e o menu continuam depois da reconstrução, preservando UI nítida.
- Os filtros bilinear/nearest/bicubic/FSR1/SGSR1 permanecem disponíveis e servem como fallback ou modos alternativos.

### Corrida de recursos: bloqueio técnico principal
A fila de apresentação armazena atualmente `im`, crop, ticket e tempos; **não armazena depth ou velocity**. Ela pode atrasar até quatro frames. A imagem final tem ticket de apresentação e `mtl_present_wait`, mas não se pode presumir que attachments depth/velocity permaneçam inalterados até a thread de apresentação processá-los. Os mesmos render targets podem ser reutilizados pelo próximo frame.

Além disso, o `mtl_sub_commit()` termina e submete o command buffer da cena; `mtl_present()` ocorre depois, como uma operação NVN separada. Em replay assíncrono, submit e present são jobs enfileirados. O desenho da captura deve respeitar essa ordem e não depender de um ponteiro `vkimg_t*` que será reutilizado.

**Decisão de engenharia:** antes de publicar um frame como candidato a SGSR2, capturar/snapshot dos inputs associados ao mesmo frame no lado de replay, com lifetime próprio e dependência Vulkan explícita. Só depois a etapa de apresentação pode executar Convert/Activate/Upscale sobre esses snapshots. A captura deve ser feita antes que outro submit possa reutilizar os alvos. Não usar attachments armazenados globalmente sem associá-los ao mesmo present ticket/epoch.

### Como descobrir inputs
O N+ já tem um caminho útil:
- `gfx_vk_exec.c` mantém attachments em `P_ca/P_da/P_sa` e `P_att[9]`;
- `pass_commit()` constrói o render pass e conhece image/views/format/load/store;
- `stage_set() → tex_desc_for()` resolve os descriptors de imagem sampled/storage de cada draw;
- trace mode pode enumerar os recursos de leitura de um pass escolhido;
- pass IDs e `g_set_epoch` ajudam a correlacionar a execução.

A passlist p34/p35/p36 (1600×900) é um ponto inicial, mas serial/offset guest não prova sozinha semântica de scene color/depth/velocity. O output do pass e os image descriptors precisam ser correlacionados por identidade Vulkan, view/subresource e vida do recurso.

Não codificar p34/p35/p36 como números fixos no core: o perfil DQXI deve declarar a seleção ou a regra de identificação. A arquitetura do N+ orienta que o core compartilhado não contenha title IDs nem ramificações específicas de jogo; diferenças devem ser dados do perfil.

## 6. Formatos, memória, sincronização e LSFG

### Output FP16 e conversão final
O sample oficial entrega SceneColorOutput `R16G16B16A16_SFLOAT`. O filtro final atual foi desenvolvido para formatos sRGB/UNORM e a lista `filter_color_supported()` não inclui FP16. O caminho blit e a conversão linear/sRGB precisam ser validados; não tratar o output FP16 como automaticamente compatível com o atual caminho de apresentação. Podemos usar um passe final de composição/conversão para o formato de swapchain, sem alterar o resultado do SGSR2.

### Custo de memória do sample
Para um exemplo de render 1600×900 e output 2560×1440, usando os formatos do sample:
- dois intermediários RGBA16F em render size: ~23,0 MB;
- YCoCg + Luma + LumaHistory R32_UINT em render size: ~17,3 MB;
- PrevHistory + HistoryOutput + SceneColorOutput RGBA16F em display size: ~88,5 MB;
- subtotal aproximado: **128,8 MB**, sem contar inputs/snapshots, alocador, descriptors, UBO, alinhamento e recursos temporários.

Isso é estimativa aritmética derivada das dimensões/formatos do sample, não medição no S24 Ultra. A implementação deve consultar format features/storage support, monitorar memória e permitir fallback.

### Histórico e frames perdidos
O N+ já possui late-frame handling e FPS cap. SGSR2 mantém história por frame. Se um frame original for descartado entre duas imagens processadas, ou se a cena/câmera mudar, o histórico deve receber `reset` ou ser invalidado. A lógica deve cobrir:
- late frame skipped;
- frame cap/drop;
- troca de resolução/surface/format;
- camera cut/load screen;
- window lost/swapchain recreated;
- suspensão/retorno do app;
- perda/reescrita de input snapshot.

### Ordem com LSFG
`present_game_image()` chama LSFG antes do present final. O ponto de integração SGSR2 deve fornecer a imagem upscaled ao LSFG. O LSFG atual copia o input para suas imagens RGBA8 e usa uma cadeia compute própria; por isso é necessário validar a conversão FP16→RGBA8 e o custo do aumento de resolução. A UI Android continua sendo aplicada após a geração no `present_window()`.

A primeira validação de desempenho deve manter LSFG desligado; depois testar SGSR2 sozinho; por último SGSR2 + LSFG. Não misturar regressões dos dois algoritmos.

## 7. Interface e compatibilidade do N+

Adicionar SGSR2 à lista existente **Screen scaling filter**, mantendo todas as opções anteriores. Alterar cuidadosamente:
- `graphics_android.c`: label, códigos permitidos, `display_choices()`, seleção/capability mask, validação de `graphics.settings`, status/erro de fallback;
- camada Vulkan: expor `vk_present_sgsr2_modes()/status()` ou API equivalente;
- novo contexto compute: pipeline layouts/descriptors/samplers/UBO/intermediates/history/fences;
- ciclo de vida: limpar/resetar recursos na perda da janela/device e na mudança de dimensão.

Não alterar:
- GUI/porter;
- `mods_android.c` / `RomfsMods` / tradução;
- importação da Lossless.dll;
- pipeline de instalação de mods;
- engine profile do jogo além dos dados necessários para identificar scene resources e habilitar o recurso.

O modo SGSR2 deve ser opcional e falhar de forma segura. Se o device/format/inputs/profile não forem compatíveis, o menu informa o motivo e mantém o filtro anterior. Não substituir o filtro selecionado silenciosamente.

## 8. Plano de trabalho dentro do N+ Recomp (sem projeto paralelo)

1. Receber `NPLUS_370_ANDROID_BUILD_INPUTS.zip`, validar SHA/manifest, auditar `dm/games/01006C300E9F0000`, `third_party`, shader sources e toolchain. O review ZIP atual não é suficiente para build.
2. Reconciliar o host instalado com N+ 3.7.0: Title ID, package, assinatura, `nx2a-data.json`, `profile_h`, `mods/build_src.sha256`, Build ID do host. Usar o caminho oficial `porter/host.py` quando compatível.
3. Criar a branch de feature do N+ a partir de `dqxi/v8-reproducible-build`; todos os commits funcionais ficam neste fork N+, não num launcher separado.
4. Adaptar a identity probe para N+ 3.7.0 e registrar outputs/inputs reais de p34/p35/p36, por identidade Vulkan, sem hard-code de IDs.
5. Definir os inputs por profile DQXI e mecanismo de snapshot por frame/ticket com fence/lifetime explícitos.
6. Compilar um host debug no runner Linux x86-64, gerar APK de teste separado e validar logs/format features/outputs sem trocar a instalação funcional.
7. Integrar shaders oficiais SGSR2 3-pass, notice BSD-3, intermediates, history, barriers, reset e conversão final.
8. Expor SGSR2 na UI existente do N+.
9. A/B: filtro nativo/SGSR1 vs SGSR2; depois SGSR2 + LSFG; medir GPU time, frametime, memória, temperatura, ghosting, estabilidade e compatibilidade de mods/traduções.
10. Atualizar release somente após testes no SM-S928B/Adreno 750, preservando assinatura e instruções de rollback.

## Estado e conclusão

- **Comprovado:** N+ possui UI, Mods/RomFS, LSFG, filtros espaciais e fluxo para rebuild/substituição somente do host quando os hashes/profiles batem.
- **Comprovado:** filtro de apresentação atual é single-image graphics, insuficiente para SGSR2 temporal.
- **Comprovado:** sample Qualcomm 3-pass requer quatro inputs de cena (com fallback de depth para velocity), UBO, buffers temporais ping-pong e 3 dispatches.
- **Comprovado:** present queue tem até quatro trabalhos e atualmente não carrega depth/velocity; snapshot/lifetime são parte essencial do projeto.
- **Inferido:** a integração pode ser feita no host N+ preservando GUI, mods e LSFG; a alteração deve ficar em `nxnative/dm/android`, `build.py` e um profile DQXI.
- **Pendente:** inputs semânticos de DQXI, snapshot por frame, camera matrices/jitter, formatos, compilação no NDK, source manifest completo, correspondência com o APK instalado e benchmark no S24 Ultra.
- **Não executado:** nenhum build SGSR2, APK modificado, instalação ou teste de gameplay neste relatório.

**Meta única:** entregar uma versão modificada do próprio N+ Recomp com SGSR2 integrado como opção nativa de upscaling temporal, mantendo a interface e os recursos que o usuário já utiliza.
