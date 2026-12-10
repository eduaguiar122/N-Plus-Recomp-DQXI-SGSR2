# Codex: tudo o que falta para o SGSR 2 completo e nativo no DQXI S (vetores de movimento e demais entradas)

> **Para o dono do projeto:** no Codex (chatgpt.com/codex), com o repositório `eduaguiar122/N-Plus-Recomp-DQXI-SGSR2` conectado,
> mande só esta frase:
>
> `Leia e execute integralmente as instruções do arquivo https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/handoff/2026-12-10/PROMPT-CODEX-VETORES-SGSR2.md`
>
> Conecte também ao ambiente do Codex (configurações do ambiente → repositórios) os repositórios **privados**:
> - `eduaguiar122/DQXI-Android-Lab`, onde estão os dados do teste e as pesquisas anteriores;
> - `eduaguiar122/UnrealEngine-4.18-DQXI-SGSR2`, o fork da UE 4.18;
> - se a sua conta do GitHub estiver ligada à Epic, o `EpicGames/UnrealEngine`, para as versões posteriores.
>
> Se ele parar antes do fim, mande: `continue o PROMPT-CODEX-VETORES-SGSR2.md de onde parou, sem refazer o que já está no relatório`.

---

## 1. A missão

O dono quer o **SGSR 2 completo e nativo** no DRAGON QUEST XI S, port Android do N+ Recomp 3.7.6 (Galaxy S24 Ultra, Adreno 750),
não um remendo. O SGSR 2 roda hoje com cor, profundidade e câmera, mas sem os vetores de movimento dos objetos. O teste no aparelho
de 10/12 provou que o jogo não grava esses vetores.

Sua tarefa:
1. **Descubra tudo o que falta**, não só os vetores: cada entrada, cada sinal e cada decisão que um SGSR 2 completo precisa. Cruze o
   teste novo com todas as evidências anteriores (seção 3).
2. **Cruze com as versões posteriores da Unreal Engine** (4.19 a 4.27 e 5.x) e com a 4.18 do jogo, para responder duas perguntas:
   - como fazer o próprio jogo produzir o que falta;
   - se ele não puder, como **nós mesmos** gerarmos esses dados a partir do que o jogo já entrega ao host (profundidade, matrizes da
     câmera, uniform buffers de primitivas e ossos, vértices, identidade dos draws entre quadros, passes de translúcidos e
     partículas). As versões posteriores resolveram vários desses problemas, por exemplo:
     - velocidade no base pass;
     - velocidade de deformação por WPO;
     - velocidade da câmera pela profundidade;
     - a interface de upscaler temporal que o FSR 2 e o SGSR usam nos plugins;
     - o histórico do TSR.

   Use essas soluções como **material de projeto** para os nossos próprios dados.
3. Entregue o que destrava a implementação completa: diagnóstico, protótipos, testes e o próximo teste no aparelho.

**Você decide como fazer.** Escolha a ordem, as ferramentas, os experimentos, o que medir e o que construir. Pode discordar das
decisões anteriores do projeto, inclusive das documentadas nas auditorias do laboratório, desde que com evidência. Nada do que está
abaixo é um roteiro obrigatório: são os dados e as hipóteses que já temos. Só as regras da seção 5 são invioláveis.

## 2. O teste novo (10/12): o jogo não grava vetores

- Resultado resumido: [VETORES_RESULTADO.md](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/reports/2026-12-10/VETORES_RESULTADO.md).
- Dados brutos, privados: https://github.com/eduaguiar122/DQXI-Android-Lab/tree/work/dqxi-vetores-2026-12-10/reports/device-2026-12-10-vetores. Dentro do `.zip`:
  - `vetores/20261210-062655-366/log.txt`: a lista de passes de 3 quadros, com formato, tamanho, operação de início e imagem de cada
    alvo, os shaders por draw, quem lê cada imagem e as cópias;
  - `censo-cvars.txt`: 751 variáveis de console int/float com valor e texto de ajuda, lidas por leitura validada pela vtable;
  - `logs/20261209-*`: sessões anteriores com o SGSR 2 ligado e desligado, a 30 e 60 FPS (`SGSR2 ident`, `[pace]`, resolução dinâmica).
