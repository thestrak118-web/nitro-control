#!/bin/bash
# nitro-control: uyqudan (suspend/S3) uyg'ongandan keyin nbfc fan boshqaruvini tiklash.
#
# Muammo: nbfc EC'ga «fanni qo'lda boshqarish» rejimini (Acer Nitro AN515-57 da
# 0x03=0x11, 0x22=12, 0x21=48) faqat xizmat ishga tushganda yozadi. Uyg'onganda EC
# bu registrlarni o'z holatiga qaytaradi — keyin nbfc «0%» desa ham fan EC'ning o'z
# jadvali bo'yicha aylanaveradi (ilovada 0%, aslida kuler ishlayapti).
#
# Yechim: uyg'ongach nbfc'ni systemd orqali qayta ishga tushiramiz (ishga tushishda registrlar
# qayta yoziladi) va FOYDALANUVCHI TANLAGAN rejimni (AUTO yoki qo'lda N%) aynan tiklaymiz —
# qo'lda tanlangan tezlik o'zgarmaydi.
#
# EC registrlari bu yerda ataylab O'QILMAYDI: nbfc «dev_port» rejimida EC portlariga qulfsiz
# murojaat qiladi — ishlab turgan nbfc bilan bir vaqtda o'qish uning yozuvini buzishi mumkin.
#
# root sifatida ishlaydi (systemd system-sleep hook yoki postinst). Testlarda
# NBFC_CONFIG_DIRS / NBFC_JSON / buyruqlar PATH orqali almashtiriladi.
set -uo pipefail

NBFC_JSON="${NBFC_JSON:-/etc/nbfc/nbfc.json}"
NBFC_CONFIG_DIRS="${NBFC_CONFIG_DIRS:-/etc/nbfc/configs /usr/share/nbfc/configs}"

ALWAYS=0
[[ "${1:-}" == "--always" ]] && ALWAYS=1   # postinst: konfiguratsiya o'zgargan bo'lishi mumkin

log() { logger -t nitro-control -- "$*" 2>/dev/null; echo "$*"; }

command -v nbfc >/dev/null 2>&1 || exit 0
systemctl is-active -q nbfc_service.service 2>/dev/null || { log "nbfc_service ishlamayapti — o'tkazildi"; exit 0; }

# Tanlangan konfiguratsiyadagi ishga tushirishda yoziladigan registrlar ("reg qiymat"; And/Or — "?").
# Bunday registr bo'lmasa, uyg'onganda tiklash kerak emas.
init_registers() {
  python3 - "$NBFC_JSON" "$NBFC_CONFIG_DIRS" <<'PY'
import json, os, sys
try:
    cfg_id = json.load(open(sys.argv[1])).get("SelectedConfigId", "")
except Exception:
    sys.exit(0)
for d in sys.argv[2].split():
    p = os.path.join(d, cfg_id + ".json")
    if os.path.isfile(p):
        break
else:
    sys.exit(0)
for w in json.load(open(p)).get("RegisterWriteConfigurations") or []:
    if w.get("WriteOccasion", "OnInitialization") != "OnInitialization":
        continue
    if w.get("WriteMode", "Set") != "Set":
        print("?")
        continue
    print(int(w["Register"]), int(w["Value"]))
PY
}

if [[ $ALWAYS -eq 0 && -z "$(init_registers)" ]]; then
  log "nbfc konfiguratsiyasida ishga tushirish registrlari yo'q — tiklash kerak emas"
  exit 0
fi

# Foydalanuvchi tanlagan rejimni eslab qolamiz: har bir fan uchun "auto" yoki "foiz"
mapfile -t modes < <(nbfc status 2>/dev/null | awk -F': *' '
  /^Auto Control Enabled/ { auto = ($2 ~ /true/) }
  /^Target Fan Speed/     { if (auto) print "auto"; else printf "%d\n", $2 + 0.5 }')
log "uyg'ongandan keyin nbfc fan boshqaruvi qayta yoqilmoqda (rejim: ${modes[*]:-?})"

systemctl restart nbfc_service.service || { log "nbfc_service qayta ishga tushmadi"; exit 1; }
# auto.conf drop-in (ExecStartPost) xizmat ishga tushganda AUTO qo'yadi — qo'lda tanlov bo'lsa qaytaramiz
for i in "${!modes[@]}"; do
  [[ "${modes[$i]}" == "auto" ]] && continue
  nbfc set -f "$i" -s "${modes[$i]}" >/dev/null 2>&1 || log "fan #$i: ${modes[$i]}% ni tiklab bo'lmadi"
done
log "nbfc fan boshqaruvi tiklandi (rejim: ${modes[*]:-AUTO})"
exit 0
