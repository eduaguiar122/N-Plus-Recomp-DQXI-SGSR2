# Captura Vulkan no próprio celular (GFXReconstruct)

O RenderDoc, o Android GPU Inspector e o Snapdragon Profiler capturam um quadro do jogo, mas todos dependem de um PC ligado ao
celular. Sem PC, a ferramenta é o **GFXReconstruct**, da LunarG (licença MIT). Ele grava num arquivo `.gfxr` todas as chamadas
Vulkan do jogo: passes, shaders, buffers (com as matrizes de câmera de cada desenho) e texturas.

O Android só deixa a camada de captura entrar num app *debuggable*. O APK `dqxi-sgsr2-debuggable.apk` já é assim; o
`identidade` do kit mostra `debuggable` = sim.

**Estado: PENDENTE.** Os comandos foram conferidos num celular simulado (`test_gfxr_cycle`).

**Primeira tentativa no S24 Ultra (10/12):** com a captura ligada no modo padrão, o jogo não abriu. A causa não foi
confirmada, porque o kit ainda não guardava o logcat.

- **Suspeita mais forte:** conflito de tratador de SIGSEGV.
  - O modo padrão de rastrear a memória da camada (`page_guard`) depende de um tratador de SIGSEGV.
  - O N+ instala o próprio tratador (`host/crash.c`, `crash_install`) e encerra o jogo em qualquer falha que não reconheça.
  - O manual do GFXReconstruct (*Conflicts With Crash Detection Libraries*) indica o modo `userfaultfd` para esses casos.
- **O que mudou no kit:**
  - O `gfxr-ligar` agora usa `userfaultfd` e manda a camada escrever o próprio log em `gfxr-log.txt`, na pasta do jogo.
  - O `gfxr-desligar` guarda um diagnóstico antes de desfazer tudo: só as linhas do jogo no logcat, o log da camada e o fim do log
    do motor.
  - O `pacote` leva esse diagnóstico.

## Ferramenta

- Página oficial: https://github.com/LunarG/gfxreconstruct/releases
- Arquivo: `gfxreconstruct-vulkan-sdk-1.4.363.0-android.zip` (73,8 MB).
  - SHA-256: `30c4c1bade07c646516326c7fe30e4fc4f8fbb2b040b28ba795c0f50c645e9c6`.
  - Link direto:
    https://github.com/LunarG/gfxreconstruct/releases/download/vulkan-sdk-1.4.363.0/gfxreconstruct-vulkan-sdk-1.4.363.0-android.zip
- O kit instala só o `tools/replay-debug.apk` que vem dentro do zip.
  - É um app separado, `com.lunarg.gfxreconstruct.replay`, e traz a camada `libVkLayer_gfxreconstruct.so` para arm64.
  - SHA-256 desta versão: `427e2ecec52fece680eb7956fb8af2d9ba680c6fdc238d7c331d13bf5d4adbd4`.

## O que muda e o que não muda

| Mexe | Não mexe |
|---|---|
| Instala o app do GFXReconstruct (separado do jogo) | APK do jogo, assinatura, saves, RomFS, `env.txt` |
| Quatro configurações de depuração da GPU do Android: `enable_gpu_debug_layers`, `gpu_debug_app`, `gpu_debug_layers` e `gpu_debug_layer_app`. Antes, o kit guarda os valores em `~/dqxi-sgsr2/backup/gpu-settings-*.txt`, com hash; o `gfxr-desligar` devolve o que era. | Outros apps (a camada vale só para o jogo) |
| Propriedades `debug.gfxrecon.*` (o `gfxr-desligar` limpa) | Root, driver, chaves |

## Passo a passo

1. **No navegador do celular:** baixe o arquivo do link acima e não o descompacte.
2. **No Termux:** atualize o kit (precisa de internet).
   ```bash
   git -C ~/dqxi-kit pull --ff-only
   ```
