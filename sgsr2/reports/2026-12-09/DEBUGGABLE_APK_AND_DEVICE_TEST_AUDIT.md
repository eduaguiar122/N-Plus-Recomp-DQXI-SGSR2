# Auditoria: APK debuggable e primeiro teste real do DQXI SGSR 2 no Android (09/12/2026)

Classes: COMPROVADO (no código, no build ou por ferramenta independente) · INFERIDO · PENDENTE · BLOQUEADO. Onde importa, o tipo de
prova vem junto: COMPROVADO_CODIGO, COMPROVADO_BUILD, COMPROVADO_MANIFESTO. **Nenhum aparelho esteve conectado nesta sessão.** Nada
aqui é COMPROVADO_RUNTIME nem COMPROVADO_DEVICE, e nada foi instalado em aparelho nenhum.

## 0. Resumo

| Pergunta | Resposta |
|---|---|
| Dá para gerar um APK debuggable sem reconstruir o `classes.dex` e com a mesma assinatura? | Sim (COMPROVADO_BUILD em APKs sintéticos; aapt2 e apksigner confirmam). O APK real ainda não foi processado: ele só existe no celular. |
| O que muda no APK diagnóstico? | Quatro bytes do manifesto (ou um atributo inserido, se o port não declarar `android:debuggable`), o `versionCode` e o motor. O resto fica byte a byte igual. |
| O motor é otimizado? | Sim. É o release rev `.3` compilado com `-g` e depois sem os símbolos. São 52 palavras de código diferentes do release puro, e todas foram classificadas como inofensivas. Os símbolos ficam num arquivo separado com o mesmo build ID. |
| Onde estão os arquivos? | No GitHub Actions (artefatos temporários, 14 dias) e na pasta privada do Drive. Nada binário no Git. |
| O que falta? | Rodar no S24 Ultra: identidade, depuração, SGSR 2 e captura. Só o dono do aparelho pode fazer isso (roteiro na seção 9). |

## 1. Commits

| | Commit | Branch |
|---|---|---|
| Início da missão | `c92d6119c8c572effee749c44d2d206f7102ec8c` | `dqxi/sgsr2-nplus` |
| Base desta branch | `98153559b2d3bfab0d4f66b2f066c32dc340d072` | `dqxi/60fps-resolucao` (rev `.3`, que já contém c92d611) |
| Trabalho | `365141a` editor AXML e `build --debuggable` · `c7716be` motor com símbolos separados + workflow · `1f48972` leitura do apksigner nos dois formatos · `b0bf1b3` kit Termux · `6ea610d` licenças no artefato | `dqxi/sgsr2-debuggable` |
| Final | o commit que traz este relatório (logo depois de `6ea610d`; hash em `git log`) | `dqxi/sgsr2-debuggable` |

## 2. Arquivos alterados e por quê

| Arquivo | Mudança | Por quê |
|---|---|---|
| `device/axml_edit.py` (novo, 454 linhas) | Leitor estrito e editor mínimo do manifesto binário | O leitor do N+ é tolerante (seção 3.1). Mexer no manifesto pedia um leitor que recusasse tudo o que não entende. |
| `device/dqxi_sgsr2_apk.py` | `build --debuggable`, `check-host`, verificação do manifesto antes de assinar e depois de gerar, `preflight` aceitando a volta ao motor original | Seção 3 da missão |
| `device/dqxi_sgsr2.sh` | Kit Termux: escolha de um aparelho, `identidade`, `motor`, `preparar-diag`, `instalar` com conferência, `restaurar`, `depuracao` (run-as), `backup-dados`, `logcat` | Seção 7 da missão |
| `build/build_host.sh` | Modo `--symbols` (release com `-g` e `.debug` separado) e `check-host` depois do build | Seção 5 |
| `build/elf_check.py`, `build/code_diff_classify.py` (novos) | Leitura de ELF (build ID, seções), pareamento lib↔`.debug` e classificação de cada instrução diferente | Provar que a lib com símbolos separados é o mesmo motor otimizado |
| `build/engine_receipt.py` (novo) | Recibo JSON, `SHA256SUMS`, LEIA-ME e textos das licenças nos artefatos | Seção 6 |
| `.github/workflows/sgsr2-engine.yml` (novo) | Testes → build release → build com símbolos → recibo → artefatos | Seção 6 |
| `patches/nplus-3.7.6-sgsr2.patch` | Agora com `build.py --symbols` e mapeamento de caminhos também nos `.S` (22 arquivos, sha256 `6c21652b…`) | Build com símbolos reproduzível em qualquer pasta |
| `tests/axml_fixtures.py`, `tests/test_axml.py` (novos), `tests/test_apk_tool.py`, `tests/test_termux_kit.py` | 60 testes ao todo (eram 17) | Seção 4 |

Os três arquivos vendorizados do N+ (`device/nplus_apk/*.py`) **não mudaram**: os hashes são os mesmos de `LICENCAS.md`. As mudanças de
comportamento entram por fora, em `dqxi_sgsr2_apk.py`.

## 3. Auditoria

### 3.1 O que já existia (N+ 3.7.6, vendorizado sem mudança)

| # | Achado | Onde | Classe |
|---|---|---|---|
| A1 | O leitor do manifesto do N+ é tolerante. Ele identifica atributos pelo nome **ou** pelo resource ID, aceita tipos inesperados em vários campos, não confere tamanhos de cabeçalho nem o equilíbrio de elementos e namespaces, e ignora chunks desconhecidos. Para o que o N+ faz (ler e trocar o `versionCode`) isso basta; para inserir um atributo, não. | `nplus_apk/apkupdate.py` `inspect_axml`, linhas 53–123 | COMPROVADO_CODIGO |
| A2 | O N+ não tem nenhum caminho para `android:debuggable` no "Atualizar": `patch_axml_version_code` (126–133) só escreve os offsets do `versionCode`. | `apkupdate.py` 126–133 | COMPROVADO_CODIGO |
| A3 | `_load_or_create_key` **cria uma chave nova** quando o arquivo não existe (136–150). Um APK assinado com outra chave não instala por cima, e desinstalar apagaria os saves. | `apkupdate.py` 136–150 | COMPROVADO_CODIGO |
| A3m | Mitigação: `select_key` só aceita uma chave cujo certificado é o do APK instalado e cuja chave privada confere com ele (prova RSA). Ela grava essa chave num arquivo temporário 0600, que sempre existe, então o N+ nunca chega a criar outra. `_verify_output` recusa o APK gerado se o certificado mudar. | `dqxi_sgsr2_apk.py` `select_key` 265–286, `build` 405–424, `_verify_output` 332–334 | COMPROVADO_CODIGO, COMPROVADO_BUILD (`test_case13_mismatched_key_refused`) |
| A4 | `update_apk` monta o ZIP de novo e reaproveita cada entrada; com `dex_path=None` o `classes.dex` sai igual ao original. | `apkupdate.py` `update_apk` 169–252; chamada em `dqxi_sgsr2_apk.py` `_repack` 313 | COMPROVADO_CODIGO, COMPROVADO_BUILD (`test_case11_12…`) |
| A5 | Ports normais saem do N+ com `android:debuggable=false` **escrito** no manifesto. O porter chama `mkapk.py … --release` fora do modo de desenvolvimento, e o `mkapk` grava `debuggable = not release`. Logo, no APK real o caso provável é a troca de 4 bytes (caso 1). | N+ 3.7.6 `porter/pipeline.py` 1890–1892; `nplus_apk/mkapk.py` 66 | COMPROVADO_CODIGO (N+); INFERIDO para o port do aparelho até o `identidade` |
| A6 | O `mkapk` ordena os atributos pelo resource ID. O Android depende dessa ordem para achar atributos (`AttributeFinder` da libandroidfw). | `mkapk.py` 132 | COMPROVADO_CODIGO |
| A7 | A verificação v2 da ferramenta recalcula o digest de conteúdo e confere a assinatura RSA de **um** signatário. Ela não lê assinatura v3 nem rotação de chave, e não cruza o algoritmo declarado com o digest. O N+ só assina com v2. Um port com v3 seria recusado ("sem v2"), ou aceito só pelo v2 se tiver os dois. | `dqxi_sgsr2_apk.py` `verify_v2` 169–226 | COMPROVADO_CODIGO; consequência para um port v3: INFERIDO (o N+ não gera v3) |
| A8 | O "Atualizar" do N+ no celular (app Java) não está no código publicado da mesma forma que o do PC. Não se sabe como ele reage a um port com `versionCode` maior instalado por fora. | — | PENDENTE. Regra do kit: **nunca aceitar uma sugestão de desinstalar.** |

