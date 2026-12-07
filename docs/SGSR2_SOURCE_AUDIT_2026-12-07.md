# Auditoria direta dos fontes N+ 3.7.0 para SGSR2

Data: 07/12/2026  
Branch de integração: `dqxi/sgsr2-integration`  
Objetivo: confirmar no código real do N+ os pontos de integração, capacidades de diagnóstico e lacunas para SGSR2 3-pass no DQXI 1.0.4.

## 1. Proveniência do pacote

O pacote completo foi recuperado a partir da release pública N+ Recomp 3.7.0 usando GitHub Actions.

- ZIP oficial: SHA-256 `7d330c3b780a0c844e2fef2215913bd739e33214234d395a262cfd84b8c80136` (verificado no runner contra os bytes baixados).
- Pacote de fontes: `NPLUS_370_ANDROID_BUILD_INPUTS_VERIFIED.zip`.
- SHA-256 do pacote: `7088051f919cf12ecc3c74b6894fc65fd1ce9a967762655af54cc92b8b48cd97`.
- Entradas: 2.415, sendo 2.414 arquivos selecionados e `BUILD_INPUTS_MANIFEST.tsv`.
- Bytes descompactados selecionados: 358.454.986.
- ZIP CRC: aprovado.
- `SOURCE-MANIFEST.json`: 3.615 entradas de hash.

Os sete arquivos centrais abaixo foram conferidos byte a byte contra `SOURCE-MANIFEST.json`:

| Arquivo | SHA-256 |
|---|---|
| `nxnative/dm/android/build.py` | `63a873f579fa9afd7c4e562fd524850912679c24eb2f032df89a666c3de68615` |
| `nxnative/dm/android/gfx_vk.h` | `5e502e92b45774ede4f2ae603faecb6e528e7546f745db44e6db8d62af934fc3` |
| `nxnative/dm/android/gfx_vk_present.c` | `f8eb29254ba4af262e375cc2056edb42fa60179f56e911a703d2e4ce58e96848` |
| `nxnative/dm/android/gfx_vk_exec.c` | `dc412856b9ee7f0d76981213c2dcb41bd8d6560928480865172f4eb8470bc851` |
| `nxnative/dm/android/gfx_vk_tex.c` | `acef6d4250f78e697dbf0b8055775b8b6cce97d8057d6cd029816ba190a979b5` |
| `nxnative/dm/android/gfx_vk_framegen.c` | `da952dd7b930ed575b273e19e79de00262853bf87806c6428877adce4441e24e` |
| `nxnative/dm/gfx/nvn/hle_nvn.c` | `7e89dd7d3ec43fb8c0bff26db34d94bf2e477c2139a5c8093edeb885ff3eb45c` |

## 2. Fronteira de integração

**Comprovado no código:** `mtl_present()` em `gfx_vk_present.c:1445-1502` é a fronteira correta para receber a imagem de apresentação:
- resolve `vk_tex_rendered(t)` ou `vk_tex(t)` em 1458-1459;
- valida existência e layout em 1484-1486;
- faz screenshot opcional;
- chama `vk_pass_dump_poll()`, `vk_pass_frame()` e `vk_tex_sweep()` em 1489;
- entrega a imagem a `present_enqueue()` em 1502.

Logo, snapshots e associações semânticas de color/depth/velocity precisam ser capturados durante o replay dos passes/descriptors, antes do sweep. Não se deve tentar reconstruir as attachments consultando somente estado transitório depois do término do pass.

**Comprovado em `hle_nvn.c:1340-1353, 1431-1449`:** no modo async, a replay thread processa JOB_SUBMIT por `submit_now()` e JOB_PRESENT chama `mtl_present()` na mesma thread e FIFO. Em modo síncrono, `submit_now()` faz o replay e depois ocorre o present. Isso mantém a ordem de CPU necessária para registrar uma submission SGSR2 após a cena na mesma fila Vulkan.

## 3. Lifetime e consumidores

