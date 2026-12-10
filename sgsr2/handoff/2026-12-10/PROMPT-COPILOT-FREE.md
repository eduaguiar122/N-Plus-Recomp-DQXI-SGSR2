# GitHub Copilot (plano Free): 5 pedidos curtos, um por mensagem

**Para o dono do projeto:**
- Use o Copilot Chat em github.com/copilot, logado na sua conta.
- O plano Free tem poucas mensagens de chat por mês. Por isso são **5 mensagens independentes**: mande **uma por vez**, na ordem de
  importância, e copie a resposta antes de mandar a próxima.
- Cada mensagem já traz os links com as linhas exatas do código. O Copilot só lê o que está linkado. Os links apontam para uma versão
  fixa (commit `28310ff`), então as linhas não mudam.
- Se a resposta vier cortada, mande só `continue` (gasta uma mensagem). Se ele disser que não conseguiu abrir um link, mande a
  mensagem de novo numa conversa nova.
- No fim, me mande as respostas que eu confiro antes de aplicar qualquer coisa.

---

## Mensagem 1: deixar o SGSR 2 mais leve (a mais importante)

```text
Contexto: upscaler temporal Snapdragon GSR 2 (BSD-3) num port Android de jogo Unreal 4.18, rodando pelo motor N+ (MIT) em Vulkan
num Galaxy S24 Ultra (Adreno 750). Cena 960x540 a 1600x900, saída 1920x1080, meta de 60 FPS (16,7 ms por quadro). O celular esquenta
e o sistema corta o relógio da GPU. Custo medido no aparelho (mediana): convert 0,24 ms, activate 0,37 ms, upscale 2,95 ms,
RCAS 0,79 ms. Upscale + RCAS (~3,75 ms, no tamanho da saída) são o problema.

Leia só estes trechos (são partes de um arquivo .patch; as linhas com + são o código):
- shader upscale: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/28310ff93c7c558743549a082772f21382fb0744/sgsr2/patches/nplus-3.7.6-sgsr2.patch#L2661-L3067
- shader RCAS (nitidez): https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/28310ff93c7c558743549a082772f21382fb0744/sgsr2/patches/nplus-3.7.6-sgsr2.patch#L2580-L2660
- formatos das imagens e criação dos recursos: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/28310ff93c7c558743549a082772f21382fb0744/sgsr2/patches/nplus-3.7.6-sgsr2.patch#L1135-L1305
- dispatch dos passes: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/28310ff93c7c558743549a082772f21382fb0744/sgsr2/patches/nplus-3.7.6-sgsr2.patch#L1438-L1632

Responda em português, em itens numerados, no máximo 8 itens, do maior ganho para o menor. Para cada item: o que mudar, um
trecho curto de GLSL ou C, ganho esperado (estimado, diga como estimou), risco de piorar a imagem e se você tem certeza ou é
suspeita. Considere: meia precisão (float16_t / mediump) onde for seguro, tamanho do workgroup para Adreno, menos leituras de
textura (textureGather), formatos menores, juntar o RCAS dentro do upscale, a variante oficial de 2 passes (fragment shader) da
Qualcomm, e gerar a saída num tamanho menor. Não invente números medidos; não sugira código da Unreal Engine.
```

## Mensagem 2: vetores de movimento (a conta da câmera está certa?)

```text
Contexto: o mesmo projeto (SGSR 2 em Vulkan, port Android de jogo Unreal 4.18, Adreno 750). O jogo não gera vetores de movimento.
Nós os calculamos só pela câmera: cada pixel é reprojetado pela profundidade (reverse-Z, far infinito, near 3) com
clip_to_prev = inversa(WorldToClip atual) x WorldToClip anterior, em vetores-linha como a FMatrix da Unreal. Objetos e personagens
que se mexem sozinhos ficam sem vetor.

Leia só estes trechos (arquivo .patch; as linhas com + são o código):
- shader convert (gera o vetor): https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/28310ff93c7c558743549a082772f21382fb0744/sgsr2/patches/nplus-3.7.6-sgsr2.patch#L2431-L2579
- clip_to_prev em C: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/28310ff93c7c558743549a082772f21382fb0744/sgsr2/patches/nplus-3.7.6-sgsr2.patch#L1633-L1663
- onde as matrizes da câmera são lidas, pareadas com o quadro anterior e validadas: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/28310ff93c7c558743549a082772f21382fb0744/sgsr2/patches/nplus-3.7.6-sgsr2.patch#L580-L752
- estrutura dos parâmetros: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/28310ff93c7c558743549a082772f21382fb0744/sgsr2/patches/nplus-3.7.6-sgsr2.patch#L991-L1080

Verifique, em itens numerados com o link da linha:
1) ordem da multiplicação e inversão com vetores-linha;
2) reverse-Z, céu (profundidade 0) e precisão em mundos grandes;
3) se a matriz "anterior" é mesmo do quadro anterior do jogo (o jogo desenha o upscale duas vezes por quadro, a segunda em 800x450);
4) escala do vetor quando a cena é menor que a textura (resolução dinâmica);
5) se existe dilatação de profundidade (profundidade mais próxima num 3x3) e se faz falta;
6) o que seria o caminho mais barato e seguro para dar vetores a personagens sem a Unreal fornecê-los
   (cache de gl_Position por transform feedback, estimativa de movimento pela imagem na GPU, ou máscaras), com prós e contras.
Diga em cada item se é certeza ou suspeita. Português, sem código da Unreal Engine.
```

