# SGSR 2 no DRAGON QUEST XI S (N+ Recomp 3.7.6)

Este diretório contém o upscaler temporal **Qualcomm Snapdragon Game Super Resolution 2 (SGSR 2)**, integrado ao motor do N+ Recomp para o DQXI S no Android. O alvo é o Galaxy S24 Ultra (SM-S928B, Adreno 750).

O N+ continua igual: interface, aba de mods, tradução PT-BR por mod, Lossless Scaling/LSFG e o "Atualizar". A única peça trocada no port é o motor nativo (`libdmhost.so`). Ficam nele o SGSR 2 e, desde o rev `.3`, o modo 60 FPS com a resolução dinâmica do próprio jogo ajustada à meta, cada um com sua página no menu de gráficos.

| O que é | Onde |
| --- | --- |
| Patch do motor (fonte) | `patches/nplus-3.7.6-sgsr2.patch` (versão atual); `patches/nplus-3.7.0-sgsr2.patch` (histórica) |
| Build reprodutível | `build/build_host.sh` (`--symbols`: o mesmo motor otimizado com os símbolos num `.debug` separado) |
| Motor pronto, compilado pelo GitHub Actions | `.github/workflows/sgsr2-engine.yml`: testes, build, recibo e artefatos temporários (motor e símbolos) |
| Instalação no port, com volta | `device/dqxi_sgsr2_apk.py` e `device/dqxi_sgsr2.sh` (Termux; veja `device/README.md`) |
| APK de diagnóstico (debuggable) | `dqxi_sgsr2.sh preparar-diag`; auditoria em `reports/2026-12-09/DEBUGGABLE_APK_AND_DEVICE_TEST_AUDIT.md` |
| Testes | `tests/` (60 testes; veja `tests/README.md`); o harness Vulkan fica em DQXI-Android-Lab `tests/vk_harness` |
| Teste de 60 FPS e resolução no celular | `TESTE-60FPS.md` (matriz A–F, comando `bench`) |
| Estado e provas | `EVIDENCIAS.md` |
| Licenças e procedência | `LICENCAS.md` |
| Como funciona | `ARQUITETURA.md` |

Nenhum binário (APK, `.so`, ZIP do N+, chaves, saves ou logs) fica neste repositório. O motor e os símbolos saem só como artefatos
temporários do GitHub Actions (14 dias), com as licenças e o recibo, e na pasta privada do Drive do dono.

---

## Passo a passo no celular (Termux)

O roteiro completo, com o que conferir em cada etapa, está em `reports/2026-12-09/DEBUGGABLE_APK_AND_DEVICE_TEST_AUDIT.md` (seções 7–9);
a lista de comandos, em `device/README.md`. Em resumo:

1. **Salve o jogo e exporte uma cópia do save** pelo próprio N+: *Saves e cópias de segurança → Exportar cópia do save*.
2. Tenha à mão o **backup de assinaturas** do N+ que criou o port (um JSON). Sem a chave que assinou o port instalado, o Android não
   aceita a atualização; a ferramenta nunca cria chave nova e recusa qualquer outra.
3. Instale o Termux, ligue a depuração por Wi-Fi e pareie o próprio celular (`adb pair`, depois `adb connect`). Baixe o kit:
   ```bash
   pkg install android-tools python git
   ```
   ```bash
   git clone --depth 1 -b dqxi/sgsr2-debuggable https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2 ~/dqxi-kit
   ```
4. Baixe pelo navegador o artefato `dqxi-sgsr2-engine-<commit>` da última execução do workflow e, em `~/dqxi-kit/sgsr2/device`:
   ```bash
   bash dqxi_sgsr2.sh identidade
   ```
   ```bash
   bash dqxi_sgsr2.sh motor ~/storage/downloads/dqxi-sgsr2-engine-<commit>.zip
   ```
   ```bash
   bash dqxi_sgsr2.sh copiar-apk
   ```
   ```bash
   bash dqxi_sgsr2.sh preparar ~/storage/downloads/assinaturas.json ~/dqxi-sgsr2/motor/<data>/libdmhost.so
   ```
   ```bash
   bash dqxi_sgsr2.sh instalar ~/dqxi-sgsr2/out-<data>/dqxi-sgsr2.apk
   ```
   O `preparar` gera e confere dois APKs:
   - `dqxi-sgsr2.apk`: o port com o SGSR 2;
   - `dqxi-restore.apk`: o port com o motor original. Guarde-o, é o caminho de volta.

   Para investigar (run-as, backup da pasta privada, camadas de depuração), use `preparar-diag`, que gera
   `dqxi-sgsr2-debuggable.apk`. Ele **não** serve para medir desempenho.
5. Abra o jogo: **Gráficos → SGSR 2 (upscaler temporal) → Ligado**. A troca vale na hora. Na 3.7.6 as linhas aparecem em *Gráficos avançados*, porque o menu Java do port não é trocado (veja `ARQUITETURA.md`). Os textos saem em português quando o menu do N+ está em português.
6. Relatório de diagnóstico: `diag-ligar`; jogue cerca de 1 minuto com o SGSR 2 ligado e feche o jogo; depois `log` e
   `diag-desligar`. O `log` separa em `sgsr2.txt` as linhas do SGSR 2: identidade dos recursos Vulkan, tempo de GPU de cada passe,
   quadros reconstruídos e falhas.

