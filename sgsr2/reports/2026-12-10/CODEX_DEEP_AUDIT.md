# Auditoria de reconstrução temporal do DQXI S no Android

## Ambiente e reprodução

Base pública `28310ff93c7c558743549a082772f21382fb0744`. Laboratório privado `024be552bb97b11c40e1bead48dcda36dae48aea`, consultado pelo conector GitHub. Nenhuma imagem, binário ou telemetria do jogo foi usada como entrada dos testes de imagem.

- COMPROVADO_TESTE — Debian 13 x86-64, Python 3, GCC. Na base, `PYTHONDONTWRITEBYTECODE=1 python3 -B -I -m unittest discover -s sgsr2/tests -p 'test_*.py' -v` concluiu 66 testes. Inicialmente sem leitores Android independentes no PATH, o que desativa verificações internas mesmo com “OK”.
- COMPROVADO_TESTE — Quatro módulos (convert, activate, upscale e RCAS) compilados com `glslangValidator -V --target-env vulkan1.1` e validados com `spirv-val --target-env vulkan1.1`. Mesa 25.0.7, lavapipe LLVM 19.1.7, Vulkan 1.4.305. Ferramentas Debian extraídas em diretório do usuário. Tempos de lavapipe não representam a GPU do telefone.

## Fase 2 — Reprojeção no caminho de produção

