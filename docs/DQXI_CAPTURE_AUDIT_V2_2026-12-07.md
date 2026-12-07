# DQXI SGSR2 — auditoria da captura Termux v2

Data da captura: 2026-12-07 12:00:39 (Android log; horário local do dispositivo)  
Branch do projeto: `dqxi/sgsr2-integration`

## Integridade e origem

Arquivo recebido: `DQXI_SGSR2_CAPTURE_V2_20261207_120039.zip`

- Tamanho: 37.574.941 bytes
- SHA-256: `5e31af0bafa49cc016b1f5cc94640bdb77f9a32bf50a44d17baf8c6ee057219a`
- Entradas ZIP: 15
- CRC: aprovado
- Conteúdo: `log.txt`, `log.prev.txt`, cinco imagens PPM e cinco dumps RGB float32, `env.txt.used`, `env.txt.original`, `metadata.txt`.

O arquivo `env.txt.original` preserva `DM_LANG`, `DM_FPS_TARGET`, `DM_VK_X_FENCES`, `TU_DEBUG` e `DM_ROMFS_OVERLAY`. A metadata confirma que o script restaurou o original após a coleta.

## Runtime

O log confirma:
- GPU: Turnip Adreno 750.
- Vulkan: 1.4.368.
- Driver: Mesa 27.0.0-devel, commit `0bcc50d880`.
- Driver carregado: `libvulkan_freedreno.so` via adrenotools.
- Sem timeline semaphores; submissions sinalizadas por fences.

A resolução inicial do swapchain observada no startup foi 1920×1080, diferente da resolução de render da cena de DQXI (1600×900).

## Pass dumps obtidos

Todos os dumps são do present 3600, resolução 1600×900, target color 0.

| Arquivo | Pass do replay | Vk/NVN format number | Observação |
|---|---:|---:|---|
| `pass_00` | 1 | 122 | Cena principal candidata; imagem visivelmente mais escura que pass 34 |
| `pass_01` | 34 | 122 | Cena clara |
| `pass_02` | 35 | 97 | Imagem quase preta, com poucos valores RGB não nulos |
| `pass_03` | 36 | 122 | Dados RGB float32 exatamente idênticos a pass 34 |
| `pass_04` | 37 | 122 | Muito próximo de pass 34, mas não idêntico |

Comparação dos dumps float32:
- Pass 34 vs pass 36: MAE 0, diferença máxima 0; identidade bit a bit em todos os componentes.
- Pass 34 vs pass 37: MAE aproximado 0,0001723; cerca de 92,54% dos componentes diferem menos de 1e-5.
- Média RGB de pass 35: aproximadamente 0,0000281; o alvo é quase preto no dump.
- Média RGB de pass 1: aproximadamente 0,06355.
- Média RGB de pass 34: aproximadamente 0,13824.

Esses números descrevem apenas os conteúdos dos targets despejados. Eles não determinam semanticamente se um target é albedo, opaque color, composição, máscara ou saída final. Pass 34/36 idênticos sugerem que o segundo passe não alterou o conteúdo do target selecionado, mas não provam que o passe inteiro foi um no-op: pode ter escrito outro target, afetado uma região não representada ou usado outra rota.

## UBO e shader candidato

O shader key `ef33ac2e2c41afdc` aparece no manifesto `shader_map.tsv` de DQXI como:

`vs_game.bin`, stage vertex, material `MI_P_Chara_Base_SSS_Bd`.

O logger capturou 40 leituras de UBO, distribuídas em:
- c0: 2.896 bytes, 13 registros;
- c1: 304 bytes, 13 registros;
- c2: 32 bytes, 14 registros.

c0 apresenta blocos de floats com aparência de matrizes/transformações. Seu hash muda entre presents, mas se mantém para múltiplos draws no mesmo present. c1 também contém blocos matrix-like e varia por draw. Isso é um candidato relevante para a investigação, não prova de que c0 contenha a view-projection da câmera. A semântica, ordem de matrizes e offsets permanecem não identificados.

O log registra em draws do pass 1 um depth target com serial NVN 573 e depth test habilitado, compare function numérica 3. Esse registro isolado não revela dimensão, formato Vulkan real, sample count, aspect, layout ou a semântica de compare function.

## Falha parcial: o trace de draws não foi produzido

A configuração usada foi `DM_VK_TRACE_FRAME=1600x900`. O log de saída não contém:
- `=== traced pass`;
- `draw:`;
- `colour target`;
- `depth target:` do trace_draw.

O UBO logger produziu dados e o pass dump também funcionou, portanto a coleta não falhou por completo. A ausência de linhas de trace significa que esta execução não gerou a inspeção de attachments/descriptors que precisávamos.

No código N+ 3.7.0, `DM_VK_TRACE_FRAME` é limitado à próxima submission. O startup apresenta swapchain 1920×1080; a cena DQXI é 1600×900. A explicação mais provável é que a submission inicial consumiu a janela de trace sem corresponder à resolução DQXI.

## Próxima captura corretiva recomendada

Substituir `DM_VK_TRACE_FRAME` por:

```ini
DM_VK_TRACE_SIZE=1600x900#0
DM_VK_UBO_LOG=ef33ac2e2c41afdc#12
DM_VK_UBO_LOG_FROM=512
```

No código, `TRACE_SIZE` aguarda o primeiro passe que corresponda à dimensão fornecida; `#0` significa primeira ocorrência. O logger de UBO lê a janela de até 512 bytes a partir do offset informado, alinhado a 16 bytes. O offset 512 complementa a primeira janela já coletada.

Não repetir `PASSDUMP` nem cópia de depth nesta coleta: as imagens de cor já existem e ainda não foi provado que o depth é single-sample/layout adequado para cópia. A prioridade é obter `trace_draw` do primeiro passe 1600×900, com:
- shader keys por draw;
- número e formatos dos color targets;
- depth format e samples;
- serial, dimensões, Vk image wrapper e pool+offset dos attachments;
- views e subresources;
- descriptors sampled/storage resolvidos no draw.

Depois de receber esse trace, mapear color/depth e possíveis velocity descriptors, correlacionar serials e escolher um UBO de câmera candidato. Não implementar ainda os passes SGSR2.

## Estado de certeza

**Comprovado:** arquivo e CRC íntegros; Turnip Adreno 750/Vulkan 1.4; cinco dumps de pass obtidos; pass 34 e 36 idênticos no target 0; UBO candidate log presente; env original preservado/restaurado; trace_draw ausente.

**Inferido:** pass 1 é o melhor candidato para a cena raster principal; c0 contém dados de transformação compartilhados entre draws e pode conter dados da câmera; pass 35 está fornecendo um target muito escuro/sparse neste dump.

**Pendente:** identificação semântica dos MRTs; depth real e sua convenção; velocity; view-projection; câmera anterior; correspondência do target final com `mtl_present()`; trace de descriptors e views.

**Não executado:** SGSR2 compute, compilação de shaders, APK, benchmark ou cópia de depth.
