# Censo dos vetores de movimento no S24 Ultra: resultado (10/12)

Teste feito pelo dono com o roteiro [TESTE-VETORES.md](../../handoff/2026-12-10/TESTE-VETORES.md), motor `nplus-3.7.6-2026-12-10.5`.

Os dados brutos ficam no laboratório privado, porque têm strings do executável da Unreal:
`eduaguiar122/DQXI-Android-Lab`, branch `work/dqxi-vetores-2026-12-10`, pasta `reports/device-2026-12-10-vetores/`. O `.zip` tem
SHA-256 `8e715b5f…` e o `.txt` `1fddeedb…`.

## Veredito

**O DQXI S não grava vetores de movimento** na configuração em que roda (`COMPROVADO_DEVICE`):
- 189 passes em 3 quadros seguidos (presents 9510..9512), com o formato de **todos** os alvos de cada passe;
- nenhum alvo de 2 canais de 16 bits (R16G16, o formato da velocidade da Unreal 4.18) em nenhuma posição;
- o motor também confirmou pelo dump: "no pass had a two-channel 16-bit colour target".

Isso fecha a pendência antiga dos slots 2–5 do G-buffer, que os censos anteriores não viam.

## O quadro (fatos da captura)

| Item | Valor | Classe |
|---|---|---|
| Tamanho da cena | 1600x900, com resolução dinâmica (1280x720..1600x900; 13 trocas em 601 quadros); SGSR 2 ligado no menu | COMPROVADO_DEVICE |
| Profundidade | D24S8 (`VK_FORMAT_D24_UNORM_S8_UINT`), reverse-Z | COMPROVADO_DEVICE |
| Pré-passe de profundidade | sem cor; 385 + 11 + 126 draws em passes separados | COMPROVADO_DEVICE |
| Base pass (G-buffer) | 6 alvos: B10G11R11F (cor da cena), A2B10G10R10 (GBufferA, normais) e 4× BGRA8 (GBufferB..E); 388 draws | COMPROVADO_DEVICE (formatos); papéis INFERIDO |
| Translúcidos | provável passe RGBA16F com 39 draws (s2 p37) | INFERIDO |
| Adaptação de exposição | alvo 1x1 R32G32_SFLOAT (s2 p41) | INFERIDO |
| Bloom / cadeia de mips | B10G11R11F de 800x450 a 100x57 (s2 p40–p53) | INFERIDO |
| Pós-processo final | 3 passes BGRA8 de 1 draw a 1600x900 (s2 p54–p56; tonemap e FXAA); depois a saída 1920x1080 | COMPROVADO_DEVICE (formatos); papéis INFERIDO |

## Variáveis de console relevantes (751 lidas, só leitura)

As variáveis existem no executável e têm o valor abaixo. O nome de cada uma é deduzido do texto de ajuda e do conhecimento público
da UE4 (INFERIDO). O endereço vale só para o build `1719aabf…` (COMPROVADO_DEVICE).

| Variável (nome deduzido) | Endereço | Valor | Leitura |
|---|---|---|---|
| `r.MotionBlurQuality` | main+0x7879280 | 1 | motion blur "low", não desligado |
| `r.DefaultFeature.MotionBlur` | main+0x84ecbd0 | 1 | o padrão do projeto liga o motion blur |
| `r.MotionBlur.Amount` (sobrescrita) | main+0x84ecc48 | -1 | sem sobrescrita: vale o pós-processo do jogo |
| `r.MotionBlur.Max` (sobrescrita) | main+0x84ecc60 | -1 | idem |
| `r.DefaultFeature.AntiAliasing` | main+0x84ecc00 | 1 | FXAA |
| `r.PostProcessAAQuality` | main+0x7879298 | 2 | |
| jitter "só com TemporalAA" | main+0x84ecc18 | 2 | sem TAA, a câmera não tem jitter |
| `r.TemporalAASamples` | main+0x849cb60 | 8 | o código do TAA está no executável |
| `r.SSR.Quality` / `r.SSR.Temporal` | main+0x8493480 / +0x8493498 | 0 / 0 | sem SSR |
| `r.GenerateMeshDistanceFields` | main+0x84d73e8 | 0 | sem AO de campo de distância |
| `r.ParallelVelocity`, `r.RHICmdVelocityPassDeferredContexts` | main+0x84a6a08 / +0x84a6a20 | 1 / 1 | o passe de velocidade está compilado |

Leitura (INFERIDO, a confirmar no código da 4.18):
- o motion blur está ligado nas variáveis, mas o passe de velocidade não roda;
- o mais provável é a intensidade do motion blur no pós-processo do jogo ser 0, ou o show flag estar desligado;
- então ligar a velocidade da própria engine em tempo de execução é plausível, por exemplo por uma sobrescrita da intensidade, ou
  ligando o TAA, que também traz jitter;
- falta provar duas coisas: que os shaders estão cozidos no build e quanto isso custa.

## O que falta para o SGSR 2 completo

1. Os vetores de movimento dos objetos. Hoje o SGSR 2 só reprojeta pela câmera.
2. O jitter casado com esses vetores.
3. Uma máscara reativa/transparência confiável.
4. A decisão de onde o SGSR 2 entra: antes do tonemap, como o TAA da UE, ou depois, como hoje.

A auditoria que cruza tudo isso com as versões posteriores da UE está pedida em
[PROMPT-CODEX-VETORES-SGSR2.md](../../handoff/2026-12-10/PROMPT-CODEX-VETORES-SGSR2.md).
