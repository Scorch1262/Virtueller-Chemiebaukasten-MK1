"""Hauptfenster: Kataloge links, 3D-Labor in der Mitte, Auswahl, Inhalt, Messkurve und Journal rechts."""
from __future__ import annotations

import json
import math
import os
import sys
import time

import numpy as np
from PySide6.QtCore import QPointF, QSettings, QStandardPaths, Qt, QTimer
from PySide6.QtGui import QAction, QActionGroup, QColor, QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import (QButtonGroup, QComboBox, QDialog, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QMainWindow, QMenu, QMessageBox, QPushButton,
                               QScrollArea, QSizePolicy, QStackedWidget, QVBoxLayout, QWidget)

from . import APP_NAME, __version__, grafik, leitung
from . import thema as T
from .ansicht3d import Ansicht3D
from .bausteine import Diagramm, Farbfeld, GeraeteKachel, Karte, MengenFenster, Regler, StoffZeile, stoff_fenster
from .chemie import RAUM, Inhalt
from .formel import EIGENE, suche, vergiss
from .formelfeld import EigenerStoff, Formelkasten
from .geraete import GERAETE_GRUPPEN, TYPEN
from .labor import Gasprobe, Labor, Schaubild, Schuetteln, umfuellen, zugabe
from .stoffe import CHEMIKALIEN, FEST, GASE, GIFTIG, GRUPPEN, INDIKATOREN, TEILCHEN, einheit
from .versuche import NACH_KEY, VERSUCHE, Spieler

TEMPI = (1, 2, 5, 10, 30, 100)
z_ = T.zahl


def dunkle_titelleiste(f):
    if sys.platform == "win32":
        import ctypes
        an = ctypes.c_int(1)
        for attr in (20, 19):
            if ctypes.windll.dwmapi.DwmSetWindowAttribute(int(f.winId()), attr, ctypes.byref(an), 4) == 0:
                break


def leere(layout):
    while layout.count():
        i = layout.takeAt(0)
        if i.widget() is not None:
            i.widget().hide()
            i.widget().deleteLater()
        elif i.layout() is not None:
            leere(i.layout())


def rollbar(w):
    s = QScrollArea()
    s.setWidgetResizable(True)
    s.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    s.setFrameShape(QFrame.NoFrame)
    s.setWidget(w)
    return s


class VersuchZeile(QPushButton):
    def __init__(self, v, eltern=None):
        super().__init__(eltern)
        self.v = v
        self.setCursor(Qt.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        self.setStyleSheet(f"text-align:left; padding:0; background:{T.FELD}; border:1px solid {T.LINIE}; border-left:3px solid {v.farbe}; border-radius:5px;")
        l = QVBoxLayout(self)
        l.setContentsMargins(11, 8, 9, 9)
        l.setSpacing(2)
        a, b = QLabel(v.name), QLabel(v.kurz)
        a.setStyleSheet("font-weight:700; background:transparent; border:none;")
        b.setStyleSheet(f"color:{T.GEDAEMPFT}; font-size:8.5pt; background:transparent; border:none;")
        for x in (a, b):
            x.setWordWrap(True)
            x.setAttribute(Qt.WA_TransparentForMouseEvents)
            l.addWidget(x)
        self.setAccessibleName(v.name)

    def sizeHint(self):
        return self.layout().sizeHint()

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, w):
        return self.layout().heightForWidth(w)

    def enterEvent(self, e):
        self.setStyleSheet(self.styleSheet().replace(f"background:{T.FELD}", f"background:{T.KARTE2}", 1))
        super().enterEvent(e)

    def leaveEvent(self, e):
        self.setStyleSheet(self.styleSheet().replace(f"background:{T.KARTE2}", f"background:{T.FELD}", 1))
        super().leaveEvent(e)


