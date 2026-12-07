# SGSR2 no N+ Recomp 3.7.0 — auditoria de frame boundary, sincronização e lifetime

Data: 07/12/2026  
Escopo: modificar o próprio N+; preservar GUI, porter, Mods/RomFS/ExeFS, traduções, Lossless.dll e LSFG. Não criar frontend ou runtime paralelo.

## Resumo executivo

A inspeção de hle_nvn.c e gfx_vk_present.c revelou um hook preferencial que não tínhamos destacado antes: mtl_present() roda na replay thread, depois do JOB_SUBMIT da cena e antes de present_enqueue() encaminhar a imagem para a thread de apresentação. Em modo síncrono, mtl_present() também é chamado depois de submit_now() no thread do jogo.

O lugar recomendado para executar SGSR2 é, portanto, mtl_present(), antes de present_enqueue(), substituindo a imagem final que será enfileirada. Isso mantém a interface de apresentação existente: a thread de apresentação continuará chamando LSFG, os filtros/conversão atuais, overlay/menu e swapchain.

Mas existem dois bloqueios de lifetime:
1. img_drop() libera imediatamente o wrapper vkimg_t e agenda o destroy Vulkan. Um handle copiado para SGSR2 não ganha automaticamente vida extra para uma submission posterior.
2. A fila de apresentação retém até quatro jobs e guarda o último frame para redraw de menu. Retornar de present_window() só significa que o uso foi submetido, não que a GPU terminou de ler o output.

Decisão: não executar SGSR2 na present_thread. Coletar/pinar inputs associados ao frame durante o replay, executar SGSR2 em mtl_present(), submeter na mesma VkQueue com barreiras explícitas, e manter os outputs em ring até um fence posterior aos consumers LSFG/present/redraw.

Este é um relatório de auditoria estática, não uma patch SGSR2. Nenhuma compilação, instalação ou captura nova foi executada.

## 1. Fluxo real de replay NVN

Fonte: nxnative/dm/gfx/nvn/hle_nvn.c.

- JOB_SUBMIT e JOB_PRESENT são dois tipos da mesma fila (aprox. linha 1326).
- Em DM_NVN_ASYNC=1, nvnQueueSubmitCommands enfileira JOB_SUBMIT; nvnQueuePresentTexture enfileira JOB_PRESENT.
- replay_main() processa jobs em FIFO (aprox. 1340–1354).
- JOB_SUBMIT chama submit_now(), que executa mtl_sub_begin(), replay dos comandos e mtl_sub_commit().
- JOB_PRESENT chama mtl_present() diretamente na mesma replay thread, antes de remover o job e incrementar g_job_done.
- O jogo pode continuar gravando o frame seguinte em paralelo, mas a replay thread não reexecuta o próximo JOB_SUBMIT até mtl_present() retornar.
- Em modo síncrono, nvnQueuePresentTexture chama mtl_present() diretamente depois de submit_now().

Comprovado: mtl_present() é um limite de frame ordenado em relação ao replay. Todos os submits enfileirados antes do present já passaram pelo replay; o próximo submit ainda não foi reexecutado. Isso não significa que a GPU terminou o frame anterior. Significa que uma submission SGSR2 pode ser colocada na mesma queue depois da cena e antes do próximo frame, desde que as dependências e os lifetimes sejam explícitos.

## 2. Ponto de integração recomendado

Fonte: gfx_vk_present.c, mtl_present() (aprox. linhas 1445–1502).

Ordem atual:
1. Resolve a imagem final por vk_tex_rendered(t) ou vk_tex(t).
2. Valida se a imagem existe e está no layout GENERAL.
3. Faz screenshot opcional.
4. Executa vk_pass_dump_poll(), vk_pass_frame() e vk_tex_sweep().
5. Resolve crop fallback da camada VI.
6. Chama present_enqueue(im,...).

Ordem recomendada com SGSR2:
1. Resolver e validar a imagem final como hoje.
2. Recuperar o snapshot semântico de color/depth/velocity do mesmo present/frame, coletado durante os passes. Não inferir inputs apenas a partir da imagem final.
3. Antes do compute, aguardar espaço na fila de apresentação quando cheia; não manter g_pq_mu durante o dispatch.
4. Obter referências/pins dos inputs e reservar um slot de output.
5. Submeter Convert, Activate e Upscale na mesma V.q.
6. Liberar os pins de input só depois do fence que cobre a leitura SGSR2 ou a cópia de snapshot.
7. Substituir im pela imagem de saída SGSR2, com extent, formato e metadata corretos.
8. Executar sweep somente depois de preservar os inputs necessários.
9. Chamar present_enqueue() com o output SGSR2.