COMPROVADO_TESTE — O adaptador roda os testes originais e acrescenta cinco leituras da imagem RGBA16F do convert. A referência projeta o raio analiticamente em precisão dupla, independente da inversão usada pelo motor. Projeção perspectiva de near 3 e far infinito, bloco de primeiro plano 4×4, textura 150×90 e dois retângulos ativos. A distância é euclidiana, em pixels equivalentes a 1920×1080. A média inclui o primeiro plano dilatado, inclusive no caso “céu”. [Teste](../../tests/lavapipe/camera_cases.inc#L2)

| Caso | Retângulo | Erro médio (px) | Erro máximo (px) |
|---|---:|---:|---:|
| Translação lateral de 2 unidades | 100×60 | 0,031627 | 0,093750 |
| Rotação de 0,17 radianos | 84×50 | 0,078532 | 0,234879 |
| Focal multiplicada por 1,2 | 100×60 | 0,042129 | 0,129077 |
| Fundo no infinito e bloco próximo, translação | 84×50 | 0,000804 | 0,093750 |
| Fundo com z = 10⁻⁷ e bloco próximo | 100×60 | 0,000569 | 0,093750 |

COMPROVADO_CODIGO — A View guarda WorldToClip para movimento e ViewToClip para focal e near. Para vetores-linha, um ponto no clip atual volta ao mundo pela inversa e entra no clip anterior pela matriz anterior. A inversão usa pivô e double sobre entradas float. PreViewTranslation só se cancelaria ao usar matrizes “Translated” se ambas compartilhassem a mesma origem ou se a diferença fosse aplicada explicitamente. O hook lê WorldToClip absoluta. Em coordenadas de 10⁷ unidades a ULP de float32 é uma unidade, irrecuperável pela inversão em double. A escala real das coordenadas do jogo permanece PENDENTE. [Leitura da View](../../patches/nplus-3.7.6-sgsr2.patch#L682) · [Inversão](../../patches/nplus-3.7.6-sgsr2.patch#L1633)

COMPROVADO_CODIGO — Convert escolhe a maior profundidade reverse-Z no 3×3, usa o raio do pixel central e grava movimento atual menos anterior em NDC. Uma silhueta fina estende o movimento do primeiro plano em um pixel. Com z=0 uma translação pura não desloca o infinito, uma rotação ainda o desloca. Atrás da câmera anterior, o shader zera o vetor e marca o histórico inválido. O marcador da textura de velocity é X positivo, com centro codificado próximo a 0,5. Somente um produtor que declare a convenção Qualcomm pode alimentar esse caminho. O resultado em RGBA16F tem passo relativo de ordem 2⁻¹⁰ nos normais. O upscale aplica meio vetor e inverte o sinal vertical conforme Y-up. Jitter é um deslocamento separado em pixels de render, usado para posicionar amostras e comparar lumas. [Convert](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/28310ff93c7c558743549a082772f21382fb0744/sgsr2/patches/nplus-3.7.6-sgsr2.patch#L2492) · [Consumo](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/28310ff93c7c558743549a082772f21382fb0744/sgsr2/patches/nplus-3.7.6-sgsr2.patch#L2755)

INFERIDO — Duas Views consecutivas por índice de present provam a ordem temporal no replay. Um present repetido pode ter matriz idêntica. O segundo draw sem profundidade compatível e os presents de LSFG não avançam a história. A identidade da simulação do jogo a 60 FPS e a proveniência da View em cada menu continuam PENDENTES. Registrar contagens de Views iguais, gaps e draws válidos por present em percurso fixo. [Seleção temporal e corte](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/28310ff93c7c558743549a082772f21382fb0744/sgsr2/patches/nplus-3.7.6-sgsr2.patch#L674)

### Variantes testadas em imagem sintética

COMPROVADO_TESTE — Build-tools Android 35, modo estrito com `DQXI_REQUIRE_SDK_TOOLS=1`: 66/66 na base, incluindo aapt2 e apksigner. O build de referência com NDK r27c produziu o SHA-256 publicado `3e7eeec9…`. Para reproduzir, rode `python3 sgsr2/tests/lavapipe/run.py LAB NPLUS GLSLC DIRETORIO_NOVO`, com a árvore 3.7.6 após o patch, o glslc do NDK e o ICD lavapipe. Depois `python3 sgsr2/tests/lavapipe/images.py DIRETORIO_NOVO/build/sgsr2_imglab`. Os testes herdados e analíticos passaram com zero erro e zero aviso da camada de validação. [Adaptador](../../tests/lavapipe/run.py#L19) · [Gerador e métrica](../../tests/lavapipe/images.py#L16)

COMPROVADO_TESTE — PSNR no RGB linear numérico das entradas sintéticas (pico unitário), último de oito quadros, 51×37→102×74. O quadrado texturado se desloca um pixel de entrada por quadro sobre fundo senoidal. Cada modo passou pela validação Vulkan. O teste verifica que a opção residual mantém a imagem parada idêntica bit a bit e modifica pixels da sequência móvel.

| Modo | Parado, dB vs referência | Movimento, dB vs referência | Movimento, dB vs 3CS |
|---|---:|---:|---:|
| 3CS, nitidez zero | 29,893 | 27,008 | idêntico |
| 2CS, nitidez zero | 30,517 | 21,495 | 20,994 |
| 3CS com busca residual | 29,893 | 27,185 | 29,762 |
| 3CS + RCAS 50% | 27,943 | 25,982 | 39,167 |
| 3CS + RCAS 50% de precisão mista | 27,943 | 25,982 | 39,165 |

INFERIDO — A perda de 5,51 dB no caso móvel desaconselha adotar automaticamente o 2CS quando o telefone esquenta. Um ganho de 0,18 dB com o residual nesta textura não demonstra ganho em rostos, oclusão ou partículas. A nitidez altera a distribuição de contraste, inclusive quando piora o PSNR. Comparar também o movimento em A/B cego no aparelho.

COMPROVADO_TESTE — As especializações 2CS 16×16 e 32×8 produziram o mesmo RGB do 8×8 nos dois cenários, inclusive nos grupos parciais. A política experimental entrou em 2CS a 0,86, ficou em 2CS a 0,80 e 0,76, saiu a 0,74 e voltou a 0,89. O harness verificou a sequência de transições; o sensor foi simulado. O modo de diagnóstico usa 3CS e a troca de variante invalida o histórico. [Sequências e critérios](../../tests/lavapipe/images.py#L45)
