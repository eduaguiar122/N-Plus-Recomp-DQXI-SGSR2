# N+ Recomp 3.7.0 — auditoria técnica aprofundada para integrar SGSR2 diretamente no host

Data: 07/12/2026  
Branch: dqxi/sgsr2-integration  
Objetivo fixo: adicionar SGSR2 ao próprio N+ Recomp, preservando GUI, porter, mods/traduções, importação Lossless.dll e LSFG. Não criar um aplicativo/launcher paralelo.

## 0. Estado desta auditoria

Foi reexaminado localmente o pacote recebido do usuário:
- Arquivo: NPLUS_370_RENDERER_SOURCE_REVIEW.zip.
- SHA-256: 6b2c6255a92ea27d27de37045dd5f31c0d42dfe7f97dce2793526d9c8c4cf23d.
- 390 membros no ZIP; CRC íntegro; 389 arquivos + REVIEW_BUNDLE_MANIFEST.tsv.
- Principais arquivos analisados diretamente: build.py, graphics_android.c, gfx_vk.h, gfx_vk_core.c, gfx_vk_exec.c, gfx_vk_framegen.c/.h, gfx_vk_present.c, gfx_vk_present_filter.h, gfx_vk_tex.c, mods_android.c, nvn_obj.h, porter/host.py, porter/pipeline.py.
- Também foram consultados os fontes oficiais Qualcomm SGSR2 3-pass, o README técnico e o Vulkan sample oficial.

Este bundle é suficiente para uma auditoria arquitetural do host, mas NÃO contém todos os inputs de build (DM/games, third_party completa e shaders raiz). Ainda não foi feita compilação nem implementação SGSR2.

## 1. Decisão de arquitetura

**O N+ Recomp é o produto que vamos modificar.** Manter:
- GUI Android/Windows e pipeline porter.
- Perfis de jogos e atualização do host.
- Mods RomFS/ExeFS, IPS/IPSwitch, overlays e traduções.
- Importação Lossless.dll e configuração LSFG.
- Filtros atuais (Bilinear, Nearest, Bicubic, FSR1, SGSR1).

A integração deve ficar em nxnative/dm/android, no renderer Vulkan. O SGSR2 não é um quinto fragment filter: ele precisa de inputs de cena, UBO temporal, intermediates, history ping-pong e três compute dispatches.

Ordem desejada:
NVN render → snapshot per-frame de color/depth/velocity → SGSR2 Convert/Activate/Upscale → LSFG existente → filtro/conversão/present N+ → overlay/menu → swapchain.

## 2. Fluxo de execução encontrado no N+

### 2.1 A fronteira de frame real

Em nxnative/dm/gfx/nvn/hle_nvn.c:
- JOB_SUBMIT e JOB_PRESENT fazem parte da mesma fila de replay.
- replay_main() consome jobs em FIFO.
- JOB_SUBMIT executa submit_now(); submit_now chama mtl_sub_begin(), faz replay dos comandos e chama mtl_sub_commit().
- JOB_PRESENT chama mtl_present() diretamente na mesma replay thread.
- A fila de replay não processa o próximo JOB_SUBMIT antes de mtl_present() retornar.
- No modo síncrono, nvnQueuePresentTexture() chama mtl_present() depois de submit_now().

Portanto, mtl_present() é uma fronteira de frame ordenada pelo replay. A cena anterior já foi submetida à V.q; a próxima submission do jogo ainda não foi replayed. A GPU pode continuar executando a cena quando o CPU começa a preparar SGSR2.

### 2.2 Hook preferencial

Em nxnative/dm/android/gfx_vk_present.c, mtl_present():
1. resolve a imagem final com vk_tex_rendered(t) ou vk_tex(t);
2. verifica se a imagem existe e se foi desenhada;
3. pode tirar screenshot;
4. chama vk_pass_dump_poll(), vk_pass_frame() e vk_tex_sweep();
5. resolve crop VI fallback;
6. chama present_enqueue(im, crop, ...).

**Ponto recomendado para SGSR2:** depois de resolver a imagem original e recuperar os inputs de cena associados ao mesmo frame, mas antes de vk_tex_sweep() e present_enqueue(). Rodar SGSR2 numa nova submission na mesma V.q. Depois de produzir e validar o output, substituir im pelo output SGSR2 e enfileirá-lo.

