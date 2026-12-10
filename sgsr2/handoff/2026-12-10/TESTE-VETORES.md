# Teste dos vetores de movimento no S24 Ultra (motor `.5`)

O que falta para o SGSR 2 completo é saber se o DQXI S grava os **vetores de movimento dos objetos** (o alvo de velocidade da
Unreal 4.18, formato R16G16). Este teste responde isso direto do jogo, no próprio celular, sem PC. É o único teste agora: as
rodadas de desempenho do `.4` ficam para depois.

O motor `nplus-3.7.6-2026-12-10.5` é o `.4` mais o censo. O censo só lê: não muda a imagem, o save nem o jogo, e vem desligado.

## 0. Preparar (uma vez)

1. No N+: *Saves e cópias de segurança → Exportar cópia do save*.
2. Atualize o kit (precisa de internet no Termux):
   ```bash
   git -C ~/dqxi-kit pull --ff-only
   ```
3. Baixe pelo navegador o artefato `dqxi-sgsr2-engine-cc90746b6b7381f25116aa46100f6fa9169825ba`
   ([execução do workflow](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/actions/runs/48529507353), disponível até
   24/12; motor instalável `libdmhost.so` SHA-256 `859c549d7c67dd81d2f092f092fe5768edd38bfdb5dda413a7ed01bc8421f6b7`, patch
   `40143e54…`, revisão `nplus-3.7.6-2026-12-10.5`). Depois, em `~/dqxi-kit/sgsr2/device`:
   ```bash
   bash dqxi_sgsr2.sh motor ~/storage/downloads/dqxi-sgsr2-engine-cc90746b6b7381f25116aa46100f6fa9169825ba.zip
   ```
   Com um motor SGSR 2 de antes instalado (o `versionCode` precisa subir), volte ao original e copie o APK de novo, com o jogo
   fechado:
   ```bash
   bash dqxi_sgsr2.sh restaurar
   ```
   ```bash
   bash dqxi_sgsr2.sh copiar-apk
   ```
   ```bash
   bash dqxi_sgsr2.sh preparar-diag
   ```
   ```bash
   bash dqxi_sgsr2.sh instalar
   ```

## 1. Ligar o censo (jogo fechado)

```bash
bash dqxi_sgsr2.sh vetores-ligar
```

## 2. Capturar

1. Abra o jogo, carregue o save e vá para uma **cidade com gente andando** (ou campo aberto com monstros se mexendo). Menu do
   SGSR 2 como você costuma usar.
2. Volte ao Termux e rode:
   ```bash
   bash dqxi_sgsr2.sh vetores-capturar
   ```
3. Quando aparecer **VOLTE AO JOGO AGORA**, volte ao jogo e ande com o personagem **girando a câmera**, sem abrir menus, por uns
   30 segundos. O motor captura 3 quadros de 4 a 8 s depois de o jogo voltar à tela.
4. Volte ao Termux: o comando mostra o **VEREDITO**. Se disser *CAPTURA INCOMPLETA* ou *VAZIO*, repita o passo 2 (pode repetir
   quantas vezes quiser com o jogo aberto).

O que fica no celular: `~/dqxi-sgsr2/vetores/<data>/` com o trecho do log, a lista das variáveis do jogo, o relatório e as imagens
de 2 canais (as imagens nunca vão para o pacote).

## 3. Fim

Feche o jogo e rode:
```bash
bash dqxi_sgsr2.sh vetores-desligar
```
```bash
bash dqxi_sgsr2.sh pacote
```

Mande o `dqxi-logs-<data>.txt` de Downloads. Para voltar ao motor original a qualquer momento: `bash dqxi_sgsr2.sh restaurar`.

## O que cada veredito quer dizer

| Veredito | Próximo passo |
|---|---|
| VETORES DE MOVIMENTO DO JOGO ENCONTRADOS | O motor `.6` passa a entregar esse alvo ao SGSR 2 (hoje ele só reprojeta pela câmera). |
| O JOGO NÃO GERA VETORES DE MOVIMENTO NESTA CONFIGURAÇÃO | O motor `.6` liga o passe de velocidade da própria Unreal por uma variável de console do jogo, achada nesta mesma captura e conferida pelo tipo do objeto e pelo texto de ajuda; depois, uma captura igual a esta confirma. |
| ALVO DE VETORES ENCONTRADO, MAS VAZIO | Repetir com personagens andando na tela. |
| ALVO DE 2 CANAIS, MAS NÃO PARECE A VELOCIDADE | Análise do relatório (tamanho e quem lê o alvo). |
| CAPTURA INCOMPLETA | Repetir o passo 2 com o jogo na tela. |

Classes: o veredito vem do log do aparelho (COMPROVADO_DEVICE quando a captura está completa); a conversão em pixels usa a
codificação da Unreal 4.18 (INFERIDO). Antes deste teste, o resultado é PENDENTE.
