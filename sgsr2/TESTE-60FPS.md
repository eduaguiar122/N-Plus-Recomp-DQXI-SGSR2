# Teste no celular: 60 FPS, resolução e SGSR 2 (DQXI S, N+ 3.7.6)

Guia para quem não é técnico. Cada passo diz o que fazer e o que deve aparecer. Nenhum passo apaga save, tradução, mods ou RomFS.
Os comandos são digitados no **Termux**, dentro da pasta `sgsr2/device` deste repositório (veja "Antes de começar").

Nada aqui foi medido ainda no S24 Ultra. Este guia serve para medir. Os números só valem depois que a matriz do fim estiver preenchida.

---

## O que vamos descobrir

As seis perguntas da missão e de onde sai cada resposta:

| Pergunta | Resposta sai de |
| --- | --- |
| 1. Quanto a GPU economiza com resolução menor? | coluna `gpu_ms` de B comparada com C e C2, junto com `scene_mean_pct` (quantos % dos pixels a cena usou) |
| 2. Quanto o SGSR 2 adiciona? | coluna `sgsr2_gpu` (tempo dos passes, medido na GPU) e `gpu_ms` de D menos C2 |
| 3. O total fica menor que o economizado? | `gpu_ms` de D comparada com B |
| 4. A imagem fica boa? | fotos de tela no mesmo lugar (B, C2, D) e um trecho andando para ver rastros (ghosting) |
| 5. Chega perto de 60 FPS reais? | coluna `fps` e `low1` (1% low) de D e E |
| 6. Há gargalo de CPU ou replay? | se `fps` < 60 com `gpu_ms` abaixo de ~14 ms e `replay_ms`/`work_p95` altos, o limite é CPU/replay, não GPU |

## Dois motores, duas séries

1. **Motor oficial do N+ 3.7.6** (o que já está instalado). Ele tem recursos que o código publicado do N+ não tem: a "Resolução 3D" que
   realmente reduz a cena e a resolução dinâmica guiada pelo próprio motor. Para "60 FPS + resolução menor" **sem SGSR 2**, ele é o melhor
   ponto de partida e não exige instalar nada.
2. **Motor SGSR 2 rev .3** (`nplus-3.7.6-2026-12-09.3`, SHA-256 `3e7eeec9…`, veja `EVIDENCIAS.md`). Feito a partir do código publicado.
   Traz o SGSR 2, os orçamentos da resolução dinâmica do próprio jogo ajustados ao FPS e a página "60 FPS e resolução". **Não tem** a
   "Resolução 3D" do motor oficial: nele, as linhas "Resolução 3D" e "Resolução dinâmica" do N+ não fazem nada no DQXI. A resolução é
   reduzida pela resolução dinâmica do próprio jogo (Unreal Engine).

## Antes de começar (uma vez só)

1. **Save:** no menu do N+, *Saves e cópias de segurança → Exportar cópia do save*.
2. **LSFG desligado** em todas as medições (geração de quadros mascara o FPS real).
3. **Termux pronto**: `pkg install android-tools python coreutils`, depuração Wi-Fi pareada com o próprio aparelho, e esta pasta copiada
   para o celular (o `README.md` desta pasta explica). Confira:
   ```bash
   bash dqxi_sgsr2.sh estado
   ```
   Deve mostrar o pacote do DQXI, a versão e o motor instalado.
4. **Ligue a medição de tempo do SGSR 2** (só escreve no log; deixa ligada a matriz inteira, para todas as rodadas ficarem iguais):
   ```bash
   bash dqxi_sgsr2.sh diag-ligar
   ```
5. **Escolha a cena de teste e use sempre a mesma**: uma cidade grande, de dia, com o personagem parado e a câmera sem mexer. Salve o jogo
   bem ali, para voltar ao mesmo ponto em todas as rodadas.

## Como fazer cada rodada

1. Ajuste o menu como a linha da tabela pede (o menu do N+ abre no botão de menu do jogo).
2. Se mudou o **Modo 60 FPS**, feche o jogo por completo e abra de novo (a página mostra "Reinicie o jogo").
3. Carregue o save da cena de teste. Pare o personagem. Espere 20 segundos.
4. No Termux (alterne pelo botão de apps recentes, em tela dividida ou em janela flutuante, para o jogo continuar rodando na frente):
   ```bash
   bash dqxi_sgsr2.sh bench B-60-orig 120
   ```
   Troque `B-60-orig` pelo rótulo da linha. Durante os 120 segundos, **não mexa no jogo**. No fim aparece um resumo e uma linha nova em
   `~/dqxi-sgsr2/bench/matriz.tsv`.
5. Tire uma foto de tela do jogo (Power + Volume para baixo) nas rodadas B, C2 e D, no mesmo enquadramento.
6. **Descanso térmico:** feche o jogo e espere 3 minutos com a tela apagada antes da próxima rodada. Mantenha sempre a mesma condição de
   carregamento (sempre na tomada ou sempre fora dela).

Se o `bench` disser que não achou linhas `[pace]` ou `scene:`, a rodada foi curta demais ou o jogo estava num menu. Repita com 180 s.

## Série O: motor oficial (fazer primeiro)

| Rótulo | Limite de FPS | Resolução 3D | Resolução dinâmica | SGSR 2 |
| --- | --- | --- | --- | --- |
| `O-A-30-100` | 30 | 100% | desligada | (não existe) |
| `O-B-60-100` | 60 | 100% | desligada | (não existe) |
| `O-C-60-75` | 60 | 75% (ou a escala mais próxima que o menu oferecer) | desligada | (não existe) |
| `O-E-60-din` | 60 | 100% | ligada | (não existe) |

