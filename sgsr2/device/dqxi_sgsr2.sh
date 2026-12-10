#!/data/data/com.termux/files/usr/bin/bash
# DQXI S no N+ Recomp: instalar e testar o motor SGSR 2 pelo Termux (depuração Wi-Fi do próprio aparelho).
#
# Nunca mexe em saves, RomFS, mods, tradução, driver, chaves ou caches; nunca desinstala; nunca usa root. Só:
#   - copia o APK instalado para ~/dqxi-sgsr2/apk (para gerar a versão com SGSR 2 e a de volta), conferindo o hash no aparelho;
#   - lê a chave do port; se ela só estiver no criador do N+ (Android/media/org.nx2a.*/keys), copia-a para ~/dqxi-sgsr2/chaves (o original fica);
#   - instala um APK gerado por dqxi_sgsr2_apk.py (mesma assinatura: o Android preserva os dados), depois de comparar com o instalado;
#   - liga/desliga variáveis de diagnóstico no env.txt, sempre com backup verificável;
#   - copia logs (do jogo e logcat) para ~/dqxi-sgsr2 e mede rodadas em ~/dqxi-sgsr2/bench (fica só no aparelho).
#
#   identidade                     etapa 1: aparelho, ABI, pacote, versões, hash do APK e do motor, certificado, Title ID, debuggable
#   estado                         resumo rápido: versão, motor instalado, env.txt e opções SGSR 2 salvas
#   copiar-apk                     copia o APK instalado para ~/dqxi-sgsr2/apk/base-<versionCode>.apk (confere o hash no aparelho)
#   motor <artefato.zip>           importa o motor baixado do GitHub Actions (dqxi-sgsr2-engine-<commit>.zip) e confere os hashes
#   chave                          procura a chave do port (Downloads/Documents, ou a do criador do N+ em Android/media, copiada pelo adb)
#   preparar [chave.json] [libdmhost.so]
#                                  gera dqxi-sgsr2.apk e dqxi-restore.apk em ~/dqxi-sgsr2/out-<data> (verifica tudo); sem argumentos
#                                  usa a chave achada pelo 'chave' e o último motor importado
#   preparar-diag [chave.json] [libdmhost.so]
#                                  o mesmo, com dqxi-sgsr2-debuggable.apk (android:debuggable=true: run-as, camadas de depuração)
#   instalar [arquivo.apk]         compara com o APK instalado (assinatura, pacote, Title ID, versões, motor) e instala por cima
#                                  (adb install -r); confere a versão e o hash depois; se for debuggable, testa o run-as.
#                                  Sem nome: o APK gerado mais recente (o debuggable, se houver)
#   restaurar [dqxi-restore.apk]   instala o APK de restauração mais recente (motor e manifesto originais) com as mesmas verificações
#   depuracao                      etapa 2: debuggable no Android, "run-as <pacote> id" e a lista (só nomes) da pasta privada
#   backup-dados                   com o APK debuggable instalado: cópia (só leitura) da pasta privada do jogo, com hash
#   logcat [linhas]                copia o logcat (do processo do jogo, se aberto) para ~/dqxi-sgsr2/logs
#   diag-ligar | diag-desligar     identidade dos recursos Vulkan do SGSR 2 (res_uid/view_uid/VkImage...) e tempo de GPU dos passes
#   restaurar-env [ultimo|arquivo] volta o env.txt ao original (o de antes da 1ª mudança feita por este script);
#                                  'ultimo' desfaz só a última mudança
#   log                            copia log.txt e log.prev.txt e separa as linhas do SGSR 2 e do 60 FPS/resolução
#   pacote                         junta os logs e medições em Downloads (dqxi-logs-<data>.txt e .zip) para mandar para análise
#   teste30 <original|interpolado> configura 30 FPS no jogo, SGSR 2 em 3CS e interpolação 0/1, com backup
#   ensaio <variante|saida|grupo|cpu|residual|rcas16|turbo|ritmo|interpolacao> <valor>  aplica uma opção experimental com backup, com o jogo fechado
#   bench <rótulo> [segundos]      mede uma rodada com o jogo ABERTO e parado na cena de teste (padrão 90 s): amostra GPU, CPU,
#                                  temperatura a cada 5 s, recorta o log da rodada e grava resultado.txt + uma linha em
#                                  ~/dqxi-sgsr2/bench/matriz.tsv (rótulos sugeridos: A-30-100, B-60-100, C-60-dinamica...)
#   varredura-ligar | varredura-desligar
#                                  lista (só leitura, no log) as variáveis de console vizinhas dos orçamentos da resolução dinâmica
#   relogio-antigo | relogio-perfil
#                                  teste A/B: relógio da GPU de 19,2 MHz (como antes do rev .3) ou o do perfil do jogo (614,4 MHz)
#   vetores-identidade                 motor .6: censo com pareamento de malhas e bindings (três quadros)
#   vetores-resumo [pasta]             imprime apenas veredito e contagens para compartilhar
#   vetores-ligar | vetores-desligar
#                                  censo dos vetores de movimento (motor rev .5): o motor espera o pedido de captura e o jogo lista
#                                  as variáveis de console no log (só leitura; não muda a imagem nem o save). Com o jogo fechado
#   vetores-capturar [segundos]    com o jogo ABERTO no mapa: pede a captura, você volta ao jogo e anda; depois copia o trecho do log
#                                  e as imagens de 2 canais para ~/dqxi-sgsr2/vetores/<data> e diz se o jogo gera vetores (padrão 240 s)
#   vetores-relatorio [pasta]      refaz o relatório da última captura (ou da pasta dada)
#   gfxr-instalar [zip]            instala o app oficial do GFXReconstruct (traz a camada de captura Vulkan) do .zip Android baixado
#   gfxr-ligar | gfxr-desligar     liga a camada só para o jogo (guarda antes as 4 configurações gpu_debug do Android) / devolve tudo
#   gfxr-capturar [segundos]       com o jogo ABERTO: captura 2 quadros num .gfxr na pasta do jogo (fica no celular)
#   gfxr-diagnostico               o que o Android, a camada e o motor disseram (o gfxr-desligar também guarda), para o pacote
#
# Variáveis: DQXI_PKG (padrão org.nx2a.dragonquestxide.mobile.test), DQXI_MODEL (SM_S928B), DQXI_SGSR2_DIR (~/dqxi-sgsr2),
#            DQXI_CONFIRMAR=sim (pula a pergunta antes de instalar), DQXI_ALLOW_UNKNOWN_SOURCE=1 (aceita em preparar um motor original
#            fora da lista do N+ 3.7.6: só se souber que o port é DQXI 1.0.4 com o perfil atual).
set -Eeuo pipefail

PKG="${DQXI_PKG:-org.nx2a.dragonquestxide.mobile.test}"
MODEL="${DQXI_MODEL:-SM_S928B}"
WORK="${DQXI_SGSR2_DIR:-$HOME/dqxi-sgsr2}"
REMOTE="/sdcard/Android/data/${PKG}/files"
ENV_FILE="${REMOTE}/env.txt"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DIAG_KEYS='DM_VK_SGSR2_IDENT|DM_VK_SGSR2_TIMING'
SCAN_KEYS='DM_UE_CVAR_SCAN'
TICK_KEYS='DM_GPU_TICK_RATE'
MV_KEYS='DM_VK_SGSR2_MVSCAN|DM_UE_CVAR_SCAN'

fail() { printf '\nERRO: %s\n' "$*" >&2; exit 1; }
need() { command -v "$1" >/dev/null 2>&1 || fail "comando ausente: $1 (no Termux: pkg install $2)"; }
need adb android-tools
need python3 python
need sha256sum coreutils

warn() { printf 'AVISO: %s\n' "$*" >&2; }
TMPDIRS=()   # pastas temporárias desta execução (cópias de APK), apagadas na saída
cleanup() { local d; for d in "${TMPDIRS[@]}"; do rm -rf "$d"; done; }
trap cleanup EXIT
# nenhuma saída calada: uma falha inesperada diz onde foi (só no nível de cima, para não repetir a mensagem dentro de $(...))
trap 'rc=$?; (( BASH_SUBSHELL == 0 )) && printf "\nERRO inesperado (código %s) na linha %s do kit: %s\nMande um print desta tela.\n" "$rc" "$LINENO" "$BASH_COMMAND" >&2' ERR