3. Em `~/dqxi-kit/sgsr2/device`, instale o app de captura. O kit acha o zip em Downloads, confere o conteúdo e pede que você
   digite `gfxr`:
   ```bash
   bash dqxi_sgsr2.sh gfxr-instalar
   ```
4. **Feche o jogo** e ligue a captura:
   ```bash
   bash dqxi_sgsr2.sh gfxr-ligar
   ```
5. Abra o jogo, carregue o save e vá a uma cidade com gente andando. Volte ao Termux e rode:
   ```bash
   bash dqxi_sgsr2.sh gfxr-capturar
   ```
6. Quando aparecer **VOLTE AO JOGO AGORA**, volte ao jogo e ande girando a câmera por uns 20 segundos.
   - A captura pega 2 quadros seguidos. Durante a gravação o jogo pode congelar por alguns segundos.
   - Depois, volte ao Termux. O comando diz o nome e o tamanho do arquivo, que fica em
     `Android/data/org.nx2a.dragonquestxide.mobile.test/files/captura_<data>.gfxr`.
7. **Feche o jogo** e desligue tudo:
   ```bash
   bash dqxi_sgsr2.sh gfxr-desligar
   ```
8. Mande só o print da tela do Termux. O arquivo `.gfxr` tem texturas e shaders do jogo, então nunca vai para o GitHub, o Drive
   ou o pacote. O app do GFXReconstruct pode ficar instalado (parado, não faz nada) ou ser desinstalado como qualquer app.

Se o jogo fechar sozinho ou não abrir com a captura ligada:

1. Feche o jogo pela tela de apps recentes. Se o kit disser que o jogo continua aberto, use *Configurações → Apps → DRAGON QUEST
   XI S → Forçar parada*.
2. Rode o passo 7. Tudo volta como era, e o kit guarda o diagnóstico em `~/dqxi-sgsr2/gfxr/<data>/`.
3. Gere o pacote e mande o `.txt` que aparece em Downloads:
   ```bash
   bash dqxi_sgsr2.sh pacote
   ```

Se você já tinha desligado tudo antes de atualizar o kit, rode o comando abaixo assim que puder. Ele guarda o que o Android ainda
tem no logcat da tentativa:
```bash
bash dqxi_sgsr2.sh gfxr-diagnostico
```

## O que pode dar errado (honesto)

- **O jogo pode não abrir com a camada.** Foi o que aconteceu na primeira tentativa (veja acima).
  - Se o modo `userfaultfd` também falhar, o diagnóstico diz em que ponto o jogo parou.
  - Pode ter sido um sinal do sistema, um erro da camada ou um erro do motor.
- **A camada pode não carregar.** O N+ carrega o driver Vulkan de um jeito próprio, que pode pular as camadas do Android.
  - Nesse caso o `gfxr-capturar` avisa *o Android não mostra a camada* e termina com *nenhuma captura saiu*.
  - Isso também é uma resposta: mostra que, sem PC, só o censo do nosso motor enxerga o jogo.
- **Ler a captura exige mais ferramentas.** O `.gfxr` é a matéria-prima.
  - Para tirar dele as matrizes de câmera dos dois quadros, os shaders de vértice e os formatos, falta um leitor:
    - no PC: `gfxrecon-info` e `gfxrecon-convert`;
    - no celular: um leitor que o kit ainda não tem.
  - Esse leitor é o próximo passo, se a captura sair. Ele roda no próprio celular e põe só números e nomes no pacote, sem imagens.
- **O arquivo é grande:** centenas de MB a alguns GB. Ele fica na pasta do jogo e pode ser apagado depois.

## Com PC (para referência)

- RenderDoc: https://renderdoc.org
- Android GPU Inspector: https://gpuinspector.dev (o suporte ao S24 Ultra não foi confirmado)
- Snapdragon Profiler: https://www.qualcomm.com/developer/software/snapdragon-profiler