- Como os dados foram gerados (leia para interpretar):
  - o motor rev `.5`, no [patch](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/patches/nplus-3.7.6-sgsr2.patch):
    procure `sg_mv_poll`, `pd_rg16`, `ueb_scan_wide` e o cabeçalho `--- pass`;
  - o analisador [dqxi_vetores.py](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/device/dqxi_vetores.py);
  - o kit [dqxi_sgsr2.sh](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/device/dqxi_sgsr2.sh)
    (`vetores-*`).
- Pontos que chamam a atenção (hipóteses, não conclusões):
  - o motion blur está ligado nas variáveis (qualidade 1, padrão do projeto 1) e a sobrescrita da intensidade está em -1, mas não há
    passe de velocidade: a intensidade no pós-processo do jogo pode ser 0;
  - o AA é FXAA (padrão 1), o jitter só existe com TemporalAA (variável em 2) e `r.TemporalAASamples` = 8 existe;
  - as variáveis do passe de velocidade paralelo existem: o código do passe está no executável. Os shaders cozidos no build não estão
    provados;
  - o base pass tem 6 alvos e nenhum é de velocidade;
  - há um provável passe de translúcidos RGBA16F e uma adaptação de exposição 1x1 RG32F.

## 3. O que o projeto já tem (leia, cruze e conteste)

Repositório principal (público, MIT), branch `dqxi/sgsr2-debuggable`:
- [ARQUITETURA.md](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/ARQUITETURA.md)
  (vetores §6, jitter §7, memória §9, limites §12), [EVIDENCIAS.md](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/EVIDENCIAS.md),
  [RESULTADOS.md](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/handoff/2026-12-10/RESULTADOS.md).
- O SGSR 2 inteiro está no patch do motor:
  - variantes 3CS e 2CS, residual e RCAS;
  - jitter de viewport, desligado por padrão;
  - câmera lida do UBO do fs `ede44d334b976bb1`;
  - substituição do draw do upscale do jogo, com a cor de antes do FXAA;
  - o portão das variáveis de console por build ID + vtable em `hle_fpslock.c`.
- A auditoria anterior do Codex: [CODEX_DEEP_AUDIT.md](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/blob/dqxi/sgsr2-debuggable/sgsr2/reports/2026-12-10/CODEX_DEEP_AUDIT.md).
- O build reprodutível (`sgsr2/build/build_host.sh`), o CI (`.github/workflows/sgsr2-engine.yml`) e os testes (`sgsr2/tests`, 77).

Laboratório (privado), branch `work/dqxi-sgsr2-continuation-2026-12-02`:
- `docs/audits/`, entre elas:
  - `dqxi-native-velocity-audit.md` e `dqxi-motion-vector-architecture-decision.md` (velocity nativo × XFB, passos E1–E3);
  - `dqxi-ue418-renderer-architecture.md`, `dqxi-sgsr2-input-contract-audit.md`, `dqxi-pipeline-shader-semantic-map.md` e
    `dqxi-nvn-vulkan-host-map.md`.
- `reports/`:
  - `dqxi-ue418-mobile-deferred-velocity-audit-2026-12-06.md`;
  - `dqxi-reactive-mask-p34-p36-static-audit-2026-12-06.md`;
  - `dqxi-xfb-temporal-cache-harness-2026-12-04.md`;
  - `dqxi-dgf20-auditoria-2026-12-04.md` (identidade dos draws entre quadros).
- `tests/velocity_harness`, `tests/xfb_harness`, `tests/xfb_temporal_cache` e `tests/vk_harness` (lavapipe + camada de validação).
- `patches/`: a linha nx2android, com os censos DGF `.18`–`.20`, o jitter e a cor antes do FXAA.

Fontes externas (confirme você mesmo a licença e a versão):
- N+ Recomp (MIT): https://github.com/sinxzinho97/N-Plus-Recomp
- SGSR 1/2 (BSD-3): https://github.com/SnapdragonGameStudios/snapdragon-gsr
- FidelityFX FSR 2 / 3.1 (MIT): https://github.com/GPUOpen-LibrariesAndSDKs/FidelityFX-SDK
- Arm ASR (MIT): https://github.com/arm/accuracy-super-resolution
- Fork da UE 4.18 do dono (privado, somente leitura): https://github.com/eduaguiar122/UnrealEngine-4.18-DQXI-SGSR2/tree/dqxi-sgsr2-dev
- Unreal Engine 4.19–4.27 e 5.x (privado, Epic; somente leitura, se você tiver acesso): https://github.com/EpicGames/UnrealEngine.
  Os plugins públicos de upscaler para UE (FSR 2, SGSR, Arm ASR) mostram como um upscaler temporal se pluga no renderer. Confira a
  licença de cada um antes de portar qualquer linha.

