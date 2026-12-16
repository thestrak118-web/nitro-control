#!/usr/bin/env python3
"""nitro-fan-gui xatti-harakati — offscreen, barcha fan/tizim buyruqlari soxta (apparatga tegmaydi).

Asosiy qoida: foydalanuvchi qo'lda tanlagan fan tezligini ilova HECH QACHON o'zgartirmaydi;
avtomatik 100% faqat AUTO rejimda. PyQt5 bo'lmasa (CI) — o'tkazib yuboriladi.
"""
import importlib.machinery
import importlib.util
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
try:
    from PyQt5.QtCore import QEventLoop, QTimer
    from PyQt5.QtWidgets import QApplication
except ImportError:
    print("  (PyQt5 yo'q — GUI testi o'tkazib yuborildi)")
    sys.exit(0)

loader = importlib.machinery.SourceFileLoader("nfg", os.path.join(ROOT, "usr/bin/nitro-fan-gui"))
spec = importlib.util.spec_from_loader("nfg", loader)
m = importlib.util.module_from_spec(spec)
sys.modules["nfg"] = m
loader.exec_module(m)

calls = []
m.nbfc_set_speed = lambda pct: calls.append(("speed", pct)) or (True, "")
m.nbfc_set_auto = lambda: calls.append(("auto",)) or (True, "")
m.run_nbfc = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("nbfc bloklandi"))
m.set_power_profile = lambda name: calls.append(("profile", name)) or (True, "")


class _Which:          # CI'da nbfc / nvidia-smi yo'q — testlar mashinaga bog'liq bo'lmasin
    @staticmethod
    def which(name):
        return f"/usr/bin/{name}"


m.shutil = _Which
FAKE = {"st": None}
m.fetch_status = lambda: FAKE["st"]

fail = 0


def check(cond, name):
    global fail
    print(("  ok   " if cond else "  FAIL ") + name)
    fail |= not cond


def status(cpu, auto, target, gpu=None, gpu_ts=0.0, profile=""):
    st = m.Status()
    if gpu is not None:
        st.gpu_state, st.gpu_temp, st.gpu_power, st.gpu_ts = "on", gpu, 60.0, gpu_ts
    st.power_profile = profile
    st.service_active = True
    st.cpu_temp = cpu
    for name in ("CPU fan", "GPU fan"):
        f = m.FanInfo(name=name)
        f.temperature, f.auto, f.target, f.current = cpu, auto, target, 100.0
        st.fans.append(f)
    st.mem_percent, st.mem_used_gb, st.mem_total_gb = 40.0, 6.0, 15.0
    st.swap_percent, st.swap_used_gb, st.swap_total_gb = 5.0, 0.8, 16.0
    st.disk_percent, st.disk_used_gb, st.disk_total_gb = 25.0, 107.0, 452.0
    return st


def wait(ms=150):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec_()


def feed(w, st, n=7):
    """n ta poll natijasi (median uchun ≥5 o'lchov) — fon vazifalari tugashini kutadi."""
    for _ in range(n):
        w._on_status(st, w._gen)
    wait()


app = QApplication([])
FAKE["st"] = status(50, True, 40)


def window():
    w = m.NitroFanWindow()
    w.timer.stop()
    wait(300)
    calls.clear()
    w._cpu_hist.clear()
    w._gpu_hist.clear()
    return w


def feed_gpu(w, temps, auto, target, cpu=55):
    """Har GPU_POLL_S da bitta GPU o'lchovi (gpu_ts o'zgaradi), oraliqda bir necha poll."""
    for i, t in enumerate(temps):
        for _ in range(3):
            w._on_status(status(cpu, auto, target, gpu=t, gpu_ts=100.0 + i * m.GPU_POLL_S), w._gen)
    wait()


print("== nitro-fan-gui (offscreen) ==")
w = window()
check(w.g_mode.title == "FAN", "o'lchagich nomi FAN")
check(w.minimumHeight() >= w.centralWidget().minimumSizeHint().height(), "oyna tarkibni siqmaydi")

feed(w, status(76, False, 0))
check("Fanlar to'xtatilgan" in w.lbl_alert.text() and w.lbl_alert.isVisibleTo(w),
      "qo'lda 0% + 76°C — ogohlantirish")
check(calls == [], "qo'lda 0% — fan buyrug'i yuborilmadi")
check(w.slider.value() == 0 and w.g_mode.subtitle == "QO'LDA", "slayder va FAN: qo'lda 0%")
w.close()

w = window()
feed(w, status(93, False, 25))
check(calls == [], "qo'lda 25% + 93°C — tezlik o'zgartirilmadi")
check("o'zgartirilmadi" in w.status_bar.text(), "holat qatorida «qo'lda — o'zgartirilmadi»")
check(w.slider.value() == 25, "slayder qo'lda 25% ni ko'rsatadi")
w.close()