## Mensagem 3: serrilhado, histórico e jitter

```text
Contexto: o mesmo projeto (SGSR 2, Vulkan, Adreno 750, jogo Unreal 4.18 sem TAA nem jitter próprio). Com o SGSR 2 a imagem melhorou,
mas ainda há serrilhado. O jitter de subpixel existe no nosso código (desloca o viewport dos draws da cena; padrão 4x4 ou Halton
8/16/32) mas está desligado por padrão. No laboratório, com jitter, as bordas ficaram ~1/4 melhores com a câmera parada e um personagem
em movimento ~1/10 pior.

Leia só estes trechos (arquivo .patch; linhas com + são o código):
- shader activate (decide quanto do histórico usar): https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/28310ff93c7c558743549a082772f21382fb0744/sgsr2/patches/nplus-3.7.6-sgsr2.patch#L2194-L2430
- shader upscale (acumulação e rejeição do histórico): https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/28310ff93c7c558743549a082772f21382fb0744/sgsr2/patches/nplus-3.7.6-sgsr2.patch#L2661-L3067
- jitter no host: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/28310ff93c7c558743549a082772f21382fb0744/sgsr2/patches/nplus-3.7.6-sgsr2.patch#L430-L451 e https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/28310ff93c7c558743549a082772f21382fb0744/sgsr2/patches/nplus-3.7.6-sgsr2.patch#L509-L551

Responda em itens numerados (no máximo 8), com link de linha: por que ainda há serrilhado; se o jitter está correto (escala, fase,
remoção do jitter no vetor, interação com o FXAA do jogo que roda antes); qual padrão usar para upscale de 1,2x, 1,5x e 2x; e como
reduzir rastros em personagens sem perder nitidez. Trechos curtos de GLSL/C quando ajudar. Diga se é certeza ou suspeita.
```

## Mensagem 4: sincronização Vulkan e recursos

```text
Contexto: o mesmo projeto (SGSR 2 em compute Vulkan, 3 passes + RCAS, dentro do replay de um emulador/recompilador no Android, Adreno
750). Quero achar erros de sincronização ou de vida útil de recursos que possam causar artefatos, travamentos ou custo extra.

Leia só estes trechos (arquivo .patch; linhas com + são o código):
- recursos, transições de layout e limpezas: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/28310ff93c7c558743549a082772f21382fb0744/sgsr2/patches/nplus-3.7.6-sgsr2.patch#L1135-L1305
- invalidação, timestamps e processamento do quadro: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/28310ff93c7c558743549a082772f21382fb0744/sgsr2/patches/nplus-3.7.6-sgsr2.patch#L1330-L1632
- pipelines e dispatch: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/28310ff93c7c558743549a082772f21382fb0744/sgsr2/patches/nplus-3.7.6-sgsr2.patch#L753-L990
- integração com o replay do jogo: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/28310ff93c7c558743549a082772f21382fb0744/sgsr2/patches/nplus-3.7.6-sgsr2.patch#L580-L752

Liste no máximo 10 achados, do mais grave ao menos grave, cada um com link da linha, o problema (barreira, máscara de acesso,
estágio, layout, recurso liberado cedo, recriação ao trocar de tamanho, estado pela metade em erro, corrida entre threads), a correção
em trecho curto e se é certeza ou suspeita. Aponte também barreiras ou limpezas que custam tempo sem necessidade.
```

## Mensagem 5: FPS, calor e a melhor configuração

```text
Contexto: port Android de DRAGON QUEST XI S (Unreal 4.18) no Galaxy S24 Ultra, motor N+ com SGSR 2. Todos os testes foram SEM cooler.
Resultados e tabela de FPS frio/quente: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/handoff/2026-12-10/RESULTADOS.md
Detalhe das medições (seções 12.4 a 12.6): https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/reports/2026-12-09/DEBUGGABLE_APK_AND_DEVICE_TEST_AUDIT.md
Como os orçamentos da resolução dinâmica são escritos com proteção: https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/28310ff93c7c558743549a082772f21382fb0744/sgsr2/patches/nplus-3.7.6-sgsr2.patch#L3151-L3291

Resumo: frio, sem SGSR 2, 60 FPS (GPU 15 ms). Depois de ~2 min o sistema corta o relógio da GPU (mesmo quadro passa a 23 ms) e cai
para 40 FPS na tela de 120 Hz. Com "resolução dinâmica ajustada ao FPS" fica em 54-60; com SGSR 2 ligado a cena desce ao mínimo
(960x540) e fica em 54.

Responda em português, em itens numerados:
1) a leitura dos dados está correta? Algo que eu não vi?
2) vale mais travar em 40 FPS estáveis (cadência exata a 120 Hz) com mais qualidade, ou 54-60 instáveis?
3) como reduzir o aquecimento sem perder FPS (o motor força a GPU no relógio máximo o tempo todo);
4) "resolução interna menor + ampliação melhor": trocar o SGSR 2 por FSR 2/3.1 ou Arm ASR ajudaria aqui, ou o ganho viria de dar
   ao SGSR 2 jitter e vetores de movimento melhores? Compare custo e qualidade num celular;
5) uma configuração recomendada para 60 FPS sem cooler e outra com cooler, e o teste que confirma cada uma.
Não invente medições; diga quando for estimativa.
```