### 3.2 O editor novo (`device/axml_edit.py`)

| # | O que garante | Onde | Classe |
|---|---|---|---|
| E1 | Recusa qualquer chunk desconhecido, tamanho ou offset fora do lugar, cabeçalho de tamanho errado, typed value com `size≠8`/`res0≠0`, elemento ou namespace desequilibrado, mais de uma raiz, índice de string fora do pool, raiz que não seja `<manifest>` | `Axml.__init__` 139–219 | COMPROVADO_CODIGO; 18 corrupções conhecidas + fuzz de 1 byte (`test_case7_*`) |
| E2 | `android:debuggable` é achado pelo **resource ID** `0x0101000f` no namespace android, nunca só pelo texto | `Axml.attr` 249–259, `debuggable` 290–298 | COMPROVADO_BUILD (`test_case4_*`) |
| E3 | Valor não booleano, atributo repetido ou dois `<application>` → recusa | `debuggable` 290–298, `application` 244–247 | COMPROVADO_BUILD |
| E4 | Atributo existente: só os 4 bytes do valor mudam | `set_debuggable` 336–353 | COMPROVADO_BUILD (`test_case1_false_to_true_is_a_four_byte_change`) |
| E5 | Atributo ausente: inserido na ordem de resource ID. Sem string mapeada para `0x0101000f`, insere "debuggable" logo depois das strings mapeadas, acrescenta `0x0101000f` ao resource map e desloca os índices posteriores. Recusa se o `<application>` não estiver ordenado ou o layout de atributo não for o padrão (20 bytes). | `_insert_debuggable` 355–402 | COMPROVADO_BUILD (`test_case3_*`, `test_case6_*`); aapt2 lê cada resultado |
| E6 | Depois de editar, lê de novo e compara evento a evento com o original: só o debuggable pode diferir | `_check_edit` 404–420 | COMPROVADO_BUILD |
| E7 | `check_changes` compara pacote, Title ID, versionName, permissões, componentes, meta-data, rótulo e todos os atributos. Só aceita mudança no `versionCode` pedido e no debuggable pedido. | `check_changes` 422–454 | COMPROVADO_BUILD (`test_unexpected_changes`, `test_case8_*`) |
| E8 | `summary` exige `android:name` como string em componentes, permissões e meta-data. `set_debuggable` roda `summary` antes de tudo, então ninguém edita um manifesto que o empacotador não lê por inteiro. | `summary` 300–330, `set_debuggable` 336 | COMPROVADO_BUILD (achado pelo fuzz e corrigido) |

### 3.3 Empacotamento (`dqxi_sgsr2_apk.py build`)

| # | Item | Onde | Classe |
|---|---|---|---|
| P1 | O manifesto é editado **dentro** do `update_apk`, depois da leitura e antes da assinatura. Se `check_changes` falhar, nada é assinado. | `_manifest_patcher` 297–306, `_repack` 309–318 | COMPROVADO_CODIGO, COMPROVADO_BUILD (`test_case8_*` com variantes maliciosas por mock) |
| P2 | O APK gerado é relido do zero: v2 válida com o mesmo certificado, pacote, `versionCode`, Title ID, versionName, permissões, componentes e debuggable esperados, o motor escolhido e todos os outros arquivos byte a byte iguais. Só depois é movido para a pasta de saída. | `_verify_output` 328–363 | COMPROVADO_BUILD |
| P3 | O modo padrão (sem `--debuggable`) mantém o manifesto, exceto o `versionCode` | `build` → `_repack(debuggable=False)` | COMPROVADO_BUILD (`test_default_mode_keeps_the_manifest`) |
| P4 | `versionCode`: diagnóstico = instalado + 1; restauração = instalado + 2 (com o motor e o manifesto originais). A rodada seguinte parte do APK de restauração (+3/+4). APK de entrada que já tem SGSR 2 → recusa. | `build` 377–378, 404–405 | COMPROVADO_BUILD (`test_case15_*`, incluindo a rodada 2) |
| P5 | Nenhuma chave é criada. A chave temporária é sobrescrita com zeros e apagada; recibo e saída não contêm `d`, nem em decimal nem em hexa. | `build` 408–424 | COMPROVADO_BUILD (`test_case18_*`) |
| P6 | Recusa: outro jogo, motor 1.0.3 de perfil antigo, `nx2-compatible-data.json`, motor de origem desconhecida (sem `--allow-unknown-source`), motor sem as marcas do SGSR 2 e do perfil | `build` 366–386 | COMPROVADO_BUILD |
| P7 | `preflight` (antes de instalar) compara com o APK **instalado**: certificado, pacote, Title ID, versionName, `versionCode` maior, tipo de motor | `preflight` 429–454 | COMPROVADO_BUILD (`test_preflight_refusals`) |

### 3.4 O kit Termux: o que anuncia × o que faz

| Anuncia | Faz (função, linhas de `device/dqxi_sgsr2.sh`) | Classe |
|---|---|---|
| Um único aparelho | `pick_device` 62–93: lista `adb devices -l`, avisa `unauthorized`/`offline`, junta o mesmo celular visto como localhost e mDNS pelo `ro.serialno`, recusa ≠ 1, confere `model:SM_S928B` e ABI `arm64-v8a` | COMPROVADO_BUILD (simulado: `test_device_checks`) |
| Jogo fechado | `game_closed` 99–102 (`pidof` + processos `pacote:`) antes de instalar e de copiar dados | COMPROVADO_BUILD (simulado) |
| Cópia íntegra do APK | `pull_installed` 115–123: hash calculado no aparelho = hash da cópia; recusa APK dividido (`apk_path` 104–109) | COMPROVADO_BUILD (simulado com cópia corrompida) |
| Motor do Actions conferido | `cmd_motor` 200–220: aceita só os arquivos esperados (e textos de licença com nome simples), `sha256sum -c`, marcas, recibo sem problemas | COMPROVADO_BUILD (simulado + zip real do CI) |
| Instalação conferida | `install_checked` 233–270: preflight contra o instalado, resumo, confirmação digitada, `adb install -r`, depois `versionCode` e hash do APK no aparelho, coerência do debuggable no Android (`pkgFlags`) | COMPROVADO_BUILD (simulado) |
| Nunca desinstala | Nenhum `uninstall` no script; em `INSTALL_FAILED_UPDATE_INCOMPATIBLE` imprime "NÃO desinstale o jogo" | COMPROVADO_CODIGO; o adb falso marca qualquer `uninstall` e os testes confirmam que não houve nenhum |
| `run-as` registrado | `cmd_depuracao` 285–307: `run-as <pacote> id` com o código de saída e uma listagem só de nomes e tamanhos | COMPROVADO_BUILD (simulado); PENDENTE no aparelho |
| Backup dos dados | `cmd_backup_dados` 309–322: `run-as … tar -cf -` pelo `exec-out`, validado com `tar -tf`, com lista e sha256 | COMPROVADO_BUILD (simulado). No aparelho: PENDENTE (toybox `tar` com `--exclude` no contexto do app é INFERIDO) |
| Restauração simples | `cmd_restaurar` 277–283: sem argumento usa o `dqxi-restore.apk` mais novo e exige motor original | COMPROVADO_BUILD (ciclo completo simulado) |
| Logs | `cmd_logcat` 324–338: só o processo do jogo quando aberto, mais o buffer de crash; fica no aparelho | COMPROVADO_BUILD (simulado) |

