# Testes

```bash
python3 -B -I -m unittest discover -s sgsr2/tests -p 'test_*.py'
```

68 testes, todos com dados sintéticos: nenhum APK real, chave real, jogo ou save. O workflow `sgsr2-engine.yml` roda os mesmos testes
antes de compilar o motor.

| Arquivo | Testes | O que cobre |
|---|---|---|
| `test_axml.py` | 23 | Leitor e editor do manifesto binário: estados do `android:debuggable` (false, true, ausente; UTF-8 e UTF-16), resource ID × nome, namespace, ordens de atributo, atributos extras, inserção com e sem string mapeada, 18 corrupções conhecidas, fuzz de 1 byte, `check_changes` |
| `test_apk_tool.py` | 24 | `dqxi_sgsr2_apk.py`: assinatura, chave, `versionCode`, motor, recusas, os 18 casos do APK debuggable (classe `DebuggableApk`), recibo sem chave privada |
| `test_termux_kit.py` | 14 | `dqxi_sgsr2.sh` contra um adb e um aparelho falsos (com um `dumpsys` do tamanho do real): instalar → depuração → backup → restaurar, recusas, checagens do aparelho, importação do motor, chave e motor achados sem digitar caminhos, chave copiada do criador do N+ em `Android/media` (original intacto), ritmo `[pace]` no resumo do `log`, `pacote` em Downloads só com os logs (sem chave, logcat, backup, APK ou endereço do adb), falhas sempre com mensagem, `bench`, chaves do `env.txt` |
| `test_menu_lang.py`, `test_ue_budget.py`, `test_bench_parse.py`, `test_menu_snapshot.py` | 7 | Regra de idioma do menu, orçamentos da resolução dinâmica (compilados a partir do patch), leitor do log da medição, leitura do estado do menu sem corrida (V01 da auditoria do Codex) |

`axml_fixtures.py` é um escritor AXML independente do editor, para que os testes não verifiquem o editor com ele mesmo. Também gera
APKs com o assinador do N+ e chama as ferramentas do Android SDK.

**Verificação independente:** os testes do APK debuggable usam o `aapt2` (`dump xmltree`, `dump badging`) e o `apksigner` do Android SDK.
Eles são procurados em `ANDROID_BUILD_TOOLS`, depois em `ANDROID_HOME`/`ANDROID_SDK_ROOT`, depois no `PATH`. Sem eles, essas
checagens são puladas numa máquina local. No CI (`DQXI_REQUIRE_SDK_TOOLS=1`) a falta das ferramentas é erro, então um resultado verde
lá sempre inclui a verificação independente.

Teste sintético não é teste no aparelho: o resultado no S24 Ultra continua PENDENTE até o roteiro do relatório
`reports/2026-12-09/DEBUGGABLE_APK_AND_DEVICE_TEST_AUDIT.md` ser feito.