**Para voltar:**
- motor original: `bash dqxi_sgsr2.sh restaurar` (instala o `dqxi-restore.apk` mais novo, com as mesmas conferências);
- `env.txt` como era antes: `bash dqxi_sgsr2.sh restaurar-env`;
- para desligar só o SGSR 2, basta o menu do jogo;
- **nunca desinstale o jogo**: isso apagaria os saves. Com a mesma assinatura sempre há volta por cima.

## Compilar o motor

```bash
bash sgsr2/build/build_host.sh 3.7.6
```

O script:
- baixa o ZIP oficial do N+ 3.7.6 e confere o SHA-256 `435c21c4…`;
- extrai só `nxnative/` e aplica o patch;
- compila com o NDK r27c, a revisão fixada pelo N+;
- recusa o resultado se o `game_profile.h` não for idêntico ao do motor oficial do DQXI (`44f87aee…`).

O mesmo código, compilado em pastas diferentes, gerou `3e7eeec9…` (rev `.3`) todas as vezes, aqui e no GitHub Actions.

Com `--symbols` sai o motor que o workflow publica: `c7ffe071…` (build ID `efbf398a1c13ff7e`) mais `libdmhost.so.debug` (`0f4c56a8…`).
É o mesmo código otimizado. Das 416 624 palavras do `.text`, 52 diferem do release, e todas foram classificadas como inofensivas pelo
`build/code_diff_classify.py` (instruções independentes em outra ordem ou destino de desvio no `nop` de alinhamento).

## Estado atual (níveis 1–9 do handoff)

Os detalhes e as provas de cada item estão em `EVIDENCIAS.md`.

| Nível | Situação | Classe |
| --- | --- | --- |
| 1 Identidade | Source, patch, build e hashes do motor fechados. O APK instalado só é identificado no aparelho, pelo comando `estado`. O motor oficial não é reproduzível porque as fontes "new-native" não foram publicadas. | COMPROVADO_BUILD / BLOQUEADO (oficial) / PENDENTE (aparelho) |
| 2 Recursos | Registro por quadro de `res_uid`, `view_uid`, `frame_id`, `pass_id`, VkImage, VkImageView, VkDeviceMemory, pool+offset, formato, tamanho, samples, usage, layout e tempo de vida (`DM_VK_SGSR2_IDENT`) | COMPROVADO_CODIGO; PENDENTE no aparelho |
| 3 Motion vectors | Só reprojeção de câmera: profundidade + WorldToClip/ViewToClip do UBO da cena, com cortes de câmera detectados. Objetos móveis, esqueletos e partículas ainda não têm vetores próprios. | COMPROVADO_CODIGO (câmera); PENDENTE (resto) |
| 4 SGSR 2 | Convert, Activate e Upscale, mais RCAS, histórico ping-pong e barreiras. Harness Vulkan: 63/63 checagens e 0 erros de validação no lavapipe. | COMPROVADO_BUILD (lavapipe); PENDENTE (Adreno 750) |
| 5 Integração | Substitui o draw de upscale do próprio jogo dentro do replay, antes do HUD | COMPROVADO_CODIGO; PENDENTE no aparelho |
| 6 Validação visual | Não feita | PENDENTE |
| 7 Aparelho | Não executado: nenhum aparelho conectado. Kit Termux, APK debuggable e roteiro prontos (`reports/2026-12-09/…AUDIT.md`), testados contra um aparelho simulado | PENDENTE |
| 8 Desempenho | Tempo de GPU por passe já instrumentado (`DM_VK_SGSR2_TIMING`). Memória estimada em cerca de 113 MiB para 1600×900 → 1920×1080 (INFERIDO). | PENDENTE (medição) |
| 9 Preservação do N+ | Troca só o `libdmhost.so`, com mesma assinatura, `classes.dex` original, assets, mods, RomFS e saves intactos (testado em APK sintético e no `apksigner`). LSFG fica no caminho de apresentação, independente. | COMPROVADO_CODIGO / COMPROVADO_BUILD; PENDENTE (jogo real com tradução e LSFG) |
| 10 60 FPS e resolução (rev `.3`) | Modo 60 FPS (já existia no N+), relógio da GPU do perfil aplicado aos timestamps NVN, orçamentos da resolução dinâmica do jogo ajustados ao FPS com portão por vtable e volta ao original, monitor da resolução da cena, página no menu, medição `bench`. O rev `.3` **não** tem a "Resolução 3D" do motor oficial (fontes não publicadas). | COMPROVADO_CODIGO / COMPROVADO_BUILD; PENDENTE no aparelho; BLOQUEADO (escala oficial + SGSR 2) |
| 11 Depuração | APK debuggable sem trocar o `classes.dex` nem a assinatura, com editor AXML estrito conferido por aapt2 e apksigner; motor otimizado com símbolos separados (mesmo build ID); workflow que reproduz os hashes bit a bit. RenderDoc exige PC; GFXReconstruct pode capturar no próprio celular. | COMPROVADO_BUILD (sintético e CI); PENDENTE no APK real e no aparelho; BLOQUEADO (RenderDoc sem PC) |

O SGSR 2 e o modo 60 FPS com resolução reduzida **não** estão declarados como funcionando no jogo. Isso só será afirmado depois da matriz de `TESTE-60FPS.md` no aparelho e da comparação de imagens.