A thread present_thread não deve descobrir depth/velocity. Ela pode processar o frame depois de submits seguintes e só recebe a imagem final, crop, ticket e tempos.

### Fila cheia

PQ_N é 4. present_enqueue() espera enquanto g_pq_head-g_pq_tail >= PQ_N. Em async replay, mtl_present() é o producer serial da queue. Pode-se adicionar uma função de espera/reserva de capacidade que usa a mesma condição antes do dispatch SGSR2. Ela deve ser no-op para sync/headless. A reserva não deve manter o mutex da fila durante o trabalho Vulkan. A mesma chamada mtl_present() deve enfileirar o frame depois do dispatch.

Isso evita computar um frame caro enquanto a fila já está cheia e mtl_present() ficaria bloqueado no enqueue. A premissa de single producer deve ser revalidada para todos os caminhos do port.

## 3. Captura de scene inputs: não depender de globals transitórios

gfx_vk_exec.c monta P_ca/P_da/P_sa, P_ri e P_att por pass. Para color, a view autoritativa é P_ca[i].imageView; depth/stencil vem de P_da.imageView/P_sa.imageView. Não presumir que P_att[i].v está preenchido por todos os caminhos.

Os dados são substituídos ao construir o próximo pass. A coleta precisa ocorrer no ponto de pass/attachment, armazenando uma descrição imutável associada ao frame:
- present/frame e g_set_epoch;
- pass, submission, command buffer e draw ordinal;
- attachment color/depth/stencil, VkImage, VkImageView e subresource range;
- extent, format, samples, usage, layout, load/store;
- image descriptors sampled/storage lidos por cada draw;
- identidade da memória e offset de bind, além de UID por vida do objeto.

Não hard-code p34/p35/p36 no core. Os IDs de pass são locais à sequência da cena. Um seletor de perfil DQXI pode usar a assinatura dos recursos e as evidências atuais, mas o core deve trabalhar com recursos já classificados pelo seletor.

O trace existente já é útil: prepare_draw() liga g_tracing antes de stage_set(); stage_set() chama tex_desc_for() para image descriptors. Estender esse log com shader stage/key, binding, kind, array index, VkImage, VkImageView, range e identidade de memória é preferível a construir um tracer novo.

## 4. Lifetime de vkimg_t — bloqueio técnico real

gfx_vk_tex.c: img_drop() (aprox. 455–462):
- Remove a imagem das tabelas/aliases e baixa estatísticas.
- Libera views via vk_tex_view_drop_all().
- Solicita a liberação da VkImage/memória ou subalocação via vk_defer_free_image[_sub]().
- Executa free(im) no wrapper vkimg_t.

vk_tex_sweep() (aprox. linha 642) pode executar evicção por idade/budget e chamar img_drop(). Há também remoção por overlap, finalização de pool, BC companion e resolução escalada.

gfx_vk_core.c: df_add() adia a destruição Vulkan até o fence do submission que solicitou a liberação; se não há submission aberto, espera os submits existentes e destrói. slot_recycle() espera o fence do slot antes de executar destroy/free.

Isso protege o uso gravado no submission original. Não cria referência para uma nova submission SGSR2 que será gravada depois. Copiar apenas VkImage/VkImageView ou vkimg_t* e confiar no deferred-free é insuficiente.

### Estratégia A — pin/refcount por vida de imagem

- Adicionar refcount, drop_pending e UID monotônico em vkimg_t.
- vk_tex_pin() protege a operação com g_img_mu, confirma que o objeto continua vivo e incrementa a referência. Call sites que já seguram g_img_mu precisam de variante interna _locked.
- img_drop() remove dos mapas, marca drop_pending e preserva wrapper, views, imagem, memória/subslot e companions enquanto houver refs.
- vk_tex_unpin() decrementa; a última referência de um objeto drop_pending agenda destruição conforme o sistema atual de fences.
- Revisar bc_draw, res_scaled, LRZ, aliases, view cache e todos os call sites de img_drop()/vk_tex_drop_pool(). Não basta pin no objeto primário.

Risco: alteração no gerenciamento de memória global do renderer; exige auditoria de lock order e regressão ampla.

### Estratégia B — snapshot/cópia por frame

- Copiar color/depth/velocity para images próprias de SGSR2 logo após identificar os inputs, mantendo os recursos fonte retidos somente até o fence da cópia.
- SGSR2 passa a ler snapshots dedicados que não dependem do cache NVN/pool/aliases.
- Custa bandwidth, tempo e memória, mas reduz acoplamento à vida dos objetos internos do jogo.

