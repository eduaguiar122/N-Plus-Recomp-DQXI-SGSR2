# Kit do celular (Termux)

Ferramentas para instalar o motor SGSR 2 no port do DQXI S feito pelo N+ Recomp, testar e voltar, tudo pelo Termux com a depuração
por Wi-Fi do próprio aparelho. Não precisa de PC nem de root.

| Arquivo | Para quê |
|---|---|
| `dqxi_sgsr2.sh` | O kit: conversa com o adb e chama o resto. `bash dqxi_sgsr2.sh` sem argumento mostra a ajuda. |
| `dqxi_sgsr2_apk.py` | Gera e confere os APKs (`inspect`, `build`, `preflight`, `check-host`). Só biblioteca padrão do Python. |
| `axml_edit.py` | Leitor estrito do manifesto binário e o editor do `android:debuggable` |
| `nplus_apk/` | Empacotador e assinador do N+ 3.7.6, sem nenhuma mudança (MIT) |
| `dqxi_bench_parse.py` | Leitor do log da medição (`bench`) |
| `dqxi_pacote.py` | Junta os logs e medições num `.txt` e num `.zip` em Downloads (`pacote`), só os arquivos da lista: nunca a chave, saves, APKs, logcat ou o endereço do adb |
| `dqxi_vetores.py` | Analisador do censo dos vetores de movimento (`vetores-capturar`, motor rev .5): diz se o jogo grava um alvo de velocidade que o SGSR 2 possa ler |
| `dqxi_gfxr_diag.py` | Diagnóstico da captura GFXReconstruct (`gfxr-diagnostico`, `gfxr-desligar`): do logcat só as linhas do jogo (gráficos e quedas), o log da camada e um resumo |

## Instalar o kit

```bash
pkg install android-tools python git
```

```bash
termux-setup-storage
```

```bash
git clone --depth 1 -b dqxi/sgsr2-debuggable https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2 ~/dqxi-kit
```

```bash
cd ~/dqxi-kit/sgsr2/device
```

Para atualizar depois (faça isto antes de cada sessão de teste):

```bash
git -C ~/dqxi-kit pull
```

## Ligar o adb no próprio celular

1. Abra *Configurações → Opções do desenvolvedor → Depuração por Wi-Fi*, ligue e toque em *Parear dispositivo com código*.
2. Com a tela dividida com o Termux, use a porta e o código dessa janela:
   ```bash
   adb pair 127.0.0.1:PORTA_DO_PAREAMENTO CODIGO
   ```
3. Use a porta mostrada na tela principal da Depuração por Wi-Fi, que é outra:
   ```bash
   adb connect 127.0.0.1:PORTA_DA_CONEXAO
   ```

O kit recusa trabalhar com mais de um aparelho. O mesmo celular listado duas vezes (localhost e mDNS) conta como um.

## Comandos

| Comando | O que faz | Muda algo no celular? |
|---|---|---|
| `identidade` | Aparelho, Android, ABI, pacote, versões, Title ID e hashes do APK, do motor, do certificado e do `classes.dex`; debuggable no manifesto e no Android | não |
| `estado` | Resumo rápido, linhas do `env.txt` e opções salvas | não |
| `motor <artefato.zip>` | Importa o motor baixado do GitHub Actions e confere hashes, marcas e recibo | não |
| `copiar-apk` | Copia o APK instalado para `~/dqxi-sgsr2/apk`, conferindo o hash no aparelho | não |
| `chave` | Procura em Downloads/Documents o arquivo de assinaturas do N+ que tem a chave do port copiado (só mostra o caminho) | não |
| `preparar [chave] [motor]` | Gera `dqxi-sgsr2.apk` e `dqxi-restore.apk`; sem argumentos usa a chave achada e o último motor importado | não |
| `preparar-diag [chave] [motor]` | O mesmo, com `dqxi-sgsr2-debuggable.apk` | não |
| `instalar [apk]` | Compara com o instalado, pede confirmação, `adb install -r`, confere depois; sem nome, o APK gerado mais recente | **sim** (instala por cima, mantém os dados) |
| `restaurar [apk]` | Instala o `dqxi-restore.apk` mais novo, com as mesmas conferências | **sim** |
| `depuracao` | `run-as <pacote> id` e a lista de nomes da pasta privada | não |
| `backup-dados` | Copia a pasta privada do jogo (só leitura, exige o APK debuggable) | não |
| `logcat [linhas]` | Copia o logcat (do jogo, se aberto) | não |
| `diag-ligar` / `diag-desligar`, `varredura-*`, `relogio-*` | Chaves de diagnóstico no `env.txt`, sempre com backup | **sim** (`env.txt`) |
| `restaurar-env [ultimo]` | Volta o `env.txt` ao original | **sim** (`env.txt`) |
| `vetores-ligar` / `vetores-desligar` | Censo dos vetores de movimento e varredura larga das variáveis de console no `env.txt`, com backup (jogo fechado) | **sim** (`env.txt`) |
| `vetores-capturar [segundos]`, `vetores-relatorio [pasta]` | Com o jogo aberto: cria `mv_capturar` na pasta do jogo (o motor apaga ao ver), copia o trecho do log e as imagens de 2 canais para `~/dqxi-sgsr2/vetores/<data>` e dá o veredito | só o arquivo de pedido |
| `gfxr-instalar [zip]` | Tira o `tools/replay-debug.apk` do zip Android oficial do GFXReconstruct (Downloads), confere o pacote `com.lunarg.gfxreconstruct.replay` e a camada arm64, pede confirmação, `adb install -g -t -r` | **sim** (um app separado; o jogo não muda) |
| `gfxr-ligar` / `gfxr-desligar` | Com o jogo fechado: guarda as 4 configurações `gpu_debug` do Android (com hash), liga a camada só para o jogo (rastreio de memória `userfaultfd`, que não disputa o tratador de SIGSEGV do N+; log da camada em `gfxr-log.txt`) / guarda o diagnóstico, devolve os valores de antes e limpa as propriedades `debug.gfxrecon.*` | **sim** (configurações de depuração da GPU) |
| `gfxr-diagnostico` | Guarda em `~/dqxi-sgsr2/gfxr/<data>/` só as linhas do jogo no logcat (`dqxi_gfxr_diag.py`), o log da camada, o fim do log do motor e um resumo (entra no `pacote`) | não |
| `gfxr-capturar [segundos]` | Com o jogo aberto: puxa o gatilho (2 quadros) e espera o `.gfxr` parar de crescer; a captura fica na pasta do jogo | só as propriedades `debug.gfxrecon.*` |
| `log`, `bench` | Logs do jogo e medição | não |
| `pacote` | Junta todos os logs e medições em `Downloads/dqxi-logs-<data>.txt` (relatório para mandar) e `.zip` (arquivos completos) | não (só escreve em Downloads) |