### 3.5 Riscos de perda de dados

| Risco | Situação | Classe |
|---|---|---|
| Assinatura diferente → o Android recusa → alguém desinstala → saves perdidos | Bloqueado em 3 camadas: `select_key`, `_verify_output` e `preflight`. Se ainda assim o Android recusar, a mensagem é "NÃO desinstale". | COMPROVADO_CODIGO/BUILD |
| `versionCode` menor → o Android recusa | `preflight` recusa antes; restauração sempre +1 acima do diagnóstico | COMPROVADO_BUILD |
| Instalar por cima apaga dados? | Não: `install -r` com o mesmo certificado mantém `/data/data/<pacote>` e `/sdcard/Android/data/<pacote>` (comportamento do Android) | INFERIDO (documentação do Android); PENDENTE no aparelho |
| APK debuggable expõe a pasta privada | Só pelo `run-as` do próprio adb, que exige depuração ligada e pareada. É exatamente o que permite o backup. Volte ao APK normal (`restaurar`) quando terminar. | INFERIDO |
| Desempenho com o APK debuggable | O Android pode desligar otimizações do ART para apps debuggable (código Java). O motor nativo é o mesmo binário otimizado. Medições de FPS valem só com o APK **não** debuggable. | INFERIDO; regra do roteiro |
| Onde ficam os saves | Pasta privada **ou** `/sdcard/Android/data/<pacote>/files`: não confirmado. O `depuracao` lista os nomes. | PENDENTE |

## 4. Testes

60 testes, `python3 -B -I -m unittest discover -s sgsr2/tests -p 'test_*.py'`: **OK** localmente (build-tools 36.0.0) e no GitHub
Actions (build-tools 37, `ubuntu-24.04`), nas execuções [48396006887](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/actions/runs/48396006887),
[48397893117](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/actions/runs/48397893117) e
[48398530387](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/actions/runs/48398530387).

**Tudo é sintético.** Os manifestos vêm de um escritor AXML independente (`axml_fixtures.py`) e de portas do `mkapk.py` do N+. Os APKs
são assinados com chaves geradas no teste. A verificação independente usa o **aapt2** (`dump xmltree` e `dump badging`) e o **apksigner**
do Android SDK, que não compartilham código com a ferramenta. No CI a variável `DQXI_REQUIRE_SDK_TOOLS=1` transforma a falta
dessas ferramentas em erro, para que um resultado verde nunca venha de checagens puladas. Teste no APK real: PENDENTE (seção 9, etapa 1).

| Caso da missão | Testes |
|---|---|
| 1 false → true | `test_axml.Reading.test_case1_2_3_states_utf16_and_utf8`, `Editing.test_case1_false_to_true_is_a_four_byte_change`, `test_apk_tool.DebuggableApk.test_case1_16_17_false_port` |
| 2 true | `Editing.test_case2_true_stays_true_and_can_go_back`, `DebuggableApk.test_case2_true_port` |
| 3 ausente | `Editing.test_case3_absent_is_inserted`, `…reuses_an_existing_mapped_string`, `…unmapped_debuggable_string_elsewhere`, `DebuggableApk.test_case3_absent_port` |
| 4 namespace android + resid | `Reading.test_case4_identified_by_resource_id_not_by_name`, `…wrong_namespace_refused`, `Editing.test_case4_inserted_attribute_has_android_namespace_and_resid` |
| 5 atributos extras | `Editing.test_case5_extra_attributes_on_application` |
| 6 ordem | `Editing.test_case6_attribute_orders`, `…other_element_order`, `DebuggableApk.test_unsorted_application_refused_for_insert_but_default_mode_works` |
| 7 inválido/truncado | `Corrupt.test_case7_known_corruptions` (18), `Corrupt.test_case7_fuzz_single_byte_flips` |
| 8 mudança inesperada | `CheckChanges.test_unexpected_changes`, `DebuggableApk.test_case8_unexpected_manifest_change_is_refused` |
| 9–10 pacote, Title ID, permissões, componentes | `DebuggableApk.test_case9_10_identity_permissions_components` |
| 11–12 `classes.dex`, assets, drivers, libs | `DebuggableApk.test_case11_12_dex_assets_driver_libs_untouched` |
| 13 certificado | `test_case13_certificate_kept`, `test_case13_mismatched_key_refused` |
| 14 APK adulterado | `test_case14_tampered_apks_refused`, `ApkTool.test_tampered_apk_fails_v2_verification` |
| 15 versionCode | `test_case15_version_codes_install_and_restore` |
| 16 debuggable=true confirmado por fora | `test_case1_16_17_false_port` (aapt2 `xmltree` + `badging application-debuggable`) |
| 17 a restauração volta ao original | `test_case1_16_17_false_port`; `test_termux_kit.InstallFlow.test_full_cycle_install_debug_backup_restore` |
| 18 nenhuma chave privada em recibo/log | `test_case18_no_private_key_in_receipt_or_logs` |
| Kit Termux | `InstallFlow.test_full_cycle_…`, `test_refusals_change_nothing`, `test_device_checks`, `test_motor_import` |

## 5. Símbolos nativos

| Coisa | O que é | Para que serve | Usa para medir desempenho? |
|---|---|---|---|
| APK debuggable | Só o manifesto com `android:debuggable=true` | `run-as` (ler a pasta privada, copiar uma camada Vulkan para dentro do app), anexar LLDB/`gdbserver`, camadas de depuração da GPU (`gpu_debug_app`) | **Não** |
| Lib otimizada com símbolos separados (artefato A + D) | `libdmhost.so` sem símbolos (`c7ffe071…`) + `libdmhost.so.debug` (`0f4c56a8…`) com `.debug_info`, `.debug_line` e `.symtab`, mesmo build ID `efbf398a1c13ff7e` | Instalar a lib e usar o `.debug` no PC para LLDB, `ndk-stack` ou `addr2line` sobre um crash | **Sim**: é o código do release |
| Lib debug (`--debug`, `01250c47…`, 12 MB) | `-O0`/`-g`, asserts e checagens extras | Só para caçar um bug específico | **Nunca** |
| Captura Vulkan (GFXReconstruct/RenderDoc) | Gravação das chamadas Vulkan do motor | Ver passes, imagens e buffers fora do jogo | Não (a captura pesa) |
| LLDB | Depurador nativo | Parar o processo, ver variáveis | Não |