No motor oficial, as colunas `scene_*` e `sgsr2_gpu` ficam vazias (essas linhas de log só existem no rev .3). Nos rótulos, a resolução
real da cena vale o que o menu mostrar.

## Série S: motor rev .3

Instalar e voltar: veja o `README.md` desta pasta (`preparar` gera `dqxi-sgsr2.apk` e o `dqxi-restore.apk` de volta).
No rev .3 as linhas novas ficam em **Gráficos avançados**, porque o menu Java do port não é trocado:
- *60 FPS e resolução* → **Modo 60 FPS**, **Resolução dinâmica do jogo**;
- *SGSR 2 (upscaler temporal)* → **SGSR 2**.

| Rótulo | Modo 60 FPS | Resolução dinâmica do jogo | SGSR 2 | Equivale na matriz da missão |
| --- | --- | --- | --- | --- |
| `A-30-orig` | Desligado (30 FPS) | Original do jogo | Desligado | A (30, 100%, original) |
| `B-60-orig` | Ligado (60 FPS) | Original do jogo | Desligado | B (60, ~100%, original) |
| `C-60-ajust` | Ligado | Ajustada ao FPS | Desligado | C (60, reduzida, upscaler do próprio jogo) |
| `C2-60-leve30` | Ligado | Mais leve (-30%) | Desligado | C, mais reduzida |
| `D-60-leve30-sgsr2` | Ligado | Mais leve (-30%) | Ligado | D (60, reduzida, SGSR 2) |
| `E-60-ajust-sgsr2` | Ligado | Ajustada ao FPS | Ligado | E (60, dinâmica, SGSR 2) |
| `F-30-leve30-sgsr2` | Desligado | Mais leve (-30%) | Ligado | F (30, reduzida, SGSR 2) |

O que conferir na página *60 FPS e resolução* durante a rodada:
- **Orçamento:** com "Ajustada ao FPS" a 60 FPS deve mostrar `16.5/15.0/17.5/14.0 ms (jogo 33/30/35/28)`. Os valores do jogo vêm do
  relato do Peanuts; se aparecerem outros, anote (o motor usa os que leu). Se mostrar "recusado
  (estrutura diferente)", o motor não reconheceu a memória do jogo e não escreveu nada (seguro). Anote e avise.
- **Cena:** `Cena: 1280x720 de 1600x900 (64%)`, por exemplo. É a resolução real da cena 3D naquele momento.

Uma resolução fixa mais baixa (por exemplo, 67% sempre) não existe no rev .3: o código publicado do N+ não tem o escalonamento da cena do
motor oficial, e o piso da resolução dinâmica do jogo não foi localizado com segurança. Para procurar esse piso (só leitura):
```bash
bash dqxi_sgsr2.sh varredura-ligar
```
Abra o jogo, carregue a cena, feche, rode `bash dqxi_sgsr2.sh log` e depois `bash dqxi_sgsr2.sh varredura-desligar`. A lista vai para o
log (`fps-resolucao.txt`).

## Teste extra: relógio da GPU (A/B)

O rev .3 passou a converter o tempo da GPU com o relógio do perfil do DQXI (614,4 MHz). Antes, o código publicado usava 19,2 MHz, e a
resolução dinâmica do jogo via a GPU 32× mais rápida do que é (INFERIDO). Para comprovar no aparelho:
```bash
bash dqxi_sgsr2.sh relogio-antigo
```
Rode `B-60-orig-relogio19` e `C-60-ajust-relogio19`. Depois volte:
```bash
bash dqxi_sgsr2.sh relogio-perfil
```
Se com o relógio antigo a coluna `scene_changes` ficar em zero e com o do perfil ela mudar, a correção está comprovada.

## Depois da matriz

1. Feche o jogo e desligue o diagnóstico:
   ```bash
   bash dqxi_sgsr2.sh diag-desligar
   ```
2. Se quiser o `env.txt` exatamente como era:
   ```bash
   bash dqxi_sgsr2.sh restaurar-env
   ```
3. Mande `~/dqxi-sgsr2/bench/matriz.tsv`, as pastas das rodadas (cada uma tem `resultado.txt`, `amostras.tsv`, `config.txt`,
   `log-trecho.txt`) e as fotos de tela. **O `log-trecho.txt` fica só com você** se preferir: o `resultado.txt` e a matriz já trazem os
   números. Nenhum desses arquivos vai para o GitHub.

## Colunas da matriz

| Coluna | O que é |
| --- | --- |
| `fps` | média das linhas `[pace]` (quadros reais apresentados pelo jogo) |
| `frame_mean`, `frame_p50`, `frame_p95`, `frame_p99` | tempo de quadro em ms (linhas `[nvn] timing` e `frame interval`) |
| `low1` | 1% low = 1000 / pior p99 da rodada |
| `work_p50`, `work_p95` | tempo de CPU do quadro (`[pace]`) |
| `gpu_ms`, `gpu_p50`, `gpu_p95`, `gpu_busy_ms` | tempo de GPU por quadro |
| `replay_ms`, `submit_ms` | custo do replay Vulkan e do envio |
| `scene_min`, `scene_max`, `scene_alloc`, `scene_mean_pct`, `scene_changes` | resolução real da cena (só rev .3) |
| `sgsr2`, `sgsr2_gpu` | SGSR 2 ligado e tempo dos passes na GPU (só rev .3 com `diag-ligar`) |
| `maxfps`, `tick_mhz`, `budget_pref`, `budget_ms` | meta de FPS, relógio da GPU e orçamentos usados |
| `gpu_mhz`, `gpu_busy`, `cpu_big_mhz`, `bat_start`, `bat_end`, `thermal_max` | frequências, ocupação, temperatura da bateria e estado térmico (amostras a cada 5 s) |