class Hauptfenster(QMainWindow):
    def __init__(self, laden=True):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(QIcon(T.asset("icon.png")))
        self.resize(1560, 940)
        self.setMinimumSize(1080, 660)
        self.spieler = None
        self.rueck = []
        self.popup = None
        self.regler = {}
        self._warten = self._warten_leer = None           # Aktionen, die auf die Zielwahl warten
        w = QWidget()
        w.setObjectName("wurzel")
        self.setCentralWidget(w)
        aussen = QVBoxLayout(w)
        aussen.setContentsMargins(0, 0, 0, 0)
        aussen.setSpacing(0)
        self.sicht = Ansicht3D()
        aussen.addWidget(self._kopf())
        mitte = QHBoxLayout()
        mitte.setContentsMargins(10, 10, 10, 10)
        mitte.setSpacing(10)
        mitte.addWidget(self._links())
        mitte.addWidget(self.sicht, 1)
        mitte.addWidget(self._rechts())
        aussen.addLayout(mitte, 1)
        aussen.addWidget(self._fuss())
        s = self.sicht
        s.gewaehlt.connect(self.zeige_auswahl)
        s.vor_aenderung.connect(self.merke)
        s.stoff_abgelegt.connect(self.stoff_fragen)
        s.stoff_auf_tisch.connect(self.stoff_auf_tisch)
        s.leer_gewaehlt.connect(self._leer)
        s.umfuellen_wunsch.connect(self.umfuellen_fragen)
        s.ziel_gewaehlt.connect(self._ziel)
        s.hinweis.connect(self.sage)
        s.fehler.connect(self._gl_fehler)
        s.takt.connect(self._takt)
        s.schlauch_abgelegt.connect(self.schlauch_legen)
        self._kuerzel()
        self.uhr = QTimer(self)
        self.uhr.timeout.connect(self._auffrischen)
        self.uhr.start(250)
        self._journal_n = -1
        self.l_schlauch = None
        e = QSettings()
        if e.value("fenster") is not None:
            self.restoreGeometry(e.value("fenster"))
        s.qualitaet = e.value("qualitaet", "automatisch")
        self.a_gase.setChecked(str(e.value("gase", "1")) != "0")
        self.zeige_auswahl(None)
        if laden and not self._letzten_stand_laden():
            self.versuch_bauen(NACH_KEY["destillation"], merken=False)

    # ================================================================== Aufbau der Oberfläche
    def _kopf(self):
        k = QFrame()
        k.setObjectName("kopf")
        z = QHBoxLayout(k)
        z.setContentsMargins(11, 8, 11, 8)
        z.setSpacing(7)
        m = QWidget()                                     # Name zweizeilig, damit die Knöpfe Platz haben
        mv = QVBoxLayout(m)
        mv.setContentsMargins(0, 0, 0, 0)
        mv.setSpacing(0)
        for text, art in (("VIRTUELLER", "markeoben"), ("CHEMIEBAUKASTEN", "marke")):
            q = QLabel(text)
            q.setObjectName(art)
            mv.addWidget(q)
        v = QLabel(f"MK1 · v{__version__}")
        v.setObjectName("version")
        self.kopfleiste = k
        z.addWidget(m)
        z.addWidget(v)
        z.addSpacing(5)

        def knopf(text, tipp, tun, pruefbar=False):
            b = QPushButton(text)
            b.setToolTip(tipp)
            b.setCheckable(pruefbar)
            b.clicked.connect(tun)
            z.addWidget(b)
            return b
        knopf("Neu", f"Tisch leeren ({T.STRG}N)", self.neu)
        knopf("Öffnen …", f"Gespeicherten Aufbau laden ({T.STRG}O)", self.oeffnen)
        knopf("Speichern …", f"Aufbau mit Inhalten speichern ({T.STRG}S)", self.speichern)
        self.b_zurueck = knopf("Rückgängig", f"Letzte Änderung zurücknehmen ({T.STRG}Z)", self.zurueck)
        self.b_zurueck.setEnabled(False)
        self.b_formel = knopf("+ Formel", f"Stoff über seine Formel hinzufügen, zum Beispiel H2O ({T.STRG}F)", self.formel_eingeben)
        z.addStretch(1)
        self.b_pause = knopf("❚❚", "Pause (Leertaste)", self.pause_um, True)
        self.b_pause.setFixedWidth(40)
        self.b_pause.setAccessibleName("Pause")
        l = l_raffer = QLabel("ZEITRAFFER")
        l.setObjectName("kicker")
        z.addWidget(l)
        self.tempo_gruppe = QButtonGroup(self)
        for t in TEMPI:
            b = QPushButton(f"{t}×")
            b.setObjectName("chip")
            b.setCheckable(True)
            b.setChecked(t == 1)
            b.setToolTip("Echtzeit" if t == 1 else f"Reaktionen, Wärme und Ausfluss laufen {t}-mal so schnell")
            b.clicked.connect(lambda _=0, t=t: self.setze_tempo(t))
            self.tempo_gruppe.addButton(b, t)
            z.addWidget(b)
        z.addStretch(1)
        self.b_licht = knopf("Licht", "Raumlicht an/aus (L)", self.licht_um, True)
        self.b_licht.setChecked(True)
        b_wisch = knopf("Aufwischen", "Pfützen und Schaum vom Tisch entfernen", self.aufwischen)
        b_bild = knopf("Bild …", "3D-Ansicht als PNG speichern", self.bild_speichern)
        b = knopf("Mehr", "Darstellung, Hilfe, Info", lambda: None)
        me = QMenu(b)
        b.setMenu(me)
        a_wisch = me.addAction("Aufwischen", self.aufwischen)
        a_bild = me.addAction("Bild speichern …", self.bild_speichern)
        a_licht = me.addAction("Raumlicht an/aus (L)", self.b_licht.click)
        # Bei schmalem Fenster verschwinden diese Teile der Reihe nach aus der Kopfzeile, die Knöpfe stehen dann im Menü
        self.kopf_schmal = [(l_raffer, None), (b_bild, a_bild), (v, None), (b_wisch, a_wisch), (self.b_licht, a_licht)]
        a = me.addAction("Schilder in der 3D-Ansicht")
        a.setCheckable(True)
        a.setChecked(True)
        a.toggled.connect(lambda an: setattr(self.sicht, "schilder", an))
        a = self.a_gase = me.addAction("Entweichende Gase anzeigen")
        a.setCheckable(True)
        a.setChecked(True)
        a.toggled.connect(self._gase_um)
        q = me.addMenu("Darstellungsqualität")
        gr = QActionGroup(self)
        for n in ("automatisch", "niedrig", "mittel", "hoch"):
            x = QAction(n.capitalize(), self, checkable=True)
            x.setChecked(QSettings().value("qualitaet", "automatisch") == n)
            x.triggered.connect(lambda _=0, n=n: self._qualitaet(n))
            gr.addAction(x)
            q.addAction(x)
        me.addAction("Kamera zurücksetzen (H)", self.kamera_heim)
        me.addAction("Laborjournal speichern …", self.journal_speichern)
        me.addSeparator()
        me.addAction("Bedienung (F1)", self.hilfe)
        me.addAction("Über dieses Programm", self.info)
        return k

    def _kopf_anpassen(self):
        """Kopfzeile auf die Fensterbreite kürzen, damit kein Knopf abgeschnitten wird."""
        for w, a in self.kopf_schmal:
            w.setVisible(True)
            if a is not None:
                a.setVisible(False)
        for w, a in self.kopf_schmal:
            self.kopfleiste.layout().invalidate()
            if self.kopfleiste.layout().sizeHint().width() <= self.width():
                break
            w.setVisible(False)
            if a is not None:
                a.setVisible(True)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._kopf_anpassen()

    def showEvent(self, e):
        super().showEvent(e)
        self._kopf_anpassen()

    def _links(self):
        w = QWidget()
        w.setFixedWidth(306)
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)
        z = QHBoxLayout()
        z.setSpacing(5)
        self.stapel = QStackedWidget()
        self.reiter = QButtonGroup(self)
        for i, n in enumerate(("Versuche", "Geräte", "Chemikalien")):
            b = QPushButton(n)
            b.setObjectName("reiter")
            b.setCheckable(True)
            b.setChecked(i == 0)
            b.clicked.connect(lambda _=0, i=i: self.stapel.setCurrentIndex(i))
            self.reiter.addButton(b, i)
            z.addWidget(b, 1)
        v.addLayout(z)
        self.stapel.addWidget(self._seite_versuche())
        self.stapel.addWidget(self._seite_geraete())
        self.stapel.addWidget(self._seite_stoffe())
        v.addWidget(self.stapel, 1)
        return w

    def _seite_versuche(self):
        s = QWidget()
        v = QVBoxLayout(s)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)
        self.k_versuch = Karte("Laufender Versuch", klappbar=False)
        self.k_versuch.hide()
        v.addWidget(self.k_versuch)
        li = QWidget()
        l = QVBoxLayout(li)
        l.setContentsMargins(0, 0, 4, 0)
        l.setSpacing(6)
        for x in VERSUCHE:
            b = VersuchZeile(x)
            b.clicked.connect(lambda _=0, x=x: self.versuch_bauen(x))
            l.addWidget(b)
        l.addStretch(1)
        v.addWidget(rollbar(li), 1)
        return s

    def _seite_geraete(self):
        s = QWidget()
        v = QVBoxLayout(s)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)
        such = QLineEdit()
        such.setPlaceholderText("Gerät suchen")
        such.setClearButtonEnabled(True)
        v.addWidget(such)
        li = QWidget()
        l = QVBoxLayout(li)
        l.setContentsMargins(0, 0, 4, 0)
        l.setSpacing(6)
        self.geraete_felder = []
        for g in GERAETE_GRUPPEN:
            k = QLabel(g.upper())
            k.setObjectName("kicker")
            l.addWidget(k)
            f = QWidget()
            r = QGridLayout(f)
            r.setContentsMargins(0, 0, 0, 4)
            r.setSpacing(6)
            r.setAlignment(Qt.AlignLeft | Qt.AlignTop)
            ka = []
            for t in TYPEN.values():
                if t.gruppe == g:
                    x = GeraeteKachel(t, f)              # gleich mit Eltern, sonst blitzt jede Kachel als eigenes Fenster auf
                    x.geklickt.connect(lambda d: self.geraet_dazu(d.split(":")[1]))
                    ka.append(x)
            l.addWidget(f)
            self.geraete_felder.append((k, f, r, ka))
        l.addStretch(1)
        self._geraete_filtern("")
        such.textChanged.connect(self._geraete_filtern)
        v.addWidget(rollbar(li), 1)
        return s

    def _geraete_filtern(self, text):
        t = text.lower().strip()
        for k, f, r, ka in self.geraete_felder:
            da = [x for x in ka if t in (x.typ.name + " " + x.typ.text).lower()]
            for x in ka:
                r.removeWidget(x)
                x.setVisible(x in da)
            for i, x in enumerate(da):
                r.addWidget(x, i // 3, i % 3)
            k.setVisible(bool(da))
            f.setVisible(bool(da))

    def _seite_stoffe(self):
        s = QWidget()
        v = QVBoxLayout(s)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)
        such = self.such = QLineEdit()
        such.setPlaceholderText("Formel oder Name, z. B. H2O")
        such.setAccessibleName("Formel oder Name")
        such.setToolTip("Formel eingeben und mit der Eingabetaste ins Gefäß geben. Beispiele: H2O, NaCl, Ca(OH)2, CuSO4*5H2O, CO2")
        such.setClearButtonEnabled(True)
        v.addWidget(such)
        self.formelkasten = Formelkasten()
        self.formelkasten.stoff.connect(self.stoff_geklickt)
        self.formelkasten.eigener.connect(self.eigener_stoff)
        v.addWidget(self.formelkasten)
        li = QWidget()
        l = QVBoxLayout(li)
        l.setContentsMargins(0, 0, 4, 0)
        l.setSpacing(4)
        self.k_eigene = QLabel("EIGENE STOFFE")
        self.k_eigene.setObjectName("kicker")
        l.addWidget(self.k_eigene)
        self.l_eigene = QVBoxLayout()
        self.l_eigene.setSpacing(4)
        l.addLayout(self.l_eigene)
        self.eigene_zeilen = {}
        self.stoff_zeilen = []
        for g in GRUPPEN:
            k = QLabel(g.upper())
            k.setObjectName("kicker")
            l.addSpacing(3)
            l.addWidget(k)
            ze = []
            for key, c in CHEMIKALIEN.items():
                if c.gruppe == g:
                    x = StoffZeile(key)
                    x.geklickt.connect(lambda d: self.stoff_geklickt(d.split(":")[1]))
                    ze.append(x)
                    l.addWidget(x)
            self.stoff_zeilen.append((k, ze))
        self.l_nichts = QLabel("Im Regal steht nichts Passendes.")
        self.l_nichts.setStyleSheet(f"color:{T.GEDAEMPFT};font-size:8.5pt")
        self.l_nichts.hide()
        l.addWidget(self.l_nichts)
        l.addStretch(1)
        such.textChanged.connect(self._stoffe_filtern)
        such.returnPressed.connect(self._formel_nehmen)
        v.addWidget(rollbar(li), 1)
        self._eigene_zeigen()
        return s

    def _stoffe_filtern(self, text):
        t = text.lower().strip()
        tief = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")
        e = self.formelkasten.zeige(text, {x.key for _k, ze in self.stoff_zeilen for x in ze})
        gezeigt = set(e.treffer) if e.formel is not None else set()
        genau = bool(gezeigt) and text.strip()[:1].isupper()   # eindeutige Formel: das Regal darunter bleibt leer
        gesamt = 0
        for k, ze in [*self.stoff_zeilen, (self.k_eigene, list(self.eigene_zeilen.values()))]:
            da = 0
            for x in ze:
                an = not genau and x.key not in gezeigt and t in f"{x.c.name} {x.c.formel} {x.c.formel.translate(tief)} {x.c.text}".lower()
                x.setVisible(an)
                da += an
            k.setVisible(da > 0)
            gesamt += da
        self.l_nichts.setVisible(gesamt == 0 and not self.formelkasten.isVisibleTo(self.formelkasten.parentWidget()))

    # ------------------------------------------------------------------ Stoffe über die Formel
    def formel_eingeben(self):
        """Formelfeld öffnen und den Cursor hineinsetzen."""
        self.stapel.setCurrentIndex(2)
        self.reiter.button(2).setChecked(True)
        self.such.setFocus()
        self.such.selectAll()

    def _formel_nehmen(self):
        """Eingabetaste im Formelfeld: bester Treffer, sonst eigener Stoff."""
        e = suche(self.such.text())
        if e.treffer:
            self.stoff_geklickt(e.treffer[0])
        elif e.formel is not None:
            self.eigener_stoff(e.formel.schoen)
        elif e.meldung:
            self.sage(e.meldung)

    def eigener_stoff(self, formel):
        d = EigenerStoff(formel, self)
        dunkle_titelleiste(d)
        if d.exec() == QDialog.Accepted:
            self._eigene_zeigen()
            self.stoff_geklickt(d.schluessel)

    def _eigene_zeigen(self):
        """Liste der eigenen Stoffe an den Bestand anpassen."""
        for k in [k for k in self.eigene_zeilen if k not in EIGENE]:
            x = self.eigene_zeilen.pop(k)
            x.hide()
            x.deleteLater()
        for k in EIGENE:
            if k not in self.eigene_zeilen:
                x = StoffZeile(k)
                x.geklickt.connect(lambda d: self.stoff_geklickt(d.split(":")[1]))
                x.setContextMenuPolicy(Qt.ActionsContextMenu)
                a = QAction("Aus der Liste entfernen", x)
                a.triggered.connect(lambda _=0, k=k: (vergiss(k), self._eigene_zeigen()))
                x.addAction(a)
                self.eigene_zeilen[k] = x
                self.l_eigene.addWidget(x)
        self._stoffe_filtern(self.such.text())

    def _rechts(self):
        li = QWidget()
        v = QVBoxLayout(li)
        v.setContentsMargins(0, 0, 4, 0)
        v.setSpacing(8)
        self.k_auswahl = Karte("Auswahl", klappbar=False)
        v.addWidget(self.k_auswahl)
        # Inhalt
        self.k_inhalt = Karte("Inhalt")
        z = QHBoxLayout()
        self.farbfeld = Farbfeld()
        z.addWidget(self.farbfeld)
        self.werte = {}
        for n, e in (("V", "ml"), ("T", "°C"), ("pH", "pH")):
            b = QVBoxLayout()
            b.setSpacing(0)
            w = QLabel("–")
            w.setObjectName("gross")
            w.setStyleSheet("font-size:12.5pt;")
            u = QLabel(e)
            u.setObjectName("klein")
            b.addWidget(w)
            b.addWidget(u)
            z.addLayout(b, 1)
            self.werte[n] = (w, u)
        self.k_inhalt.inhalt.addLayout(z)
        self.l_stoffe = QLabel()
        self.l_stoffe.setTextFormat(Qt.RichText)
        self.l_stoffe.setWordWrap(True)
        self.k_inhalt.inhalt.addWidget(self.l_stoffe)
        self.l_aktiv = QLabel()
        self.l_aktiv.setTextFormat(Qt.RichText)
        self.l_aktiv.setWordWrap(True)
        self.k_inhalt.inhalt.addWidget(self.l_aktiv)
        self.l_sperre = QLabel()
        self.l_sperre.setTextFormat(Qt.RichText)
        self.l_sperre.setWordWrap(True)
        self.l_sperre.setStyleSheet(f"border:1px solid {T.ROT}; border-radius:4px; padding:7px;")
        self.l_sperre.hide()
        self.k_inhalt.inhalt.addWidget(self.l_sperre)
        v.addWidget(self.k_inhalt)
        # Messkurve
        self.k_kurve = Karte("Messkurve")
        z = QHBoxLayout()
        z.setSpacing(6)
        self.c_reihe = QComboBox()
        self.c_reihe.addItems([r[0] for r in Diagramm.REIHEN])
        self.c_reihe.setAccessibleName("Messgröße")
        self.c_x = QComboBox()
        self.c_x.addItems(["über Zeit", "über Zugabe"])
        self.c_x.setAccessibleName("x-Achse")
        b = QPushButton("CSV")
        b.setObjectName("mini")
        b.setToolTip("Messwerte als CSV speichern")
        b.clicked.connect(self.csv_speichern)
        z.addWidget(self.c_reihe, 3)
        z.addWidget(self.c_x, 3)
        z.addWidget(b)
        self.k_kurve.inhalt.addLayout(z)
        self.kurve = Diagramm()
        self.k_kurve.inhalt.addWidget(self.kurve)
        self.c_reihe.currentIndexChanged.connect(lambda i: (setattr(self.kurve, "reihe", i), self.kurve.update()))
        self.c_x.currentIndexChanged.connect(lambda i: (setattr(self.kurve, "ueber_zugabe", i == 1), self.kurve.update()))
        v.addWidget(self.k_kurve)
        # Journal
        self.k_journal = Karte("Laborjournal")
        self.l_journal = QLabel()
        self.l_journal.setTextFormat(Qt.RichText)
        self.l_journal.setWordWrap(True)
        self.l_journal.setAlignment(Qt.AlignTop)
        self.k_journal.inhalt.addWidget(self.l_journal)
        v.addWidget(self.k_journal)
        v.addStretch(1)
        r = rollbar(li)
        r.setFixedWidth(330)
        return r

    def _fuss(self):
        f = QFrame()
        f.setObjectName("fuss")
        z = QHBoxLayout(f)
        z.setContentsMargins(14, 5, 14, 5)
        self.l_status = QLabel("Linke Maustaste: wählen und ziehen · Freie Fläche ziehen: Kamera drehen · Mausrad: Zoom · Umschalt + Ziehen: verschieben")
        self.l_status.setObjectName("klein")
        z.addWidget(self.l_status, 1)
        self.l_zeit = QLabel()
        self.l_zeit.setObjectName("version")
        z.addWidget(self.l_zeit)
        return f

    def _kuerzel(self):
        for t, f in ((QKeySequence.New, self.neu), (QKeySequence.Open, self.oeffnen), (QKeySequence.Save, self.speichern), (QKeySequence.Undo, self.zurueck),
                     (QKeySequence.Find, self.formel_eingeben), ("F1", self.hilfe), ("F11", lambda: self.showNormal() if self.isFullScreen() else self.showFullScreen())):
            QShortcut(QKeySequence(t), self, f)
        for t, f in (("Space", lambda: self.b_pause.click()), ("Delete", self.entfernen), ("Backspace", self.entfernen), ("Escape", self.abbrechen), ("L", lambda: self.b_licht.click()),
                     ("H", self.kamera_heim), ("R", lambda: self.drehen(15)), ("Shift+R", lambda: self.drehen(-15)),
                     ("F", lambda: self.sicht.nah_heran(self.sicht.auswahl) if self.sicht.auswahl else None)):
            QShortcut(QKeySequence(t), self.sicht, f, context=Qt.WidgetWithChildrenShortcut)

    # ================================================================== Allgemeines
    @property
    def labor(self):
        return self.sicht.labor

    def sage(self, text):
        self.l_status.setText(text)

    def merke(self):
        """Stand für „Rückgängig“ ablegen."""
        self.rueck.append(self.labor.als_dict())
        del self.rueck[:-25]
        self.b_zurueck.setEnabled(True)

    def zurueck(self):
        if not self.rueck:
            return
        nr = self.sicht.auswahl.nr if self.sicht.auswahl else None
        d = self.rueck.pop()
        l = Labor()
        l.aus_dict(d)
        self._spieler_weg()
        self.sicht.setze_labor(l)
        self.b_zurueck.setEnabled(bool(self.rueck))
        self.sicht.waehle(l.suche(nr) if nr else None)
        self._eigene_zeigen()
        self.sage("Letzte Änderung zurückgenommen")

    def neu(self):
        if self.labor.geraete:
            self.merke()
        self._spieler_weg()
        self.sicht.setze_labor(Labor())
        self.setze_tempo(1)
        self.kamera_heim()
        self.sage("Tisch geleert. „Rückgängig“ holt alles zurück.")

    def setze_tempo(self, t):
        self.sicht.tempo = float(t)
        b = self.tempo_gruppe.button(min(TEMPI, key=lambda x: abs(x - t)))
        b.setChecked(True)

    def pause_um(self):
        self.sicht.pause = self.b_pause.isChecked()
        self.b_pause.setText("▶" if self.sicht.pause else "❚❚")

    def licht_um(self):
        self.sicht.licht_ziel = 1.0 if self.b_licht.isChecked() else 0.04

    def setze_licht(self, w):
        self.sicht.licht_ziel = w
        self.b_licht.setChecked(w > 0.5)

    def _gase_um(self, an):
        self.sicht.gase_zeigen = self.labor.gase_zeigen = an
        if not an:
            self.labor.gaszeichen.clear()
        QSettings().setValue("gase", "1" if an else "0")

    def _qualitaet(self, n):
        self.sicht.qualitaet = n
        self.sicht._auto = "hoch"
        QSettings().setValue("qualitaet", n)

    def aufwischen(self):
        self.labor.pfuetzen.clear()
        self.labor.scherben.clear()
        d = self.labor.partikel.d
        d[d[:, 9] == 4, 8] = 0
        self.sage("Tisch gewischt")

    def kamera_heim(self):
        self.sicht.flug(self.spieler.v.kamera if self.spieler else ((0, 13, 0), 92, 0.0, 0.26))

    def abbrechen(self):
        if self.popup is not None:
            self.popup.schliessen()
        self.sicht.modus = None
        self._warten = None

    # ================================================================== Versuche
    def versuch_bauen(self, v, merken=True):
        if merken and self.labor.geraete:
            self.merke()
        l = Labor()
        self._spieler_weg()
        self.spieler = Spieler(v, l)
        self.sicht.setze_labor(l)
        self.setze_tempo(1)
        self.setze_licht(1.0)
        self.sicht.flug(v.kamera)
        self.sicht.waehle(self.spieler.g.get(v.zeigen))
        if v.key == "titration":
            self.c_reihe.setCurrentIndex(1)
            self.c_x.setCurrentIndex(1)
        elif v.zeigen == "prober":
            self.c_reihe.setCurrentIndex(3)
            self.c_x.setCurrentIndex(0)
        else:
            self.c_x.setCurrentIndex(0)
        self.stapel.setCurrentIndex(0)
        self.reiter.button(0).setChecked(True)
        self._schritte_zeigen()

    def _spieler_weg(self):
        self.spieler = None
        self.k_versuch.hide()
        self.setze_licht(1.0)

    def _schritte_zeigen(self):
        s = self.spieler
        l = self.k_versuch.inhalt
        leere(l)
        if s is None:
            self.k_versuch.hide()
            return
        t = QLabel(s.v.name)
        t.setObjectName("titel")
        t.setWordWrap(True)
        l.addWidget(t)
        if s.v.hinweis:
            h = QLabel("⚠ " + s.v.hinweis)
            h.setObjectName("warnung")
            h.setWordWrap(True)
            l.addWidget(h)
        for i, x in enumerate(s.v.schritte):
            jetzt = i == s.nr
            f = T.AMBER if jetzt and s.laeuft else T.TEAL if i <= s.nr else T.GEDAEMPFT
            zeichen = "▶" if jetzt and s.laeuft else "✓" if i <= s.nr else str(i + 1)
            text = f"<table cellspacing=0 cellpadding=0><tr><td width=20 style='color:{f};font-weight:700'>{zeichen}</td><td style='color:{T.TEXT if i <= s.nr + 1 else T.GEDAEMPFT}'>{x.titel}"
            if jetzt:
                text += f"<br><span style='color:{T.GEDAEMPFT};font-size:8.5pt'>{x.text}</span>"
            q = QLabel(text + "</td></tr></table>")
            q.setTextFormat(Qt.RichText)
            q.setWordWrap(True)
            l.addWidget(q)
        z = QHBoxLayout()
        z.setSpacing(6)
        b = QPushButton("Versuch starten" if s.nr < 0 else "Nächster Schritt")
        b.setObjectName("haupt")
        b.setEnabled(s.nr < len(s.v.schritte) - 1 and not s.laeuft)
        b.clicked.connect(self._schritt)
        a = QPushButton("Automatisch")
        a.setCheckable(True)
        a.setChecked(s.auto)
        a.setToolTip("Alle Schritte nacheinander abspielen")
        a.setEnabled(s.nr < len(s.v.schritte) - 1 or s.laeuft)
        a.clicked.connect(self._auto)
        z.addWidget(b, 3)
        z.addWidget(a, 2)
        l.addLayout(z)
        z = QHBoxLayout()
        z.setSpacing(6)
        for n, tun in (("Von vorn", lambda: self.versuch_bauen(s.v, merken=False)), ("Frei weiterarbeiten", self._frei)):
            b = QPushButton(n)
            b.setObjectName("mini")
            b.clicked.connect(tun)
            z.addWidget(b)
        l.addLayout(z)
        self.k_versuch.show()
        self._stand = (s.nr, s.laeuft, s.auto)

    def _schritt(self):
        if self.spieler and self.spieler.weiter():
            self._schritte_zeigen()

    def _auto(self, an):
        if self.spieler:
            self.spieler.auto = an
            self._schritte_zeigen()

    def _frei(self):
        self._spieler_weg()
        self.sage("Schrittliste geschlossen, der Aufbau bleibt stehen.")

    def _takt(self, dt):
        s = self.spieler
        if s is None or dt <= 0:
            return
        s.takt(dt)
        if s.tempo is not None:
            self.setze_tempo(s.tempo)
            s.tempo = None
        if s.licht is not None:
            self.setze_licht(s.licht)
            s.licht = None
        if (s.nr, s.laeuft, s.auto) != getattr(self, "_stand", None):
            self._schritte_zeigen()

    # ================================================================== Geräte und Chemikalien
    def geraet_dazu(self, key):
        """Klick in der Liste: an die Auswahl stecken oder frei hinstellen."""
        if key == "schlauch":
            self.schlauch_legen(self.sicht.auswahl)
            return
        self.merke()
        l = self.labor
        t = TYPEN[key]
        a = self.sicht.auswahl
        g = l.neu(key)
        if a is not None and a in l.geraete and l.stecke(g, a):
            self.sage(f"{t.name} sitzt auf: {a.name}")
        else:
            for q in l.geraete:                           # Teile, die nicht allein stehen, an den ersten passenden Platz
                if not t.steht and q is not g and l.stecke(g, q):
                    self.sage(f"{t.name} sitzt auf: {q.name}")
                    break
            else:
                g.x, g.z = 1e6, 1e6
                g.x, g.z = l.freier_platz(t, 0, 6)
        l.lagen()
        self.sicht.waehle(g)

    def stoff_geklickt(self, key):
        """Chemikalie ins ausgewählte oder einzige Gefäß geben, sonst nach dem Ziel fragen."""
        sonst = "kolbenprober" if CHEMIKALIEN[key].art == "gas" else "magnesia"
        g = self.sicht.auswahl
        if g is None or g.inhalt is None and g.typ.key != sonst:
            da = [q for q in self.labor.geraete if q.inhalt is not None]
            if not da:
                self.stoff_auf_tisch(key)
                return
            g = da[0] if len(da) == 1 else None
        if g is not None:
            self.sicht.waehle(g)
            self.stoff_fragen(key, g, self._ort(g))
        else:
            self._waehle_ziel(f"{CHEMIKALIEN[key].name}: Gefäß anklicken oder freie Stelle für ein neues", lambda q: q.inhalt is not None or q.typ.key == sonst,
                              lambda q, p: self.stoff_fragen(key, q, p), lambda x, z: self.stoff_auf_tisch(key, x, z))

    def _ort(self, g):
        return self.sicht.bildpunkt(g.mund() if g.inhalt is not None else g.M[:3, 3]) or QPointF(200, 200)

    def stoff_auf_tisch(self, key, x=0.0, z=6.0):
        """Neues Gefäß hinstellen und die Chemikalie hineingeben."""
        self.merke()
        l = self.labor
        t = TYPEN["erlen250" if CHEMIKALIEN[key].art == "gas" else "becher250"]
        x, z = l.freier_platz(t, x, z)
        g = l.neu(t.key, x, z)
        l.lagen()
        self.sicht.waehle(g)
        self.stoff_fragen(key, g, self._ort(g))

    def _waehle_ziel(self, text, filter_, dann, leer=None, warum=None):
        self.sicht.modus, self.sicht.modus_filter, self._warten = text, filter_, dann
        self.sicht.modus_warum = warum
        self._warten_leer, self.sicht.modus_leer = leer, leer is not None
        self.sicht.setFocus()

    def _leer(self, x, z):
        f, self._warten, self._warten_leer = self._warten_leer, None, None
        if f is not None:
            f(x, z)

    def _ziel(self, g):
        f, self._warten = self._warten, None
        if f is not None:
            f(g, self._ort(g))

    def _oeffne_popup(self, f, pos):
        if self.popup is not None:
            self.popup.schliessen()
        self.popup = f
        f.setParent(self.sicht)
        f.adjustSize()
        x = min(max(pos.x() + 26, 12), self.sicht.width() - f.width() - 12)
        y = min(max(pos.y() - 30, 12), self.sicht.height() - f.height() - 12)
        f.move(int(x), int(y))
        f.zu.connect(lambda: setattr(self, "popup", None))
        f.show()
        f.raise_()
        f.feld.setFocus()

    def stoff_fragen(self, key, g, pos):
        gas = CHEMIKALIEN[key].art == "gas"
        if g.typ.key == "magnesia" and not gas:
            self.merke()
            zugabe(self.labor, g, key, 1)
            return
        if g.typ.key == "kolbenprober" and gas:
            frei = round(100.0 - sum(g.gas.values()), 1)
            if frei < 0.5:
                self.sage(f"{g.name} ist voll")
                return
            f = MengenFenster(CHEMIKALIEN[key].name, "ml", min(50.0, frei), frei, gefahr=CHEMIKALIEN[key].gefahr, knopf="Einleiten", eltern=self.sicht)
            f.bestaetigt.connect(lambda m, _k: g in self.labor.geraete and (self.merke(), zugabe(self.labor, g, key, m)))
            self._oeffne_popup(f, pos)
            return
        if g.inhalt is None:
            self.sage(f"{CHEMIKALIEN[key].name} passt nicht zu: {g.name}")
            return
        frei = g.typ.form.voll - g.inhalt.volumen() - g.inhalt.v_stuecke()
        if frei < 0.3 and einheit(key) == "ml" and not gas:
            self.sage(f"{g.name} ist voll")
            return
        ziel = g
        obere = next((k for k in g.kinder if k.typ.key in ("trichter", "tropf")), None)
        if obere is not None and g.hals_kind() is obere:
            ziel = obere
        elif g.hals_kind() is not None:
            self.sage(f"{g.name} ist verschlossen: zuerst {g.hals_kind().name} abnehmen")
            return
        f = stoff_fenster(key, ziel.typ.form.voll - ziel.inhalt.volumen(), self.sicht)

        def los(m, k):
            if ziel in self.labor.geraete:
                self.merke()
                zugabe(self.labor, ziel, key, m, k)
                self.labor.pruefe(ziel, next(iter(CHEMIKALIEN[key].teile)) if gas else None)
        f.bestaetigt.connect(los)
        self._oeffne_popup(f, pos)

    def umfuellen_fragen(self, a, b, pos):
        v = a.inhalt.volumen()
        if v < 0.2:
            self.sage(f"{a.name} ist leer")
            return
        frei = b.typ.form.voll - b.inhalt.volumen() - b.inhalt.v_stuecke()
        g = round(min(v, max(frei, 0.1)), 1)
        chips = sorted({round(x, 1) for x in (min(10.0, g), g / 2, g) if x > 0})
        f = MengenFenster(f"{a.name} → {b.name}", "ml", g, max(g, 0.1), knopf="Umfüllen", chips=chips, eltern=self.sicht)

        def los(m, _k):
            if a in self.labor.geraete and b in self.labor.geraete:
                self.merke()
                umfuellen(self.labor, a, b, m)
                self.labor.pruefe(b)
        f.bestaetigt.connect(los)
        self._oeffne_popup(f, pos)

    def entfernen(self):
        g = self.sicht.auswahl
        if self.sicht.schlauch is not None:
            self._schlauch_weg()
            return
        if g is None:
            return
        self.merke()
        self.labor.entferne(g)
        self.sicht.waehle(None)
        self.sage(f"{g.name} entfernt")

    def drehen(self, grad):
        g = self.sicht.auswahl
        if g is not None:
            g.dreh += np.radians(grad)

    def abnehmen(self):
        g = self.sicht.auswahl
        if g is None or g.eltern is None:
            return
        self.merke()
        self.labor.loesen(g)
        g.x, g.z = self.labor.freier_platz(g.typ, g.x + 8, g.z + 10)
        self.zeige_auswahl(g)

    def ausleeren(self):
        g = self.sicht.auswahl
        self.merke()
        if g.inhalt is not None:
            g.inhalt = Inhalt(huelle=g.typ.huelle)
            g.bild = Schaubild(g.typ.form)
            g.verlauf.clear()
            g.zulauf = 0.0
        g.gas.clear()
        g.salz = {}
        g.werte.pop("voll", None)
        self.sage(f"{g.name} geleert und gespült")

    # ================================================================== Auswahl rechts
    def zeige_auswahl(self, g):
        l = self.k_auswahl.inhalt
        leere(l)
        self.regler = {}
        self.l_schlauch = None
        if g is None and self.sicht.schlauch in self.labor.schlaeuche:
            self._zeige_schlauch(self.sicht.schlauch)
            return
        if g is None or g not in self.labor.geraete:
            t = QLabel("Nichts ausgewählt")
            t.setObjectName("titel")
            l.addWidget(t)
            h = QLabel("Ein Gerät anklicken, um es einzustellen. Teile rasten beim Ziehen an den markierten Anschlüssen ein.")
            h.setObjectName("klein")
            h.setWordWrap(True)
            l.addWidget(h)
            self.k_inhalt.hide()
            self.k_kurve.hide()
            return
        t = QLabel(g.name)
        t.setObjectName("titel")
        t.setWordWrap(True)
        l.addWidget(t)
        h = QLabel(g.typ.text + (f" Sitzt auf: {g.eltern.name}." if g.eltern else ""))
        h.setObjectName("klein")
        h.setWordWrap(True)
        l.addWidget(h)
        k = g.typ.key

        def regler(name, feld, von, bis, einh, n=0, schritt=None, faktor=1.0):
            r = Regler(name, von, bis, g.werte[feld] * faktor, einh, n, schritt)
            r.geaendert.connect(lambda w: g.werte.__setitem__(feld, w / faktor))
            self.regler[feld] = (r, faktor)
            l.addWidget(r)
        if k == "brenner":
            regler("Gas", "gas", 0, 100, "%", faktor=100)
            regler("Luftzufuhr", "luft", 0, 100, "%", faktor=100)
        elif k == "heizplatte":
            regler("Temperatur der Platte", "soll", 0, 350, "°C", schritt=5)
            regler("Rührer", "drehzahl", 0, 1200, "1/min", schritt=50)
        elif k == "stativ":
            regler("Höhe der Klemme", "hoehe", 8, 56, "cm", 1, 0.5)
        elif k in ("buerette", "scheide", "tropf"):
            regler("Hahn", "hahn", 0, 100, "% offen", faktor=100)
        elif k == "kuehler":
            regler("Kühlwasser", "wasser", 0, 100, "%", faktor=100)
        elif k == "netzgeraet":
            regler("Spannung", "volt", 0, 15, "V", 1, 0.5)
        if g.typ.form is not None and g.typ.steht and g.eltern is None:
            regler("Anheben", "heben", 0, 40, "cm", 1, 0.5)
            regler("Kippen", "kipp", 0, 130, "°", schritt=1)
        knoepfe = []
        if g.inhalt is not None and k != "trichter":
            knoepfe += [("Umfüllen …", self._umfuellen_start), ("Schütteln", self._schuetteln), ("Ausleeren", self.ausleeren)]
        elif k == "trichter":
            knoepfe += [("Filter leeren", self.ausleeren)]
        if g.inhalt is not None and k not in ("trichter", "buerette", "tropf", "scheide") or k == "kolbenprober":
            knoepfe += [("Glimmender Span", lambda: self._span(False)), ("Brennender Span", lambda: self._span(True))]
            if g.inhalt is not None:
                knoepfe += [("Flamme abdecken", lambda: (self.merke(), self.labor.abdecken(g)))]
        if k == "kolbenprober":
            knoepfe += [("Ausleeren", self.ausleeren)]
        if leitung.anschluesse(self.labor, g):
            knoepfe += [("Schlauch zu …", lambda: self.schlauch_legen(g))]
        if k == "netzgeraet":
            knoepfe += [("Elektroden in …", self._elektroden)]
            if g.ziel is not None:
                knoepfe += [("Verbindung lösen", self._elektroden_ab)]
        if k == "waage":
            knoepfe += [("Tara", lambda: g.werte.__setitem__("tara", self.labor.masse(g)))]
        if k == "magnesia":
            knoepfe += [("Salz abwischen", self.ausleeren)]
        if g.eltern is not None:
            knoepfe += [("Abnehmen", self.abnehmen)]
        knoepfe += [("Drehen", lambda: self.drehen(15)), ("Entfernen", self.entfernen)]
        r = QGridLayout()
        r.setSpacing(6)
        for i, (n, tun) in enumerate(knoepfe):
            b = QPushButton(n)
            b.setObjectName("chip")
            b.clicked.connect(tun)
            r.addWidget(b, i // 2, i % 2)
        l.addLayout(r)
        for s in self.labor.schlaeuche_von(g):            # angeschlossene Schläuche einstellen
            e = s.b if s.a.g is g or s.a.g.eltern is g else s.a
            b = QPushButton(f"Schlauch: {(e.gefaess or e.g).name}")
            b.setObjectName("chip")
            b.setToolTip("Klemme, Pumpe und Ansaugen einstellen")
            b.clicked.connect(lambda _=0, s=s: self.sicht.waehle_schlauch(s))
            l.addWidget(b)
        self.k_inhalt.setVisible(g.inhalt is not None or k == "kolbenprober")
        self.k_kurve.setVisible(g.inhalt is not None or k in ("kolbenprober", "thermometer", "aufsatz"))
        self._auffrischen()

    def _umfuellen_start(self):
        g = self.sicht.auswahl
        if g.inhalt.volumen() < 0.2:
            self.sage(f"{g.name} ist leer")
            return
        self._waehle_ziel(f"{g.name} umfüllen: Zielgefäß anklicken", lambda q: q.inhalt is not None and q is not g, lambda q, p: self.umfuellen_fragen(g, q, p))

    def _schuetteln(self):
        g = self.sicht.auswahl
        if g is not None and g.hand is None:
            self.labor.ablaeufe.append(Schuetteln(g))

    def _span(self, brennend):
        g = self.sicht.auswahl
        if g.inhalt is not None and g.hals_kind() is not None:
            self.sage(f"Zuerst {g.hals_kind().name} abnehmen")
            return
        self.labor.ablaeufe.append(Gasprobe(g, brennend))

    def _elektroden(self):
        g = self.sicht.auswahl
        self._waehle_ziel("Elektroden: weites Gefäß anklicken", lambda q: q.inhalt is not None and q.typ.form.rand > 2.0, lambda q, p: self._elektroden_in(g, q))

    def _elektroden_in(self, g, q):
        self.merke()
        g.ziel = q
        self.sicht.waehle(g)
        self.zeige_auswahl(g)
        self.sage(f"{g.name} mit {q.name} verbunden")

    def _elektroden_ab(self):
        g = self.sicht.auswahl
        self.merke()
        g.ziel = None
        self.zeige_auswahl(g)

    # ================================================================== Schläuche
    def schlauch_legen(self, g=None):
        """Fragt nach dem ersten und dem zweiten Gefäß und verbindet sie."""
        l = self.labor
        kann = lambda q: bool(leitung.anschluesse(l, q))
        warum = lambda q: leitung.warum_nicht(l, q)
        if not any(kann(q) for q in l.geraete):
            self.sage("Zuerst ein Gefäß auf den Tisch stellen, dann den Schlauch legen")
            return
        if g is None or g not in l.geraete or not kann(g):
            if g is not None and g in l.geraete and g.inhalt is not None:
                self.sage(warum(g))
            self._waehle_ziel("Schlauch: Gefäß anklicken, aus dem er kommt", kann, lambda q, p: self.schlauch_legen(q), warum=warum)
            return
        quelle = leitung.anschluesse(l, g)[0][0].eltern or g
        gleich = lambda q: q is g or q is quelle or q.eltern is quelle or q is g.eltern
        self._waehle_ziel(f"Schlauch von {quelle.name}: zweites Gefäß anklicken, freie Stelle stellt ein Becherglas hin", lambda q: kann(q) and not gleich(q), lambda q, p: self._schlauch_zu(g, q),
                          lambda x, z: self._schlauch_zu(g, None, x, z), lambda q: "Das ist schon der Anfang des Schlauchs" if gleich(q) else warum(q))

    def _schlauch_zu(self, g, q, x=0.0, z=0.0):
        self.merke()
        l = self.labor
        if q is None:
            q = l.neu("becher250", *l.freier_platz(TYPEN["becher250"], x, z))
            l.lagen()
        s = l.schlauch(g, q)
        if isinstance(s, str):
            self.rueck.pop()
            self.b_zurueck.setEnabled(bool(self.rueck))
            self.sage(s)
            return
        self.sicht.waehle_schlauch(s)
        self.sage(f"Schlauch liegt von {s.a.name()} nach {s.b.name()}")

    def _schlauch_weg(self):
        s = self.sicht.schlauch
        if s in self.labor.schlaeuche:
            self.merke()
            self.labor.schlaeuche.remove(s)
            self.sage("Schlauch entfernt")
        self.sicht.waehle(None)

    def _zeige_schlauch(self, s):
        l, lab = self.k_auswahl.inhalt, self.labor
        t = QLabel("Schlauch")
        t.setObjectName("titel")
        l.addWidget(t)
        h = QLabel(f"Von {s.a.name()} nach {s.b.name()}.")
        h.setObjectName("klein")
        h.setWordWrap(True)
        l.addWidget(h)
        self.l_schlauch = QLabel()
        self.l_schlauch.setWordWrap(True)
        self.l_schlauch.setStyleSheet(f"color:{T.TEAL};")
        l.addWidget(self.l_schlauch)
        r = Regler("Klemme", 0, 100, s.klemme * 100, "% offen")
        r.geaendert.connect(lambda w: setattr(s, "klemme", w / 100))
        l.addWidget(r)
        r = Regler("Pumpe", 0, 10, s.pumpe, "ml/s", 1, 0.5)
        r.geaendert.connect(lambda w: setattr(s, "pumpe", w))
        r.setToolTip("Fördert Flüssigkeit, solange das Rohr eintaucht, sonst Gas")
        l.addWidget(r)
        for e, ort in ((s.a, "Anfang"), (s.b, "Ende")):
            if e.taucht_ein:
                f = e.gefaess.typ.form
                hoch = max(1.0, math.floor((f.y1 - f.y0 - 0.4) * 10) / 10)
                r = Regler(f"Rohrspitze am {ort}", 0.3, hoch, min(e.tief, hoch), "cm", 1, 0.1)
                r.setToolTip(f"Abstand der Rohrspitze vom Boden im Gefäß: {e.gefaess.name}")
                r.geaendert.connect(lambda w, e=e: setattr(e, "tief", w))
                l.addWidget(r)

        def um():
            self.merke()
            s.umkehren()
            self.zeige_auswahl(None)

        def anders(seite):
            self.merke()
            if leitung.wechsle(lab, s, seite):
                self.zeige_auswahl(None)
            else:
                self.sage("Das andere Glasrohr ist schon belegt")
        knoepfe = [("Ansaugen", lambda: self.sage(s.ansaugen(lab))), ("Richtung umkehren", um)]
        for seite, e in ((0, s.a), (1, s.b)):
            if e.g.typ.key == "doppel":
                knoepfe += [(f"{'Anfang' if seite == 0 else 'Ende'}: {'kurzes' if e.art == 'lang' else 'langes'} Rohr", lambda seite=seite: anders(seite))]
        knoepfe += [("Entfernen", self._schlauch_weg)]
        r = QGridLayout()
        r.setSpacing(6)
        for i, (n, tun) in enumerate(knoepfe):
            b = QPushButton(n)
            b.setObjectName("chip")
            b.clicked.connect(lambda _=0, tun=tun: tun())
            r.addWidget(b, i // 2, i % 2)
        l.addLayout(r)
        self.k_inhalt.hide()
        self.k_kurve.hide()
        self._auffrischen()

    # ================================================================== Anzeigen auffrischen
    def _auffrischen(self):
        l = self.labor
        m, s = divmod(int(l.laborzeit), 60)
        g = self.sicht.auswahl
        self.l_zeit.setText(f"Laborzeit {m}:{s:02d}   {self.sicht.fps:.0f} Bilder/s")
        if g is not None and g not in l.geraete:
            self.sicht.waehle(None)
            g = None
        if self.sicht.schlauch is not None and self.sicht.schlauch not in l.schlaeuche:
            self.sicht.waehle(None)
        if self.l_schlauch is not None and self.sicht.schlauch is not None:
            self.l_schlauch.setText(self.sicht.schlauch.status(l))
        for feld, (r, f) in self.regler.items():          # Werte, die ein Versuch geändert hat
            if g is not None and not r.s.isSliderDown() and abs(r.wert() - g.werte.get(feld, 0) * f) > (r.bis - r.von) / r.stufen * 0.6:
                r.setze(g.werte.get(feld, 0) * f)
        if g is not None and self.k_inhalt.isVisibleTo(self):
            self._inhalt(g)
        if g is not None and self.k_kurve.isVisibleTo(self):
            self.kurve.setze(g.verlauf)
        if len(l.journal) != self._journal_n or (l.journal and l.journal[-1] is not getattr(self, "_j_letzt", None)):
            self._journal_n = len(l.journal)
            self._j_letzt = l.journal[-1] if l.journal else None
            self._journal()

    def _inhalt(self, g):
        i = g.inhalt
        wv, wt, wp = (self.werte[k][0] for k in ("V", "T", "pH"))
        zeilen = []
        if i is None:                                     # Kolbenprober
            v = sum(g.gas.values())
            wv.setText(z_(v, 1))
            wt.setText(z_(RAUM, 0))
            wp.setText("–")
            zeilen = [(GASE[k][0], GASE[k][1], f"{z_(x, 1)} ml") for k, x in sorted(g.gas.items(), key=lambda q: -q[1]) if x > 0.05]
            self.farbfeld.setze(QColor(T.FELD))
            self.l_aktiv.hide()
            self.l_sperre.hide()
        else:
            v, nass = i.volumen(), i.v_wasser() > 0.5
            schicht = v > 0.5 and not nass
            wv.setText(z_(v, 1 if v < 100 else 0))
            wt.setText(z_(i.t, 1))
            wp.setText(z_(max(-1.0, min(15.0, i.ph())), 2) if nass else "–")
            if nass or schicht:
                f = np.exp(-np.array(i.gussfarbe() if schicht else i.farbe()) * 3.0)
                tf, tr, _ = i.trueb()
                x = min(1.0, tr * 220)
                f = (f * 0.93 + 0.03) * (1 - x) + np.array(tf) * x
            else:
                f = np.array(i.trueb()[0]) if i.trueb()[2] > 0 else None
            self.farbfeld.setze(QColor.fromRgbF(*[float(np.clip(q, 0, 1)) for q in f]) if f is not None else QColor(T.FELD))
            sp = i.spezies()
            vl = max(i.v_wasser() / 1000, 1e-9)
            for k, x in i.n.items():
                if k in TEILCHEN and TEILCHEN[k].fluessig:
                    t = TEILCHEN[k]
                    if x * t.M > 0.01:
                        zeilen.append((t.name, t.formel, f"{z_(x * t.M / t.fluessig, 1)} ml", 3e3 + x * t.M))
                elif k in FEST:
                    t = FEST[k]
                    if x * t.M > 5e-4 and k != "MSilT":
                        zeilen.append((t.name + " (fest)", t.formel, f"{z_(x * t.M, 3 if x * t.M < 0.1 else 2)} g", 2e3 + x * t.M))
                elif k in INDIKATOREN:
                    zeilen.append((INDIKATOREN[k][0], "Indikator", f"{z_(x, 1)} ml", 1.0))
                elif k in TEILCHEN and k != "O2aq":
                    t = TEILCHEN[k]
                    c = x / vl
                    if c > 1e-6 and nass:
                        zeilen.append((t.name, t.formel, (f"{z_(c, 3)} mol/l" if c >= 0.001 else f"{z_(c * 1e6, 0)} µmol/l"), 1e3 + c if c > 1e-3 else c))
            if nass:
                for n, f_, c in (("Hydronium-Ionen", "H⁺", sp.H), ("Hydroxid-Ionen", "OH⁻", sp.OH)):
                    if c > 1e-4:
                        zeilen.append((n, f_, f"{z_(c, 4 if c < 0.01 else 3)} mol/l", 1e3 + c))
            for k, x in g.bild.kopf.items():              # Gase über dem Inhalt
                if x > 0.015:
                    zeilen.append(((f"<span style='color:{T.ROT}'>{GASE[k][0]}</span>" if k in GIFTIG else GASE[k][0]) + " (Gas)", GASE[k][1], f"{z_(x * 100, 0)} % im Gasraum", 5e3 + x))
            zeilen.sort(key=lambda q: -q[3])
            akt = []
            for k in i.aktiv:
                e = next((j for j in reversed(self.labor.journal) if j["art"] == "reaktion" and j.get("text") and self._zu(k, j)), None)
                if e is not None and e["titel"] not in akt:
                    akt.append(e["titel"])
            gase = sorted(((r * 60, k) for k, r in g.bild.abgabe.items() if r * 60 >= 0.5), reverse=True)[:3]
            self.l_aktiv.setVisible(bool(akt or gase))
            self.l_aktiv.setText("".join(f"<div style='color:{T.ROT if k in GIFTIG else T.TEAL};font-size:8.5pt'>↑ {GASE[k][0]} ({GASE[k][1]}): {z_(r, 0) if r >= 1 else 'unter 1'} ml/min, bisher {z_(g.bild.gesamt.get(k, 0), 0)} ml</div>"
                                         for r, k in gase) + "".join(f"<div style='color:{T.AMBER};font-size:8.5pt'>▸ {a}</div>" for a in akt[:4]))
            if i.t > 500:
                wt.setText(z_(i.t, 0))
            self.l_sperre.setVisible(g.sperre is not None)
            if g.sperre is not None:
                q = g.sperre[0]
                self.l_sperre.setText(f"<b style='color:{T.ROT}'>Gesperrt: {q.titel}</b><br><span style='font-size:8.5pt'><span style='color:{T.GEDAEMPFT}'>Warum gesperrt:</span> {q.grund}<br>"
                                      f"<span style='color:{T.AMBER}'>⚠ Warnhinweis:</span> {q.warnung}</span>")
        t = "".join(f"<tr><td style='padding:1px 0'>{q[0]}</td><td style='color:{T.GEDAEMPFT};padding:1px 6px;font-size:8.5pt'>{q[1]}</td><td align=right style='padding:1px 0;white-space:nowrap'>{q[2]}</td></tr>"
                    for q in zeilen[:11])
        if len(zeilen) > 11:
            t += f"<tr><td colspan=3 style='color:{T.GEDAEMPFT}'>und {len(zeilen) - 11} weitere</td></tr>"
        self.l_stoffe.setText(f"<table width=100% cellspacing=0>{t}</table>" if t else f"<span style='color:{T.GEDAEMPFT}'>Leer</span>")

    @staticmethod
    def _zu(schluessel, eintrag):
        """Gehört der laufende Vorgang zu diesem Journaleintrag?"""
        return eintrag.get("key") == schluessel

    def _journal(self):
        t = []
        for j in self.labor.journal[:-26:-1]:
            m, s = divmod(int(j["zeit"]), 60)
            f = {"reaktion": T.AMBER, "warnung": T.ROT, "sperre": T.ROT}.get(j["art"], T.TEXT)
            t.append(f"<p style='margin:0 0 7px 0'><span style='color:{T.TEAL};font-size:8pt'>{m}:{s:02d}</span>&nbsp; <span style='color:{f}'>{j['titel']}</span>"
                     + (f"<br><span style='color:{T.GEDAEMPFT};font-size:8.5pt'>{j['text']}{' · ' + j['geraet'] if j['geraet'] else ''}</span>" if j["text"] or j["geraet"] else "")
                     + (f"<br><span style='color:{T.AMBER};font-size:8.5pt'>⚠ Warnhinweis:</span> <span style='font-size:8.5pt'>{j['warnung']}</span>" if j.get("warnung") else "") + "</p>")
        self.l_journal.setText("".join(t) or f"<span style='color:{T.GEDAEMPFT}'>Hier erscheinen Zugaben und erkannte Reaktionen mit Gleichung.</span>")

    # ================================================================== Dateien
    def _dokumente(self):
        return QSettings().value("ordner", QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation))

    def speichern(self):
        p, _ = QFileDialog.getSaveFileName(self, "Aufbau speichern", os.path.join(self._dokumente(), "Versuch.labor"), "Chemiebaukasten (*.labor)")
        if not p:
            return
        try:
            with open(p, "w", encoding="utf-8") as f:
                json.dump(self._stand_dict(), f, ensure_ascii=False)
        except OSError as e:
            QMessageBox.warning(self, "Speichern nicht möglich", f"Die Datei konnte nicht geschrieben werden:\n{e}")
            return
        QSettings().setValue("ordner", os.path.dirname(p))
        self.sage(f"Gespeichert: {os.path.basename(p)}")

    def _stand_dict(self):
        k = self.sicht.kam
        return {"programm": APP_NAME, "version": __version__, "kamera": [list(map(float, k.ziel)), k.abstand, k.gier, k.nick], **self.labor.als_dict()}

    def oeffnen(self):
        p, _ = QFileDialog.getOpenFileName(self, "Aufbau öffnen", self._dokumente(), "Chemiebaukasten (*.labor);;Alle Dateien (*)")
        if p:
            self.lade_datei(p)

    def lade_datei(self, p, merken=True):
        try:
            with open(p, encoding="utf-8") as f:
                d = json.load(f)
            l = Labor()
            l.aus_dict(d)
        except (OSError, ValueError, KeyError, TypeError, IndexError) as e:
            QMessageBox.warning(self, "Öffnen nicht möglich", f"{os.path.basename(p)} ist keine lesbare Labor-Datei.\n{e}")
            return False
        if merken and self.labor.geraete:
            self.merke()
        self._spieler_weg()
        self.sicht.setze_labor(l)
        self._eigene_zeigen()
        if "kamera" in d:
            z, a, g, n = d["kamera"]
            self.sicht.flug((z, a, g, n))
        if merken:
            QSettings().setValue("ordner", os.path.dirname(p))
            self.sage(f"Geöffnet: {os.path.basename(p)}")
        return True

    def _standdatei(self):
        o = QStandardPaths.writableLocation(QStandardPaths.AppDataLocation)
        return os.path.join(o, "letzter_stand.labor") if o else ""

    def _letzten_stand_laden(self):
        p = self._standdatei()
        if not p or not os.path.isfile(p):
            return False
        try:
            with open(p, encoding="utf-8") as f:
                if not json.load(f).get("geraete"):
                    return False
        except (OSError, ValueError):
            return False
        return self.lade_datei(p, merken=False)

    def bild_speichern(self):
        b = self.sicht.grabFramebuffer()
        p, _ = QFileDialog.getSaveFileName(self, "Bild speichern", os.path.join(self._dokumente(), time.strftime("Labor_%Y-%m-%d_%H-%M-%S.png")), "PNG-Bild (*.png)")
        if p:
            self.sage(f"Bild gespeichert: {os.path.basename(p)}" if b.save(p) else "Das Bild konnte nicht gespeichert werden")

    def csv_speichern(self):
        g = self.sicht.auswahl
        if g is None or not g.verlauf:
            self.sage("Noch keine Messwerte")
            return
        p, _ = QFileDialog.getSaveFileName(self, "Messwerte speichern", os.path.join(self._dokumente(), "Messwerte.csv"), "CSV-Tabelle (*.csv)")
        if not p:
            return
        try:
            with open(p, "w", encoding="utf-8-sig", newline="") as f:
                f.write("Zeit_s;Temperatur_C;pH;Volumen_ml;Gas_ml;Zugabe_ml\r\n")
                for r in g.verlauf:
                    f.write(";".join("" if x is None else f"{x:.3f}".replace(".", ",") for x in r) + "\r\n")
        except OSError as e:
            QMessageBox.warning(self, "Speichern nicht möglich", str(e))
            return
        self.sage(f"Messwerte gespeichert: {os.path.basename(p)}")

    def journal_speichern(self):
        p, _ = QFileDialog.getSaveFileName(self, "Laborjournal speichern", os.path.join(self._dokumente(), "Laborjournal.txt"), "Text (*.txt)")
        if not p:
            return
        try:
            with open(p, "w", encoding="utf-8") as f:
                for j in self.labor.journal:
                    m, s = divmod(int(j["zeit"]), 60)
                    f.write(f"{m}:{s:02d}  {j['titel']}\n" + (f"       {j['text']}\n" if j["text"] else "") + (f"       Warnhinweis: {j['warnung']}\n" if j.get("warnung") else "") + (f"       ({j['geraet']})\n" if j["geraet"] else ""))
        except OSError as e:
            QMessageBox.warning(self, "Speichern nicht möglich", str(e))
            return
        self.sage(f"Journal gespeichert: {os.path.basename(p)}")

    # ================================================================== Hilfe
    def _dialog(self, titel, html):
        d = QDialog(self)
        d.setWindowTitle(titel)
        d.setMinimumWidth(560)
        v = QVBoxLayout(d)
        v.setContentsMargins(20, 18, 20, 16)
        l = QLabel(html)
        l.setTextFormat(Qt.RichText)
        l.setWordWrap(True)
        l.setOpenExternalLinks(False)
        v.addWidget(l)
        b = QPushButton("Schließen")
        b.setObjectName("haupt")
        b.clicked.connect(d.accept)
        v.addWidget(b, 0, Qt.AlignRight)
        dunkle_titelleiste(d)
        return d

    def hilfe(self):
        z = [("Gerät auf den Tisch", "aus der Liste ziehen oder anklicken"), ("Teile verbinden", "ans andere Gerät ziehen, freie Anschlüsse leuchten auf"),
             ("Chemikalie zugeben", "auf ein Gefäß oder eine freie Stelle ziehen, Menge wählen"), ("Stoff über die Formel", f"{T.STRG}F, Formel eingeben (z. B. H2O), Eingabetaste"), ("Umfüllen", "Gefäß auf ein anderes ziehen oder „Umfüllen …“"),
             ("Schlauch legen", "„Schlauch mit Glasrohren“ anklicken, dann beide Gefäße. Schlauch anklicken: Ansaugen, Pumpe, Klemme"),
             ("Anzünden", "Gefäß anklicken, „Brennender Span“"), ("Flamme löschen", "Gefäß anklicken, „Flamme abdecken“"),
             ("Kamera", "freie Fläche oder rechte Maustaste ziehen, Mausrad zoomt, Umschalt verschiebt"), ("Nah heran", "Doppelklick oder F"),
             ("Drehen, Entfernen", "R, Entf"), ("Pause, Licht, Kamera zurück", "Leertaste, L, H"), ("Rückgängig, Vollbild", f"{T.STRG}Z, F11"), ("Scherben und Pfützen", "„Aufwischen“ oben rechts")]
        self._dialog("Bedienung", "<h3>Bedienung</h3><table cellspacing=0>" + "".join(f"<tr><td style='padding:4px 18px 4px 0;color:{T.AMBER}'>{a}</td><td style='padding:4px 0'>{b}</td></tr>" for a, b in z)
                     + "</table>").exec()

    def info(self):
        self._dialog("Über dieses Programm", f"<h3>{APP_NAME} · v{__version__}</h3><p>Glasgeräte, Chemikalien und Reaktionen in 3D. Alles wird auf diesem Rechner berechnet, es werden keine Daten übertragen.</p>"
                     f"<p style='color:{T.AMBER}'>Die Rechnung ist vereinfacht und dient der Veranschaulichung. Sie ist keine Anleitung für echte Versuche: Mengen, Gefahren und Schutzmaßnahmen gehören dort zu einer Fachkraft.</p>"
                     "<p>Sprengstoffe, Kampfstoffe und Drogen sind nicht enthalten. Gefährliche Mischungen, deren Reaktion gesperrt ist, erklärt das Programm mit Begründung und Warnhinweis.</p>"
                     f"<p style='color:{T.GEDAEMPFT}'>Qt 6 / PySide6 (LGPL 3) · NumPy (BSD) · ModernGL (MIT)<br>Grafik: {self.sicht.zeichner.info['GL_RENDERER'] if self.sicht.zeichner else 'keine'}</p>").exec()

    def _gl_fehler(self, text):
        m = QMessageBox(self)
        m.setWindowTitle("3D-Darstellung")
        kopf, mehr = grafik.erklaere(text)
        m.setText(kopf)
        m.setInformativeText(mehr)
        m.setTextInteractionFlags(Qt.TextSelectableByMouse)
        b = None
        if sys.platform == "win32" and not grafik.zustand["software"]:
            b = m.addButton("Mit Software-Grafik neu starten (langsam)", QMessageBox.AcceptRole)
        m.addButton("Schließen", QMessageBox.RejectRole)
        m.exec()
        if b is not None and m.clickedButton() is b:
            import subprocess
            a = [sys.executable] if getattr(sys, "frozen", False) else [sys.executable, os.path.abspath(sys.argv[0])]
            subprocess.Popen(a + ["--software"])
            self.close()

    def closeEvent(self, e):
        s = QSettings()
        s.setValue("fenster", self.saveGeometry())
        p = self._standdatei()
        if p and getattr(self, "autosichern", True):
            try:
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, "w", encoding="utf-8") as f:
                    json.dump(self._stand_dict(), f, ensure_ascii=False)
            except OSError:
                pass
        self.uhr.stop()
        self.sicht.schliessen()
        super().closeEvent(e)
