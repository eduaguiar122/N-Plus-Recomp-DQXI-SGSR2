# N+ Recomp 3.7.5

O N+ Recomp cria um aplicativo Android por jogo a partir dos arquivos do seu próprio console. Prepare o jogo no **Windows x64** ou diretamente em um aparelho **Android 13+ ARM64**. Os dois criadores públicos compartilham o catálogo e as referências de preparação.

**[Baixar para Android](https://github.com/sinxzinho97/N-Plus-Recomp/releases/download/v3.7.5/N-Plus-Recomp-3.7.5-android-arm64.apk)** · **[Baixar para Windows](https://github.com/sinxzinho97/N-Plus-Recomp/releases/download/v3.7.5/N-Plus-Recomp-3.7.5-windows-x64.zip)** · [Conferir SHA-256](SHA256SUMS.txt)

[Catálogo completo por região e versão](docs/CATALOGO.md) · [Como criar e atualizar](docs/USO.md) · [Como relatar um problema](docs/DIAGNOSTICOS.md) · [Créditos e licenças](CREDITOS.md)

**English:** Both creators and the in-game menu support English and Portuguese. Select **English** manually or use the automatic setting. On Windows, extract the entire ZIP before opening **N+ Recomp.exe**. On Android, install the creator APK over the previous public version. Use your own game files and console keys.

## Jogos desde a última versão pública (3.7.0)

Os quatro perfis abaixo passaram a **jogáveis** em testes com ports preparados no Windows e jogados no Galaxy S25 Ultra (Snapdragon 8 Elite, Adreno 830).

- **Digimon Story Time Stranger 1.2.1** recebeu ajustes na memória e na fila de animação. Esta é a versão confirmada em gameplay.
- **Toy Story 3 Complete Edition 1.0.3** rodou sem falha visual percebida durante a partida. A preparação reutiliza a referência de 3.070 shaders dessa versão.
- **Xenoblade Chronicles 3 2.2.0** passou da primeira batalha sem a queda infinita dos personagens. Foram relatados cerca de 30 minutos de gameplay sem falha visível na última sessão. Houve piscadas em algumas cenas de testes anteriores com FSR 1 ativo.
- **NieR:Automata The End of YoRHa Edition, edição asiática 1.0.2**, teve os blocos perto de 9S corrigidos. Em City Ruins, com Turnip V9 e escala de cena de 75%, duas medições ficaram entre 29,7 e 30 FPS de média. A iluminação da fábrica no prólogo ainda precisa de reteste. A edição global tem outro Title ID e segue em desenvolvimento.

**Hogwarts Legacy 1.0.5** passa a **experimental**. O port preparado no PC chegou à primeira caverna no Galaxy S25 Ultra com Turnip V9, sem DLC. Os dois criadores incorporam o ajuste de abertura, as referências de materiais e a leitura do índice externo de shaders dessa versão. No emulador Android 15 com tradução ARM64, o decodificador do APK público processou as 81.072 entradas reais sem falha e produziu os mesmos 705.705.974 bytes da referência do PC. As quatro bibliotecas reconstruídas também coincidiram com as do port jogado. A etapa final agora lê um registro de cada vez para reduzir o consumo de memória. Ainda aparecem faixas de iluminação no cabelo e no casaco e blocos junto ao arco. A preparação integral desse título em um celular físico permanece pendente.

**Tales of Berseria Remastered 1.0.5** tem duas edições regionais. A edição asiática (`01003FD01F22E000`) continua jogável. Reproduzi na 3.7.0 o bloqueio da edição do [relato #2](https://github.com/sinxzinho97/N-Plus-Recomp/issues/2) (`0100E0D01F224000`). Na 3.7.5 ela entra como experimental. O executável público do Windows gerou o port do zero em 4 min 32 s com a base e o update 1.0.5, sem DLC. Conferi a assinatura do APK, os 90 arquivos de dados e 11.531 variantes de shaders. O criador Android inclui o perfil regional e as tabelas dessa versão. Ainda falta confirmar a criação integral e a gameplay dessa edição no celular.

## Idioma, criação e atualização

- Os dois criadores e o menu dos jogos oferecem **português e inglês**. O modo automático usa português para idioma português ou região Brasil e inglês nas demais configurações. A escolha manual fica salva. O idioma do próprio jogo depende dos arquivos dele.
- A criação mostra a versão efetiva e os DLCs reconhecidos, inclusive quando vêm junto da base. A preparação gráfica mostra o andamento e, quando disponíveis, quantos shaders já foram processados e o total. O diagnóstico pode ser exportado com o identificador da compilação.
- A troca de opções no menu do jogo preserva a posição e evita a piscada do painel antigo. A recuperação e o diagnóstico ajudam a investigar ports que fecham antes de começar a partida.
- O motor recebeu correções na tradução de shaders, nas transferências de textura e no desenho de geometria. As referências de cada jogo identificam as combinações de versão, GPU e driver testadas.
- Para receber motor e menu em um port já instalado, use **Atualizar** com a chave de assinatura original. Para receber mudanças nos shaders, use **Criar** com a mesma base, update e DLCs, depois instale o APK e os dados correspondentes. O atualizador preserva os dados gráficos existentes. Ports antigos identificados de Dragon Quest XI S 1.0.3 também podem receber o novo menu mantendo o motor compatível.
- No Windows, extraia o ZIP inteiro antes de abrir **N+ Recomp.exe**. No Android, instale o APK público sobre a versão pública anterior. O driver **N+ Turnip V8** é um download opcional para Adreno compatível. As medições que citam V9 indicam o driver usado naquela partida.

## Conferências da 3.7.5

O ZIP final do Windows, extraído em uma pasta vazia, abriu o catálogo em português e inglês e preparou Untitled Goose Game 1.0.0 do zero em 1 min 35 s. O APK público atualizou a 3.7.2 no emulador Android 15 mantendo a instalação e o idioma escolhido. Conferi na tela os dois perfis experimentais em português e inglês. O emulador também exibiu um aviso temporário de falta de resposta na abertura a frio, observado já na 3.7.2, e a interface voltou a responder. Os dois pacotes trazem os mesmos 119 perfis, com 75 jogáveis, 2 experimentais e 42 em desenvolvimento.

## Sobre o projeto

Sou um desenvolvedor brasileiro e mantenho o N+ Recomp de forma independente. Gostaria de testar em mais aparelhos, mas meu acesso a diferentes GPUs é limitado. Se você puder testar, um relato com o modelo do aparelho, a versão do jogo, o driver e a cena que jogou me ajuda a ampliar a compatibilidade. [Enviar um relato](https://github.com/sinxzinho97/N-Plus-Recomp/issues/new/choose)

Obrigado a **shirai91 e à equipe do nx2android**, pela base de integração Android, e a **igawa6 e à comunidade do Peanuts Native**, pelas referências, investigações e correções que ajudaram este projeto. Agradeço também a **seedds e aos colaboradores do nxnative**, pelo motor de origem. [nx2android](https://github.com/shirai91/nx2android) · [Peanuts Native](https://github.com/igawa6/peanuts-native) · [nxnative](https://github.com/seedds/nxnative)

## Downloads

| Arquivo | Tamanho | SHA-256 |
| --- | --- | --- |
| [N-Plus-Recomp-3.7.5-android-arm64.apk](https://github.com/sinxzinho97/N-Plus-Recomp/releases/download/v3.7.5/N-Plus-Recomp-3.7.5-android-arm64.apk) | 115,43 MiB | `99fba04ee609a7f3972462e5264d119e1d6b7ebd8ed61b79b8cc79de87f063a3` |
| [N-Plus-Recomp-3.7.5-windows-x64.zip](https://github.com/sinxzinho97/N-Plus-Recomp/releases/download/v3.7.5/N-Plus-Recomp-3.7.5-windows-x64.zip) | 605,13 MiB | `0b060b9eefae9ad242589365fa6138ea129f98ca9a31b481eb4fe1248812b13d` |
| [n-plus-turnip-V8.zip](https://github.com/sinxzinho97/N-Plus-Recomp/releases/download/v3.7.5/n-plus-turnip-V8.zip) | 2,66 MiB | `86e93ceeda63d5ab117012310c54b3e2839e229ad2185b3f1e5255bb5849c56d` |

## Catálogo · 75 jogáveis entre 119 perfis

| Jogo | Versões de referência | Onde foi testado |
| --- | --- | --- |
| 13 Sentinels: Aegis Rim | 1.10 | v65536 Lenovo Legion Y700 TB322FC (Snapdragon 8 Elite, Adreno 830, Android 16) |
| 13 Sentinels: Aegis Rim (Asia) | 1.00 | v0 Xiaomi 23117RK66C (Snapdragon 8 Gen 3, Adreno 750, Android 16) |
| Advance Wars 1+2: Re-Boot Camp | 1.0.0 | v0 Lenovo Legion Y700 TB322FC (Snapdragon 8 Elite, Adreno 830, Android 16) |
| Animal Crossing: New Horizons | 3.0.3 | v2228224 Lenovo Legion Y700 TB322FC (Snapdragon 8 Elite, Adreno 830, Android 16) |
| Blasphemous 2 | 1.0.8 | v524288 Lenovo Legion Y700 TB322FC (Snapdragon 8 Elite, Adreno 830, Android 16) |
| Captain Toad: Treasure Tracker | 1.4.2 | v393216 Lenovo Legion Y700 TB322FC (Snapdragon 8 Elite, Adreno 830, Android 16) |
| Cardfight!! Vanguard Dear Days 2 | 1.7.2 | v1441792 AYN Odin 2 (Snapdragon 8 Gen 2, Adreno 740, Android 13) |
| Castlevania: Belmont's Curse | 1.1.0 | v65536 Lenovo Legion Y700 TB322FC (Snapdragon 8 Elite, Adreno 830, Android 16) |
| Celeste | 1.4.1.1 | v589824 Lenovo Legion Y700 TB322FC (Snapdragon 8 Elite, Adreno 830, Android 16) |
| DARK SOULS: REMASTERED | 1.0.3 | v196608 Lenovo Legion Y700 TB322FC (Snapdragon 8 Elite, Adreno 830, Android 16) |
| Digimon Story Time Stranger | 1.2.1, 1.2.2 | v196608 (1.2.1) Samsung Galaxy S25 Ultra (SM-S938B, Snapdragon 8 Elite, Adreno 830, Turnip) |
| Disco Elysium - The Final Cut | 1.0.7 | v0 (1.0.7) Sony XQ-DQ72 (Adreno 740) and OnePlus 15 (Snapdragon 8 Elite Gen 5), 2026-11-10 |
| Divinity: Original Sin 2 - Definitive Edition | 1.0.12 | v786432 Legion Y700 Gen 4 (Snapdragon 8 Elite, Adreno 830, Android 16) |
| Donkey Kong Country Returns HD | 1.1.0 | v65536 Lenovo Legion Y700 TB322FC (Snapdragon 8 Elite, Adreno 830, Android 16) |
| DRAGON BALL: Sparking! ZERO | 1.0.0, 2.0.73 | 1.0.0, 2.0.7 e 2.0.73 (início de gameplay) — Samsung Galaxy S25 Ultra (SM-S938B, Snapdragon 8 Elite, Adreno 830, N+ Turnip V8); 2.0.73: Batalha Personalizada e terreno em combate no Samsung Galaxy S25 FE (Exynos 2400, Xclipse 940, driver Samsung). |
| DRAGON QUEST XI S: Echoes of an Elusive Age – Definitive Edition | 1.0.4, 1.0.3 | 1.0.4 (início de gameplay) — Samsung Galaxy S25 Ultra (SM-S938B, Snapdragon 8 Elite, Adreno 830, N+ Turnip V8); referência anterior AYN Odin 2 (Adreno 740, Turnip). Versões 1.0.4 (v262144) e 1.0.3 (v196608) registradas com decodificador LZ5 embarcado. |
| FINAL FANTASY RESONANCE | 1.0.1 | v65536 Lenovo Legion Y700 TB322FC (Snapdragon 8 Elite, Adreno 830, Android 16) |
| FINAL FANTASY RESONANCE (Asian release) | 1.0.1 | v65536 Lenovo Legion Y700 TB321FU (Snapdragon 8 Gen 3, Adreno 750, Android 16) |
| Fire Emblem Engage | 2.0.0 | v327680 AYN Thor (Snapdragon 8 Gen 2, Adreno 740, Android 13) |
| Fire Emblem: Three Houses | 1.2.0 | v327680 Lenovo Legion Y700 TB322FC (Snapdragon 8 Elite, Adreno 830, Android 16) |
| FM24 Touch | 1.0.1 | v65536 Lenovo Legion Y700 TB322FC (Snapdragon 8 Elite, Adreno 830, Android 16) |
| Football Manager 26 Touch | 1.0.2 | v131072 Lenovo Legion Y700 TB322FC (Snapdragon 8 Elite, Adreno 830, Android 16) |
| Graveyard Keeper 2 | 1.0.4 | v262144 Lenovo Legion Y700 TB322FC (Snapdragon 8 Elite, Adreno 830, Android 16) |
| Hades II | 1.0.141667, 0.0.126424 | v655360 Lenovo Legion Y700 TB322FC (Snapdragon 8 Elite, Adreno 830, Android 16) |
| Hollow Knight: Silksong | 1.0.30000 | v655360 Lenovo Legion Y700 TB322FC (Snapdragon 8 Elite, Adreno 830, Android 16) |
| Kirby and the Forgotten Land | 1.1.0 | v65536 AYN Thor (Snapdragon 8 Gen 2, Adreno 740, Android 13) |
| Kirby’s Return to Dream Land Deluxe | 1.0.0 | v0 AYN Thor (Snapdragon 8 Gen 2, Adreno 740, Android 13) |
| Layton's Mystery Journey: Katrielle and the Millionaires' Conspiracy DX+ | 1.1.0 | v65536 iQOO 9 V2171A (Snapdragon 8 Gen 1, Adreno 730, Android 15) |
| Lonely Mountains: Downhill | 1.0.5 | v0 Retroid Pocket 6 (QCS8550, Adreno 740, Android 13); PurpleVK-public git-62ac221a33 |
| Mario vs. Donkey Kong | 1.0.1 | v65536 Lenovo Legion Y700 TB322FC (Snapdragon 8 Elite, Adreno 830, Android 16) |
| MEGAMAN BATTLE NETWORK LEGACY COLLECTION Vol.1 | 1.0.2 | v131072 (1.0.2) AYN Odin 2 (QCS8550, Adreno 740, Android 13, Turnip), 2026-11-14 |
| MEGAMAN BATTLE NETWORK LEGACY COLLECTION Vol.2 | 1.0.3 | v196608 (1.0.3) AYN Odin 2 (QCS8550, Adreno 740, Android 13, Turnip), 2026-11-13 |
| Metroid Dread | 2.1.0 | v327680 Lenovo Legion Y700 TB322FC (Snapdragon 8 Elite, Adreno 830, Android 16) |
| Monster Hunter Rise | 16.0.2 | 16.0.2 (início de gameplay; criado do zero no celular) — Samsung Galaxy S25 Ultra (SM-S938B, Snapdragon 8 Elite, Adreno 830, N+ Turnip V8) |
| NEO: The World Ends with You | 1.03 | v196608 Lenovo Legion Y700 TB322FC (Snapdragon 8 Elite, Adreno 830, Android 16) |
| NieR:Automata The End of YoRHa Edition (Asia) | 1.0.2, 1.0.3 | v65536 (1.0.2, no DLC) Samsung Galaxy S25 Ultra (Snapdragon 8 Elite, Adreno 830, Android 17, Turnip V9); City Ruins exterior at 29.7-30.0 fps; prologue lighting pending |
| NOBUNAGA'S AMBITION: Shinsei | 1.0.1 | v65536 Lenovo Legion Y700 TB321FU (Snapdragon 8 Gen 3, Adreno 750, Android 16) |
| OCTOPATH TRAVELER 0 | 1.0.5 | v327680 AYN Thor (Snapdragon 8 Gen 2, Adreno 740, Android 13) |
| Paper Mario: The Origami King | 1.0.1 | v65536 Lenovo Legion Y700 TB322FC (Snapdragon 8 Elite, Adreno 830, Android 16) |
| Picross S＋ | 1.0.1 | v65536 Retroid Pocket 6 (Adreno 740, Android 13); PurpleVK-public git-62ac221a33 |
| Pokémon Brilliant Diamond | 1.3.0 | v393216 AYN Thor (Snapdragon 8 Gen 2, Adreno 740, Android 13) |
| Pokémon Legends: Arceus | 1.1.1 | v262144 AYN Thor (Snapdragon 8 Gen 2, Adreno 740, Android 13) |
| Pokémon Legends: Z-A | 2.0.2 | v393216 Lenovo Legion Y700 TB322FC (Snapdragon 8 Elite, Adreno 830, Android 16) |
| Pokémon Mystery Dungeon Rescue Team DX | 1.0.2 | 1.0.2 AYN Odin 2 (Adreno 740, Turnip) |
| Pokémon Scarlet | 4.0.0, 1.0.0 | 1.0.0 e 4.0.0 (com mods) — Samsung Galaxy S25 Ultra (SM-S938B, Snapdragon 8 Elite, Adreno 830) |
| Pokémon Shield | 1.3.2 | v458752 AYN Odin 2 (Snapdragon 8 Gen 2, Adreno 740, Android 13) |
| Pokémon Shining Pearl | 1.3.0 | 1.3.0 (início de gameplay) — Samsung Galaxy S25 Ultra (SM-S938B, Snapdragon 8 Elite, Adreno 830, N+ Turnip V8) |
| Pokémon Sword | 1.3.2 | v458752 AYN Odin 2 (Snapdragon 8 Gen 2, Adreno 740, Android 13) |
| Pokémon Violet | 4.0.0 | 4.0.0 AYN Odin 2 (Adreno 740, Android 13, Turnip) |
| Rhythm Heaven Groove | 1.0.0 | v0 Xiaomi 15 (Snapdragon 8 Elite, Adreno 830, Android 16) |
| ROMANCE OF THE THREE KINGDOMS XIV | 1.1.1 | v786432 Xiaomi 2410DPN6CC haotian (Snapdragon 8 Elite, Adreno 830, Android 16) |
| South Park™: The Stick Of Truth™ | 1.0.0 | v0 Xiaomi Pad 5 21051182G (Snapdragon 860, Adreno 640, Android 13) |
| Super Mario 3D World + Bowser's Fury | 1.2.2 | v262144 AYN Thor (Snapdragon 8 Gen 2, Adreno 740, Android 13) |
| Super Mario Bros. Wonder | 1.0.0, 1.2.1 | v327680 Lenovo Legion Y700 TB322FC (Snapdragon 8 Elite, Adreno 830, Android 16) |
| Super Mario Odyssey | 1.4.1 | v393216 Lenovo Legion Y700 TB322FC (Snapdragon 8 Elite, Adreno 830, Android 16) |
| Super Robot Wars 30 | 1.2.3 | v655360 Lenovo Legion Y700 TB321FU (Snapdragon 8 Gen 3, Adreno 750, Android 16) |
| Tales of Berseria Remastered (Asia) | 1.0.5 | v262144 (1.0.5) Sony XQ-DQ72 (Adreno 740) and OnePlus 15 (Snapdragon 8 Elite Gen 5) |
| Tales of Eternia Remastered | 2.0.0 | v65536 Lenovo Legion Y700 TB322FC (Snapdragon 8 Elite, Adreno 830, Android 16) |
| The Legend of Zelda: Breath of the Wild | 1.9.0, 1.6.0 | 1.6.0 e 1.9.0 (com mods) — Samsung Galaxy S25 Ultra (SM-S938B, Snapdragon 8 Elite, Adreno 830, N+ Turnip V8) |
| The Legend of Zelda: Echoes of Wisdom | 1.1.0 | v196608 Retroid Pocket 6 (Adreno 740, PurpleVK) |
| The Legend of Zelda: Link's Awakening | 1.1.0 | v131072 Lenovo TB323FU (Snapdragon 8 Elite Gen 5, Adreno 840, Android 16) |
| The Legend of Zelda: Tears of the Kingdom | 1.4.3, 1.2.1 | 1.2.1 e 1.4.3 (com mods) — Samsung Galaxy S25 Ultra (SM-S938B, Snapdragon 8 Elite, Adreno 830, N+ Turnip V8) |
| The World Ends with You -Final Remix- | 1.0.0 | v0 Lenovo Legion Y700 TB322FC (Snapdragon 8 Elite, Adreno 830, Android 16) |
| Tomodachi Life: Living the Dream | 1.0.4 | v262144 Lenovo Legion Y700 TB322FC (Snapdragon 8 Elite, Adreno 830, Android 16) |
| Toy Story 3 Complete Edition | 1.0.3 | 1.0.3 (v196608) — gameplay fluido, sem falha visual observada no Samsung Galaxy S25 Ultra (SM-S938B, Snapdragon 8 Elite, Adreno 830), port criado no Windows Dev. Referência NX2Android: Samsung Galaxy S23 Ultra SM-S918B (Snapdragon 8 Gen 2, Adreno 740, Android 17). |
| Ultra Kaiju Monster Rancher | 1.0.1 | v0 AYN Odin 2 (Snapdragon 8 Gen 2, Adreno 740, Turnip driver), tutorials and battles |
| UNDER NIGHT IN-BIRTH Exe:Late[cl-r] | 1.0.3 | v131072 Lenovo Legion Y700 TB322FC (Snapdragon 8 Elite, Adreno 830, Android 16) |
| UNDER NIGHT IN-BIRTH II Sys:Celes | 1.42 | v1179648 Lenovo Legion Y700 TB322FC (Snapdragon 8 Elite, Adreno 830, Android 16) |
| Unpacking | 2.01 | v327680 Lenovo Legion Y700 TB322FC (Snapdragon 8 Elite, Adreno 830, Android 16) |
| Untitled Goose Game | 1.1.2, 1.0.0 | v458752 Lenovo Legion Y700 TB322FC (Snapdragon 8 Elite, Adreno 830, Android 16) |
| Viractal | 1.4.5 | v131072 Lenovo Legion Y700 TB322FC (Snapdragon 8 Elite, Adreno 830, Android 16) |
| Xenoblade Chronicles 3 | 2.2.0 | v655360 (2.2.0, no DLC) Samsung Galaxy S25 Ultra (Snapdragon 8 Elite, Adreno 830, Android 17, Turnip V9); Everblight Plain and Colony 9, 30 min; earlier intermittent flashes in cutscenes/dialogue |
| Xenoblade Chronicles X: Definitive Edition | 1.0.2 | 1.0.2 (início de gameplay; criado do zero no celular) — Samsung Galaxy S25 Ultra (SM-S938B, Snapdragon 8 Elite, Adreno 830, N+ Turnip V8) |
| Xenoblade Chronicles: Definitive Edition | 2.0.0 | v262144 AYN Odin 2 (Snapdragon 8 Gen 2, Adreno 740, Android 13); Turnip (vulkan.ad07xx.so) |
| 歧路旅人0 OCTOPATH TRAVELER 0 | 1.0.5 | v327680 Xiaomi 23117RK66C (Android 16) |

## Experimentais (2)

| Jogo | Title ID | Versões de referência | Registro de teste |
| --- | --- | --- | --- |
| Hogwarts Legacy | `0100F7E00C70E000` | 1.0.5, 1.0.0 | v327680 (1.0.5, no DLC), Samsung Galaxy S25 Ultra (Snapdragon 8 Elite, Adreno 830, Turnip V9). Opening cave reached with the Windows-built port. Lighting artifacts on hair, coat and arch. On-device preparation pending. |
| Tales of Berseria Remastered | `0100E0D01F224000` | 1.0.5 | v262144 (1.0.5), Windows Dev APK and data verified, no DLC. Standalone Android creation and gameplay pending. |