**Prova de que a lib com símbolos separados é o mesmo motor** (COMPROVADO_BUILD, `elf_check.py same-code` + `code_diff_classify.py`):
- mesmo layout de todas as seções carregadas;
- das 416 624 palavras do `.text`, 52 diferem, em 24 funções:
  - 41 são instruções independentes em outra ordem;
  - 11 são destinos de desvio movidos para o `nop` de alinhamento antes do mesmo bloco;
- 0 sem explicação. Causa: o `-g` muda levemente o escalonamento do clang.

O `.debug` não tem `.gnu_debuglink`; o pareamento é pelo build ID. Mapa de fontes para o LLDB:
`settings set target.source-map nxnative/dm/android/nxnative/dm <checkout>/nxnative/dm`.

## 6. Artefatos e hashes

| | Artefato | SHA-256 / identificação | Onde |
|---|---|---|---|
| A | Motor otimizado `libdmhost.so` (3 048 864 B) | `c7ffe0714d739e88a2ba6ea08bf9b0522987e233de0fcb24b1fd0672c5f08105`, build ID `efbf398a1c13ff7e` | Actions `dqxi-sgsr2-engine-<commit>` e Drive privado |
| A′ | Release de referência (não instalar; só comparação) | `3e7eeec9f61724084f43fdfdd1b6d4f81b8b1de7d8173b5b638c024eea69a4eb`, build ID `b79475ef6d4e0235` | reproduzido no CI |
| B | APK diagnóstico `dqxi-sgsr2-debuggable.apk` | gerado **no celular** pelo `preparar-diag` (a chave e o APK nunca saem dele); hash no `receipt.json` local | celular |
| C | APK de restauração `dqxi-restore.apk` (`versionCode` diagnóstico + 1) | idem | celular |
| D | Símbolos `libdmhost.so.debug` (8 773 744 B) | `0f4c56a8262b17180c964745846613459394091be9d82b0d5489a228b253c93c` | Actions `dqxi-sgsr2-symbols-<commit>` e Drive privado (xz) |
| E | `engine-receipt.json` (artefato) e `receipt.json` (APKs, no celular) | hashes, build IDs, versões do N+/NDK/patch, estados de debuggable | nos artefatos e no celular |

Execução do CI com o motor atual: [48398530387](https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/actions/runs/48398530387), commit `6ea610d`:
- artefato do motor: zip `bfe2c411d2e35731b2da9d86d8093701fa8b8262110aff26248c07b010785ee4`, 1 625 980 B;
- artefato dos símbolos: zip `b27c3ca83d835bda77de58ca1f835c9272269e28178897a4515818e01b486a26`;
- os dois expiram em 23/12/2026.

O recibo traz `matches_development_build` = true nos três binários e `problems` = []. O artefato foi baixado aqui e conferido com
`sha256sum -c` e `check-host`, e importado pelo comando `motor` do kit.

Entradas fixadas: ZIP do N+ 3.7.6 `435c21c4…`; NDK r27c `27.2.12479018`; patch `6c21652b…`; `game_profile.h` `44f87aee…`.
O artefato leva as licenças da obra combinada (GPL-3.0-or-later por causa do LSFG do N+, MIT, BSD-3-Clause) e aponta o código-fonte
correspondente (`LICENCAS.md` §4).

## 7. Comandos exatos no Termux

Preparação (uma vez):

```bash
pkg install android-tools python git
```

```bash
termux-setup-storage
```

```bash
git clone --depth 1 -b dqxi/sgsr2-debuggable https://github.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2 ~/dqxi-kit
```

Depuração por Wi-Fi do próprio celular. Em *Opções do desenvolvedor → Depuração por Wi-Fi*, toque em *Parear com código* e, com a tela
dividida com o Termux, use a porta e o código que aparecem:

```bash
adb pair 127.0.0.1:PORTA_DO_PAREAMENTO CODIGO
```

Depois use a porta da tela principal da Depuração por Wi-Fi, que é outra:

```bash
adb connect 127.0.0.1:PORTA_DA_CONEXAO
```

Antes de qualquer instalação, dentro do jogo: salve e exporte uma cópia do save pelo N+ (*Saves e cópias de segurança → Exportar*).

Baixe pelo navegador do celular: GitHub → repositório → *Actions* → execução mais recente de "DQXI SGSR2 engine" → *Artifacts* →
`dqxi-sgsr2-engine-<commit>` (precisa estar logado no GitHub). O arquivo vai para *Downloads*.