w = window()
feed(w, status(93, True, 80))
check(("speed", 100) in calls, "AUTO + 93°C — 100% ga ko'tarildi")
calls.clear()
w._cpu_hist.clear()
feed(w, status(55, False, 100))
check(("auto",) in calls, "sovigach — AUTO ga qaytdi")
w.close()

w = window()
w.slider.triggerAction(w.slider.SliderPageStepAdd)   # foydalanuvchi surdi, hali qo'llamadi
moved = w.slider.value()
feed(w, status(50, False, 30), n=2)
check(w.slider.value() == moved, "surilgan (qo'llanmagan) slayder poll bilan qaytarilmaydi")
w.chart.push(55.0, 40.0)
check(len(w.chart.points) > 0, "grafikka nuqta qo'shiladi")
w.close()

print("== GPU ==")
w = window()
feed_gpu(w, [91], True, 45)
check(calls == [] and "GPU" not in w.lbl_alert.text(), "GPU: bitta issiq o'lchov — ogohlantirish yo'q")
feed_gpu(w, [91, 90, 89], True, 45)
check(("speed", 100) in calls, "AUTO + GPU 89°C (barqaror) — 100% ga ko'tarildi")
check(w.g_gpu.isVisibleTo(w) and round(w.g_gpu.value) == 89 and w.g_gpu.subtitle == "60 W",
      "GPU o'lchagichi: 89°C, 60 W")
calls.clear()
feed_gpu(w, [62, 61, 60], False, 100)
check(("auto",) in calls, "GPU sovigach — AUTO ga qaytdi")
w.close()

w = window()
feed_gpu(w, [92, 92, 92], False, 25)
check(calls == [], "qo'lda 25% + GPU 92°C — tezlik o'zgartirilmadi")
w.close()

w = window()
feed_gpu(w, [75, 76, 75], False, 0)
check("Fanlar to'xtatilgan, GPU" in w.lbl_alert.text() and calls == [],
      "qo'lda 0% + GPU 75°C — ogohlantirish, buyruq yo'q")
st = status(55, False, 0)
st.gpu_state = "sleep"
feed(w, st, n=2)
check(w.g_gpu.text == "—" and w.g_gpu.subtitle == "uxlayapti" and not w._gpu_hist,
      "GPU uxlasa: «—  uxlayapti», tarix tozalanadi")
w.close()

print("== Quvvat rejimi ==")
w = window()
feed(w, status(50, True, 40, profile="balanced"), n=1)
check(w.power_box.isVisibleTo(w) and w.power_btns["balanced"].isChecked(), "joriy rejim belgilangan")
w.power_btns["performance"].click()
wait(300)
check(("profile", "performance") in calls and w._power_profile == "performance",
      "UNUMDOR bosildi — rejim o'rnatildi")
calls.clear()
w.power_btns["performance"].click()
wait(150)
check(calls == [], "o'sha rejimni qayta bosish — buyruq yo'q")
feed(w, status(50, True, 40, profile=""), n=1)
check(not w.power_box.isVisibleTo(w), "power-profiles-daemon yo'q — tugmalar yashirin")
w.close()

print("== read_gpu: uxlayotgan dGPU uyg'otilmaydi ==")
smi = []
real_run_cmd = m.run_cmd


class _P:
    stdout, stderr, returncode = "47, 14.20\n", "", 0


m.run_cmd = lambda args, timeout=8.0: smi.append(args[0]) or _P()
with tempfile.TemporaryDirectory() as d:
    (Path(d) / "power").mkdir()
    rs = Path(d) / "power" / "runtime_status"
    m._gpu_dev[:] = [Path(d)]
    m._gpu_cache.update(ts=0.0, temp=None, power=None)
    rs.write_text("suspended\n")
    r = m.read_gpu(now=1000.0)
    check(r[0] == "sleep" and smi == [], "suspended — nvidia-smi chaqirilmadi")
    rs.write_text("active\n")
    r = m.read_gpu(now=1000.0)
    check(r[:3] == ("on", 47.0, 14.2) and smi == ["nvidia-smi"], "active — o'qildi: 47°C, 14.2 W")
    m.read_gpu(now=1000.0 + m.GPU_POLL_S - 1)
    check(len(smi) == 1, f"{m.GPU_POLL_S} s ichida qayta so'ralmaydi")
    m.read_gpu(now=1000.0 + m.GPU_POLL_S)
    check(len(smi) == 2, f"{m.GPU_POLL_S} s dan keyin yana so'raladi")
m.run_cmd = real_run_cmd

sys.exit(fail)
