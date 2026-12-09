#!/data/data/com.termux/files/usr/bin/bash
# DQXI S no N+ Recomp: instalar e testar o motor SGSR 2 pelo Termux (depuração Wi-Fi do próprio aparelho).
#
# Nunca mexe em saves, RomFS, mods, tradução, driver, chaves ou caches. Só:
#   - copia o APK instalado para ~/dqxi-sgsr2/apk (para gerar a versão com SGSR 2 e a de volta);
#   - instala um APK gerado por dqxi_sgsr2_apk.py (mesma assinatura: o Android preserva os dados);
#   - liga/desliga DUAS variáveis de diagnóstico no env.txt (DM_VK_SGSR2_IDENT, DM_VK_SGSR2_TIMING), com backup verificável;
#   - copia log.txt/log.prev.txt do jogo para ~/dqxi-sgsr2/logs (fica só no aparelho).
#
#   estado                         pacote, versão, motor instalado (hash), env.txt e opções SGSR 2 salvas
#   copiar-apk                     copia o APK instalado para ~/dqxi-sgsr2/apk/base-<versionCode>.apk
#   preparar <chave.json> <libdmhost.so>
#                                  gera dqxi-sgsr2.apk e dqxi-restore.apk em ~/dqxi-sgsr2/out-<data> (verifica tudo)
#   instalar <arquivo.apk>         instala por cima (adb install -r); recusa se a assinatura mudar
#   diag-ligar | diag-desligar     identidade dos recursos Vulkan do SGSR 2 (res_uid/view_uid/VkImage...) e tempo de GPU dos passes
#   restaurar-env [ultimo|arquivo] volta o env.txt ao original (o de antes da 1ª mudança feita por este script);
#                                  'ultimo' desfaz só a última mudança
#   log                            copia log.txt e log.prev.txt e separa as linhas do SGSR 2
#
# Variáveis: DQXI_PKG (padrão org.nx2a.dragonquestxide.mobile.test), DQXI_MODEL (SM_S928B), DQXI_SGSR2_DIR (~/dqxi-sgsr2).
set -Eeuo pipefail

PKG="${DQXI_PKG:-org.nx2a.dragonquestxide.mobile.test}"
MODEL="${DQXI_MODEL:-SM_S928B}"
WORK="${DQXI_SGSR2_DIR:-$HOME/dqxi-sgsr2}"
REMOTE="/sdcard/Android/data/${PKG}/files"
ENV_FILE="${REMOTE}/env.txt"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DIAG_KEYS='DM_VK_SGSR2_IDENT|DM_VK_SGSR2_TIMING'

fail() { printf '\nERRO: %s\n' "$*" >&2; exit 1; }
need() { command -v "$1" >/dev/null 2>&1 || fail "comando ausente: $1 (no Termux: pkg install $2)"; }
need adb android-tools
need python3 python
need sha256sum coreutils

pick_device() {
  mapfile -t T < <(adb devices -l | awk -v m="model:${MODEL}" '$2 == "device" && index($0, m) {print $1}')
  if (( ${#T[@]} != 1 )); then
    adb devices -l >&2
    fail "esperava exatamente 1 aparelho ${MODEL} conectado (depuração Wi-Fi: adb pair / adb connect); achei ${#T[@]}."
  fi
  SERIAL="${T[0]}"
}
sh_dev() { adb -s "$SERIAL" shell "$1" | tr -d '\r'; }
stamp() { date +%Y%m%d-%H%M%S-%3N; }

game_closed() {
  local pid; pid="$(sh_dev "pidof $PKG 2>/dev/null || true")"
  [[ -z "$pid" ]] || fail "o jogo está aberto (PID ${pid}). Salve, feche o jogo e rode de novo."
}

apk_path() {
  local p; p="$(sh_dev "pm path $PKG" | sed -n 's/^package://p' | grep '/base.apk$' | head -n 1)"
  [[ -n "$p" ]] || fail "o pacote $PKG não está instalado"
  printf '%s' "$p"
}

version_info() { sh_dev "dumpsys package $PKG" | grep -m2 -oE 'versionCode=[0-9]+|versionName=[^ ]+' | tr '\n' ' '; }

host_label() {
  case "$1" in
    3227f75530a6555e58ce01876bfcd4f3c20270fdb86c35d8230f0afff10fadfa) echo 'motor oficial N+ 3.7.0';;
    8f0edb7ead43dcf5fd661bbd51d3358a84dd0532e2557af851fa20feed8cce45) echo 'motor oficial N+ 3.7.6';;
    0ab08b2fb1c3595e235fdd4e8362007dc81e93196969f35ad82aec9042f85bc8|3c438fb4837d27890d43136e3c2cecb63fa0d2ab1f19e194de63bd9dce5dd583|79a8516cf772d4b11bf03ce0aa654455648ce66e4cc830175044311e31860269)
      echo 'motor oficial N+ anterior (compatível com o perfil atual)';;
    cd1217d68ae1e58ef86bde5be385d015774ddd9a61075a3b52ee3397890344ea) echo 'motor DQXI 1.0.3 com perfil antigo (o N+ não troca)';;
    *) if [[ -f "$WORK/known-hosts.txt" ]] && grep -q "^$1 " "$WORK/known-hosts.txt"; then grep "^$1 " "$WORK/known-hosts.txt" | cut -d' ' -f2-; else echo 'desconhecido'; fi;;
  esac
}