```bash
cd ~/dqxi-kit/sgsr2/device
```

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
bash dqxi_sgsr2.sh chave
```

```bash
bash dqxi_sgsr2.sh preparar-diag
```

```bash
bash dqxi_sgsr2.sh instalar
```

Sem argumentos, o `preparar-diag` usa a chave que o `chave` achou e o último motor importado, e o `instalar` usa o APK gerado mais
recente. A primeira versão destas instruções tinha `<data>` no caminho; digitado literalmente, o bash entende `<` como "ler do
arquivo data" (seção 12).

```bash
bash dqxi_sgsr2.sh backup-dados
```

```bash
bash dqxi_sgsr2.sh logcat
```

O `instalar` de um APK debuggable já roda o `depuracao`. Para repetir:

```bash
bash dqxi_sgsr2.sh depuracao
```

O arquivo de assinaturas é o backup de assinaturas do N+ que criou o port, ou o `signing-key.json` dele. O `identidade` mostra o SHA-256
do certificado instalado, e a ferramenta só aceita a chave desse certificado.

## 8. Restauração

```bash
bash dqxi_sgsr2.sh restaurar
```

Esse comando instala o `dqxi-restore.apk` mais novo: motor e manifesto originais, mesma assinatura, `versionCode` acima do diagnóstico.
Ele confere tudo de novo antes e depois. Se você ligou diagnósticos no `env.txt`:

```bash
bash dqxi_sgsr2.sh restaurar-env
```

Se algo der errado no meio: o port instalado continua o anterior (o Android só troca quando a instalação termina). **Nunca desinstale o
jogo**: com a mesma assinatura sempre há caminho de volta por cima. O backup do `backup-dados` e a cópia exportada pelo N+ ficam em
`~/dqxi-sgsr2/backup` e na pasta do N+.

O teste desses passos foi feito contra um adb e um aparelho simulados (`test_full_cycle_install_debug_backup_restore`). No aparelho: PENDENTE.

## 9. Roteiro do teste real (nada disto foi executado; **não instalar sem a autorização explícita do dono**)

**Etapa 1 — Identidade.** Rode `identidade` e confira:
- modelo `SM-S928B`, ABI `arm64-v8a`;
- pacote `org.nx2a.dragonquestxide.mobile.test` (ou o que o N+ usou), Title ID `01006C300E9F0000`, versionName `1.0.4`;
- motor instalado entre os do N+ 3.7.6 (`host_label`);
- `debuggable manifesto=false Android=não` (esperado: caso 1, pela seção 3.1 A5).

Critério: nenhum campo "desconhecido". Saída: `~/dqxi-sgsr2/relatorios/identidade-*.txt`.

**Etapa 2 — Depuração.** `preparar-diag` → `instalar` (o `depuracao` roda sozinho).

Critérios:
- `pkgFlags` com `DEBUGGABLE`;
- `run-as … id` com código 0 e `uid=`;
- a listagem da pasta privada aparece;
- o jogo abre e o save carrega.

Depois disso, rode `backup-dados`.

**Etapa 3 — SGSR 2.** Com o diagnóstico instalado (o motor já é o SGSR 2):
1. Rode `diag-ligar`.
2. Abra o jogo e ligue *Gráficos → SGSR 2*. Jogue 1 minuto e feche.
3. Rode `log`, depois `diag-desligar`.

Critérios no `sgsr2.txt`:
- `SGSR2: first frame …`;
- linhas `SGSR2 ident` estáveis (sem `CHANGED` a cada quadro);
- `SGSR2 GPU time` presente;
- nenhuma falha no `logcat`.

Só então a classe vira COMPROVADO_DEVICE. "Funcional" exige também a comparação visual (seção 10).

**Etapa 4 — Captura Vulkan.**

| | RenderDoc | GFXReconstruct |
|---|---|---|
| Onde roda | Precisa da interface do RenderDoc num PC ligado por adb: ela instala o próprio APK auxiliar e injeta a camada | Captura no próprio celular: a camada é um `.so` e a análise pode ser feita depois |
| Sem notebook | **BLOQUEADO** | Possível, pelo Termux |
| O APK debuggable basta? | **Não.** Ele só permite carregar a camada; RenderDoc com o N+ (driver próprio via adrenotools, replay a partir de NVN) nunca foi testado | Idem: debuggable é condição, não garantia |
| Classe | BLOQUEADO (sem PC); compatibilidade PENDENTE | PENDENTE |

Caminho proposto (INFERIDO; validar passo a passo):
1. Coloque `libVkLayer_gfxreconstruct.so` (arm64, release oficial do GFXReconstruct) em `/data/local/tmp`.
2. `adb shell run-as <pacote> cp /data/local/tmp/libVkLayer_gfxreconstruct.so .`
3. `adb shell settings put global enable_gpu_debug_layers 1`, depois `… gpu_debug_app <pacote>` e `… gpu_debug_layers VK_LAYER_LUNARG_gfxreconstruct`.
4. `adb shell setprop debug.gfxrecon.capture_file /sdcard/Android/data/<pacote>/files/cap.gfxr` e `… debug.gfxrecon.capture_frames 300-302`.

Antes de mudar qualquer configuração, guarde os valores antigos (`settings get global …`). Para voltar: `settings delete global` nas
três chaves e `setprop … ''`. O kit ainda **não** automatiza isto. Uma captura contém texturas e shaders do jogo: ela fica no celular
(ou em armazenamento privado do dono, se ele decidir), nunca em lugar público. O adrenotools pode interferir no carregamento da camada
(INFERIDO).

**Etapa 5 — Motion vectors.** Hoje o SGSR 2 usa só a reprojeção de câmera (`ARQUITETURA.md` §6).

| Categoria | Situação | Como validar sem ligar nada não testado |
|---|---|---|
| MVs reais do jogo (velocity do UE4.18) | Desconhecido se o DQXI no Switch escreve um alvo de velocity. No UE4 ele seria um RG16F escrito por um passe próprio depois do pré-passe de profundidade, só para objetos móveis. | `DM_VK_TRACE_PASS=-2` / `DM_VK_LIST_AT=<present>#2` (lista de passes e imagens lidas), `DM_VK_PASSDUMP=N` (primeiro alvo de cor de cada passe) numa cena com personagem andando. Procure um alvo de 2 canais 16F. PENDENTE |
| Reprojeção de câmera pela profundidade | Implementada | `DM_VK_SGSR2_IDENT` + a visualização de diagnóstico do menu: com a câmera girando parada no lugar, o histórico deve casar. PENDENTE no aparelho |
| Movimento de objetos (rígidos/skinning) | Plano: cache temporal de `gl_Position` por transform feedback (harness 478/478 no lavapipe) | Primeiro provar no aparelho que a identidade do draw é estável entre quadros: `DM_VK_VATTR_LOG`, `DM_VK_UBO_LOG=<shader>` e `DM_VK_WATCH=<offset>`. Sem isso, não ligar. PENDENTE |
| Fluxo óptico | Não implementado | Só se as três acima falharem; custo de GPU alto no Adreno 750 (INFERIDO) |

Os diagnósticos do N+ entram pelo `env.txt` (o kit faz backup e volta). Eles gravam no log e na pasta do app, que ficam no celular.
`DM_CTL` não funciona em release (`front_android.c` 1857), por isso use `env.txt` com `=N` (espera N−1 quadros).

## 10. Critérios de aceitação

| Critério | Situação |
|---|---|
| `build --debuggable` no manifesto binário real | COMPROVADO_BUILD em manifestos sintéticos e portas do `mkapk`; **PENDENTE no APK real** (etapa 1/2) |
| Preservar pacote, Title ID, versionName, permissões e componentes | COMPROVADO_BUILD (`_verify_output` + testes 9–10) |
| `classes.dex`, assets, libs, ícones e drivers originais | COMPROVADO_BUILD (11–12) |
| Assinatura original, só com a chave do certificado; recusa chave errada; nunca cria chave | COMPROVADO_BUILD (13) |
| `versionCode` crescente; restauração acima do diagnóstico | COMPROVADO_BUILD (15) |
| Manifesto validado antes de assinar e depois de gerar | COMPROVADO_CODIGO/BUILD (P1, P2) |
| Sem instalação automática | COMPROVADO_CODIGO (só `instalar`/`restaurar`, com palavra digitada) |
| Modo padrão preserva o manifesto | COMPROVADO_BUILD |
| Lib otimizada + símbolos separados com o mesmo build ID | COMPROVADO_BUILD (CI e local, bit a bit) |
| Workflow fixado que testa, compila, confere e publica | COMPROVADO_BUILD (3 execuções verdes) |
| Kit Termux com todas as recusas | COMPROVADO_BUILD (simulado); PENDENTE no aparelho |
| debuggable=true no aparelho e `run-as` | PENDENTE |
| SGSR 2 "funcional" | **PENDENTE.** Só com a evidência do Adreno 750 (etapa 3) e a comparação visual nativo × SGSR 2 |
| Captura Vulkan | RenderDoc BLOQUEADO sem PC; GFXReconstruct PENDENTE |
| Motion vectors além da câmera | PENDENTE (etapa 5) |

## 11. Limitações

- Testes sintéticos não substituem o APK real. Um manifesto com algo que o leitor estrito não conheça será **recusado** (é o desenho);
  nesse caso o modo padrão (sem debuggable) ainda pode funcionar, e o relatório do `copiar-apk` mostra o erro exato.
- O `run-as` no Samsung (One UI) foi testado em 09/12/2026 e funciona com o APK debuggable (seção 12.3).
- A verificação v2 da ferramenta não trata v3; o N+ não gera v3.
- O `tar` do `backup-dados` depende do toybox do aparelho.
- O motor oficial `8f0edb7e…` continua não reproduzível (fontes não publicadas). A restauração volta ao motor que estava instalado,
  qualquer que seja.
- Nada aqui mede desempenho; a matriz de `TESTE-60FPS.md` continua PENDENTE e deve ser feita com o APK **não** debuggable.

## 12. Primeiro contato com o aparelho (09/12/2026)

O dono rodou o kit no S24 Ultra (Termux, depuração por Wi-Fi do próprio aparelho, `adb connect 127.0.0.1:<porta>`) e mandou prints.
Nada foi instalado.