pick_device() {   # exatamente 1 aparelho (o mesmo celular listado duas vezes, localhost e mDNS, conta como 1), modelo e ABI conferidos
  local l st serial
  local -a ok=() bad=()
  while read -r l; do
    [[ -z "$l" || "$l" == List* || "$l" == '*'* ]] && continue
    st="$(awk '{print $2}' <<< "$l")"
    if [[ "$st" == device ]]; then ok+=("$l"); else bad+=("$l"); fi
  done < <(adb devices -l 2>/dev/null | tr -d '\r')
  local b; for b in "${bad[@]}"; do
    case "$(awk '{print $2}' <<< "$b")" in
      unauthorized) warn "$(awk '{print $1}' <<< "$b"): autorize a depuração no aviso que aparece no celular";;
      offline) warn "$(awk '{print $1}' <<< "$b"): offline (rode: adb disconnect; depois adb connect de novo)";;
      *) warn "ignorado: $b";;
    esac
  done
  (( ${#ok[@]} >= 1 )) || fail "nenhum aparelho conectado. Depuração por Wi-Fi: Opções do desenvolvedor > Depuração por Wi-Fi > parear (adb pair IP:PORTA) e adb connect IP:PORTA."
  local -A seen=()
  local sn
  for l in "${ok[@]}"; do
    serial="$(awk '{print $1}' <<< "$l")"
    sn="$(adb -s "$serial" shell 'getprop ro.serialno' 2>/dev/null | tr -d '\r' || true)"
    seen["${sn:-$serial}"]="$serial"
  done
  if (( ${#seen[@]} != 1 )); then
    adb devices -l >&2
    fail "há ${#seen[@]} aparelhos diferentes conectados; deixe só o celular do jogo (adb disconnect <endereço> nos outros)."
  fi
  SERIAL="$(awk '{print $1}' <<< "${ok[0]}")"
  [[ "${ok[0]}" == *"model:${MODEL}"* ]] || fail "o aparelho conectado não é o ${MODEL} ($(grep -o 'model:[^ ]*' <<< "${ok[0]}")); use DQXI_MODEL=<modelo> se for outro de propósito."
  ABI="$(sh_dev 'getprop ro.product.cpu.abi')"
  [[ "$ABI" == arm64-v8a ]] || fail "ABI $ABI: o motor é só para arm64-v8a"
}
sh_dev() { adb -s "$SERIAL" shell "$1" | tr -d '\r'; }
stamp() { date +%Y%m%d-%H%M%S-%3N; }
kit() { python3 -I "$HERE/dqxi_sgsr2_apk.py" "$@"; }
jget() { python3 -I -c 'import json,sys; v=json.load(open(sys.argv[1])); [v:=v[k] for k in sys.argv[2:]]; print("" if v is None else str(v).lower() if isinstance(v,bool) else v)' "$@"; }

game_closed() {
  local pid; pid="$(sh_dev "pidof $PKG 2>/dev/null; ps -A -o NAME 2>/dev/null | grep -F '${PKG}:' || true")"
  [[ -z "$pid" ]] || fail "o jogo está aberto ($(tr '\n' ' ' <<< "$pid")). Salve, feche o jogo (deslize nos apps recentes) e rode de novo."
}

apk_path() {
  local paths p; paths="$(sh_dev "pm path $PKG" || true)"
  p="$(sed -n 's/^package://p' <<< "$paths" | grep '/base.apk$' || true)"
  if [[ -z "$p" ]]; then
    local cand; cand="$(sh_dev "pm list packages" | sed -n 's/^package://p' | grep -iE 'dragonquest|nx2a' | tr '\n' ' ' || true)"
    fail "o pacote $PKG não está instalado. Pacotes parecidos: ${cand:-nenhum}. Se for um deles: DQXI_PKG=<nome> bash dqxi_sgsr2.sh ..."
  fi
  [[ "$(grep -c '^package:' <<< "$paths")" == 1 ]] || fail "o pacote tem APKs divididos (split): este kit só trata o APK único do N+"
  printf '%s' "$p"
}

# a saída do dumpsys é lida inteira e só depois filtrada: um "grep -m" direto no fluxo fecha o cano antes do fim, o adb leva SIGPIPE e,
# com pipefail, o script parava calado no celular de verdade (a saída real tem centenas de KB; a do teste simulado cabia no cano)
pkg_dump() { sh_dev "dumpsys package $PKG"; }
pkg_flags() { local d; d="$(pkg_dump)"; grep -m1 -oE 'pkgFlags=\[[^]]*\]' <<< "$d" || true; }
version_info() { local d; d="$(pkg_dump)"; { grep -m2 -oE 'versionCode=[0-9]+|versionName=[^ ]+' <<< "$d" || true; } | tr '\n' ' '; }
version_code() { local v; v="$(version_info)"; [[ "$v" =~ versionCode=([0-9]+) ]] && printf '%s' "${BASH_REMATCH[1]}"; true; }
android_debuggable() { local f; f="$(pkg_flags)"; if [[ "$f" =~ (^|[^A-Z_])DEBUGGABLE([^A-Z_]|$) ]]; then echo sim; else echo não; fi; }

pull_installed() {   # pull_installed <destino>: copia o base.apk instalado e confere o hash calculado no próprio aparelho
  local dst="$1" apk want got; apk="$(apk_path)"
  want="$(sh_dev "sha256sum '$apk'" | cut -d' ' -f1)"
  [[ "$want" =~ ^[0-9a-f]{64}$ ]] || fail "não consegui calcular o hash do APK no aparelho"
  adb -s "$SERIAL" pull "$apk" "$dst.partial" >/dev/null || fail "não consegui copiar o APK instalado"
  got="$(sha256sum "$dst.partial" | cut -d' ' -f1)"
  [[ "$got" == "$want" ]] || { rm -f "$dst.partial"; fail "a cópia do APK não confere com o aparelho ($got × $want)"; }
  mv "$dst.partial" "$dst"
}

confirm() {   # confirm <palavra>: o usuário digita a palavra (ou DQXI_CONFIRMAR=sim)
  [[ "${DQXI_CONFIRMAR:-}" == sim ]] && return 0
  local r; read -r -p "Para continuar, digite '$1': " r || true
  [[ "$r" == "$1" ]] || fail "cancelado (nada foi instalado)"
}

host_label() {
  case "$1" in
    3227f75530a6555e58ce01876bfcd4f3c20270fdb86c35d8230f0afff10fadfa) echo 'motor oficial N+ 3.7.0';;
    8f0edb7ead43dcf5fd661bbd51d3358a84dd0532e2557af851fa20feed8cce45) echo 'motor oficial N+ 3.7.6';;
    fc9eb1a15e40374cc870bdaa8b9a4ac4c96832df7aca0bdd7114b343ada790a1) echo 'SGSR 2 rev .2 (código publicado do N+ 3.7.6)';;
    3e7eeec9f61724084f43fdfdd1b6d4f81b8b1de7d8173b5b638c024eea69a4eb) echo 'SGSR 2 + 60 FPS e resolução rev .3 (código publicado do N+ 3.7.6)';;
    c7ffe0714d739e88a2ba6ea08bf9b0522987e233de0fcb24b1fd0672c5f08105) echo 'SGSR 2 rev .3 com símbolos separados (build ID efbf398a1c13ff7e)';;
    0ab08b2fb1c3595e235fdd4e8362007dc81e93196969f35ad82aec9042f85bc8|3c438fb4837d27890d43136e3c2cecb63fa0d2ab1f19e194de63bd9dce5dd583|79a8516cf772d4b11bf03ce0aa654455648ce66e4cc830175044311e31860269)
      echo 'motor oficial N+ anterior (compatível com o perfil atual)';;
    cd1217d68ae1e58ef86bde5be385d015774ddd9a61075a3b52ee3397890344ea) echo 'motor DQXI 1.0.3 com perfil antigo (o N+ não troca)';;
    *) if [[ -f "$WORK/known-hosts.txt" ]] && grep -q "^$1 " "$WORK/known-hosts.txt"; then grep "^$1 " "$WORK/known-hosts.txt" | cut -d' ' -f2-; else echo 'desconhecido'; fi;;
  esac
}

cmd_identidade() {
  pick_device
  local d="$WORK/relatorios"; mkdir -p "$d"
  local s; s="$(stamp)"
  local tmp; tmp="$(mktemp -d)"; TMPDIRS+=("$tmp")
  pull_installed "$tmp/base.apk"
  kit inspect --apk "$tmp/base.apk" > "$tmp/inspect.json" || fail "o APK instalado não passou na verificação (assinatura v2, manifesto)"
  local r="$d/identidade-$s.txt" host; host="$(jget "$tmp/inspect.json" host_sha256)"
  {
    echo "identidade do port ($s)"
    echo "aparelho:     $SERIAL  modelo $(sh_dev 'getprop ro.product.model')  Android $(sh_dev 'getprop ro.build.version.release') (SDK $(sh_dev 'getprop ro.build.version.sdk'))  ABI $ABI"
    echo "SoC/GPU:      $(sh_dev 'getprop ro.soc.model') / $(sh_dev 'getprop ro.hardware.egl') vulkan=$(sh_dev 'getprop ro.hardware.vulkan')"
    echo "pacote:       $(jget "$tmp/inspect.json" package)  $(version_info)"
    echo "Title ID:     $(jget "$tmp/inspect.json" title_id)"
    echo "APK:          sha256 $(jget "$tmp/inspect.json" apk_sha256)"
    echo "certificado:  sha256 $(jget "$tmp/inspect.json" signer_sha256)"
    echo "motor:        sha256 $host  build ID $(jget "$tmp/inspect.json" host_build_id)  ($(host_label "$host"))"
    echo "classes.dex:  sha256 $(jget "$tmp/inspect.json" classes_dex_sha256)"
    echo "debuggable:   manifesto=$(jget "$tmp/inspect.json" debuggable)  Android=$(android_debuggable)"
    echo "jogo:         $(sh_dev "pidof $PKG >/dev/null && echo aberto || echo fechado")"
  } | tee "$r"
  cp "$tmp/inspect.json" "$d/identidade-$s.json"
  echo "salvo em: $r"
}

