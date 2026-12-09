#!/data/data/com.termux/files/usr/bin/bash
# DQXI S no N+ Recomp: instalar e testar o motor SGSR 2 pelo Termux (depuração Wi-Fi do próprio aparelho).
#
# Nunca mexe em saves, RomFS, mods, tradução, driver, chaves ou caches. Só:
#   - copia o APK instalado para ~/dqxi-sgsr2/apk (para gerar a versão com SGSR 2 e a de volta);
#   - instala um APK gerado por dqxi_sgsr2_apk.py (mesma assinatura: o Android preserva os dados);
#   - liga/desliga variáveis de diagnóstico no env.txt (DM_VK_SGSR2_IDENT, DM_VK_SGSR2_TIMING, DM_UE_CVAR_SCAN, DM_GPU_TICK_RATE),
#     sempre com backup verificável;
#   - copia log.txt/log.prev.txt do jogo para ~/dqxi-sgsr2/logs e mede rodadas em ~/dqxi-sgsr2/bench (fica só no aparelho).
#
#   estado                         pacote, versão, motor instalado (hash), env.txt e opções SGSR 2 salvas
#   copiar-apk                     copia o APK instalado para ~/dqxi-sgsr2/apk/base-<versionCode>.apk
#   preparar <chave.json> <libdmhost.so>
#                                  gera dqxi-sgsr2.apk e dqxi-restore.apk em ~/dqxi-sgsr2/out-<data> (verifica tudo)
#   instalar <arquivo.apk>         instala por cima (adb install -r); recusa se a assinatura mudar
#   diag-ligar | diag-desligar     identidade dos recursos Vulkan do SGSR 2 (res_uid/view_uid/VkImage...) e tempo de GPU dos passes
#   restaurar-env [ultimo|arquivo] volta o env.txt ao original (o de antes da 1ª mudança feita por este script);
#                                  'ultimo' desfaz só a última mudança
#   log                            copia log.txt e log.prev.txt e separa as linhas do SGSR 2 e do 60 FPS/resolução
#   bench <rótulo> [segundos]      mede uma rodada com o jogo ABERTO e parado na cena de teste (padrão 90 s): amostra GPU, CPU,
#                                  temperatura a cada 5 s, recorta o log da rodada e grava resultado.txt + uma linha em
#                                  ~/dqxi-sgsr2/bench/matriz.tsv (rótulos sugeridos: A-30-100, B-60-100, C-60-dinamica...)
#   varredura-ligar | varredura-desligar
#                                  lista (só leitura, no log) as variáveis de console vizinhas dos orçamentos da resolução dinâmica
#   relogio-antigo | relogio-perfil
#                                  teste A/B: relógio da GPU de 19,2 MHz (como antes do rev .3) ou o do perfil do jogo (614,4 MHz)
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
SCAN_KEYS='DM_UE_CVAR_SCAN'
TICK_KEYS='DM_GPU_TICK_RATE'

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
    fc9eb1a15e40374cc870bdaa8b9a4ac4c96832df7aca0bdd7114b343ada790a1) echo 'SGSR 2 rev .2 (código publicado do N+ 3.7.6)';;
    3e7eeec9f61724084f43fdfdd1b6d4f81b8b1de7d8173b5b638c024eea69a4eb) echo 'SGSR 2 + 60 FPS e resolução rev .3 (código publicado do N+ 3.7.6)';;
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
  echo "env.txt (linhas deste kit e o alvo de FPS do perfil):"
  sh_dev "grep -E '^[[:space:]]*(DM_VK_SGSR2|DM_UE_|DM_GPU_TICK_RATE|DM_FPS_TARGET)' '$ENV_FILE' 2>/dev/null || echo '  (nenhuma)'" | sed 's/^/  /'
  echo "opções salvas no menu (graphics.settings):"
  sh_dev "grep -E '^(sgsr2|fps_limit|ue_budget|dyn_scale)' '$REMOTE/graphics.settings' 2>/dev/null || echo '  (ainda não salvas)'" | sed 's/^/  /'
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
  echo "Envie $d/sgsr2.txt e $d/fps-resolucao.txt para análise (revise antes: não contêm saves nem chaves)."
}

sample() {   # uma amostra: MHz da GPU, % ocupada, MHz do núcleo principal (cpu7), bateria em °C, estado térmico
  sh_dev 'g=$(cat /sys/class/kgsl/kgsl-3d0/devfreq/cur_freq 2>/dev/null || cat /sys/class/kgsl/kgsl-3d0/gpuclk 2>/dev/null); b=$(cat /sys/class/kgsl/kgsl-3d0/gpu_busy_percentage 2>/dev/null | tr -dc 0-9); c=$(cat /sys/devices/system/cpu/cpu7/cpufreq/scaling_cur_freq 2>/dev/null); t=$(dumpsys battery 2>/dev/null | grep -m1 " temperature" | tr -dc 0-9); s=$(dumpsys thermalservice 2>/dev/null | grep -m1 -oE "Thermal Status: [0-9]+" | tr -dc 0-9); echo "$g|$b|$c|$t|$s"'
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
  estado) cmd_estado ;;
  copiar-apk) cmd_copiar_apk ;;
  preparar) shift; cmd_preparar "$@" ;;
  instalar) shift; cmd_instalar "$@" ;;
  diag-ligar) cmd_ident 1 ;;
  diag-desligar) cmd_ident 0 ;;
  restaurar-env) shift; cmd_restaurar_env "$@" ;;
  log) cmd_log ;;
  bench) shift; cmd_bench "$@" ;;
  varredura-ligar) cmd_scan 1 ;;
  varredura-desligar) cmd_scan 0 ;;
  relogio-antigo) cmd_tick antigo ;;
  relogio-perfil) cmd_tick perfil ;;
  *) sed -n '2,30p' "$0"; exit 1 ;;
esac