A captura dos attachments não deve ocorrer nesse momento consultando P_att global: esses arrays refletem o último pass e são sobrescritos na sequência de replay. Os candidatos color/depth/velocity devem ser capturados e associados ao frame no momento em que os passes/descritores são processados.

### 2.3 Por que não executar na present_thread

present_thread() trabalha numa thread separada, assíncrona, que consome present_job posteriormente. O trabalho pode estar atrasado em relação às próximas submissions do jogo; ela recebe essencialmente im/crop/ticket/period, e não os attachments depth/velocity ou matrizes da câmera.

O SGSR2 deve produzir uma imagem por frame antes de enfileirar. A present_thread deve continuar apenas apresentando a imagem já processada.

## 3. Sincronização e lifetime — os riscos de maior gravidade

### 3.1 Fila de apresentação

Em gfx_vk_present.c:
- PQ_N = 4.
- present_enqueue() bloqueia se g_pq_head - g_pq_tail >= 4.
- present_thread() mantém o elemento corrente na fila até terminar present_game_image().
- A thread retém também o último present_job em last para redraw de menu/pause quando não há novos frames.
- present_game_image() chama vk_fg_frame() antes de apresentar o frame original; cada frame gerado pelo LSFG é submetido/apresentado antes da imagem original.

O ring de output SGSR2 deve considerar os jobs em fila, o elemento em apresentação e a referência last. Não assumir que a saída pode ser reutilizada quando mtl_present() retorna ou quando present_enqueue() retorna.

**Capacidade:** um ring inicial de cinco outputs display-resolution é um mínimo de projeto plausível se mtl_present reservar espaço na fila antes de calcular e se cada job/last possuir referência explícita. Se não houver reserva prévia, o produtor pode manter outro output aguardando enqueue. A capacidade final tem de ser provada pelo tracking de ownership sob modos async, sync, headless, skip-late e redraw; não hard-code cinco como verdade universal.

### 3.2 img_drop() destrói o wrapper na hora

Em gfx_vk_tex.c:
- img_drop() elimina imagem da tabela, libera cached views/companions, chama vk_defer_free_image[_sub]() e faz free(im) no vkimg_t.
- vk_tex_sweep() faz evicção por idade/budget e pode chamar img_drop().
- O deferred free protege o uso coberto pelo fence do submission que pediu o drop, mas não cria uma referência para uma nova submission SGSR2 posterior.

Copiar VkImage/VkImageView ou guardar vkimg_t* sem pin/refcount não protege o recurso.

### 3.3 Duas estratégias

A — pin/refcount por geração de imagem:
- introduzir UID monotônico e refcount/drop_pending;
- img_drop() marca pending e não libera wrapper/views/suballocation até refcount zero;
- pin obtido durante o replay; unpin após fence que cobre SGSR2;
- revisar aliases, BC companion, res_scaled, LRZ e todos os callsites.
É global e arriscado; não deve ser a primeira patch sem necessidade demonstrada.

B — snapshot por frame:
- copiar os inputs de cena para images SGSR2 próprias enquanto as fontes ainda estão válidas;
- pin curto só até o fence da cópia;
- SGSR2 usa snapshots independentes do cache NVN/pool/aliases.
Custa bandwidth e memória, mas limita o risco ao novo caminho.

**Decisão para primeiro protótipo:** snapshot explícito por frame e pin curto até a cópia terminar. Só avaliar refcount direto após validar correctness e medir custo.

### 3.4 Lifetime dos outputs

- SGSR2 output pode ser lido por LSFG e depois por present_window().
- present_window() aguarda/reutiliza PRESENT_SLOTS=8 para seus próprios command buffers, mas isso não prova por si que o output SGSR2 deixou de ser referenciado por LSFG ou pela referência last.
- LSFG tem FG_SLOTS=3 e faz uma submission própria na mesma V.q.
- Retornar de present_window() ocorre depois do vkQueueSubmit/vkQueuePresentKHR, não depois da conclusão GPU.

O slot de output precisa de:
1. job reference durante a fila e apresentação;
2. last/redraw reference enquanto for o último frame;
3. fence/marker posterior ao último consumer LSFG/present/redraw.

Um marker submit vazio com fence próprio, enfileirado depois de todos os submits de LSFG e present_window() que leram o output, pode indicar retirement porque estão na mesma queue. O marker só deve ser usado depois de documentar a ordem de submits e o lock g_vk_queue_mu. Redraw posterior deve atualizar o retirement. Em swapchain/window loss, drenar queue/consumers antes de destruir ring e history.