cmd_estado() {
  pick_device
  local apk; apk="$(apk_path)"
  echo "aparelho: $SERIAL  ($ABI)"
  echo "pacote:   $PKG  $(version_info)  debuggable=$(android_debuggable)"
  local tmp; tmp="$(mktemp -d)"; TMPDIRS+=("$tmp")
  adb -s "$SERIAL" pull "$apk" "$tmp/base.apk" >/dev/null
  local host; host="$(python3 -I -c 'import sys,zipfile,hashlib; print(hashlib.sha256(zipfile.ZipFile(sys.argv[1]).read("lib/arm64-v8a/libdmhost.so")).hexdigest())' "$tmp/base.apk")"
  echo "motor:    $host  ($(host_label "$host"))"
  echo "jogo:     $(sh_dev "pidof $PKG >/dev/null && echo aberto || echo fechado")"
  echo "env.txt (linhas deste kit e o alvo de FPS do perfil):"
  sh_dev "grep -E '^[[:space:]]*(DM_VK_SGSR2|DM_UE_|DM_GPU_TICK_RATE|DM_FPS_TARGET)' '$ENV_FILE' 2>/dev/null || echo '  (nenhuma)'" | sed 's/^/  /'
  echo "opções salvas no menu (graphics.settings):"
  sh_dev "grep -E '^(sgsr2|fps_limit|ue_budget|dyn_scale)' '$REMOTE/graphics.settings' 2>/dev/null || echo '  (ainda não salvas)'" | sed 's/^/  /'
}

cmd_copiar_apk() {
  pick_device
  local code; code="$(version_code)"
  [[ "$code" =~ ^[0-9]+$ ]] || fail "não consegui ler o versionCode"
  mkdir -p "$WORK/apk"
  local dst="$WORK/apk/base-${code}.apk"
  pull_installed "$dst"
  kit inspect --apk "$dst" > "$dst.inspect.json" || { rm -f "$dst"; fail "o APK copiado não passou na verificação (assinatura v2, manifesto)"; }
  [[ "$(jget "$dst.inspect.json" title_id)" == 01006C300E9F0000 ]] || fail "o APK instalado não é o DQXI S (Title ID $(jget "$dst.inspect.json" title_id))"
  (cd "$WORK/apk" && sha256sum "base-${code}.apk" > "base-${code}.apk.sha256")
  echo "copiado: $dst"; cat "$dst.sha256"
  echo "motor: $(jget "$dst.inspect.json" host_sha256) ($(host_label "$(jget "$dst.inspect.json" host_sha256)")), debuggable=$(jget "$dst.inspect.json" debuggable)"
}

cmd_motor() {   # importa o artefato do GitHub Actions: só os 4 arquivos esperados (e os textos das licenças), hashes conferidos, marcas do SGSR 2 e do perfil
  local z="${1:-}"
  [[ -n "$z" ]] || fail "uso: motor ~/storage/downloads/dqxi-sgsr2-engine-<commit>.zip  (baixe pelo Drive ou pelo GitHub Actions)"
  [[ -f "$z" ]] || fail "não achei o arquivo $z (o download terminou? confira o nome com:  ls ~/storage/downloads)"
  local d="$WORK/motor/$(stamp)"; mkdir -p "$d"
  python3 -I - "$z" "$d" <<'PY' || fail "o zip não é o artefato do motor"
import re, sys, zipfile
want = {'libdmhost.so', 'engine-receipt.json', 'SHA256SUMS.txt', 'LEIA-ME.txt'}
with zipfile.ZipFile(sys.argv[1]) as z:
    names = set(z.namelist())
    lic = {n for n in names - want if re.fullmatch(r'LICENSE-[A-Za-z0-9.-]+\.(txt|md)', n)}   # textos das licenças, sem pastas
    if not want <= names or names - want - lic:
        sys.exit('conteúdo inesperado: %s' % sorted(names))
    for n in want | lic:
        open(sys.argv[2] + '/' + n, 'wb').write(z.read(n))
PY
  (cd "$d" && sha256sum -c SHA256SUMS.txt) || fail "os hashes do artefato não conferem"
  kit check-host --host "$d/libdmhost.so" > "$d/check-host.json" || fail "o motor não tem as marcas do SGSR 2 / perfil do DQXI"
  [[ "$(jget "$d/engine-receipt.json" problems)" == "[]" ]] || fail "o recibo do artefato lista problemas: $(jget "$d/engine-receipt.json" problems)"
  echo "motor importado: $d/libdmhost.so"
  echo "  sha256 $(jget "$d/check-host.json" sha256)  build ID $(jget "$d/check-host.json" build_id)  commit $(jget "$d/engine-receipt.json" commit)"
  printf '%s %s\n' "$(jget "$d/check-host.json" sha256)" "SGSR 2 do artefato $(jget "$d/engine-receipt.json" commit | cut -c1-12)" >> "$WORK/known-hosts.txt"
}

latest_apk_copy() { ls -t "$WORK"/apk/base-*.apk 2>/dev/null | head -n 1 || true; }
latest_motor() { ls -t "$WORK"/motor/*/libdmhost.so 2>/dev/null | head -n 1 || true; }

key_search() {   # key_search <sha256 do certificado>: arquivos .json das pastas comuns que têm a chave desse certificado (só os caminhos)
  # Download e Documents com uma subpasta (o seletor de arquivos do Android às vezes cria uma); ~/.config/nx2android é onde o criador
  # do N+ guarda a chave fora do Windows e do Mac (porter/paths.py, settings_root), caso ele tenha rodado no próprio Termux
  local cfg="${XDG_CONFIG_HOME:-$HOME/.config}/nx2android"
  local -a deep=("$HOME/storage/downloads" "$HOME/storage/shared/Download" "$HOME/storage/shared/Documents")
  # o criador do N+ no celular (pacote org.nx2a.builder.*) guarda as chaves em Android/media/<pacote>/keys/<sha256 do certificado>.json;
  # ~/dqxi-sgsr2/chaves é onde creator_keys_copy deixa a cópia quando o Termux não consegue ler essa pasta
  local -a flat=("$HOME/storage/shared" "$WORK" "$WORK/chaves" "$HOME" "$cfg" "$cfg/signing-keys" "$cfg/signing-key-backups"
                 "$cfg/developer" "$cfg/developer/signing-keys" "$cfg/developer/signing-key-backups"
                 "$HOME"/storage/shared/Android/media/org.nx2a.*/keys)
  local -a files=() d f
  for d in "${deep[@]}"; do
    [[ -d "$d" ]] || continue
    for f in "$d"/*.json "$d"/*/*.json; do [[ -f "$f" ]] && files+=("$f"); done
  done
  for d in "${flat[@]}"; do
    [[ -d "$d" ]] || continue
    for f in "$d"/*.json; do [[ -f "$f" ]] && files+=("$f"); done
  done
  (( ${#files[@]} )) || return 0
  kit find-key --signer "$1" --path "${files[@]}" || true
}

creator_keys_copy() {   # creator_keys_copy <sha256 do certificado>: COPIA a chave do criador do N+ do celular para ~/dqxi-sgsr2/chaves
  # pelo adb (que lê Android/media mesmo quando o Termux não lê). Só leitura no celular: o original não é movido, trocado nem apagado.
  local signer="$1" list f want='' name dst="$WORK/chaves" n=0
  [[ "$signer" =~ ^[0-9a-f]{64}$ ]] || return 0
  pick_device
  # caminhos relativos a Android/media (org.nx2a.<…>/keys/<arquivo>.json), qualquer que seja o caminho real de /sdcard
  list="$(sh_dev "cd /sdcard/Android/media 2>/dev/null && ls -1 org.nx2a.*/keys/*.json 2>/dev/null" || true)"
  [[ -n "$list" ]] || return 0
  while IFS= read -r f; do [[ "$f" == */keys/"$signer".json ]] && want="$f"; done <<< "$list"
  [[ -n "$want" ]] && list="$want"   # o arquivo com o nome do certificado do port; sem ele, todas (no máximo 32) para conferir
  ( umask 077; mkdir -p "$dst" ); chmod 700 "$dst"
  while IFS= read -r f; do
    [[ "$f" =~ ^(org\.nx2a\.[A-Za-z0-9_.]+)/keys/([A-Za-z0-9_.-]+\.json)$ ]] || continue
    (( n++ < 32 )) || break
    name="${BASH_REMATCH[1]}-${BASH_REMATCH[2]}"
    [[ -f "$dst/$name" ]] && continue
    if adb -s "$SERIAL" pull "/sdcard/Android/media/$f" "$dst/$name.partial" >/dev/null 2>&1; then
      chmod 600 "$dst/$name.partial"; mv "$dst/$name.partial" "$dst/$name"
      printf 'copiada do criador do N+ (o original fica onde está): Android/media/%s\n' "$f" >&2
    else
      rm -f "$dst/$name.partial"
    fi
  done <<< "$list"
}

key_find() {   # key_find <sha256 do certificado>: os caminhos com a chave; procura nas pastas e, se não achar, copia a do criador do N+ do celular
  local found; found="$(key_search "$1")"
  if [[ -z "$found" ]]; then creator_keys_copy "$1" || true; found="$(key_search "$1")"; fi
  printf '%s' "$found"
}

key_help() {   # key_help <sha256 do certificado>: onde está a chave e como trazê-la (texto para o usuário; não procura nada)
  echo "nenhum arquivo .json com a chave do certificado ${1:0:12}… em Downloads, Documents (e uma subpasta), ~/dqxi-sgsr2, ~"
  echo "nem em Android/media/org.nx2a.*/keys (onde o criador do N+ no celular guarda as chaves)."
  echo "A chave fica dentro do criador do N+ que gerou o port (o app N+ no celular ou o N+ no computador). Ela não sai do APK."
  echo "  - criador no celular: o arquivo é Android/media/org.nx2a.builder.<…>/keys/${1:0:12}….json. Deixe o celular conectado"
  echo "    pelo adb e rode de novo; ou exporte a assinatura pelo app e salve o .json em Downloads."
  echo "  - criador no computador (Windows): 'Assinaturas dos seus jogos' > linha que termina em ${1:0:12} > 'Exportar a selecionada…'"
  echo "    (ou copie %APPDATA%\\nx2android\\signing-key.json) e leve o arquivo para Downloads no celular."
  echo "Esse arquivo é a sua chave privada: guarde só no celular e não mande para ninguém. Depois rode de novo: bash dqxi_sgsr2.sh chave"
}