**Etapa 1, identidade** (COMPROVADO_DEVICE, saída do `identidade`):

| Campo | Valor |
|---|---|
| Aparelho | SM-S928B, Android 17 (SDK 37), ABI arm64-v8a, SoC SM8650, Vulkan `adreno` |
| Pacote | `org.nx2a.dragonquestxide.mobile.test`, **versionCode 196609, versionName 1.0.3** |
| Title ID | `01006C300E9F0000` |
| Motor instalado | `3227f755…` (motor oficial do N+ 3.7.0), build ID `a9c92b010224951f` |
| Certificado | `9a2fce8cda3d…` (o kit só aceita a chave dele) |
| `classes.dex` | `09de59e3…` |
| debuggable | manifesto=false, Android=não. É o caso 1 previsto na seção 3.1 (A5): a edição será a troca de 4 bytes. |

**DQXI 1.0.3, não 1.0.4.** O relatório anterior (REPORTADO) falava em 1.0.4 / 262145. O perfil do DQXI no N+ 3.7.6 (`games/01006C300E9F0000/game.tsv`)
lista `v196608 1.0.3` com o **mesmo executável** da 1.0.4 (`main=1719aabfa5eae42b132b65770b871288`, o build id em que o rev `.3` confere
os orçamentos). O `porter/menu_update.py` só segura o motor antigo para a 1.0.3 com o motor `cd1217d6…` (perfil antigo), que a ferramenta
recusa, e que não é este caso. O shader que o SGSR 2 substitui (`bf89a9ea913b4025`) é do `GlobalShaderCache` do próprio Unreal em
`pakchunk0`. Conclusão: o motor SGSR 2 serve para este port (COMPROVADO_CODIGO no N+; o comportamento no jogo é PENDENTE).

**Defeito achado no aparelho e corrigido:** o `copiar-apk` saía calado (código 141).
- Causa: `version_info` lia o `dumpsys package` com `grep -m2` direto no fluxo. No celular a saída tem centenas de KB, o `grep` fechava
  o cano antes do fim, o `adb` levava SIGPIPE e, com `pipefail`, a atribuição `code="$(version_code)"` derrubava o script sem mensagem.
  O adb simulado dos testes escrevia poucas linhas, que cabiam no cano, por isso os testes não pegaram.
- Correção: a saída do `dumpsys` é lida inteira e filtrada depois (`pkg_dump`, `pkg_flags`). Um `trap ERR` passou a dizer a linha e o
  comando de qualquer falha não prevista. O `dumpsys` simulado agora escreve ~1,5 MB, e o kit antigo falha nesse teste com o mesmo
  código 141 do celular.
- Também corrigido: `android_debuggable` tinha o mesmo risco, e poderia responder "não" para um app debuggable.

**Usabilidade:**
- `<data>` nas instruções foi digitado literalmente. Agora `preparar-diag` e `instalar` funcionam sem caminhos.
- O comando novo `chave` procura em Downloads/Documents o arquivo de assinaturas que tem a chave do certificado instalado. Ele mostra só
  o caminho, e o arquivo nunca sai do celular.
- A chave fica no criador do N+ que gerou o port. No Windows é `%APPDATA%\nx2android\signing-key.json` (`porter/paths.py`, `settings_root`
  e `signing_key`), ou a exportação da tela "Assinaturas dos seus jogos" (`gui/signatures.py`, nomes `N-Plus-assinaturas.json` /
  `N-Plus-chave-<16 hex>.json`). Ver 12.1 para o criador no celular.

### 12.1 Segunda rodada no aparelho (09/12/2026, commit 32fc671)

| Passo | Resultado |
|---|---|
| `git pull` | 3cda494 → 32fc671 no Termux |
| `copiar-apk` | **COMPROVADO_DEVICE.** `base-196609.apk`, sha256 `5f9088d1…`, igual ao hash calculado no aparelho; motor `3227f755…` (oficial N+ 3.7.0); debuggable=false. O defeito do código 141 não voltou. |
| `chave` | Nenhum `.json` com a chave do certificado `9a2fce8cda3d…` em Downloads, Documents, `~/dqxi-sgsr2` ou `~`. |

**Defeito novo e corrigido:** quando não acha a chave, o `chave` terminava com `return 1`. O `trap ERR` (seção 12) tratou esse retorno
como falha não prevista e mostrou "ERRO inesperado (código 1) … return 1". A recusa era correta, mas a mensagem estava errada. Agora o
texto de ajuda fica em `key_help`, e a recusa usa `fail` (mensagem `ERRO:` normal, sem o trap). O `preparar` usa o mesmo texto. O teste
`test_key_and_engine_found_without_typing_paths` confere que não aparece "ERRO inesperado" nesse caso.

**Onde está a chave deste port (INFERIDO):**
- O README do N+ 3.7.6 diz que a preparação pode ser feita "no próprio celular ou no computador": há um criador Android
  (`N-Plus-Recomp-<versão>-android-arm64.apk`) com uma área **Assinaturas** para levar as chaves de um criador ao outro.
- O `apk_signing_keys.py` diz "Keep this file byte-identical to the Android adapter copy". O backup que ele exporta é o formato
  `n-plus-signing-keys` (`export_backup`), que o kit já lê.
- O sufixo `.mobile.test` do pacote só aparece no código do N+ em ports do criador Android (`porter/motor_base.py`, `org.nx2a.plarceus.mobile.test`,
  "the 3.6.1 Xclipse diagnostic Creator"). O dono não usa notebook.
- O dono mostrou a pasta de saída do port no armazenamento do celular (`…-v196608-f0d988dd/`: `DragonQuestXISMods.apk`, `DragonQuestXISMods-data/`, `N-Plus-Recomp-completo.json`). O `.json` só marca o fim da preparação (`version`, `job`, `complete`, `created`, `apk`, `data`): não é a chave. Ele não é escrito pelo porter Python publicado, o que reforça que veio do criador Android.
- Conclusão provável: a chave está **dentro do app criador do N+ no próprio celular**, na área privada do app. O `adb` não lê essa área
  sem root, e o kit não tenta. O caminho é o dono exportar a assinatura pelo próprio criador para Downloads.
- O kit agora também procura uma subpasta de Download/Documents e `~/.config/nx2android` (com `signing-keys/`, `signing-key-backups/` e
  `developer/`), que é onde o criador guarda a chave fora do Windows e do Mac.

**Pasta `DragonQuestXISMods-data/`** (print do dono): `aoc/`, `mods/`, `RomFS/`, `env.txt`, `nx2a-data.json`, `settings.txt`, `shaders.dmsv`.
Nenhum é a chave. O `nx2a-data.json` é o manifesto do pacote de dados: jogo, pacote, versão e requisitos do aparelho (`porter/datapack.py`, `MANIFEST`).
O dono diz que o app criador do N+ que ele tem **não mostra a área "Assinaturas"** (REPORTADO; versão do app ainda não conferida).

**Não há como trocar o motor sem a chave** (COMPROVADO_CODIGO): o jogo carrega o motor só de dentro do APK (`System.loadLibrary("dmhost")` em
`ModsActivity.java` e `ExternalActivity.java`; `nativeLibraryDir` em `GameVersions.java`), e o `DriverStore.java` reserva o nome `libdmhost.so`,
então nem a pasta de drivers serve de atalho.

