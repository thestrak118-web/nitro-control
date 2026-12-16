#!/bin/bash
# nbfc-resume.sh testi — soxta nbfc / ec_probe / systemctl bilan (apparatga tegmaydi).
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SCRIPT="$ROOT/usr/lib/nitro-control/nbfc-resume.sh"
fail=0
ok()  { echo "  ok   $*"; }
bad() { echo "  FAIL $*"; fail=1; }

T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
mkdir -p "$T/bin" "$T/configs"
cat > "$T/nbfc.json" <<'J'
{"SelectedConfigId": "Test Nitro", "EmbeddedControllerType": "dev_port"}
J
cat > "$T/configs/Test Nitro.json" <<'J'
{"RegisterWriteConfigurations": [
  {"WriteMode": "Set", "WriteOccasion": "OnInitialization", "Register": 3,  "Value": 17},
  {"WriteMode": "Set", "WriteOccasion": "OnInitialization", "Register": 34, "Value": 12},
  {"WriteMode": "Set", "WriteOccasion": "OnWriteFanSpeed",  "Register": 99, "Value": 1},
  {"WriteMode": "Set", "WriteOccasion": "OnInitialization", "Register": 33, "Value": 48}]}
J
# soxta buyruqlar: chaqiruvlar $T/calls ga yoziladi; holat fayllardan o'qiladi
cat > "$T/bin/ec_probe" <<'S'
#!/bin/bash
echo "ec_probe $*" >> "$FAKE/calls"
S
cat > "$T/bin/nbfc" <<'S'
#!/bin/bash
echo "nbfc $*" >> "$FAKE/calls"
[[ "$1" == status ]] && cat "$FAKE/status"
exit 0
S
cat > "$T/bin/systemctl" <<'S'
#!/bin/bash
echo "systemctl $*" >> "$FAKE/calls"
[[ "$1" == is-active ]] && exit "${FAKE_INACTIVE:-0}"
exit 0
S
printf '#!/bin/sh\nexit 0\n' > "$T/bin/logger"
chmod +x "$T/bin/"*

status() {   # $1 $2 = fan0 fan1: "auto" yoki foiz
  : > "$T/status"
  for m in "$@"; do
    if [[ "$m" == auto ]]; then a=true; t=37.00; else a=false; t="$m.00"; fi
    printf 'Fan Display Name         : F\nAuto Control Enabled     : %s\nCurrent Fan Speed        : 100.00\nTarget Fan Speed         : %s\n\n' "$a" "$t" >> "$T/status"
  done
}
run() {
  : > "$T/calls"
  FAKE="$T" PATH="$T/bin:$PATH" NBFC_JSON="$T/nbfc.json" NBFC_CONFIG_DIRS="$T/configs" bash "$SCRIPT" "$@" > "$T/out" 2>&1
}

echo "== nbfc-resume.sh =="
status 0 25
run
if grep -q "systemctl restart nbfc_service" "$T/calls" && grep -q "nbfc set -f 0 -s 0" "$T/calls" \
   && grep -q "nbfc set -f 1 -s 25" "$T/calls"; then ok "qayta ishga tushdi, qo'lda 0% / 25% aynan tiklandi"
else bad "qo'lda tiklash: $(cat "$T/calls")"; fi
if ! grep -q ec_probe "$T/calls" 2>/dev/null; then ok "EC o'qilmaydi (nbfc bilan to'qnashuv yo'q)"; else bad "ec_probe chaqirildi"; fi

status auto auto
run
if grep -q "systemctl restart" "$T/calls" && ! grep -q "nbfc set" "$T/calls"; then ok "AUTO rejim — AUTO qoladi"
else bad "auto: $(cat "$T/calls")"; fi

status 40 auto
run
if grep -q "nbfc set -f 0 -s 40" "$T/calls" && ! grep -q "set -f 1" "$T/calls"; then ok "aralash: fan #0 qo'lda, #1 AUTO"
else bad "aralash: $(cat "$T/calls")"; fi

FAKE_INACTIVE=3 run
if ! grep -q restart "$T/calls"; then ok "nbfc_service ishlamasa — hech narsa qilinmaydi"; else bad "inactive"; fi

printf '{"RegisterWriteConfigurations": []}' > "$T/configs/Test Nitro.json"
status 0 0
run
if ! grep -q restart "$T/calls"; then ok "init registrlari yo'q konfiguratsiya — tegilmaydi"; else bad "no-init"; fi
status 30 30
run --always
if grep -q "systemctl restart" "$T/calls" && grep -q "nbfc set -f 1 -s 30" "$T/calls"; then ok "--always (postinst) — rejim saqlanadi"
else bad "always: $(cat "$T/calls")"; fi

exit $fail