Decisão proposta: protótipo inicial usa snapshot explícito por frame, com retenção curta dos inputs até o fim da cópia. Depois de comprovar correção e medir o custo, avaliar pin/refcount direto para otimização. Não modificar img_drop() na primeira patch sem necessidade demonstrada.

## 5. Queue order, barriers e submissions

gfx_vk_core.c:
- mtl_sub_begin() adquire g_sub_lock, escolhe slot de submission e espera slot_recycle().
- mtl_sub_commit() termina command buffers, incrementa g_fence e faz vkQueueSubmit(V.q) sob g_vk_queue_mu; suporta timeline semaphore e fallback de fence ring.
- vk_img_barrier_all() é uma barreira global ALL_COMMANDS → ALL_COMMANDS, usada no começo de present_window(), mas não substitui as dependências específicas entre passes.

A ordem de vkQueueSubmit na mesma queue ordena as submissions, mas SGSR2 ainda precisa expressar memory dependencies:
1. Scene attachment writes → compute sampled reads.
2. Convert storage writes → Activate sampled reads.
3. Activate storage writes → Upscale sampled reads.
4. Upscale storage output → LSFG/present sampled ou transfer reads.
5. History ping-pong e leitura/escrita entre frames.
6. Snapshot transfer writes → compute reads, se snapshot for usado.

Verificar layout, access masks e stage masks com os recursos reais; não presumir que depth sampled view pode usar qualquer layout/aspect.

## 6. Output SGSR2 — fila, LSFG, present e redraw

present_thread tem:
- fila com até quatro jobs;
- variável last que retém o último frame apresentado para redraw quando o jogo está em pause/menu;
- skip_late_output() que pode omitir um frame atrasado antes de apresentar;
- g_pq_tail só avança depois de present_game_image() retornar.

present_game_image():
1. chama vk_fg_frame() para gerar frames LSFG;
2. apresenta cada imagem gerada;
3. apresenta a imagem original.

present_window() usa PRESENT_SLOTS=8, cada slot com fence; espera o fence do slot antes de reutilizar seu command buffer. LSFG usa outra cadeia de buffers/fences. Ambos submetem reads na mesma queue Vulkan.

Portanto, o retorno de present_window() não prova conclusão GPU do uso do output SGSR2. A saída precisa ficar viva até todos os reads por LSFG/present acabarem. O último frame também precisa continuar vivo enquanto last permitir redraw.

### Retirement proposto

- Output ring com estado por slot: VkImage/view, extent/format, fence/marker, referências na fila e retenção como último frame.
- Depois que present_game_image() enfileirar todos os submits LSFG e o último present_window(), enfileirar um marker/fence posterior na mesma V.q. O marker sinaliza conclusão dos reads anteriores.
- Não liberar output baseado apenas no retorno CPU de present_window().
- Redraw do last precisa estender o lifetime ou emitir novo marker.
- Window lost/resize/swapchain recreation deve aguardar consumers e limpar o ring/history.
- Mesmo se skip_late_output() descartar a exibição, o trabalho SGSR2 já feito deve ser aposentado pelo fence e o history permanece coerente com o frame processado.

Com reserva de espaço antes do dispatch, existem no máximo quatro outputs em queue e um last separado: orçamento inicial de cinco outputs. Sem reserva antes do compute, o produtor pode reter um sexto output esperando enqueue. O tamanho final do ring precisa ser validado sob stress; cinco é ponto inicial, não prova matemática para todos os caminhos sync/headless/redraw.

### Memória estimada

Para render 1600×900, display 2560×1440 e formatos da amostra Qualcomm:
- MDA RGBA16F + YCoCg R32UI + MotionDepthClip RGBA16F + Luma/LumaHistory R32UI: ~40,32 MB em render resolution.
- PrevHistory + HistoryOutput + SceneColorOutput: ~88,47 MB em display resolution.
- Estado de amostra sem ring: ~128,79 MB.
- Para dois buffers temporais display FP16 e cinco outputs display FP16: 40,32 + 58,98 + 147,46 ≈ 246,76 MB decimal, antes de inputs/snapshots, UBOs, descriptors, alignment e recursos do jogo.

Estimativa aritmética, não medição no S24 Ultra. Não alocar isso quando SGSR2 estiver desligado. Medir memória real do allocator e oferecer fallback quando a capacidade for insuficiente.

## 7. Cor, formats e integração com LSFG