Sequência sem nada para trocar (cada linha é um comando; rode dentro de `~/dqxi-kit/sgsr2/device`):

```bash
bash dqxi_sgsr2.sh identidade
```
```bash
bash dqxi_sgsr2.sh motor ~/storage/downloads/dqxi-sgsr2-engine-6ea610d87ef32a976043b4022ca78777cfa8d09f.zip
```
```bash
bash dqxi_sgsr2.sh copiar-apk
```
```bash
bash dqxi_sgsr2.sh chave
```
```bash
bash dqxi_sgsr2.sh preparar-diag
```
```bash
bash dqxi_sgsr2.sh instalar
```

**A chave do port** é a do criador do N+ que gerou o port. O criador no celular (`org.nx2a.builder.<…>`) guarda as chaves em
`Android/media/<pacote do criador>/keys/<sha256 do certificado>.json`. O `chave` procura lá e, se o Termux não conseguir ler essa pasta,
**copia** o arquivo pelo adb para `~/dqxi-sgsr2/chaves` (pasta 700, arquivo 600). O original não é movido nem trocado. Não use gerenciador
de arquivos para "substituir" nada nessa pasta: se a chave for sobrescrita, o port nunca mais aceita atualização. No computador, use
"Assinaturas dos seus jogos" > "Exportar a selecionada…". O `N-Plus-Recomp-completo.json` da pasta de saída do port **não** é a chave: ele só marca que a
preparação terminou. A chave é privada: deixe o arquivo só no celular.

Nos textos de ajuda, `<algo>` é só um exemplo de nome: nunca digite os sinais `<` e `>` (o bash os entende como "ler/gravar arquivo").

Tudo o que o kit grava fica em `~/dqxi-sgsr2` (relatórios, cópias, backups e logs). Nada é enviado para fora do celular.

## Regras do kit

- Nunca desinstala, nunca usa root, nunca mexe em saves, RomFS, mods, tradução, driver ou chaves.
- Só aceita a chave que assinou o port instalado e nunca cria uma.
- Recusa quando:
  - o jogo está aberto;
  - há mais de um aparelho;
  - o modelo ou a ABI não confere;
  - o certificado, o pacote, o Title ID ou a versão do jogo não são os do instalado;
  - o `versionCode` não é maior (igual: o APK saiu da mesma cópia do port que o instalado; a saída é `restaurar`, `copiar-apk`, `preparar`, `instalar`);
  - o motor não tem as marcas do SGSR 2 e do perfil do DQXI.
- Se o Android recusar a assinatura, a mensagem é: **não desinstale o jogo**.

Roteiro do primeiro teste real e restauração: `../reports/2026-12-09/DEBUGGABLE_APK_AND_DEVICE_TEST_AUDIT.md`, seções 7–9.

Para comparar 30 FPS originais com a interpolação por câmera e profundidade, o motor .7 inclui os comandos `teste30 original` e `teste30 interpolado`. [Instalação por Wi-Fi e teste de cinco minutos](../handoff/2026-12-10/INTERPOLACAO-30-60.md)