**Comprovado em `gfx_vk_present.c`:**
- `PQ_N=4` (linha 1310).
- A fila de present conserva o job até sua apresentação; a thread retém um `last` para redraw durante pause/menu (linhas 1350 em diante).
- `present_game_image()` chama `vk_fg_frame()` antes de `present_window()` (1263-1273). Portanto, substituir a imagem enfileirada antes da apresentação faz o LSFG consumir a imagem SGSR2 sem reescrever o módulo LSFG.
- `present_window()` espera sua fence de slot antes de reutilizar os recursos (1146-1158), mas não demonstra que a imagem SGSR2 não tenha outra referência de redraw/LSFG.

**Comprovado em `gfx_vk_tex.c:455-464`:** `img_drop()` libera imediatamente o wrapper `vkimg_t` e suas views/cache, enquanto destrói/desaloca recursos Vulkan via deferred free. Guardar um `vkimg_t*` sem pin/refcount ou snapshot não é seguro contra sweep/eviction.

**Decisão recomendada:** primeira implementação deve usar snapshot por frame com pin curto apenas até terminar a cópia, e outputs próprios com ownership explícito para fila, `last`/redraw e consumo LSFG/present. O tamanho do ring ainda exige prova por fence/retirement e não deve ser fixado em cinco por suposição.

## 4. Capacidade real de diagnóstico já existente — não criar probe ainda

A auditoria revelou que esta revisão do renderer já possui instrumentação de alta granularidade.

### 4.1 `DM_VK_TRACE_FRAME`

Em `gfx_vk_exec.c:480-488`, `DM_VK_TRACE_FRAME=WxH[:fmt[:fmt]]` ativa o trace de todos os passes da próxima submission que correspondem à resolução/formatos indicados. É melhor que manter `DM_VK_TRACE_PASS=n` ativo durante várias submissions: o modo por frame é consumido após uma submission e permite capturar, numa mesma listagem, a cadeia de passes da resolução escolhida.

### 4.2 Trace dos draws e recursos

`trace_draw()` em `gfx_vk_exec.c:2841-2858` registra para draws de um pass traçado:
- shader keys de vertex/pixel/geometry;
- contagem de targets, formatos, depth format, samples e dimensões;
- para cada attachment: serial NVN, ponteiro do wrapper `vkimg_t*`, dimensões, layers, levels, samples, VkFormat, vtype, NVN target/format/flags, tamanho e `pool+offset`;
- metadados de view: mip/layer range, target e format;
- metadados do depth target;
- depth range, viewport, scissor e vertex streams.

O logger de `tex_desc_for()` em `gfx_vk_exec.c:1876-1953` registra descritores amostrados/storage com shader, binding, handle/ID NVN, tamanho, serial, pool+offset, guest memory pointer, dimensões, formato e wrapper/view Vulkan. Isso permite ligar uma leitura a um recurso, em vez de confiar somente em slots de texture state obsoletos.

**Limite atual:** o trace imprime o ponteiro do wrapper `vkimg_t*`, mas não serializa `VkImage`, `VkDeviceMemory`, usage flags e view subresource range completo. Para prova completa dos handles e sincronização, uma extensão pequena e direcionada do logger ainda será necessária após os inputs serem identificados.

### 4.3 Lista de reads e watch

- `DM_VK_TRACE_PASS=-2` / `DM_VK_LIST_AT=<present>[#n]` em `gfx_vk_exec.c:162-204, 475-488` gera lista de passes e offsets lidos.
- `DM_VK_WATCH=<pool offset hex>[#n]` acompanha os próximos usos de uma imagem (attachment, sampled ou copy), com pass e present (134-136, 179-184).
- **Limite:** a listagem de passes imprime offsets sem identidade do pool. Não correlacionar offsets iguais como se fossem o mesmo recurso sem pool/ID.

### 4.4 UBOs e textures

- `DM_VK_UBO_LOG=<shader key hex>[#n]` registra present, pass, stage, register, guest address, tamanho, hash e dados brutos do UBO. O logger lê até 4096 bytes e imprime até 512 bytes como floats (linhas 137-157, 202-204). `DM_VK_UBO_LOG_FROM=<offset>` seleciona uma janela posterior de 16 bytes.
- `DM_VK_LOG_FS=<pixel shader key>` registra samplers das draws com esse pixel shader, com limite de 60 registros (linha 128 e tex_desc_for).
- `DM_VK_BIND_DUMP=<pixel shader key>:<binding>` salva o backing store da textura resolvida pelo descriptor para análise offline; limitado a oito pares key/binding (1911-1929). Isso é memória NVN deswizzled somente depois de uma etapa própria; não é uma imagem Vulkan pronta.

