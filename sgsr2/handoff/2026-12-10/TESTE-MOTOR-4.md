# Teste do motor `.4` no S24 Ultra (roteiro curto)

Motor `nplus-3.7.6-2026-12-10.4`: o patch da auditoria do Codex mais a checagem de formato do blit. Tudo o que é novo vem
**desligado**: sem o comando `ensaio`, o jogo roda como no `.3`. Protocolo completo (rodadas A–L):
[CODEX_DEEP_AUDIT.md](../../reports/2026-12-10/CODEX_DEEP_AUDIT.md).

## 0. Preparar (uma vez)

1. No N+: *Saves e cópias de segurança → Exportar cópia do save*.
2. Atualize o kit (precisa de internet no Termux):
   ```bash
   git -C ~/dqxi-kit pull --ff-only
   ```
3. Baixe pelo navegador o artefato `dqxi-sgsr2-engine-dbbba18c55cf3bdaf9ffb371a89567afbd27f281`
   ([execução do workflow](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/actions/runs/48523262086), disponível até
   24/12; motor instalável `libdmhost.so` SHA-256 `45f624ce0ecb053682f2b047bb23ff095ee669e20d019d31e60c8ffd986c128c`, patch
   `9c2b60ec…`, revisão `nplus-3.7.6-2026-12-10.4`). Depois, em
   `~/dqxi-kit/sgsr2/device`:
   ```bash
   bash dqxi_sgsr2.sh motor ~/storage/downloads/dqxi-sgsr2-engine-<commit>.zip
   ```
   ```bash
   bash dqxi_sgsr2.sh preparar-diag
   ```
   ```bash
   bash dqxi_sgsr2.sh instalar
   ```
4. Abra o jogo uma vez, feche e confira se o log mostra `hook nplus-3.7.6-2026-12-10.4`:
   ```bash
   bash dqxi_sgsr2.sh log
   ```
5. Medição do tempo de CPU (só mede, fica ligada em todas as rodadas):
   ```bash
   bash dqxi_sgsr2.sh ensaio cpu 1
   ```

## 1. Regras de cada rodada

- Celular frio: 10 minutos parado, fora da capa, antes de cada rodada.
- Menu: SGSR 2 ligado, resolução **Ajustada ao FPS**, 60 FPS. Mude **só uma coisa** por rodada.
- `ensaio` só com o jogo **fechado**. Para desfazer só a última mudança: `bash dqxi_sgsr2.sh restaurar-env ultimo`.
- Abra o jogo, vá à mesma cena de teste e rode (5 minutos):
  ```bash
  bash dqxi_sgsr2.sh bench <rótulo> 300
  ```
- Anote o que viu: tremor, rastro atrás de personagem andando, serrilhado, nitidez.

## 2. Rodadas (sem cooler)

| Rodada | O que mudar | Rótulo do `bench` | Depois |
|---|---|---|---|
| 1 | nada (referência) | `R1-base` | — |
| 2 | menu: **Nitidez 0** | `R2-nitidez0` | deixe a nitidez como preferir |
| 3 | `ensaio saida 1600` | `R3-saida1600` | `restaurar-env ultimo` |
| 4 | `ensaio variante 2cs` (olhe personagens andando) | `R4-2cs` | `restaurar-env ultimo` |
| 5 | `ensaio variante thermal` (troca sozinha para 2cs quando esquenta) | `R5-thermal` | `restaurar-env ultimo` |
| 6 | menu: **Adaptive FPS On** + `ensaio ritmo 40` | `R6-ritmo40` | `restaurar-env ultimo`, Adaptive FPS como antes |

## 3. Com o cooler

Repita a rodada 1 e a melhor das rodadas 2–6, com o cooler ligado desde o começo: rótulos `C1-base` e `C-<melhor>`.

## 4. Fim

```bash
bash dqxi_sgsr2.sh restaurar-env
```
```bash
bash dqxi_sgsr2.sh diag-desligar
```
```bash
bash dqxi_sgsr2.sh pacote
```

Mande o `dqxi-logs-<data>.txt` de Downloads. Para voltar ao motor original a qualquer momento:
`bash dqxi_sgsr2.sh restaurar`.