cmd_chave() {   # acha o arquivo de assinaturas do N+ que tem a chave do port copiado (o arquivo nunca sai do celular)
  local apk; apk="$(latest_apk_copy)"; [[ -n "$apk" ]] || fail "rode antes: copiar-apk"
  local signer; signer="$(jget "$apk.inspect.json" signer_sha256)"
  local found; found="$(key_find "$signer")"
  # sem a chave: uma recusa explicada (fail), não um "return 1", que o trap ERR mostraria como erro inesperado do kit
  [[ -n "$found" ]] || { key_help "$signer"; fail "a chave do port ainda não está no celular (nada foi alterado)"; }
  echo "chave do port encontrada (certificado ${signer:0:12}…):"
  local f; while IFS= read -r f; do printf '  %s\n' "$f"; done <<< "$found"
}

cmd_preparar() {
  local key="${1:-}" host="${2:-}" extra="${3:-}"
  local apk; apk="$(latest_apk_copy)"
  [[ -n "$apk" ]] || fail "rode antes: copiar-apk"
  if [[ -z "$key" || "$key" == auto ]]; then
    local signer found; signer="$(jget "$apk.inspect.json" signer_sha256)"; found="$(key_find "$signer")"; key="${found%%$'\n'*}"
    [[ -n "$key" ]] || { key_help "$signer"; fail "sem a chave do port não dá para gerar o APK (o Android recusaria outra assinatura)"; }
    echo "chave: $key"
  fi
  if [[ -z "$host" || "$host" == ultimo ]]; then
    host="$(latest_motor)"; [[ -n "$host" ]] || fail "rode antes: motor ~/storage/downloads/dqxi-sgsr2-engine-<commit>.zip"
    echo "motor: $host"
  fi
  [[ -f "$key" ]] || fail "não achei o arquivo de chave $key (rode: bash dqxi_sgsr2.sh chave)"
  [[ -f "$host" ]] || fail "não achei o motor $host"
  (cd "$WORK/apk" && sha256sum -c "$(basename "$apk").sha256" >/dev/null) || fail "a cópia do APK não confere com o hash salvo"
  local out="$WORK/out-$(stamp)"
  kit build --apk "$apk" --key "$key" --host "$host" --out "$out" $extra ${DQXI_ALLOW_UNKNOWN_SOURCE:+--allow-unknown-source}
  echo; echo "gerados em: $out"
  echo "próximo passo: feche o jogo e rode  bash dqxi_sgsr2.sh instalar   (instala $out/$( [[ -n "$extra" ]] && echo dqxi-sgsr2-debuggable.apk || echo dqxi-sgsr2.apk ))"
}

install_checked() {   # install_checked <apk> <rótulo>: preflight contra o instalado, confirmação, adb install -r e conferência depois
  local f="$1" what="$2"
  pick_device; game_closed
  local d="$WORK/relatorios"; mkdir -p "$d"
  local s; s="$(stamp)"
  local tmp; tmp="$(mktemp -d)"; TMPDIRS+=("$tmp")
  pull_installed "$tmp/instalado.apk"
  kit preflight --apk "$f" --installed "$tmp/instalado.apk" > "$tmp/preflight.json" || fail "recusado na verificação: nada foi instalado"
  local new_code new_dbg kind; new_code="$(jget "$tmp/preflight.json" new_version_code)"; new_dbg="$(jget "$tmp/preflight.json" new_debuggable)"
  kind="$(jget "$tmp/preflight.json" new_host_kind)"
  if [[ "$what" == restaurar && "$kind" != original ]]; then fail "este APK não tem o motor original (tem: $kind)"; fi
  echo "$what: $(basename "$f")"
  echo "  pacote $(jget "$tmp/preflight.json" package), Title ID $(jget "$tmp/preflight.json" title_id), versão $(jget "$tmp/preflight.json" version_name)"
  echo "  versionCode $(jget "$tmp/preflight.json" installed_version_code) -> $new_code; motor $kind; debuggable $(jget "$tmp/preflight.json" installed_debuggable) -> $new_dbg"
  echo "  mesma assinatura do instalado: saves, mods, tradução, driver e configurações ficam."
  confirm "$what"
  adb -s "$SERIAL" install -r "$f" 2>&1 | tr -d '\r' | tee "$tmp/install.txt"
  if ! grep -q '^Success' "$tmp/install.txt"; then
    if grep -q 'INSTALL_FAILED_UPDATE_INCOMPATIBLE\|INSTALL_PARSE_FAILED_NO_CERTIFICATES' "$tmp/install.txt"; then
      fail "o Android recusou a assinatura. NÃO desinstale o jogo (apagaria os saves). Nada mudou."
    fi
    fail "a instalação falhou (veja acima). O port instalado continua o mesmo."
  fi
  local got; got="$(version_code)"
  [[ "$got" == "$new_code" ]] || fail "depois da instalação o versionCode é $got, esperado $new_code"
  [[ "$(sh_dev "sha256sum '$(apk_path)'" | cut -d' ' -f1)" == "$(sha256sum "$f" | cut -d' ' -f1)" ]] || fail "o APK instalado não confere com o arquivo"
  local adbg; adbg="$(android_debuggable)"
  { echo "$what $(basename "$f") em $s"; cat "$tmp/preflight.json"; cat "$tmp/install.txt"; echo "versionCode depois: $got"; echo "debuggable no Android: $adbg"; } > "$d/instalacao-$s.txt"
  echo "instalado e conferido: versionCode $got, debuggable no Android: $adbg"
  if [[ "$new_dbg" == true ]]; then
    [[ "$adbg" == sim ]] || fail "o manifesto diz debuggable, mas o Android não marcou o pacote como DEBUGGABLE"
    cmd_depuracao
  elif [[ "$adbg" == sim ]]; then
    fail "o APK não é debuggable, mas o Android marcou o pacote como DEBUGGABLE"
  fi
  echo "relatório: $d/instalacao-$s.txt"
}

cmd_instalar() {
  local f="${1:-}"
  if [[ -z "$f" ]]; then
    local out; out="$(ls -td "$WORK"/out-*/ 2>/dev/null | head -n 1 || true)"
    for f in "${out}dqxi-sgsr2-debuggable.apk" "${out}dqxi-sgsr2.apk" ''; do [[ -n "$f" && -f "$f" ]] && break; done
    [[ -n "$f" ]] || fail "nenhum APK gerado: rode antes preparar-diag (ou preparar)"
    echo "APK mais recente: $f"
  fi
  [[ -f "$f" ]] || fail "não achei o arquivo $f"
  install_checked "$f" instalar
}

cmd_restaurar() {
  local f="${1:-}"
  [[ -n "$f" ]] || f="$(ls -t "$WORK"/out-*/dqxi-restore.apk 2>/dev/null | head -n 1)"
  [[ -f "$f" ]] || fail "uso: restaurar [dqxi-restore.apk]  (nenhum encontrado em $WORK/out-*)"
  install_checked "$f" restaurar
  echo "motor original de volta. Para voltar também o env.txt: restaurar-env"
}

cmd_depuracao() {   # etapa 2: o Android marcou DEBUGGABLE? run-as funciona? (não presume: testa e registra)
  [[ -n "${SERIAL:-}" ]] || pick_device
  local d="$WORK/relatorios"; mkdir -p "$d"
  local r; r="$d/depuracao-$(stamp).txt"
  local flags out rc
  flags="$(pkg_flags)"
  set +e
  out="$(adb -s "$SERIAL" shell "run-as $PKG id" 2>&1 | tr -d '\r')"; rc=$?
  set -e
  {
    echo "flags do pacote: ${flags:-(não lidas)}"
    echo "run-as $PKG id  ->  código $rc"
    echo "$out" | sed 's/^/  /'
    if [[ $rc == 0 && "$out" == uid=* ]]; then
      echo "pasta privada (só nomes e tamanhos, nada é lido nem alterado):"
      sh_dev "run-as $PKG sh -c 'pwd; ls -la; du -sk * 2>/dev/null'" | sed 's/^/  /'
      echo "RESULTADO: run-as funciona."
    else
      echo "RESULTADO: run-as NÃO funciona com este APK/aparelho (o APK instalado é o debuggable? o Android permite run-as aqui?)."
    fi
  } | tee "$r"
  echo "salvo em: $r"
}