Se um acesso faltar, registre `BLOQUEADO (sem acesso a X)` e siga com o resto. O conhecimento público vale como `INFERIDO` com fonte
citada: documentação da Epic, notas de versão, apresentações e o código dos plugins abertos.

## 4. O que esperamos no fim

O formato é seu. Precisa ter:
1. **Uma matriz de tudo o que o SGSR 2 completo precisa no DQXI S.** Para cada entrada (vetores, jitter, máscara reativa/transparência,
   exposição, profundidade, cor HDR ou LDR, reset do histórico em corte de câmera, resolução dinâmica, UI, etc.):
   - o estado hoje;
   - de onde virá: do jogo, do host ou gerado por nós;
   - a evidência;
   - o risco;
   - o próximo passo.
2. **O caminho recomendado para os vetores de movimento**, com as alternativas comparadas. Por exemplo:
   - ligar a velocidade da própria engine em tempo de execução;
   - ligar o TAA e pôr o SGSR 2 no lugar dele;
   - gerar os vetores pelo host a partir dos dados do jogo, com as ideias das versões posteriores;
   - uma combinação.

   Para cada uma: qualidade (personagens com esqueleto, partículas, WPO), custo na Adreno 750 (ESTIMADO, com método), risco e o que
   ainda precisa ser provado no aparelho.
3. **O que der para construir já**, em código, atrás de opções desligadas por padrão, com testes. Exemplos: um motor `.6` com as
   sondas ou o protótipo que você escolher, novos comandos do kit e harnesses no lavapipe.
4. **O próximo teste no aparelho**, como protocolo curto para o dono: comandos do kit, o que ele faz no jogo e o que mandar de volta.
5. Um relatório em português do Brasil em `sgsr2/reports/<data>/`, com um resumo para leigo no fim. Cada afirmação leva um rótulo:
   `COMPROVADO_CODIGO` (com arquivo:linha e link), `COMPROVADO_TESTE` (com o comando), `COMPROVADO_DEVICE` (só dos dados do
   aparelho), `ESTIMADO`, `INFERIDO`, `PENDENTE` ou `BLOQUEADO` (com o motivo).

## 5. Regras invioláveis

1. Nunca suba nem peça: APK, chave de assinatura, `prod.keys`, firmware, ROM/NSP/XCI, saves, logcat, DLL/EXE/PAK proprietários,
   capturas com imagens do jogo, número de série, IP, e-mail ou outro dado pessoal.
2. **Nenhum código da Unreal Engine em repositório público** (EULA da Epic). Cite nomes de arquivos, funções e CVars e descreva o
   algoritmo com suas palavras. Os textos de ajuda das variáveis ficam no laboratório privado.
3. Nenhum endereço de memória novo sem portão: build ID do executável, versão do jogo, vtable/estrutura e faixa dos valores, como em
   `hle_fpslock.c`. Escrita em variável do jogo só atrás de opção desligada por padrão e só depois de validar o objeto.
4. Você não tem o aparelho: não declare resultado de aparelho que não esteja nos dados; tudo o que for de aparelho vira protocolo
   para o dono. Não instale nada, não troque a chave, não apague saves.
5. Nada habilitado por padrão sem validação no aparelho. Não mascare falha de teste e não pule testes.
6. Licenças: SGSR (BSD-3), N+ (MIT), FSR/Arm ASR (MIT). Mantenha os avisos de copyright ao portar e atualize `LICENCAS.md`.
7. Git:
   - crie a branch `codex/vetores-sgsr2-2026-12` a partir de `dqxi/sgsr2-debuggable`;
   - faça commits pequenos e descritivos;
   - não faça push em outras branches, não faça merge e não reescreva histórico;
   - o CI do motor precisa ficar verde.
