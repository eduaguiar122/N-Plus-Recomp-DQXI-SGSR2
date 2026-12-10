# Testar DQXI a 30 FPS com interpolação no S24 Ultra

O motor experimental .7 usa a profundidade e as posições da câmera de dois quadros reais para desenhar a posição intermediária. O objetivo é renderizar o jogo 30 vezes por segundo e enviar até 60 imagens por segundo ao Android. Os controles e a simulação continuam na cadência do jogo. A imagem intermediária depende da chegada do segundo quadro real, o que pode aumentar a latência.

## Preparar uma vez

1. No N+, exporte uma cópia do save. Feche o jogo. Se já usa o kit com ADB por Wi-Fi neste aparelho, siga para o passo 3.
2. No Termux, rode os comandos abaixo. Aceite o acesso aos arquivos quando o Android perguntar.

   ```bash
   pkg install android-tools git python
   termux-setup-storage
   ```

   No Android, abra **Opções do desenvolvedor → Depuração por Wi-Fi → Parear dispositivo com código**. Em tela dividida com o Termux, substitua os números nos comandos. O primeiro usa a porta da janela de pareamento. O segundo usa a porta da tela principal de depuração.

   ```bash
   adb pair 127.0.0.1:PORTA_DO_PAREAMENTO
   adb connect 127.0.0.1:PORTA_DA_CONEXAO
   adb devices
   ```

   Digite o código de seis dígitos quando o primeiro comando pedir. A última linha deve mostrar o aparelho com o estado `device`.
3. Baixe esta versão do kit para uma pasta própria. Se essa pasta já existir, use `git -C ~/dqxi-kit-fg pull --ff-only` para atualizar.

   ```bash
   git clone --depth 1 -b codex/vetores-sgsr2-2026-12 https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2 ~/dqxi-kit-fg
   cd ~/dqxi-kit-fg/sgsr2/device
   bash dqxi_sgsr2.sh identidade
   ```

4. Baixe o ZIP **dqxi-sgsr2-engine** da execução da revisão .7. Guarde-o em **Downloads**, com o nome **motor-fg.zip**. O ZIP de símbolos é para depuração em computador. [Execuções do motor](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/actions/workflows/sgsr2-engine.yml?query=branch%3Acodex%2Fvetores-sgsr2-2026-12)

   ```bash
   bash dqxi_sgsr2.sh motor ~/storage/downloads/motor-fg.zip
   ```

5. O kit lê a instalação do jogo pelo Android. O APK guardado no armazenamento interno pode ficar onde está. Se o jogo já usa um motor experimental anterior, com o jogo fechado rode `bash dqxi_sgsr2.sh restaurar` usando o backup feito pelo kit na instalação anterior. Em seguida rode os comandos abaixo, um de cada vez. A atualização usa a chave original do port, guardada no celular. Se a chave ou o backup faltar, siga a mensagem do kit e mantenha a instalação existente.

   ```bash
   bash dqxi_sgsr2.sh copiar-apk
   bash dqxi_sgsr2.sh preparar-diag
   bash dqxi_sgsr2.sh instalar
   ```

## Medir as duas opções

1. Com o jogo fechado, rode o comando abaixo. Ele salva as configurações anteriores, pede **30 FPS ao próprio jogo**, fixa a cadência de 30 no host e seleciona SGSR 2 em três passes com saída de 1920×1080 e nitidez adicional zero. Guarde o caminho de backup mostrado pelo primeiro comando.

   ```bash
   bash dqxi_sgsr2.sh teste30 original
   ```

2. Coloque o celular em um modo de tela de pelo menos 60 Hz. Abra o jogo e ligue **SGSR 2** no menu do N+. Deixe o **LSFG** do menu desligado e desative eventuais mods de 60 FPS. Use a escala normal (1×) do host. Escolha uma área com personagens, letreiros ou contornos finos. Em tela dividida ou alternando entre apps, inicie a medição no Termux e volte imediatamente ao jogo. Caminhe e faça giros de câmera reconhecíveis.

   ```bash
   bash dqxi_sgsr2.sh bench A-30-original 300
   ```

3. Feche o jogo depois dos cinco minutos. Ative a interpolação. Reabra o mesmo save e repita o percurso com temperatura inicial semelhante.

   ```bash
   bash dqxi_sgsr2.sh teste30 interpolado
   ```

   Com o jogo aberto na cena, inicie a segunda medição.

   ```bash
   bash dqxi_sgsr2.sh bench B-30-interpolado 300
   ```

4. O resumo da segunda rodada informa os originais por segundo, a quantidade de intermediários aceitos pelo Vulkan e a taxa total enviada ao Android. Perto de 30 originais e 60 enviados indica que o motor está preenchendo a maioria dos intervalos. O painel pode descartar imagens depois do envio. Observe também a regularidade durante os giros, a resposta ao toque e os rastros no personagem e nas letras. O kit mostra tempo de GPU, resolução interna e temperatura para comparar as rodadas. Se houver zero intermediários, confira a revisão, o SGSR 2 ligado, a saída 1080p, a escala 1× e a taxa real na cena.

   ```bash
   bash dqxi_sgsr2.sh pacote
   ```

   O arquivo **dqxi-logs-….txt** fica em Downloads. Para voltar a 30 sem interpolação, feche o jogo e use `teste30 original`. Para recuperar todas as configurações anteriores ao teste, use `bash dqxi_sgsr2.sh restaurar-env CAMINHO_DO_PRIMEIRO_BACKUP`.

## O que foi verificado

- O passe de interpolação reutiliza a cor anterior, a cor atual e o movimento que o SGSR 2 calculou com a câmera e a profundidade. Ele confere também o quadro final com o HUD. Nas bordas sem correspondência, nos pixels com histórico rejeitado e onde a interface difere da cena, usa o pixel atual. A imagem gerada segue diretamente para a apresentação e nunca alimenta o histórico do jogo.
- A captura anterior do S24 não encontrou vetores próprios de objetos nos 189 passes examinados. Um personagem que se move sozinho ainda pode aparecer a 30 FPS ou apresentar artefatos. [Censo no aparelho](../../reports/2026-12-10/VETORES_RESULTADO.md)
- O passe usa grupos de 8×8 e reserva sob demanda até três imagens de saída, cerca de 23,7 MiB em 1080p antes do alinhamento do driver. O agendador pode pular um intermediário quando a base cai, a saída está ocupada ou a sequência se interrompe. A resolução interna dinâmica continua sob controle do jogo.
- No Vulkan de software (Lavapipe), 91 verificações passaram. No teste integrado, um padrão se move quatro pixels por quadro. Comparado à posição conhecida no meio do intervalo, o erro absoluto médio foi **1,656/255** com interpolação e **15,202/255** repetindo o quadro atual. O teste isolado preservou os pixels esperados do HUD, das áreas descobertas e das bordas nas duas orientações da imagem. A camada de validação Vulkan registrou zero erros e zero avisos. Os resultados medem imagens sintéticas.
- A taxa sustentada, a latência, o consumo, o aquecimento e os rastros no DQXI dependem da medição no S24 Ultra com este motor.