Sample Qualcomm usa SceneColorOutput/HistoryOutput RGBA e demonstra R16G16B16A16_SFLOAT. N+ atual escolhe swapchain SRGB apenas quando im->fmt é um formato SRGB. FP16 não é SRGB; o caminho tende a criar swapchain UNORM. Escrever linear FP16 diretamente em UNORM sem transferência linear→sRGB explícita pode mudar gama/brilho.

LSFG atual blita/copia input para cadeia RGBA8_UNORM e exige BLIT_SRC no input. Portanto:
- validar SAMPLED, STORAGE, BLIT_SRC e features do formato FP16 no Adreno750;
- manter histórico/intermediates FP16 se necessário para qualidade;
- definir passe explícito de conversão final (linear→sRGB/UNORM conforme swapchain);
- garantir que o output SGSR2 seja consumível pelo LSFG e pelo filtro/present N+;
- evitar aplicar outro upscale espacial em cima do output já upscaled.

## 8. Reset de história e ciclo de vida

vk_window_lost() segura g_present_mu, chama vk_fg_reset() e swap_destroy(). swap_destroy() faz vkDeviceWaitIdle() sob g_vk_queue_mu, descarta filtro/overlay e swapchain. Resize/format change também pode recriar swapchain.

SGSR2 precisa limpar/resetar history em:
- window lost, resize e surface recreate;
- mudança de render/display size ou formato;
- camera cut/scene load/profile change;
- first frame e resume;
- frame input invalid/missing ou gap que invalide history.

History index deve ser próprio do SGSR2, não diretamente igual ao swapchain buffer index sem provar a relação.

## 9. Preservação do produto N+

Não alterar:
- GUI Android/Windows nem fluxo do porter;
- gerenciamento RomFS/ExeFS, overlays, traduções, mods_android.c, RomfsMods ou DM_ROMFS_OVERLAY;
- importação Lossless.dll nem controles LSFG.

A nova opção fica no menu existente Screen scaling filter. Códigos 0–4 e graphics.settings versão 2 precisam permanecer estáveis; SGSR2 pode usar novo código, ampliar arrays/labels/mask/parser e fornecer status/fallback. Os filtros Bilinear, Nearest, Bicubic, FSR1 e SGSR1 permanecem disponíveis. SGSR2 começa desligado e só fica selecionável se device, formats, inputs e memória forem suportados.

Ordem final desejada:
render NVN → snapshot color/depth/velocity → SGSR2 Convert/Activate/Upscale → LSFG → conversão/present filter → overlay/menu → swapchain.

## 10. Próximos passos sem auditoria circular

1. Receber o bundle completo de build inputs e confirmar games/profile DQXI, third_party, shaders e SOURCE-MANIFEST.
2. Adaptar a instrumentação N+ 3.7.0 para descobrir inputs de cena por frame, sem hard-code dos IDs de pass no core.
3. Provar depth convention, color/opaque semantic, velocity ou fallback, jitter e matrizes.
4. Implementar snapshot per-frame mínimo, com pin curto e fence.
5. Criar módulo SGSR2 separado no host; não embutir os três compute passes no present filter.
6. Compilar libdmhost.so de teste em runner Linux x86-64 com NDK esperado; artifact separado, sem instalação automática.
7. Conectar o output SGSR2 ao LSFG e pipeline de apresentação.
8. Adicionar SGSR2 à UI existente mantendo configuração e fallback.
9. Testar SGSR2 sozinho, depois SGSR2+LSFG, mods/traduções e estabilidade no SM-S928B.

## Matriz de certeza

- **Comprovado no código:** FIFO JOB_SUBMIT/JOB_PRESENT; mtl_present na replay thread após submit e antes de present_enqueue; present_thread separada; PQ_N=4; last retido para redraw; LSFG roda antes de present_window do frame original; img_drop libera wrapper vkimg_t; deferred free cobre fence do submission que pediu drop; mtl_sub_commit submete na mesma V.q sob g_vk_queue_mu.
- **Inferido/recomendado:** mtl_present é o melhor hook; snapshot/pin por frame é necessário; ring de cinco outputs com queue pre-reservation é ponto inicial.
- **Pendente:** inputs semânticos DQXI, depth convention, velocity, camera matrices/jitter, format features/transfer, pin/snapshot, build e performance.
- **Bloqueado:** build reproduzível até analisar NPLUS_370_ANDROID_BUILD_INPUTS.zip e reconciliar o host atual com source/profile.
- **Não executado:** implementação SGSR2, patch, build, APK de teste, instalação ou captura runtime.
