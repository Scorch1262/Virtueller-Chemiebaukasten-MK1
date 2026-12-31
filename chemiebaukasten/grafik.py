"""Prüft vor dem Start, ob der Rechner OpenGL 3.3 kann, und weicht unter Windows sonst auf Software-Grafik aus.

Ohne passende Grafikkarte (alter Rechner, Fernzugriff, virtuelle Maschine) rechnet Mesa das Bild auf dem Prozessor. Die Bibliothek
opengl32sw.dll liegt Qt bei. Qt legt sich beim Start auf einen der beiden Wege fest, deshalb muss die Prüfung vor QApplication laufen."""
import os
import sys

NOETIG = (3, 3)
zustand = {"software": False, "gefunden": "", "grund": ""}


def _wgl_version():
    """OpenGL-Version des Windows-Treibers als Text, ermittelt an einem unsichtbaren Fenster."""
    import ctypes as c
    from ctypes import wintypes as w

    class Format(c.Structure):
        _fields_ = [("groesse", w.WORD), ("version", w.WORD), ("flags", w.DWORD), ("art", c.c_ubyte), ("farbe", c.c_ubyte), ("a", c.c_ubyte * 13), ("tiefe", c.c_ubyte), ("b", c.c_ubyte * 4), ("d", w.DWORD * 3)]

    def f(dll, name, ergebnis, *arten):
        q = getattr(dll, name)
        q.restype, q.argtypes = ergebnis, arten
        return q
    user, gdi, gl = c.WinDLL("user32"), c.WinDLL("gdi32"), c.WinDLL("opengl32")
    H = c.c_void_p
    fenster = f(user, "CreateWindowExW", H, w.DWORD, c.c_wchar_p, c.c_wchar_p, w.DWORD, c.c_int, c.c_int, c.c_int, c.c_int, H, H, H, H)(0, "STATIC", "", 0x06000000, 0, 0, 16, 16, None, None, None, None)
    if not fenster:
        return ""
    dc = f(user, "GetDC", H, H)(fenster)
    aktiv, weg, erzeugen = f(gl, "wglMakeCurrent", w.BOOL, H, H), f(gl, "wglDeleteContext", w.BOOL, H), f(gl, "wglCreateContext", H, H)
    text = f(gl, "glGetString", c.c_char_p, c.c_uint)
    kontexte = []

    def lesen():
        return " · ".join((text(n) or b"").decode("latin-1") for n in (0x1F02, 0x1F01))       # Version, Name der Karte
    try:
        q = Format(c.sizeof(Format), 1, 0x25, 0, 32, tiefe=24)
        nr = f(gdi, "ChoosePixelFormat", c.c_int, H, c.POINTER(Format))(dc, c.byref(q))
        if not nr or not f(gdi, "SetPixelFormat", w.BOOL, H, c.c_int, c.POINTER(Format))(dc, nr, c.byref(q)):
            return ""
        kontexte.append(erzeugen(dc))
        if not kontexte[0] or not aktiv(dc, kontexte[0]):
            return ""
        gefunden = lesen()
        if zahl(gefunden) < NOETIG:                       # manche Treiber geben 3.3 nur auf ausdrücklichen Wunsch her
            p = f(gl, "wglGetProcAddress", H, c.c_char_p)(b"wglCreateContextAttribsARB")
            if p and p not in (1, 2, 3):
                wunsch = (c.c_int * 7)(0x2091, 3, 0x2092, 3, 0x9126, 1, 0)
                k = c.WINFUNCTYPE(H, H, H, c.POINTER(c.c_int))(p)(dc, None, wunsch)
                if k:
                    kontexte.append(k)
                    if aktiv(dc, k):
                        gefunden = lesen()
        return gefunden
    finally:
        aktiv(None, None)
        for k in kontexte:
            if k:
                weg(k)
        f(user, "ReleaseDC", c.c_int, H, H)(fenster, dc)
        f(user, "DestroyWindow", w.BOOL, H)(fenster)


def zahl(text):
    """'4.6.0 NVIDIA 561.09' -> (4, 6)"""
    try:
        a, b = text.split()[0].split(".")[:2]
        return int(a), int(b)
    except (IndexError, ValueError):
        return 0, 0


def vorbereiten(argumente=()):
    """Vor QApplication aufrufen. Legt fest, ob die Grafikkarte oder der Prozessor zeichnet."""
    if sys.platform != "win32":
        return zustand
    if "--software" in argumente:
        zustand.update(software=True, grund="mit --software gestartet")
    elif os.environ.get("QT_OPENGL", "") not in ("", "desktop"):
        zustand["software"] = os.environ["QT_OPENGL"] == "software"
    else:
        try:
            zustand["gefunden"] = _wgl_version()
        except Exception as e:                            # im Zweifel normal starten
            zustand["grund"] = f"Prüfung nicht möglich: {e}"
            return zustand
        if zahl(zustand["gefunden"]) < NOETIG:
            zustand.update(software=True, grund=f"Der Grafiktreiber bietet nur OpenGL {zustand['gefunden'] or 'unbekannt'}, nötig ist 3.3.")
    if zustand["software"]:
        from PySide6.QtCore import QCoreApplication, Qt
        # Qts Mesa meldet sich als OpenGL 3.0, beherrscht aber alles, was das Programm aus 3.3 braucht
        os.environ.update(QT_OPENGL="software", MESA_GL_VERSION_OVERRIDE="3.3", MESA_GLSL_VERSION_OVERRIDE="330")
        QCoreApplication.setAttribute(Qt.AA_UseSoftwareOpenGL)
    return zustand


def erklaere(fehler):
    """Verständlicher Text zu einem Fehler beim Start der 3D-Ansicht: (Überschrift, Einzelheiten)."""
    if "Requested OpenGL version" in fehler or "cannot detect OpenGL" in fehler:
        kopf = "Die 3D-Ansicht braucht OpenGL 3.3, das stellt dieser Rechner nicht bereit."
    else:
        kopf = "Die 3D-Ansicht konnte nicht starten. An der Grafikkarte muss das nicht liegen."
    return kopf, "\n".join(x for x in (f"Fehler: {fehler[:500]}", f"Grafik: {zustand['gefunden']}" if zustand["gefunden"] else "", zustand["grund"]) if x)