**A chave foi achada (09/12, print do dono):** `Android/media/org.nx2a.builder.mods/keys/9a2fce8cda3dbeba41fda….json`, 2,65 kB, de 28/11.
O criador no celular é o pacote `org.nx2a.builder.mods` e guarda o anel de chaves em `Android/media`, que o adb lê. O nome do arquivo é o
sha256 do certificado, como o `_store_key` do N+ faz (`ring / (digest + '.json')`), e começa como o certificado do port instalado
(`9a2fce8cda3d…`). O tamanho cabe numa chave RSA 2048 no formato `{n, e, d, cert}`. A prova RSA do kit (`select_key`) roda no próximo `chave`.
- O dono achou um gerenciador de arquivos que lê a pasta mas só oferece "substituir". Ele não é necessário e não deve ser usado nessa
  pasta: sobrescrever o arquivo destruiria a única cópia da chave.
- O `chave` passou a procurar `~/storage/shared/Android/media/org.nx2a.*/keys` e, se o Termux não ler, a **copiar** pelo adb
  (`creator_keys_copy`) só o arquivo com o nome do certificado para `~/dqxi-sgsr2/chaves` (pasta 700, arquivo 600). O teste
  `test_key_copied_from_the_creator_on_the_phone` confere que o original fica com o mesmo hash, que a chave de outro certificado não é
  copiada, que o expoente privado não aparece na saída e que o `preparar-diag` usa a cópia.

### 12.2 APKs gerados no próprio celular (09/12/2026, kit 32fc671, sem internet no Termux)

O `git pull` falhou ("Could not resolve host"); o kit 32fc671 já procurava a chave em `~/dqxi-sgsr2`, e o empacotador não mudou depois dele.
O dono copiou a chave para `~/dqxi-sgsr2/chave-port.json` (600). Resultado (COMPROVADO_DEVICE):

| Passo | Resultado |
|---|---|
| `chave` | Achou `~/dqxi-sgsr2/chave-port.json` para o certificado `9a2fce8cda3d…`: a prova RSA do `select_key` passou com a chave real |
| `preparar-diag` | Recibo `dqxi-sgsr2-apk-receipt` v2, pacote `org.nx2a.dragonquestxide.mobile.test`, Title ID `01006C300E9F0000`, 1.0.3 |
| entrada | APK `5f9088d1…`, manifesto `cab425bf…`, versionCode 196609, motor `3227f755…` (build ID `a9c92b010224951f`), debuggable false |
| `dqxi-sgsr2-debuggable.apk` | `9f2f648c…`, versionCode 196610, debuggable true, motor `c7ffe071…` (build ID `efbf398a1c13ff7e`), signatário `9a2fce8cda3d…` |
| `dqxi-restore.apk` | `ff6dac87…`, versionCode 196611, debuggable false, motor original `3227f755…`, signatário `9a2fce8cda3d…` |

Os dois APKs têm o mesmo signatário do port instalado. A volta tem versionCode maior que o de teste, então restaurar é uma atualização
comum. Nada foi instalado ainda. Antes do `instalar`: salvar no jogo e exportar o save pelo menu de pausa (Jogo → exportar save ZIP;
`docs/SAVES.md` do N+), com o jogo fechado.

### 12.3 Instalação e etapa 2 (09/12/2026)

O dono rodou `instalar` (jogo fechado, palavra de confirmação digitada). Resultado (COMPROVADO_DEVICE, saída do kit):
- `dqxi-sgsr2-debuggable.apk` instalado por cima, com as conferências do kit depois da instalação (versionCode, hash do APK
  instalado igual ao arquivo, DEBUGGABLE no Android) e relatório `instalacao-<data>.txt` no celular;
- **etapa 2: `RESULTADO: run-as funciona.`** (relatório `depuracao-<data>.txt`). O `run-as` funciona no One UI / Android 17 com o
  APK debuggable, o que derruba a dúvida da seção 11 sobre o Knox.
- Próximo: `backup-dados`, depois a etapa 3 (`diag-ligar`, SGSR 2 ligado no menu, `log`, `diag-desligar`).

### 12.4 Etapa 3 no Adreno 750 (09/12/2026, `diag-ligar` → jogo ~2 min com SGSR 2 → `log`)

Saída do `log` (COMPROVADO_DEVICE; o `backup-dados` ainda não foi rodado):

| Linha | Valor | Leitura |
|---|---|---|
| `SGSR2: on` | 1 | o hook `nplus-3.7.6-2026-12-09.3` ligou |
| `first frame` | cena 1600x900 (profundidade reverse-Z 1600x900) → 1920x1080; tan(hfov/2) 0,8391, near 3 | o SGSR 2 roda no aparelho |
| quadros | 6280 pelo SGSR 2; 0 cortes de câmera, 0 mudanças do retângulo, 0 com jitter (Jitter desligado); 6280 com a cor de antes do FXAA (`DM_VK_SGSR2_PRE`) | sem reinício do histórico |
| upscale do jogo | 6920: 6281 "depth size differs from the colour" + 638 "no View this present" + 1 | as 6281 são o 2º desenho do mesmo shader a cada quadro (800x450), recusado de propósito sem zerar o histórico (teste 4; `sg_skip`); as 638 são telas sem câmera |
| tempo de GPU (171 quadros, mediana / p95 / máx.) | convert 0,64 / 0,64 / 0,65; activate 1,00 / 1,49 / 5,41; upscale 3,00 / 3,03 / 3,85; RCAS 0,79 / 0,79 / 1,54 ms | **~5,4 ms por quadro (mediana)**, medido com o aparelho aquecido |
| `SGSR2 ident` | 6602 registros, 6562 com `CHANGED` | o critério "estável" **não** foi atingido como escrito; falta ver se é um papel alternando entre 2–3 imagens (ex.: o alvo final em fila), o que seria esperado |
| falhas | 0 | |
| relógio | `counter timestamps: 614.4 MHz` | correção do rev .3 ativa |
| limite | `t.MaxFPS 30 → 60` | Modo 60 FPS ligado |
| orçamentos | os do jogo, 33/30/35/28 ms; **preference 0**, alvo 60 | "Resolução dinâmica do jogo" em **Original do jogo** |
| cena | 1600x900..1600x900 de 1600x900, 100% dos pixels, 0 mudanças em 601 quadros | a resolução nunca baixou |

Relato do dono (REPORTADO): imagem "mais bonita", com serrilhado ainda visível; aquecimento sem o cooler; 60 FPS não se mantiveram (sem
geração de quadros).

Leitura (INFERIDO a partir das linhas acima e do código do rev .3):
1. Com a preferência 0 os orçamentos ficam os de 30 FPS. A 60 FPS o jogo não reduz a cena (só reduz quando um quadro passa do orçamento
   de 33 ms) e perde quadros. É o caso que a opção "Ajustada ao FPS" (preferência 100) do rev .3 trata.
2. A 100% da cena o SGSR 2 só soma custo (1600x900 → 1920x1080 é 1,2× por eixo): ~5,4 ms de 16,7 ms. Ele só compensa se a cena baixar.
3. O aquecimento derruba o relógio da GPU, e o tempo do SGSR 2 acima foi medido nessa condição.
4. Serrilhado com Jitter desligado é esperado: sem deslocamento de subpixel o SGSR 2 não acumula detalhe entre quadros.

Próximo: matriz do `TESTE-60FPS.md` com o cooler (B-60-orig, C-60-ajust, E-60-ajust-sgsr2), resumo dos `res_uid` por papel no
`sgsr2.txt`, e depois Jitter Halton e nitidez. SGSR 2 "funcional" continua PENDENTE (comparação visual e análise do `CHANGED`).