cmd_backup_dados() {   # cópia só de leitura da pasta privada (saves ficam nela), pelo run-as do APK debuggable
  pick_device; game_closed
  [[ "$(sh_dev "run-as $PKG id 2>&1" || true)" == uid=* ]] || fail "o run-as não funciona: instale antes o APK debuggable (preparar-diag + instalar)"
  mkdir -p "$WORK/backup"
  local s; s="$(stamp)"
  local f="$WORK/backup/dados-$s.tar"
  adb -s "$SERIAL" exec-out "run-as $PKG tar -cf - --exclude=./cache --exclude=./code_cache ." > "$f.partial" || fail "a cópia falhou"
  tar -tf "$f.partial" > "$f.lista.txt" 2>/dev/null || { rm -f "$f.partial"; fail "a cópia não é um tar válido (nada foi alterado no aparelho)"; }
  [[ -s "$f.lista.txt" ]] || { rm -f "$f.partial"; fail "a cópia veio vazia"; }
  mv "$f.partial" "$f"
  (cd "$WORK/backup" && sha256sum "dados-$s.tar" > "dados-$s.tar.sha256")
  echo "backup da pasta privada: $f ($(wc -l < "$f.lista.txt") itens, $(du -h "$f" | cut -f1))"
  cat "$f.sha256"
}

cmd_logcat() {
  local n="${1:-5000}"; [[ "$n" =~ ^[0-9]+$ ]] || fail "uso: logcat [linhas]"
  pick_device
  local d="$WORK/logs"; mkdir -p "$d"
  local f; f="$d/logcat-$(stamp).txt"
  local pid; pid="$(sh_dev "pidof $PKG 2>/dev/null || true" | awk '{print $1}')"
  if [[ -n "$pid" ]]; then
    adb -s "$SERIAL" logcat -d -v threadtime --pid="$pid" > "$f" || fail "não consegui ler o logcat"
  else
    adb -s "$SERIAL" logcat -d -v threadtime -t "$n" > "$f" || fail "não consegui ler o logcat"
  fi
  adb -s "$SERIAL" logcat -d -b crash -v threadtime > "${f%.txt}-crash.txt" 2>/dev/null || true
  echo "logcat salvo (fica no aparelho): $f  ($(wc -l < "$f") linhas$( [[ -n "$pid" ]] && echo ", só do processo $pid"))"
  echo "  linhas do motor: $(grep -c -E 'dmhost|nx2a|SGSR|vulkan|adreno' "$f" || true); falhas fatais: $(grep -c 'F DEBUG\|FATAL' "$f" || true)"
}

env_backup() {   # copia o env.txt atual para o Termux e para o lado do jogo; imprime o caminho local
  mkdir -p "$WORK/backup"
  local s; s="$(stamp)"
  local local_copy="$WORK/backup/env-${s}.txt"
  adb -s "$SERIAL" pull "$ENV_FILE" "$local_copy" >/dev/null || fail "não consegui copiar $ENV_FILE"
  (cd "$WORK/backup" && sha256sum "env-${s}.txt" > "env-${s}.txt.sha256")
  if [[ ! -f "$WORK/backup/env-original.txt" ]]; then   # o estado de antes de qualquer mudança deste script
    cp "$local_copy" "$WORK/backup/env-original.txt"
    (cd "$WORK/backup" && sha256sum env-original.txt > env-original.txt.sha256)
  fi
  sh_dev "cp '$ENV_FILE' '$ENV_FILE.bak.dqxisgsr2.${s}'"
  [[ "$(sh_dev "sha256sum '$ENV_FILE.bak.dqxisgsr2.${s}'" | cut -d' ' -f1)" == "$(cut -d' ' -f1 "$local_copy.sha256")" ]] || fail "backup no aparelho não confere"
  printf '%s' "$local_copy"
}

env_push() {   # env_push <arquivo local>: grava no lugar do env.txt e confere o hash
  local f="$1" want; want="$(sha256sum "$f" | cut -d' ' -f1)"
  adb -s "$SERIAL" push "$f" "$ENV_FILE.new.dqxisgsr2" >/dev/null
  sh_dev "mv '$ENV_FILE.new.dqxisgsr2' '$ENV_FILE'"
  [[ "$(sh_dev "sha256sum '$ENV_FILE'" | cut -d' ' -f1)" == "$want" ]] || fail "o env.txt gravado não confere; restaure com: restaurar-env"
}

env_edit() {   # env_edit <regex das chaves> [linhas novas...]: tira as chaves e acrescenta as linhas, com backup verificável; imprime o backup
  local keys="$1"; shift
  pick_device; game_closed
  [[ "$(sh_dev "test -f '$ENV_FILE' && echo ok || true")" == ok ]] || fail "não achei $ENV_FILE"
  local backup; backup="$(env_backup)"
  local tmp; tmp="$(mktemp)"
  grep -vE "^[[:space:]]*(${keys})[[:space:]]*=" "$backup" > "$tmp" || true
  local l; for l in "$@"; do printf '%s\n' "$l" >> "$tmp"; done
  env_push "$tmp"; rm -f "$tmp"
  echo "backup: $backup"
}

cmd_ensaio() {
  local key
  [[ $# == 2 ]] || fail "uso: ensaio <variante|saida|grupo|cpu|residual|rcas16|turbo|ritmo|interpolacao> <valor>"
  case "$1/$2" in
    variante/2cs|variante/3cs|variante/thermal) key=DM_VK_SGSR2_VARIANT ;;
    saida/1600|saida/1728|saida/1920) key=DM_VK_SGSR2_OUTPUT_WIDTH ;;
    grupo/8x8|grupo/16x16|grupo/32x8) key=DM_VK_SGSR2_GROUP ;;
    cpu/0|cpu/1) key=DM_VK_SGSR2_CPU_TIMING ;;
    residual/0|residual/1) key=DM_VK_SGSR2_RESIDUAL ;;
    rcas16/0|rcas16/1) key=DM_VK_SGSR2_RCAS_FP16 ;;
    interpolacao/0|interpolacao/1) key=DM_VK_SGSR2_FG ;;
    ritmo/30|ritmo/40|ritmo/60) key=DM_FPS_PIN ;;
    turbo/auto|turbo/need|turbo/1) key=DM_GPU_TURBO ;;
    *) fail "opção ou valor desconhecido (variante 2cs/3cs/thermal, saida 1600/1728/1920, grupo 8x8/16x16/32x8, cpu/residual/rcas16 0/1, turbo 1/auto/need, ritmo 30/40/60, interpolacao 0/1)" ;;
  esac
  env_edit "$key" "$key=$2"
}

cmd_ident() {
  local on="$1"
  if [[ "$on" == 1 ]]; then env_edit "$DIAG_KEYS" DM_VK_SGSR2_IDENT=1 DM_VK_SGSR2_TIMING=1; else env_edit "$DIAG_KEYS"; fi
  echo "diagnóstico SGSR 2 $([[ "$on" == 1 ]] && echo ligado || echo desligado). Abra o jogo, ande ~1 min com SGSR 2 ligado no menu, feche e rode: log"
}

cmd_scan() {
  if [[ "$1" == 1 ]]; then env_edit "$SCAN_KEYS" DM_UE_CVAR_SCAN=1; else env_edit "$SCAN_KEYS"; fi
  echo "varredura das variáveis de console $([[ "$1" == 1 ]] && echo ligada || echo desligada) (só leitura; aparece no log uns segundos depois do título)."
}

cmd_tick() {
  if [[ "$1" == antigo ]]; then env_edit "$TICK_KEYS" DM_GPU_TICK_RATE=19.2; else env_edit "$TICK_KEYS"; fi
  echo "relógio da GPU para o jogo: $([[ "$1" == antigo ]] && echo '19,2 MHz (como antes do rev .3)' || echo 'o do perfil (614,4 MHz no DQXI)'). Vale ao abrir o jogo."
}

cmd_vetores() {   # liga/desliga o censo dos vetores de movimento (DM_VK_SGSR2_MVSCAN=1) e a varredura larga das variáveis (DM_UE_CVAR_SCAN=2)
  if [[ "$1" == 1 ]]; then
    env_edit "$MV_KEYS" DM_VK_SGSR2_MVSCAN=1 DM_UE_CVAR_SCAN=2
    echo "censo de vetores de movimento ligado (precisa do motor rev .5 ou mais novo; só leitura: não muda a imagem nem o save)."
    echo "Agora: abra o jogo, carregue o save, vá para um lugar aberto com gente andando (uma cidade) e rode:  vetores-capturar"
  else
    env_edit "$MV_KEYS"
    echo "censo de vetores de movimento desligado (a varredura das variáveis também)."
  fi
}

