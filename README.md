# N+ Recomp 3.7.6 para Android e Windows

Sou brasileiro e desenvolvo o N+ Recomp de forma independente. Me inspirei no **nx2android**, de shirai91 e equipe, no **Peanuts Native**, de igawa6 e comunidade, e no **nxnative**, de seedds e colaboradores. Obrigado por compartilharem o trabalho de vocês. [nx2android](https://github.com/shirai91/nx2android) · [Peanuts Native](https://github.com/igawa6/peanuts-native) · [nxnative](https://github.com/seedds/nxnative)

Encontrou algum erro ou tem uma sugestão? Quero ouvir você. Se for um problema com um jogo, conte qual criador usou, o modelo do aparelho, a versão do jogo e o que aconteceu. Se o erro aparecer sempre no mesmo ponto, diga como chegar até lá. [Enviar erro ou sugestão](https://github.com/sinxzinho97/N-Plus-Recomp/issues/new/choose)

## O que mudou desde a 3.7.5

- **Resolução 3D dentro do jogo.** Em **Gráficos → Resolução**, os motores compatíveis oferecem escalas de 50% a 200% e mostram as dimensões correspondentes. Feche e reabra o jogo para aplicar. Os motores restritos à resolução nativa exibem 100%.
- **Menu reorganizado.** A aba **Jogo** reúne saves, diagnóstico, modo portátil/TV e contador de FPS. Mods e driver de vídeo ganharam abas próprias. Em **Gráficos**, resolução, desempenho e geração de quadros ficam na mesma tela. Cada seletor abre suas opções ao toque.
- **Criação no PC e no Android.** Os dois criadores escolhem automaticamente o motor testado de Octopath Traveler 1.0.5, reconhecem a base 1.0.0 de Paper Mario e aplicam ao Dragon Quest III 1.1.2 os ajustes de leitura de shaders e memória que permitiram chegar à tela de título.

## Jogos que mudaram de categoria

| Entraram como funcionais | O que foi observado no Galaxy S25 Ultra |
| --- | --- |
| Mario Kart 8 Deluxe **4.0.0** | Funcionou na primeira criação pelo PC. |
| Octopath Traveler **1.0.5** | Abriu com o motor que agora é selecionado automaticamente. |
| Paper Mario: The Thousand-Year Door **1.0.0** | Funcionou com o jogo base, sem update ou DLC. |
| Dragon Quest III HD-2D Remake **1.1.2** | Chegou a *Venture Forth*. O primeiro salvamento e a recarga ainda precisam de teste. |
| Hyrule Warriors: Age of Calamity **1.3.0** | Chegou ao objetivo dos três pontos, com quedas de FPS no combate. O pós-processamento de 205 shaders no PC levou 3,46 s, contra 4,44 s antes. O tempo total de uma criação do zero ainda precisa ser medido. |

**Entrou como experimental — Crash Team Racing Nitro-Fueled 1.0.15.** A correção de áudio permitiu passar da introdução. Na tela de título o jogo recebe o botão A, mas continua no logo. A primeira corrida e a preparação autônoma dos dois shaders de execução no Android seguem pendentes.

Os testes acima usaram ports preparados no Windows. O catálogo reúne **80 perfis funcionais, 3 experimentais e 36 em desenvolvimento** e registra versões e aparelhos para consulta. [Ver o catálogo completo de 119 perfis](https://github.com/sinxzinho97/N-Plus-Recomp/blob/v3.7.6/docs/CATALOGO.md)

## Instalação e atualização

| Plataforma | Download | Como usar |
| --- | --- | --- |
| Android ARM64 | [Baixar APK público](https://github.com/sinxzinho97/N-Plus-Recomp/releases/download/v3.7.6/N-Plus-Recomp-3.7.6-android-arm64.apk) | Instale por cima do criador público anterior. |
| Windows x64 | [Baixar ZIP público](https://github.com/sinxzinho97/N-Plus-Recomp/releases/download/v3.7.6/N-Plus-Recomp-3.7.6-windows-x64.zip) | Extraia a pasta inteira e abra **N+ Recomp.exe**. |

Para levar o menu e o motor a um port existente, use a aba **Atualizar** com a assinatura original. Para receber os shaders preparados pela nova versão, use **Criar** com a mesma base, update e DLCs. Os próximos lançamentos de drivers de vídeo terão um repositório próprio. [Guia de uso](https://github.com/sinxzinho97/N-Plus-Recomp/blob/v3.7.6/docs/USO.md) · [Hashes SHA-256](https://github.com/sinxzinho97/N-Plus-Recomp/blob/v3.7.6/SHA256SUMS.txt) · [Créditos e licenças](https://github.com/sinxzinho97/N-Plus-Recomp/blob/v3.7.6/CREDITOS.md)