## 4. SGSR2 3-pass CS: contrato exato

Fonte oficial: https://github.com/SnapdragonGameStudios/snapdragon-gsr/tree/main/sgsr/v2

Todos os shaders têm local size 8×8×1.

### Convert
Bindings:
- 0 Params UBO;
- 1 InputOpaqueColor sampled;
- 2 InputColor sampled;
- 3 InputDepth sampled;
- 4 InputVelocity sampled;
- 5 YCoCgColor storage R32_UINT;
- 6 MotionDepthAlphaBuffer storage RGBA16F.

Dispatch: ceil(renderWidth/8), ceil(renderHeight/8).

### Activate
Inputs: PrevLumaHistory R32_UINT, MotionDepthAlphaBuffer RGBA16F, YCoCgColor R32_UINT.
Outputs: MotionDepthClipAlphaBuffer RGBA16F, LumaHistory R32_UINT.
Dispatch: ceil(renderWidth/8), ceil(renderHeight/8).
PrevLumaHistory e LumaHistory fazem ping-pong por frame.

### Upscale
Inputs: PrevHistoryOutput sampled RGBA16F, MotionDepthClipAlphaBuffer sampled RGBA16F, YCoCgColor usampler R32_UINT.
Outputs: HistoryOutput storage RGBA16F e SceneColorOutput storage RGBA16F.
Dispatch: ceil(displayWidth/8), ceil(displayHeight/8).
PrevHistoryOutput/HistoryOutput fazem ping-pong.

Formatos e tipos dos descriptors são parte do contrato: R32_UINT é usampler/uimage; RGBA16F é sampler/image float. Não tratar R32_UINT como float nem usar uma view incompatível.

## 5. Inputs de DQXI: o que é possível e o que continua sem prova

### Depth
N+ img_new() cria images com SAMPLED_BIT, TRANSFER_SRC_BIT e TRANSFER_DST_BIT; acrescenta DEPTH_STENCIL_ATTACHMENT_BIT quando o formato suporta. tex_view_image() cria sampled view de depth aspect para D24S8 por padrão, separando stencil quando necessário. Isso oferece caminho tecnicamente plausível para sampling de depth.

Mas é necessário verificar para o recurso real:
- depth aspect e view range;
- samples == 1 ou resolve para single-sample;
- extent e viewport compatíveis com color;
- layout/dependencies corretos;
- D24S8 ou outro formato realmente suportado como sampled no device.

### Velocity
O README Qualcomm diz que velocity deve ser motion em clip-space, codificado como:
out = velocity * 0.2495 + 32767.0 / 65535.0
para objetos dinâmicos; objetos estáticos recebem zero.

O shader Convert faz texelFetch(InputVelocity, pixel) mesmo quando o vetor não é válido e depois usa depth + clipToPrevClip no fallback. Portanto, **descriptor nulo/dummy 1×1 não é válido**. Se não houver velocity, a implementação deverá:
- alocar uma imagem zero válida de dimensão renderWidth × renderHeight; ou
- adaptar o shader de forma explícita, com flag hasVelocity que evite o fetch.
Não inventar motion. A primeira rota tende a preservar o shader Qualcomm original.

O fallback por depth exige a convenção de Z correta e clipToPrevClip correto. Objetos dinâmicos/deformáveis sem velocity ainda podem produzir ghosting.

### Forward-Z / reverse-Z
O README Qualcomm informa que reverse-Z exige mudar a seleção de nearest depth (min→max) e a condição depthclip. Não inferir reverse-Z apenas a partir do enum NVN_DEPTH_MODE_NEAR_IS_ZERO.

Antes de escolher a variante, registrar:
- clear depth real;
- compare op dos pipelines que escrevem na depth;
- viewport depth range;
- clip depth mode;
- depth sample real/readback, se necessário.

### InputOpaqueColor
Deve ser a cor antes de transparências; InputColor é a cor final do frame. O README permite passar a mesma imagem nos dois slots se transparency não for necessária. Isso desativa a diferença que produz alpha mask, então é um modo inicial simplificado, não equivalente a transparência-aware.

### Multisampling
Os shaders usam sampler2D/texelFetch, não sampler2DMS. Inputs têm de ser single-sample ou resolvidos para imagens single-sample antes dos dispatches.

## 6. Câmara, jitter e reprojeção — bloqueio temporal

O sample Qualcomm aplica Halton jitter na projeção **antes** de renderizar a cena. Também constrói:
clipToPrevClip = previous_view_proj * inverse(current_view_proj).