cmd_vetores_capturar() {   # pede a captura ao motor (arquivo mv_capturar), espera o "[MV] capture N: done" e analisa
  local secs="${1:-240}"
  [[ "$secs" =~ ^[0-9]+$ ]] && (( secs >= 60 && secs <= 900 )) || fail "uso: vetores-capturar [segundos]  (de 60 a 900)"
  pick_device
  [[ -n "$(sh_dev "pidof $PKG 2>/dev/null || true")" ]] || fail "abra o jogo, carregue o save e pare num lugar com gente andando antes de capturar"
  if [[ -z "$(sh_dev "grep -m1 -F '[MV] motion vector census on' '$REMOTE/log.txt' 2>/dev/null || true")" ]]; then
    local hook; hook="$(sh_dev "grep -m1 -oE 'SGSR2: on .hook [^,]+' '$REMOTE/log.txt' 2>/dev/null || true")"
    fail "o censo não está ligado nesta sessão do jogo${hook:+ (log: $hook)}. Feche o jogo, rode vetores-ligar (com motor anterior ao rev .5: antes motor, preparar e instalar com o artefato novo) e abra o jogo de novo"
  fi
  local d; d="$WORK/vetores/$(stamp)"; mkdir -p "$d"
  local start; start="$(sh_dev "wc -l < '$REMOTE/log.txt' 2>/dev/null || echo 0" | tr -dc 0-9)"; start="${start:-0}"
  sh_dev "touch '$REMOTE/mv_capturar'"
  [[ "$(sh_dev "test -f '$REMOTE/mv_capturar' && echo ok || true")" == ok ]] || fail "não consegui criar o pedido de captura em $REMOTE"
  echo "pedido de captura feito. VOLTE AO JOGO AGORA e ande com o personagem girando a câmera, sem abrir menus, por uns 30 s."
  echo "(o motor captura de 4 a 8 s depois de o jogo voltar à tela; este comando espera até ${secs} s e avisa aqui quando terminar)"
  local t=0 seen='' finished='' new
  while (( t < secs )); do
    sleep 3; t=$(( t + 3 ))
    new="$(sh_dev "tail -n +$(( start + 1 )) '$REMOTE/log.txt' 2>/dev/null | grep -F '[MV] capture' || true")"
    if [[ -z "$seen" && "$new" == *"capture requested"* ]]; then seen=1; echo "  o jogo viu o pedido (${t} s): continue andando..."; fi
    if grep -qE '\[MV\] capture [0-9]+: done' <<< "$new"; then finished=1; break; fi
  done
  local tmp; tmp="$(mktemp -d)"; TMPDIRS+=("$tmp")
  adb -s "$SERIAL" pull "$REMOTE/log.txt" "$tmp/log.txt" >/dev/null 2>&1 || fail "não consegui copiar o log.txt"
  local total; total="$(wc -l < "$tmp/log.txt")"
  if (( total >= start )); then tail -n "+$(( start + 1 ))" "$tmp/log.txt" > "$d/log.txt"; else cp "$tmp/log.txt" "$d/log.txt"; fi
  grep -E 'main: cvar main\+|console variable census|SGSR2: on \(hook|\[MV\] motion vector census on' "$tmp/log.txt" > "$d/censo-cvars.txt" || true
  # as imagens de 2 canais que o motor salvou nesta captura: só os nomes pass_NN.ppm das linhas "RG16" (o caminho é sempre a pasta do jogo), até 8
  local n=0 name
  while read -r name; do
    [[ "$name" =~ ^pass_[0-9]{2}\.ppm$ ]] && (( n < 8 )) || continue
    adb -s "$SERIAL" pull "$REMOTE/$name" "$d/$name" >/dev/null 2>&1 || { warn "não consegui copiar $name"; continue; }
    adb -s "$SERIAL" pull "$REMOTE/$name.f32" "$d/$name.f32" >/dev/null 2>&1 || warn "não consegui copiar $name.f32"
    n=$(( n + 1 ))
  done < <({ grep -E 'pass dump [0-9]+: [0-9]+x[0-9]+ RG16 format' "$d/log.txt" || true; } | grep -oE 'pass_[0-9]{2}\.ppm$' | sort -u)
  local verdict_status=0
  python3 -I "$HERE/dqxi_vetores.py" "$d" > "$d/relatorio.txt" || verdict_status=$?
  echo; cat "$d/relatorio.txt"; echo
  if [[ -z "$finished" ]]; then
    if [[ -z "$seen" ]]; then warn "o jogo não viu o pedido em ${secs} s: ele precisa estar na tela (não no menu inicial). Rode vetores-capturar de novo"
    else warn "a captura não terminou em ${secs} s: rode vetores-capturar de novo e continue andando no jogo"; fi
  fi
  echo "captura salva em: $d  ($n imagem(ns) de 2 canais; as imagens ficam só no aparelho, o pacote leva o relatório e os logs)"
  echo "Para compartilhar apenas as contagens: vetores-resumo. Depois feche o jogo e rode vetores-desligar."
  return "$verdict_status"
}

cmd_vetores_relatorio() {
  local d="${1:-}"
  [[ -n "$d" ]] || d="$(ls -td "$WORK"/vetores/*/ 2>/dev/null | head -n 1 || true)"
  d="${d%/}"
  [[ -n "$d" && -d "$d" ]] || fail "nenhuma captura em $WORK/vetores: rode vetores-capturar com o jogo aberto"
  if [[ "${2:-}" == resumo ]]; then python3 -I "$HERE/dqxi_vetores.py" --resumo "$d"; return; fi
  python3 -I "$HERE/dqxi_vetores.py" "$d" > "$d/relatorio.txt" || { cat "$d/relatorio.txt"; return 1; }
  cat "$d/relatorio.txt"
}

# GFXReconstruct (LunarG, MIT): captura das chamadas Vulkan do jogo no próprio celular. A camada vem dentro do app de replay oficial;
# o Android só a carrega num app debuggable, pelas 4 chaves "gpu_debug" das configurações globais (guardadas antes e restauradas depois)
GFXR_APP='com.lunarg.gfxreconstruct.replay'
GFXR_LAYER='VK_LAYER_LUNARG_gfxreconstruct'
GFXR_KEYS='enable_gpu_debug_layers gpu_debug_app gpu_debug_layers gpu_debug_layer_app'
GFXR_PROPS='debug.gfxrecon.capture_file debug.gfxrecon.capture_android_trigger debug.gfxrecon.capture_trigger_frames debug.gfxrecon.capture_file_timestamp
  debug.gfxrecon.memory_tracking_mode debug.gfxrecon.log_file debug.gfxrecon.log_file_create_new debug.gfxrecon.log_file_flush_after_write'
# Rastreio de memória "userfaultfd": o padrão da camada ("page_guard") pega as escritas com um tratador de SIGSEGV, e o N+ instala o dele
# (host/crash.c, crash_install) e encerra o jogo em qualquer falha que os seus ganchos não reconheçam: o manual do GFXReconstruct indica
# userfaultfd para apps com tratador próprio. A camada escreve o seu log em gfxr-log.txt na pasta do jogo (lido pelo diagnóstico)

gfxr_diag() {   # o que o Android, a camada e o motor disseram: ~/dqxi-sgsr2/gfxr/<data>/ (entra no pacote; sem linhas de outros apps)
  local d t; d="$WORK/gfxr/$(stamp)"; t="$(mktemp -d)"; TMPDIRS+=("$t"); mkdir -p "$d"
  adb -s "$SERIAL" logcat -d -v threadtime -b main,system,crash 2>/dev/null | tr -d '\r' > "$t/logcat.txt" || true
  adb -s "$SERIAL" pull "$REMOTE/gfxr-log.txt" "$t/gfxr-log.txt" >/dev/null 2>&1 || true
  adb -s "$SERIAL" pull "$REMOTE/log.txt" "$t/log.txt" >/dev/null 2>&1 || true
  echo "diagnóstico ($d):"
  python3 -I "$HERE/dqxi_gfxr_diag.py" "$t/logcat.txt" "$t/gfxr-log.txt" "$t/log.txt" "$d" "$PKG" | sed 's/^/  /' || warn "não consegui montar o diagnóstico"
}

cmd_gfxr_diagnostico() { pick_device; gfxr_diag; echo "Para mandar:  bash dqxi_sgsr2.sh pacote"; }

cmd_gfxr_instalar() {   # tira tools/replay-debug.apk do .zip Android oficial (Downloads), confere o pacote e a camada arm64, instala com confirmação
  local zip="${1:-}"
  [[ -n "$zip" ]] || zip="$(ls -t "$HOME"/storage/downloads/gfxreconstruct-*-android.zip "$HOME"/storage/shared/Download/gfxreconstruct-*-android.zip 2>/dev/null | head -n 1 || true)"
  [[ -n "$zip" && -f "$zip" ]] || fail "baixe pelo navegador o gfxreconstruct-<versão>-android.zip (https://github.com/LunarG/gfxreconstruct/releases) e rode de novo"
  pick_device
  local d="$WORK/gfxr"; mkdir -p "$d"
  python3 -I - "$zip" "$d/replay-debug.apk" "$HERE/axml_edit.py" "$GFXR_APP" <<'PY' || fail "o .zip não é o pacote Android do GFXReconstruct esperado: nada foi instalado"
import importlib.util, shutil, sys, zipfile
names = [n for n in zipfile.ZipFile(sys.argv[1]).namelist() if n.endswith('/tools/replay-debug.apk')]
if len(names) != 1:
    sys.exit('sem tools/replay-debug.apk')
with zipfile.ZipFile(sys.argv[1]).open(names[0]) as src, open(sys.argv[2], 'wb') as dst:
    shutil.copyfileobj(src, dst)
spec = importlib.util.spec_from_file_location('ax', sys.argv[3]); ax = importlib.util.module_from_spec(spec); spec.loader.exec_module(ax)
apk = zipfile.ZipFile(sys.argv[2])
if ax.summary(apk.read('AndroidManifest.xml'))['package'] != sys.argv[4] or 'lib/arm64-v8a/libVkLayer_gfxreconstruct.so' not in apk.namelist():
    sys.exit('pacote ou camada inesperados')
PY
  echo "app do GFXReconstruct: $(basename "$zip") → $d/replay-debug.apk"
  echo "  sha256 $(sha256sum "$d/replay-debug.apk" | cut -d' ' -f1); pacote $GFXR_APP (um app separado: não mexe no jogo)"
  confirm gfxr
  local out; out="$(adb -s "$SERIAL" install -g -t -r "$d/replay-debug.apk" 2>&1 | tr -d '\r')"; echo "$out"
  grep -q '^Success' <<< "$out" || fail "a instalação do app do GFXReconstruct falhou (veja acima); o jogo não foi tocado"
  echo "instalado. Próximo: feche o jogo e rode  gfxr-ligar"
}

