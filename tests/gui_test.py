#!/usr/bin/env python3
"""nitro-fan-gui xatti-harakati — offscreen, barcha fan/tizim buyruqlari soxta (apparatga tegmaydi).

Asosiy qoida: foydalanuvchi qo'lda tanlagan fan tezligini ilova HECH QACHON o'zgartirmaydi;
avtomatik 100% faqat AUTO rejimda. PyQt5 bo'lmasa (CI) — o'tkazib yuboriladi.
"""
import importlib.machinery
import importlib.util
import os
import sys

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
FAKE = {"st": None}
m.fetch_status = lambda: FAKE["st"]

fail = 0


def check(cond, name):
    global fail
    print(("  ok   " if cond else "  FAIL ") + name)
    fail |= not cond


def status(cpu, auto, target):
    st = m.Status()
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
    return w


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

sys.exit(fail)