cmd_estado() {
  pick_device
  local apk; apk="$(apk_path)"
  echo "aparelho: $SERIAL"
  echo "pacote:   $PKG  $(version_info)"
  local tmp; tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' RETURN
  adb -s "$SERIAL" pull "$apk" "$tmp/base.apk" >/dev/null
  local host; host="$(python3 -I -c 'import sys,zipfile,hashlib; print(hashlib.sha256(zipfile.ZipFile(sys.argv[1]).read("lib/arm64-v8a/libdmhost.so")).hexdigest())' "$tmp/base.apk")"
  echo "motor:    $host  ($(host_label "$host"))"
  echo "jogo:     $(sh_dev "pidof $PKG >/dev/null && echo aberto || echo fechado")"
  echo "env.txt (linhas DM_VK_SGSR2*):"
  sh_dev "grep -E '^[[:space:]]*DM_VK_SGSR2' '$ENV_FILE' 2>/dev/null || echo '  (nenhuma)'" | sed 's/^/  /'
  echo "opções salvas no menu (graphics.settings):"
  sh_dev "grep -E '^sgsr2' '$REMOTE/graphics.settings' 2>/dev/null || echo '  (ainda não salvas)'" | sed 's/^/  /'
}

cmd_copiar_apk() {
  pick_device
  local apk code; apk="$(apk_path)"; code="$(version_info | grep -oE 'versionCode=[0-9]+' | cut -d= -f2)"
  mkdir -p "$WORK/apk"
  local dst="$WORK/apk/base-${code}.apk"
  adb -s "$SERIAL" pull "$apk" "$dst.partial" >/dev/null && mv "$dst.partial" "$dst"
  (cd "$WORK/apk" && sha256sum "base-${code}.apk" > "base-${code}.apk.sha256")
  echo "copiado: $dst"; cat "$dst.sha256"
}

cmd_preparar() {
  local key="${1:-}" host="${2:-}"
  [[ -f "$key" && -f "$host" ]] || fail "uso: preparar <chave.json> <libdmhost.so>"
  local apk; apk="$(ls -t "$WORK"/apk/base-*.apk 2>/dev/null | head -n 1)"
  [[ -n "$apk" ]] || fail "rode antes: copiar-apk"
  (cd "$WORK/apk" && sha256sum -c "$(basename "$apk").sha256" >/dev/null) || fail "a cópia do APK não confere com o hash salvo"
  local out="$WORK/out-$(stamp)"
  python3 -I "$HERE/dqxi_sgsr2_apk.py" build --apk "$apk" --key "$key" --host "$host" --out "$out"
  echo; echo "gerados em: $out"
}

cmd_instalar() {
  local f="${1:-}"; [[ -f "$f" ]] || fail "uso: instalar <arquivo.apk>"
  pick_device; game_closed
  python3 -I "$HERE/dqxi_sgsr2_apk.py" inspect --apk "$f" > "$WORK/.inspect.json" || fail "o APK não passou na verificação"
  echo "instalando $(basename "$f") por cima do port (dados, saves e mods são preservados pelo Android)..."
  adb -s "$SERIAL" install -r "$f"
  echo "agora: $(version_info)"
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

cmd_ident() {
  local on="$1"
  pick_device; game_closed
  [[ "$(sh_dev "test -f '$ENV_FILE' && echo ok || true")" == ok ]] || fail "não achei $ENV_FILE"
  local backup; backup="$(env_backup)"
  local tmp; tmp="$(mktemp)"
  grep -vE "^[[:space:]]*(${DIAG_KEYS})[[:space:]]*=" "$backup" > "$tmp" || true
  if [[ "$on" == 1 ]]; then printf 'DM_VK_SGSR2_IDENT=1\nDM_VK_SGSR2_TIMING=1\n' >> "$tmp"; fi
  env_push "$tmp"; rm -f "$tmp"
  echo "backup: $backup"
  echo "diagnóstico SGSR 2 $([[ "$on" == 1 ]] && echo ligado || echo desligado). Abra o jogo, ande ~1 min com SGSR 2 ligado no menu, feche e rode: log"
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
  echo "Envie $d/sgsr2.txt para análise (revise antes: não contém saves nem chaves)."
}

case "${1:-}" in
  estado) cmd_estado ;;
  copiar-apk) cmd_copiar_apk ;;
  preparar) shift; cmd_preparar "$@" ;;
  instalar) shift; cmd_instalar "$@" ;;
  diag-ligar) cmd_ident 1 ;;
  diag-desligar) cmd_ident 0 ;;
  restaurar-env) shift; cmd_restaurar_env "$@" ;;
  log) cmd_log ;;
  *) sed -n '2,20p' "$0"; exit 1 ;;
esac