cmd_gfxr_ligar() {   # guarda as 4 chaves gpu_debug (backup com hash), liga a camada só para o jogo e deixa a captura esperando o gatilho
  pick_device; game_closed
  [[ -n "$(sh_dev "pm path $GFXR_APP 2>/dev/null || true")" ]] || fail "instale antes o app do GFXReconstruct:  gfxr-instalar"
  mkdir -p "$WORK/backup"
  local s k b; s="$(stamp)"; b="$WORK/backup/gpu-settings-$s.txt"
  for k in $GFXR_KEYS; do printf '%s=%s\n' "$k" "$(sh_dev "settings get global $k")"; done > "$b"
  (cd "$WORK/backup" && sha256sum "gpu-settings-$s.txt" > "gpu-settings-$s.txt.sha256")
  if [[ ! -f "$WORK/backup/gpu-settings-original.txt" ]]; then   # o estado de antes da primeira mudança deste kit
    cp "$b" "$WORK/backup/gpu-settings-original.txt"; (cd "$WORK/backup" && sha256sum gpu-settings-original.txt > gpu-settings-original.txt.sha256)
  fi
  sh_dev "settings put global enable_gpu_debug_layers 1; settings put global gpu_debug_app $PKG; settings put global gpu_debug_layers $GFXR_LAYER; settings put global gpu_debug_layer_app $GFXR_APP"
  sh_dev "setprop debug.gfxrecon.capture_file '$REMOTE/captura.gfxr'; setprop debug.gfxrecon.capture_android_trigger false; setprop debug.gfxrecon.capture_trigger_frames 2; setprop debug.gfxrecon.capture_file_timestamp true"
  sh_dev "rm -f '$REMOTE/gfxr-log.txt'; setprop debug.gfxrecon.memory_tracking_mode userfaultfd; setprop debug.gfxrecon.log_file '$REMOTE/gfxr-log.txt'; setprop debug.gfxrecon.log_file_create_new false; setprop debug.gfxrecon.log_file_flush_after_write true"
  [[ "$(sh_dev "settings get global gpu_debug_app")" == "$PKG" && "$(sh_dev "settings get global gpu_debug_layers")" == "$GFXR_LAYER" ]] || fail "o Android não guardou as configurações; rode  gfxr-desligar"
  echo "camada de captura ligada só para o jogo (backup: $b)."
  echo "Agora: abra o jogo, carregue o save, vá a um lugar com gente andando e rode:  gfxr-capturar"
  echo "Se o jogo não abrir: feche-o e rode  gfxr-desligar  (devolve tudo e guarda o diagnóstico), depois  pacote"
}

cmd_gfxr_capturar() {   # puxa o gatilho (2 quadros), espera o arquivo parar de crescer; a captura fica no celular
  local secs="${1:-300}"
  [[ "$secs" =~ ^[0-9]+$ ]] && (( secs >= 60 && secs <= 1800 )) || fail "uso: gfxr-capturar [segundos]  (de 60 a 1800)"
  pick_device
  local pid; pid="$(sh_dev "pidof $PKG 2>/dev/null || true" | awk '{print $1}')"
  [[ -n "$pid" ]] || fail "abra o jogo e carregue o save antes de capturar"
  [[ "$(sh_dev "settings get global gpu_debug_app")" == "$PKG" ]] || fail "rode antes  gfxr-ligar  (com o jogo fechado) e abra o jogo de novo"
  if [[ -z "$(adb -s "$SERIAL" logcat -d --pid="$pid" 2>/dev/null | tr -d '\r' | grep -m1 'Initializing GFXReconstruct capture layer' || true)" ]]; then
    warn "o Android não mostra a camada do GFXReconstruct carregada no jogo: a captura pode não sair (o N+ pode carregar o driver de um jeito que pula as camadas). Tentando mesmo assim"
  fi
  local before; before="$(sh_dev "ls '$REMOTE' 2>/dev/null | grep -E '^captura.*\\.gfxr\$' || true")"
  sh_dev "setprop debug.gfxrecon.capture_android_trigger true"
  echo "gatilho puxado. VOLTE AO JOGO AGORA e ande com o personagem por uns 20 s (a captura pega 2 quadros e pode travar o jogo alguns segundos)."
  local t=0 f='' size='' last='' same=0
  while (( t < secs )); do
    sleep 5; t=$(( t + 5 ))
    f="$(sh_dev "ls '$REMOTE' 2>/dev/null | grep -E '^captura.*\\.gfxr\$' || true" | grep -vxF -f <(printf '%s\n' "$before") | tail -n 1 || true)"
    [[ -n "$f" ]] || continue
    size="$(sh_dev "stat -c %s '$REMOTE/$f' 2>/dev/null || echo 0" | tr -dc 0-9)"
    if [[ -n "$size" && "$size" != 0 && "$size" == "$last" ]]; then same=$(( same + 1 )); else same=0; fi
    last="$size"; (( same >= 2 )) && break
  done
  sh_dev "setprop debug.gfxrecon.capture_android_trigger false"
  gfxr_diag
  [[ -n "$f" ]] || fail "nenhuma captura saiu em ${secs} s (a camada não carregou ou o jogo não voltou à tela). Feche o jogo e rode  gfxr-desligar , depois  pacote"
  echo "captura: $REMOTE/$f  ($(( ${size:-0} / 1048576 )) MiB). Ela tem texturas e shaders do jogo: fica no celular, nunca em lugar público."
  echo "Depois: feche o jogo e rode  gfxr-desligar"
}

cmd_gfxr_desligar() {   # devolve as 4 chaves gpu_debug ao estado de antes (do backup original, conferido pelo hash) e limpa as propriedades
  pick_device; game_closed
  local b="$WORK/backup/gpu-settings-original.txt" k v
  [[ -f "$b" ]] || fail "nenhum backup das configurações em $WORK/backup (o gfxr-ligar nunca rodou neste celular?)"
  (cd "$WORK/backup" && sha256sum -c gpu-settings-original.txt.sha256 >/dev/null) || fail "o backup $b não confere com o hash salvo"
  gfxr_diag   # antes de desligar: o que a tentativa deixou no logcat e no log da camada
  while IFS='=' read -r k v; do
    [[ " $GFXR_KEYS " == *" $k "* ]] || continue
    [[ "$v" =~ ^[A-Za-z0-9._:-]*$ ]] || fail "valor inesperado no backup para $k"
    if [[ -z "$v" || "$v" == null ]]; then sh_dev "settings delete global $k" >/dev/null; else sh_dev "settings put global $k '$v'"; fi
    [[ "$(sh_dev "settings get global $k")" == "${v:-null}" ]] || fail "$k não voltou ao valor de antes ($v)"
  done < "$b"
  for k in $GFXR_PROPS; do sh_dev "setprop $k ''"; done
  echo "configurações de depuração da GPU de volta ao que eram antes; captura desligada."
  echo "O app do GFXReconstruct pode ficar (não faz nada sozinho) ou ser desinstalado pelas configurações do Android, como qualquer app."
}

cmd_restaurar_env() {
  pick_device; game_closed
  local b="${1:-}"
  if [[ -z "$b" ]]; then b="$WORK/backup/env-original.txt"
  elif [[ "$b" == ultimo ]]; then b="$(ls -t "$WORK"/backup/env-2*.txt 2>/dev/null | head -n 1)"; fi
  [[ -f "$b" ]] || fail "nenhum backup encontrado em $WORK/backup"
  (cd "$(dirname "$b")" && sha256sum -c "$(basename "$b").sha256" >/dev/null) || fail "o backup $b não confere com o hash salvo"
  env_push "$b"
  echo "env.txt restaurado de $b"
}

cmd_log() {
  pick_device
  local d="$WORK/logs/$(stamp)"; mkdir -p "$d"
  adb -s "$SERIAL" pull "$REMOTE/log.txt" "$d/log.txt" >/dev/null 2>&1 || true
  adb -s "$SERIAL" pull "$REMOTE/log.prev.txt" "$d/log.prev.txt" >/dev/null 2>&1 || true
  ls "$d"/log*.txt >/dev/null 2>&1 || fail "nenhum log encontrado em $REMOTE"
  grep -h "SGSR2" "$d"/log*.txt > "$d/sgsr2.txt" || true
  echo "logs em: $d"
  echo "  SGSR2 ligado:          $(grep -c 'SGSR2: on' "$d/sgsr2.txt" || true)"
  echo "  primeira imagem:       $(grep -m1 'SGSR2: first frame' "$d/sgsr2.txt" || echo '(nenhuma)')"
  echo "  quadros reconstruídos: $(grep 'frames upscaled by SGSR2' "$d/sgsr2.txt" | tail -n 1 || true)"
  echo "  tempo de GPU:          $(grep 'SGSR2 GPU time' "$d/sgsr2.txt" | tail -n 1 || echo '(sem medição: rode diag-ligar)')"
  echo "  registros de recursos: $(grep -c 'SGSR2 ident' "$d/sgsr2.txt" || true) (mudanças: $(grep -c 'CHANGED' "$d/sgsr2.txt" || true))"
  echo "  falhas:                $(grep -ciE 'SGSR2.*(fail|error|disabled)' "$d/sgsr2.txt" || true)"
  grep -hE 'counter timestamps|dynamic resolution budget|console variable scan|scene: render|t\.MaxFPS|nvn\.SyncInterval|\[pace\]' "$d"/log*.txt > "$d/fps-resolucao.txt" || true
  echo "  relógio da GPU:        $(grep -m1 'counter timestamps' "$d/fps-resolucao.txt" || echo '(sem linha: motor anterior ao rev .3)')"
  echo "  limite do jogo:        $(grep 't.MaxFPS' "$d/fps-resolucao.txt" | tail -n 1 || true)"
  echo "  orçamentos:            $(grep 'dynamic resolution budget' "$d/fps-resolucao.txt" | tail -n 1 || echo '(nenhuma linha)')"
  echo "  cena:                  $(grep 'scene: render' "$d/fps-resolucao.txt" | tail -n 1 || echo '(nenhuma linha)')"
  # o ritmo real: perf_android.c escreve uma linha [pace] a cada 600 quadros (FPS, tempo de CPU e de GPU do quadro, quadros atrasados, térmico)
  echo "  ritmo (linhas [pace], uma a cada 600 quadros; as 3 últimas):"
  { grep -h '\[pace\]' "$d/log.txt" 2>/dev/null || true; } | tail -n 3 | sed -E 's/^.*\[pace\] /    /'
  echo "Envie $d/sgsr2.txt e $d/fps-resolucao.txt para análise (revise antes: não contêm saves nem chaves)."
}