### 12.5 Três configurações a 60 FPS (09/12/2026, saídas do `log`)

O dono rodou `backup-dados` (duas cópias da pasta privada, 56 itens, 39 MB cada, sha256 `dafb417b…` e `c600e839…`) e depois o `log`
após cada configuração, em vez do `bench`. Por isso não há amostras de GPU/CPU do aparelho nem a média de FPS no resumo; as linhas
`[pace]` estão nos `log.txt` copiados e o resumo do `log` passou a mostrá-las.

| Configuração | Orçamentos | Cena (última janela de 601 quadros) | SGSR 2 (mediana, ms) |
|---|---|---|---|
| Original do jogo, SGSR 2 desligado | 33/30/35/28 ms, preferência 0 | 1600x900, 100% dos pixels, 0 mudanças | — |
| Ajustada ao FPS, SGSR 2 desligado | **16,5/15/17,5/14 ms**, preferência 100 | **1376x776, 74,2%**, 0 mudanças | — |
| Ajustada ao FPS, SGSR 2 ligado | 16,5/15/17,5/14 ms, preferência 100 | **960x540, 36,0%**, 0 mudanças | convert 0,24; activate 0,37; upscale 2,95; RCAS 0,79 (≈ 4,35 ms, 256 quadros) |

COMPROVADO_DEVICE: os orçamentos do rev .3 funcionam no aparelho. Com eles a 60 FPS o próprio jogo reduz a cena (para 74% dos pixels
sem SGSR 2), o que não acontece com os orçamentos de 30 FPS. Com o SGSR 2 ligado, 69 mudanças do retângulo da cena, 0 cortes, 0 falhas;
`SGSR2 ident` 14400 registros, 14321 `CHANGED`.

Leitura (INFERIDO):
1. O custo do SGSR 2 entra no tempo de GPU que o jogo mede (os passes são gravados no mesmo envio), então o jogo desce a cena até
   960x540, 60% por eixo, provavelmente o piso da resolução dinâmica. O SGSR 2 então reconstrói 2× por eixo (960x540 → 1920x1080).
2. Os passes no tamanho da cena ficaram ~63% mais baratos com a cena menor (convert 0,64 → 0,24; activate 1,00 → 0,37). Os passes no
   tamanho da saída não mudam: **upscale ~2,95 ms + RCAS ~0,79 ms ≈ 3,75 ms fixos em 1920x1080**. É esse custo que precisa cair para o
   SGSR 2 caber a 60 FPS sem levar a cena ao piso.
3. Se a cena já está no piso e o quadro ainda passa de 16,5 ms, o FPS fica abaixo de 60. As linhas `[pace]` confirmam ou não.

Próximo: as linhas `[pace]` desses logs; a imagem "Ajustada sem SGSR 2" (74%) contra "Ajustada com SGSR 2" (36% reconstruído);
nitidez desligada (−0,79 ms); e, no código, baixar o custo do passe `upscale` no Adreno.

**Sem a chave original não há instalação por cima.** A chave privada não sai do APK
(`select_matching_key`: "A chave privada não pode ser recuperada do APK"). Outra assinatura exigiria desinstalar o port, o que apaga os
dados do app. O kit nunca faz isso.

### 12.6 FPS e temperatura nas cinco sessões (09/12/2026, `pacote` do kit 1414a3e)

O dono mandou o `pacote`: um texto de 7330 linhas com 5 sessões de log e nenhum `bench`. As linhas `[pace]` saem uma a cada 600 quadros
(~10 s). Cada uma traz o FPS, o tempo de GPU do quadro (`GPU=`, média móvel de ~16 quadros) e `thermal=`, que é o
`AThermal_getThermalHeadroom` da previsão de 10 s (1,0 = limiar do throttling severo). As sessões foram seguidas, sem o aparelho esfriar
entre elas: todas começam com `thermal` 0,55–0,64. **Todas as cinco foram sem o cooler** (confirmado pelo dono em 10/12).

| Sessão | Configuração | Antes de aquecer | Depois de `thermal` ≥ 0,92 |
|---|---|---|---|
| 190347 | Original, SGSR 2 ligado (1600x900 → 1080p) | 51–57 fps, GPU 16–18 ms | **33 fps**, GPU 27–30 ms |
| 191854 | Original, SGSR 2 desligado | 60 fps, GPU 15 ms | **39 fps**, GPU 23 ms |
| 193056 | Original, SGSR 2 desligado | 60 fps, GPU 15 ms | **39 fps**, GPU 23–24 ms |
| 194411 | Ajustada ao FPS, SGSR 2 desligado | 60 fps, GPU 10–16 ms | 54–58 fps, GPU 16 ms (cena 1376x776) |
| 195445 | Ajustada ao FPS, SGSR 2 ligado | 56–59 fps, GPU 15–17 ms | 54 fps, GPU 16 ms (cena 960x540, o piso) |

COMPROVADO_DEVICE:
1. **O calor derruba o FPS.** Na janela em que `thermal` passa de ~0,92, o tempo de GPU da mesma configuração sobe 53–55%
   (15 → 23 ms; 17,5 → 27,2 ms). Isso acontece mesmo com `DM_GPU_TURBO=1` ("the GPU at its highest clock"): o sistema corta o relógio
   da GPU e o motor não tem como impedir. A queda vem ~1,5–2 min depois de abrir o jogo, já aquecido pela sessão anterior.
2. 23 ms não cabem em 16,7 ms. A tela a 120 Hz (`display timing: refresh 8,32 ms`, alternando com 16,6 ms) mostra cada quadro por
   3 atualizações, o que dá **40 fps (39,3)**. Com 27 ms são 4 atualizações (30 fps), misturadas: 33 fps.
3. Original + SGSR 2 não segura 60 nem frio: GPU 16–18 ms contra 15 ms sem ele, e 4824 de 7200 quadros chegaram à tela com uma
   atualização ou mais de atraso (contra 1263 de 7200 sem o SGSR 2 antes de aquecer).
4. **"Ajustada ao FPS" evita o colapso.** Quando a GPU desacelera, o jogo baixa a cena, e o FPS fica em 54–60 em vez de cair para 39/33.
   Com o SGSR 2 ligado, a cena desce de 1600x900 (1344–1504 → 960–1536 → 960x540) e para no piso. Ali a GPU fica em 16 ms, com
   7 de 64 quadros atrasados: 54 fps.
5. `work p50=0.0` não é falha: o trabalho de CPU só é registrado pela taxa adaptativa (`adapt_frame` sai antes se
   `adaptive_enabled()` é falso), que está desligada neste perfil. Os logs não dizem se a CPU também limita.

INFERIDO:
- Com o SGSR 2, o que impede 60 FPS quente são os passes no tamanho da saída (~3,75 ms em 1080p, §12.5). No piso não há mais
  resolução para cortar.
- O cooler (GameSir FX5) deve atrasar ou evitar o `thermal` ≥ 0,92, e com ele o corte de relógio. Nenhum teste foi feito com ele: falta medir.
- O serrilhado que sobra combina com `jitter off` na linha `SGSR2: on`: sem jitter, o upscaler temporal não tem amostras subpixel novas.

Próximo: testar com o cooler (Ajustada, SGSR 2 ligado e desligado); testar Nitidez desligada (−0,79 ms) e Jitter ligado; no código,
baratear os passes `upscale`/RCAS no Adreno.