### 4.5 Dumps de imagem

`DM_VK_PASSDUMP=1` guarda o primeiro color target de até 48 passes. `DM_VK_PASSDUMP_SIZE=WxH` restringe por dimensão; `DM_VK_PASSDUMP_PASS=n[,n...]` restringe por índice; `DM_VK_PASSDUMP_TARGET=n` escolhe o MRT; `DM_VK_PASSDUMP_DEPTH=1` também coleta depth para os passes aceitos pelo filtro (492-539). O dump de cor suporta, entre outros, RGBA16F e B10G11R11. É um mecanismo já implementado para classificar visualmente os candidatos antes de escrever ferramenta nova.

## 5. Capacidades Vulkan do caminho de texturas

**Comprovado em `gfx_vk_tex.c:250-304`:**
- `img_new()` registra dimensão, layers, levels, samples, NVN/Vk format e aspect.
- a usage baseline inclui `SAMPLED_BIT | TRANSFER_SRC | TRANSFER_DST`;
- color/depth attachment e storage são acrescentados conforme feature bits consultados em `VkFormatProperties`;
- a criação efetiva usa `vkCreateImage`, memória é alocada e vinculada;
- se formato ou uso não é suportado, criação pode falhar e retorna NULL.

**Comprovado em `gfx_vk_tex.c:921-990`:** `tex_view_image()` cria a view e guarda range de mip/layers da view NVN. Para imagem depth+stencil, a view não-attachment usa depth aspect por padrão, salvo seleção explícita de stencil (988-990). Existe, portanto, caminho estrutural para sampled depth.

**Pendente:** isto não prova que o D24S8 específico do DQXI está single-sample, tem aspect/range correto e suporta sampled usage no driver/runtime alvo. O código inclui SAMPLED_BIT na usage, mas não faz uma verificação explícita isolada de `VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT` antes da criação. Precisamos do trace runtime e do resultado real de criação/view.

## 6. Evidência do DQXI já disponível

A captura `NPLUS_PASSLIST_CAPTURE_20261206_215102.log` e `DQXI_PASSLIST_ANALYSIS.md` registram uma submission (present 2700) contendo uma cadeia de passes em 1600×900.

### Pass 1 — candidato à cena principal

- 198 draws;
- seis color attachments `#2755, #2743, #2744, #2745, #2746, #2747`;
- depth `#566`;
- todos os seis color attachments começam com CLEAR; depth com LOAD;
- shader map associa os draws a materiais de vegetação, billboards, ambiente e personagens (por exemplo, `MI_Grass_D_753_Duo`, `MI_Env_Billboard_Legacy`, `M_Env_Pbr_Light_Chara`, `MI_P_Chara_Base_SSS_Bd`).

**Inferido com boa sustentação:** é o principal pass multi-render-target da cena (G-buffer ou equivalente). Ainda não está provado qual target contém o color de entrada ideal do SGSR2.

### Passes 34–37 — cadeia posterior

- p34: 10 draws, escreve em `#2755`, depth `#566`; shaders mapeiam para materiais sky e alguns efeitos.
- p35: 31 draws, escreve em outro target `#2823`, depth `#566`; começa com CLEAR; shader map aponta para smoke, partículas, líquidos e vidro/translucência.
- p36: 1 draw global, volta ao target `#2755`; a passlist não registra uma linha `it reads`.
- p37: 1 draw global, target `#2836`, sem depth; a passlist lista `it reads 0`.
- depois aparecem downsamples/bloom em 800×450, 1×1 e resoluções menores.

**Comprovado:** p34/p36 usam o mesmo serial NVN de color `#2755`; p35 usa outro serial `#2823`; os três compartilham depth `#566`.  
**Não comprovado:** que p35 lê p34, que p36 faz composite, ou que `#2836` seja a imagem final entregue a `mtl_present()`. Os offsets da passlist não incluem a identidade do pool.