sample() {   # uma amostra: MHz da GPU, % ocupada, MHz do núcleo principal (cpu7), bateria em °C, estado térmico
  sh_dev 'g=$(cat /sys/class/kgsl/kgsl-3d0/devfreq/cur_freq 2>/dev/null || cat /sys/class/kgsl/kgsl-3d0/gpuclk 2>/dev/null); b=$(cat /sys/class/kgsl/kgsl-3d0/gpu_busy_percentage 2>/dev/null | tr -dc 0-9); c=$(cat /sys/devices/system/cpu/cpu7/cpufreq/scaling_cur_freq 2>/dev/null); t=$(dumpsys battery 2>/dev/null | grep -m1 " temperature" | tr -dc 0-9); s=$(dumpsys thermalservice 2>/dev/null | grep -m1 -oE "Thermal Status: [0-9]+" | tr -dc 0-9); echo "$g|$b|$c|$t|$s"'
}

cmd_pacote() {   # os logs dos testes num .txt e num .zip em Downloads (só logs do jogo e medições: sem chave, APK, save, adb ou logcat)
  local dl
  for dl in "$HOME/storage/downloads" "$HOME/storage/shared/Download" ''; do [[ -n "$dl" && -d "$dl" ]] && break; done
  [[ -n "$dl" ]] || fail "não achei a pasta Downloads: rode  termux-setup-storage  e permita o acesso"
  [[ -d "$WORK/logs" || -d "$WORK/bench" || -d "$WORK/vetores" || -d "$WORK/gfxr" ]] || fail "nenhum log ainda: depois de jogar, rode  bash dqxi_sgsr2.sh log"
  local s rev; s="$(stamp)"; rev="$(git -C "$HERE" rev-parse --short HEAD 2>/dev/null || true)"
  python3 -I "$HERE/dqxi_pacote.py" "$WORK" "$dl/dqxi-logs-$s.txt" "$dl/dqxi-logs-$s.zip" "$rev" || fail "não consegui montar o pacote"
  echo "em Downloads:"
  echo "  dqxi-logs-$s.txt   ($(du -h "$dl/dqxi-logs-$s.txt" | cut -f1)) relatório de texto: mande este"
  echo "  dqxi-logs-$s.zip   ($(du -h "$dl/dqxi-logs-$s.zip" | cut -f1)) os arquivos completos, se o .txt não bastar"
}

cmd_bench() {
  local label="${1:-}" secs="${2:-90}"
  [[ "$label" =~ ^[A-Za-z0-9._-]+$ ]] || fail "uso: bench <rótulo> [segundos]  (rótulo só com letras, números, ponto, hífen; ex.: B-60-dinamica)"
  [[ "$secs" =~ ^[0-9]+$ ]] && (( secs >= 30 && secs <= 900 )) || fail "segundos: de 30 a 900"
  pick_device
  [[ -n "$(sh_dev "pidof $PKG 2>/dev/null || true")" ]] || fail "abra o jogo e pare o personagem na cena de teste antes de medir"
  local d; d="$WORK/bench/${label}-$(stamp)"; mkdir -p "$d"
  local start; start="$(sh_dev "wc -l < '$REMOTE/log.txt' 2>/dev/null || echo 0" | tr -dc 0-9)"; start="${start:-0}"
  sh_dev "grep -E '^(sgsr2|fps_limit|ue_budget|dyn_scale)' '$REMOTE/graphics.settings' 2>/dev/null; grep -E '^[[:space:]]*(DM_|TU_)' '$ENV_FILE' 2>/dev/null" > "$d/config.txt" || true
  sh_dev "dumpsys meminfo $PKG 2>/dev/null | grep -m1 -E 'TOTAL( PSS)?:'" > "$d/memoria-inicio.txt" || true
  printf 't\tgpu_mhz\tgpu_busy\tcpu_big_mhz\tbat_c\ttermico\n' > "$d/amostras.tsv"
  echo "medindo '$label' por ${secs} s (não mexa no jogo; a tela pode ficar ligada)..."
  local t=0 v g b c bt st
  while (( t <= secs )); do
    v="$(sample)"; IFS='|' read -r g b c bt st <<< "$v"
    printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$t" "${g:+$(( g / 1000000 ))}" "$b" "${c:+$(( c / 1000 ))}" "${bt:+$(awk -v x="$bt" 'BEGIN{printf "%.1f", x/10}')}" "${st:--}" >> "$d/amostras.tsv"
    sleep 5; t=$(( t + 5 ))
  done
  sh_dev "dumpsys meminfo $PKG 2>/dev/null | grep -m1 -E 'TOTAL( PSS)?:'" > "$d/memoria-fim.txt" || true
  adb -s "$SERIAL" pull "$REMOTE/log.txt" "$d/log-completo.txt" >/dev/null 2>&1 || fail "não consegui copiar o log.txt"
  local total; total="$(wc -l < "$d/log-completo.txt")"
  if (( total >= start )); then tail -n "+$(( start + 1 ))" "$d/log-completo.txt" > "$d/log-trecho.txt"; else cp "$d/log-completo.txt" "$d/log-trecho.txt"; fi
  rm -f "$d/log-completo.txt"
  python3 -I "$HERE/dqxi_bench_parse.py" "$d" "$label" "$WORK/bench/matriz.tsv"
  echo; echo "rodada salva em: $d   (matriz: $WORK/bench/matriz.tsv)"
}

case "${1:-}" in
  identidade) cmd_identidade ;;
  estado) cmd_estado ;;
  copiar-apk) cmd_copiar_apk ;;
  motor) shift; cmd_motor "$@" ;;
  chave) cmd_chave ;;
  pacote) cmd_pacote ;;
  preparar) shift; cmd_preparar "${1:-}" "${2:-}" ;;
  preparar-diag) shift; cmd_preparar "${1:-}" "${2:-}" --debuggable ;;
  instalar) shift; cmd_instalar "$@" ;;
  restaurar) shift; cmd_restaurar "$@" ;;
  depuracao) cmd_depuracao ;;
  backup-dados) cmd_backup_dados ;;
  logcat) shift; cmd_logcat "$@" ;;
  diag-ligar) cmd_ident 1 ;;
  diag-desligar) cmd_ident 0 ;;
  restaurar-env) shift; cmd_restaurar_env "$@" ;;
  log) cmd_log ;;
  teste30)
    case "${2:-}" in
      original) fg=0 ;;
      interpolado) fg=1 ;;
      *) fail "uso: teste30 <original|interpolado>" ;;
    esac
    env_edit 'DM_FPS_TARGET|DM_FPS_PIN|DM_VK_SGSR2_VARIANT|DM_VK_SGSR2_OUTPUT_WIDTH|DM_VK_SGSR2_SHARP|DM_VK_SGSR2_FG' \
      DM_FPS_TARGET=30 DM_FPS_PIN=30 DM_VK_SGSR2_VARIANT=3cs DM_VK_SGSR2_OUTPUT_WIDTH=1920 DM_VK_SGSR2_SHARP=0 "DM_VK_SGSR2_FG=$fg"
    ;;
  ensaio) shift; cmd_ensaio "$@" ;;
  bench) shift; cmd_bench "$@" ;;
  varredura-ligar) cmd_scan 1 ;;
  varredura-desligar) cmd_scan 0 ;;
  relogio-antigo) cmd_tick antigo ;;
  relogio-perfil) cmd_tick perfil ;;
  vetores-identidade) env_edit "$MV_KEYS" DM_VK_SGSR2_MVSCAN=2 DM_UE_CVAR_SCAN=2 ;;
  vetores-resumo) shift; cmd_vetores_relatorio "${1:-}" resumo ;;
  vetores-ligar) cmd_vetores 1 ;;
  vetores-desligar) cmd_vetores 0 ;;
  vetores-capturar) shift; cmd_vetores_capturar "$@" ;;
  vetores-relatorio) shift; cmd_vetores_relatorio "$@" ;;
  gfxr-instalar) shift; cmd_gfxr_instalar "$@" ;;
  gfxr-ligar) cmd_gfxr_ligar ;;
  gfxr-capturar) shift; cmd_gfxr_capturar "$@" ;;
  gfxr-desligar) cmd_gfxr_desligar ;;
  gfxr-diagnostico) cmd_gfxr_diagnostico ;;
  *) sed -n '2,/^$/ { /^$/q; /^#/p; }' "$0"; exit 1 ;;
esac