N+ é um replay NVN de um jogo já compilado. O SGSR2 não pode aplicar jitter apenas no UBO do upscaler sem que a cena tenha sido renderizada com o jitter correspondente. Isso criaria uma divergência entre os texels e a matriz de reprojeção.

Caminhos a avaliar:
1. Primeiro protótipo com jitterOffset=0, se isso for aceitável visualmente e consistente com a cena não jittered.
2. Investigar interceptação controlada dos UBOs/projection do jogo para injetar jitter em uma branch experimental; não alterar uniform memory global sem provar o layout/copy semantics.
3. Descobrir matrices current/previous VP a partir dos UBOs dos shaders reais. Não assumir que qualquer cbuffer é uma câmera.

**Instrumentação existente útil:** DM_VK_UBO_LOG=<shader key>[#n] lê até 4096 bytes de UBO e registra os primeiros até 512 bytes como floats, juntamente com hash, present, pass, stage e register. DM_VK_UBO_LOG_FROM=<byte offset> permite examinar campos em offsets posteriores. Isso fornece um caminho real para procurar matrizes/FOV em shaders relevantes depois de identificar suas shader keys e bindings. O log é evidência de dados brutos, não semântica automática; offsets/ordem/transpose devem ser demonstrados.

O UBO Qualcomm precisa ser validado com static_assert(offsetof/sizeof) no N+ e reflexão SPIR-V. Para std140 esperado pelo shader, offsets são 0/8 para uvec2, 16/24/32/40 para vec2, 48 para mat4, 112/116/120/124 para floats e 128/132 para uints; o bloco tem stride/alinhamento de 144 bytes. Não presumir que sizeof de glm::mat4/vec2 sem configuração de alinhamento seja suficiente.

## 7. O que o N+ já oferece para implementar

### Compute Vulkan
O renderer já tem vkCreateComputePipelines, vkCmdDispatch e vkCmdPipelineBarrier usados em outras funcionalidades. O device seleciona uma fila que suporta GRAPHICS + COMPUTE. O N+ habilita as features Vulkan que o dispositivo reporta, mas SGSR2 ainda precisa consultar capacidades por formato:
- R32_UINT: storage image + sampled;
- R16G16B16A16_SFLOAT: storage image + sampled (linear filtering quando usado);
- depth format: sampled depth;
- output format/conversão e BLIT_SRC para LSFG se o output for passado diretamente.
Não habilitar SGSR2 se algum requisito faltar.

### Build de shaders
nxnative/dm/android/build.py:
- usa glslc do NDK;
- compila shaders no diretório raiz nxnative/dm/android/shaders/*.vert, *.frag, *.comp;
- passa --target-env=vulkan1.1 -O;
- converte SPIR-V em arrays uint32_t gerados em headers C;
- fonte C nova em android/*.c entra automaticamente no globo de build.
Logo os três .comp oficiais podem ser colocados diretamente em android/shaders (ou o build.py precisará de extensão para subdiretório). O NDK glslc precisa ser testado com #version 320 es e qualifiers do SGSR2; a amostra Qualcomm usa glslangValidator/CMake, não o mesmo comando do N+.

O build.py também gera headers de licença FSR1 e SGSR1 dentro do host. Deve adicionar o LICENSE BSD-3-Clause do SGSR2 em header gerado retido no binário e manter os copyright headers dos shaders.

### Build do host
build.py gera dmhost e libdmhost.so para AArch64 Android, NDK r27c padrão, API 31, max-page-size 16384. O fluxo --lib é apropriado para reconstruir só o host. O full build-input bundle ainda é necessário para perfis, shaders, headers e third_party.

### Filtros e UI
graphics_android.c guarda present_filter em graphics.settings versão 2; códigos aceitos hoje são 0..4. filter_labels, codes[5], limits, parser range e vk_present_filter_modes() também são 0..4/5 entradas.
O modo SGSR2 pode aparecer no mesmo menu, mas precisa de um caminho distinto no mtl_present. Não deve ser implementado simplesmente como quinto pipeline gráfico em gfx_vk_present_filter.h.
Se escolher código 5 na mesma opção:
- ampliar labels/codes/mask/parser;
- mtl_present executa SGSR2 e substitui im;
- filter_present recebe o output SGSR2 e faz apenas conversão/blit final, não aplica outro upscale;
- fallback deve ser explícito e não mudar silenciosamente a escolha persistida.

## 8. Colorimetria e compatibilidade com LSFG — outro bloqueio importante

O SGSR2 3-pass oficial declara SceneColorOutput/HistoryOutput como RGBA16F. O N+ atual:
- escolhe swapchain SRGB apenas quando im->fmt é formato SRGB; FP16 entra no caminho UNORM;
- filter_color_supported() não inclui R16G16B16A16_SFLOAT, portanto o present filter atual tende ao fallback blit;
- LSFG requer single-sample e verifica BLIT_SRC no input; depois faz vkCmdBlitImage de im para suas imagens RGBA8_UNORM.

A cor SGSR2 produzida em FP16 precisa de uma política explícita de linear/sRGB/tone mapping antes de ser consumida pelo LSFG e pela swapchain. Não assumir que um blit linear FP16→UNORM preserva a aparência da cena. Também não presumir que LSFG espera linear ou gamma-encoded sem validar a interface e o resultado.

**Solução mais controlável:** manter history/outputs internos SGSR2 em FP16 e adicionar um passe final N+ de composição/conversão para o formato de apresentação que:
- aplique a transferência linear→sRGB/tone map apropriado;
- gere uma imagem display-resolution compatível com o LSFG existente (single sample, color aspect, BLIT_SRC);
- preserve crop, orientação, alpha e aspect fit;
- seja passada para vk_fg_frame() e depois para o pipeline atual.

Esse passe é parte da integração SGSR2, não uma nova ferramenta visual. A saída FP16 deve permanecer disponível como history; output de display pode ser convertido para o formato N+ em cada frame.

### Memória estimada — 1600×900 → 2560×1440
A amostra 3-pass aloca em render resolution:
- MotionDepthAlphaBuffer RGBA16F (8 B/px);
- YCoCgColor R32_UINT (4);
- MotionDepthClipAlphaBuffer RGBA16F (8);
- Luma R32_UINT (4);
- LumaHistory R32_UINT (4).
Subtotal: 28 B/px × 1.440.000 = 40.320.000 bytes (~40,32 MB).

Em display resolution, as duas histories (PrevHistory/HistoryOutput) em RGBA16F ocupam 16 B/px × 3.686.400 = 58.982.400 bytes (~58,98 MB).
Um output FP16 por frame ocuparia mais 29.491.200 bytes (~29,49 MB). Com ring de cinco outputs, 147.456.000 bytes.
Total com duas histories + cinco outputs + intermediates de render: ~246.758.400 bytes (~246,76 MB decimal / ~235,3 MiB). Não inclui input snapshots, descriptors, UBOs, alignment, allocator overhead ou texturas do jogo. É cálculo, não medição do S24 Ultra.

## 9. Integração com LSFG e preservação de recursos existentes

gfx_vk_present.c::present_game_image() chama vk_fg_frame() antes de present_window(). Portanto, ao substituir a imagem enfileirada em mtl_present(), LSFG receberá naturalmente o resultado SGSR2. Isso mantém a ordem pedida.

gfx_vk_framegen.c:
- está desligado por padrão e não aloca imagens quando off;
- importa o arquivo Lossless.dll do usuário;
- usa FG_SLOTS=3, imagens RGBA8 e sua própria cadeia de compute/fences;
- não deve ser reescrito para integrar SGSR2, apenas receber a nova imagem já convertida.
Não processar frames gerados pelo LSFG novamente no SGSR2.

mods_android.c e RomfsMods/overlay não precisam ser tocados. O porter pode reconstruir e injetar só libdmhost.so se o profile_h e mods/build_src.sha256 corresponderem, além de exigir a mesma assinatura local. Não compartilhar chave de assinatura.

## 10. Passes 34/35/36: evidência que temos e o que falta

A passlist 06/12 mostra:
- p34/p36: 1600×900, color format pair 122/97, depth 129, NVN serial #2755 e guest tex_t.mem 0x6bb8960000; 10 draws em p34 e 1 em p36.
- p35: 1600×900, format pair 97/97, depth 129, serial #2823 e guest tex_t.mem 0x6bba160000; 31 draws; load c0 CLEAR.
- depth serial #566/guest pointer 0x6b94830000 nos três.
- 122 = B10G11R11_UFLOAT_PACK32; 97 = R16G16B16A16_SFLOAT; 129 = D24_UNORM_S8_UINT.

Isso não prova que p34 é scene color/opaque color, p35 é resolve ou history, nem que p35 lê p34. tex_t.mem é endereço guest e não handle Vulkan. O format pair do header não demonstra dois attachments físicos. O próximo probe deve registrar VkImage/VkImageView/subresources nos attachments e os sampled/storage image descriptors por draw (stage_set→tex_desc_for) e mapear o UBO de câmera.

## 11. Plano técnico decisivo

### Fase A — terminar prova de inputs
1. Obter NPLUS_370_ANDROID_BUILD_INPUTS.zip e validar SOURCE-MANIFEST, profiles/DQXI 01006C300E9F0000, shaders e third_party.
2. Usar trace existente e extensão de tex_desc_for() para mapear descriptors; usar DM_VK_UBO_LOG para localizar matrizes/FOV.
3. Correlacionar color outputs p34/p35/p36 com entradas de draws posteriores e com a imagem passada a mtl_present.
4. Confirmar depth format/aspect/samples, forward/reverse Z, viewport range e clear.
5. Decidir InputOpaqueColor=InputColor inicialmente ou localizar um verdadeiro opaque color.
6. Decidir velocity real (encoding/documentação) ou recurso zero render-resolution + fallback depth.
7. Decidir jitter=0 inicialmente ou mecanismo seguro para injetar jitter na projeção do jogo.

### Fase B — primeiro build sem SGSR2
1. Compilar libdmhost.so de debug no runner Linux x86-64 com NDK r27c.
2. Verificar source/profile hashes do port atual e usar porter/host.py só se passar.
3. Emitir APK de teste separado/assinado localmente; nunca instalar automaticamente.

### Fase C — primeira implementação SGSR2 no N+
1. Novo módulo C gfx_vk_sgsr2.c/.h, fora de gfx_vk_present_filter.h.
2. Inicialização capability-gated; pipelines, descriptors, samplers, UBO rings, intermediates/history ping-pong.
3. Snapshot color/depth/velocity por frame e sincronização/fence.
4. Convert→Activate→Upscale na mtl_present() antes do sweep/enqueue.
5. Output ring e ownership job/last/GPU fence.
6. Passe final FP16→display output com cor explícita.
7. LSFG e present N+ continuam consumidores da imagem convertida.
8. Reset em window lost, resize, profile/scene/camera cut e input discontinuity.

### Fase D — UX e regressão
1. SGSR2 como opção experimental no menu atual, com capability mask e reason/status; filtros antigos inalterados.
2. Testar SGSR2 sozinho; depois SGSR2+LSFG; depois overlays, mods e tradução.
3. A/B qualidade, ghosting, frametime, GPU timestamps, energia/temperatura e memória no SM-S928B/Adreno 750.
4. Manter rollback simples para SGSR1/FSR1/default.

## 12. Estado de certeza

**Comprovado no código/fontes:**
- N+ mtl_present roda após JOB_SUBMIT e antes da fila de apresentação.
- Present queue tem 4 slots e conserva last para redraw.
- LSFG executa no present_game_image antes do present original.
- img_drop libera o wrapper vkimg_t imediatamente.
- N+ gera shaders do Android com glslc na raiz android/shaders e inclui C sources android/*.c.
- O menu atual guarda 0..4, settings v2.
- N+ SGSR1 é fragment/single image; SGSR2 3-pass é compute/multi-input/temporal.
- Qualcomm Convert faz fetch de velocity mesmo no fallback.
- SGSR2 output 3-pass é RGBA16F; o current N+ filter whitelist não inclui FP16 e LSFG espera BLIT_SRC no input.

**Inferido e recomendado:**
- mtl_present antes de vk_tex_sweep/present_enqueue é o hook mais adequado.
- Snapshot per-frame + pin curto é a menor superfície de risco para primeiro protótipo.
- Um passe de conversão FP16→formato N+ deve ser adicionado antes de LSFG/present.
- A implementação SGSR2 deve ser um módulo dedicado e não um fragment pipeline adicional.

**Pendente:**
- Semântica exata dos inputs DQXI; p34/p35/p36 não estão classificados.
- Velocity/motion vectors e encoding.
- Câmara, FOV, clipToPrevClip e jitter.
- Forward/reverse Z e depth aspect/samples do input final.
- Shader compile do SGSR2 com NDK r27c glslc.
- Formatos/features reais do driver Adreno 750.
- Output ring/retirement implementado e stress-tested.
- Full build bundle e source/profile hash do port instalado.

**Não executado:** implementação SGSR2, build, APK teste, instalação ou benchmark.