A passlist mostra ponteiros `tex_t.mem` do guest, não `VkDeviceMemory` nem handles Vulkan.

## 7. Build do host e integração de shaders

**Comprovado em `build.py:86-119`:**
- usa NDK r27c padrão e o `glslc` do NDK;
- compila apenas `dm/android/shaders/*.*` na raiz, extensões `.vert`, `.frag`, `.comp`, com `--target-env=vulkan1.1 -O`;
- gera headers C contendo SPIR-V;
- portanto os três shaders SGSR2 devem entrar diretamente em `dm/android/shaders/` (não subdiretório, salvo extensão do glob);
- `build.py:121-129` inclui fontes `android/*.c` no build do host.

O build gera notice retido no binário para FSR1 e SGSR1 (102-108). A integração SGSR2 deve acrescentar sua licença BSD-3-Clause ao notice gerado. Nenhum shader SGSR2 foi compilado com NDK nesta auditoria.

## 8. Próxima captura recomendada (sem código novo)

A próxima ação deve usar os diagnósticos já existentes para uma única submission e os passes 1600×900. No `env.txt` do N+ (preservar todas as demais linhas), acrescentar:

```ini
DM_VK_TRACE_FRAME=1600x900
DM_VK_UBO_LOG=ef33ac2e2c41afdc#24
DM_VK_PASSDUMP=1
DM_VK_PASSDUMP_SIZE=1600x900
DM_VK_PASSDUMP_PASS=1,34,35,36,37
DM_VK_PASSDUMP_TARGET=0
DM_VK_PASSDUMP_DEPTH=1
```

Racional:
- `DM_VK_TRACE_FRAME` captura draws/descriptors de todos os passes 1600×900 da próxima submission, incluindo p1 e p34–p37, sem manter o trace por várias submissions.
- `DM_VK_UBO_LOG` escolhe um VS de personagem presente no pass1 (`ef33ac2e2c41afdc`) como candidato inicial para estudar UBOs. A associação com câmera ainda não está provada; comparar valores entre draws e depois com outros shaders.
- `DM_VK_PASSDUMP` salva targets c0 e depth dos passes selecionados, permitindo classificação visual e leitura do depth.

O pass1 tem até 198 draws, então o log pode crescer. Esta captura é de um submission e 5 índices de pass, não deve ser repetida em loop. Após a coleta, remover/limpar essas linhas para não gerar novos dumps. Guardar `log.txt` e os arquivos `pass_*.ppm`/depth gerados no `DM_ROOT`.

## 9. Estado de certeza

**Comprovado**
- bundle completo e hashes dos sete arquivos centrais conferem com a release 3.7.0;
- hook `mtl_present()`, ordenação FIFO de JOB_SUBMIT/JOB_PRESENT, PQ_N=4, redraw `last` e consumidor LSFG antes do present;
- `img_drop()` libera wrapper; trace e UBO logger já estão implementados;
- pass1 tem seis color attachments e depth; p34/p35/p36 têm relações de serial descritas acima;
- build Android compila shaders só do diretório raiz `android/shaders`.

**Inferido**
- pass1 é G-buffer/principal MRT da cena;
- snapshot por frame é uma primeira estratégia de ownership de menor risco;
- pass37/downsample posteriores formam parte da cadeia pós-processada.

**Pendente**
- color final entregue a `mtl_present()` e melhor entrada InputColor;
- identificar qual MRT/target representa opaque color, se distinto;
- depth sampled real, samples/aspect/layout e convenção forward/reverse-Z;
- velocity e encoding; câmera/UBOs/clipToPrevClip/jitter;
- VkImage/VkDeviceMemory/subresource range e uso real de cada attachment no runtime;
- suporte de formatos e compile SGSR2 com NDK r27c no runner;
- ring/retirement e política de cor FP16→LSFG/present.

**Não executado**
- nenhum passe SGSR2 foi implementado;
- nenhum shader SGSR2 foi compilado;
- nenhum APK foi gerado/instalado;
- nenhuma medição de performance no S24 Ultra.
