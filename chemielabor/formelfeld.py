"""Formeleingabe: Trefferkasten unter dem Suchfeld und Dialog für eigene Stoffe."""
from __future__ import annotations

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (QAbstractButton, QButtonGroup, QCheckBox, QColorDialog, QDialog, QDoubleSpinBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
                               QVBoxLayout, QWidget)

from . import formel as fo
from . import thema as T
from .bausteine import StoffZeile

FARBEN = ("#F0F0EC", "#F2D33A", "#F08A24", "#D8332B", "#E888B4", "#8A46C8", "#2F62D8", "#35B0C8", "#3CA050", "#7A5230", "#8E949C", "#1E2024")


class Formelkasten(QFrame):
    """Zeigt, was das Programm unter der Eingabe versteht."""
    stoff = Signal(str)                   # Schlüssel in CHEMIKALIEN
    eigener = Signal(str)                 # gültige Formel ohne hinterlegten Stoff

    def __init__(self, eltern=None):
        super().__init__(eltern)
        self.setObjectName("karte")
        self.v = QVBoxLayout(self)
        self.v.setContentsMargins(9, 8, 9, 9)
        self.v.setSpacing(5)
        self.kopf = QLabel()
        self.kopf.setTextFormat(Qt.RichText)
        self.v.addWidget(self.kopf)
        self.zeilen = QVBoxLayout()
        self.zeilen.setSpacing(4)
        self.v.addLayout(self.zeilen)
        self.text = QLabel()
        self.text.setWordWrap(True)
        self.text.setStyleSheet(f"color:{T.GEDAEMPFT};font-size:8.5pt")
        self.v.addWidget(self.text)
        self.knopf = QPushButton("Eigenen Stoff anlegen …")
        self.knopf.clicked.connect(lambda: self.eigener.emit(self.erg.formel.schoen))
        self.v.addWidget(self.knopf)
        self.erg = None
        self.hide()

    def zeige(self, text, ohne=()):
        """Sucht zur Eingabe und füllt den Kasten. ohne: Schlüssel, die schon im Regal darunter stehen, wenn die Eingabe ein Name ist."""
        e = self.erg = fo.suche(text)
        while self.zeilen.count():
            w = self.zeilen.takeAt(0).widget()
            w.hide()
            w.deleteLater()
        f = e.formel
        treffer = [k for k in e.treffer if f is not None or k not in ohne]
        self.kopf.setVisible(f is not None)
        if f is not None:
            self.kopf.setText(f"<b style='font-size:12pt'>{f.schoen}</b> &nbsp;<span style='color:{T.GEDAEMPFT}'>{T.zahl(f.masse, 2)} g/mol</span>")
        for k in treffer:
            z = StoffZeile(k)
            z.geklickt.connect(lambda d: self.stoff.emit(d.split(":")[1]))
            self.zeilen.addWidget(z)
        hinweis = e.meldung
        if treffer and not hinweis and f is not None and any("geschätzt" in fo.CHEMIKALIEN[k].text for k in treffer):
            hinweis = "Aus bekannten Ionen zusammengesetzt, die Löslichkeit ist geschätzt."
        if treffer and f is not None:
            hinweis += (" " if hinweis else "") + ("Eingabetaste gibt den ersten Treffer zu. " if len(treffer) > 1 else "Eingabetaste gibt ihn zu. ") + "Ziehen geht auch."
        self.text.setText(hinweis)
        self.text.setVisible(bool(hinweis))
        self.knopf.setVisible(f is not None and not e.treffer)
        self.setVisible(bool(text.strip()) and (f is not None or bool(treffer) or bool(hinweis)))
        return e


class Farbknopf(QAbstractButton):
    def __init__(self, farbe, eltern=None):
        super().__init__(eltern)
        self.farbe = QColor(farbe)
        self.setCheckable(True)
        self.setFixedSize(26, 26)
        self.setCursor(Qt.PointingHandCursor)
        self.setAccessibleName("Farbe " + self.farbe.name())

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(T.AMBER if self.isChecked() else T.TEAL if self.hasFocus() else T.LINIE2), 2 if self.isChecked() else 1))
        p.setBrush(self.farbe)
        p.drawRoundedRect(QRectF(self.rect()).adjusted(2, 2, -2, -2), 5, 5)


class EigenerStoff(QDialog):
    """Fragt Aussehen und Zustand eines Stoffs ab, den das Programm nicht kennt."""

    def __init__(self, formel, eltern=None):
        super().__init__(eltern)
        self.formel, self.schluessel = formel, None
        f = fo.lies(formel)
        self.setWindowTitle("Eigener Stoff")
        self.setMinimumWidth(430)
        v = QVBoxLayout(self)
        v.setContentsMargins(20, 18, 20, 16)
        v.setSpacing(12)
        k = QLabel(f"<span style='font-size:15pt;font-weight:700'>{f.schoen}</span> &nbsp;<span style='color:{T.GEDAEMPFT}'>{T.zahl(f.masse, 2)} g/mol</span>")
        v.addWidget(k)
        g = QGridLayout()
        g.setHorizontalSpacing(14)
        g.setVerticalSpacing(11)
        g.setColumnStretch(1, 1)
        v.addLayout(g)
        self.name = QLineEdit()
        self.name.setMaxLength(40)
        self.name.setPlaceholderText(f.schoen)
        self.name.setAccessibleName("Name")
        g.addWidget(QLabel("Name"), 0, 0)
        g.addWidget(self.name, 0, 1)
        z = QHBoxLayout()
        z.setSpacing(5)
        self.zustand = QButtonGroup(self)
        for i, t in enumerate(fo.ZUSTAND.values()):
            b = QPushButton(t)
            b.setObjectName("chip")
            b.setCheckable(True)
            b.setChecked(i == 0)
            self.zustand.addButton(b, i)
            z.addWidget(b, 1)
        g.addWidget(QLabel("Zustand"), 1, 0)
        g.addLayout(z, 1, 1)
        w = QWidget()
        q = QGridLayout(w)
        q.setContentsMargins(0, 0, 0, 0)
        q.setSpacing(4)
        self.farben = QButtonGroup(self)
        for i, c in enumerate(FARBEN):
            b = Farbknopf(c)
            b.setChecked(i == 0)
            self.farben.addButton(b, i)
            q.addWidget(b, i // 6, i % 6)
        andere = QPushButton("Andere …")
        andere.setObjectName("mini")
        andere.clicked.connect(self._andere)
        q.addWidget(andere, 0, 6, 2, 1)
        q.setColumnStretch(7, 1)
        self.eigene_farbe = None
        self.farben.idClicked.connect(lambda _i: setattr(self, "eigene_farbe", None))
        g.addWidget(QLabel("Farbe"), 2, 0, Qt.AlignTop)
        g.addWidget(w, 2, 1)
        self.wasser = QCheckBox()
        g.addWidget(QLabel("Wasser"), 3, 0)
        g.addWidget(self.wasser, 3, 1)
        self.l_dichte = QLabel("Dichte")
        self.dichte = QDoubleSpinBox()
        self.dichte.setDecimals(2)
        self.dichte.setRange(0.3, 23.0)
        self.dichte.setSuffix(" g/ml")
        self.dichte.setAccessibleName("Dichte")
        g.addWidget(self.l_dichte, 4, 0)
        g.addWidget(self.dichte, 4, 1)
        h = QLabel("Das Programm weiß nichts über diesen Stoff. Er lässt sich einfüllen, umfüllen und mischen, nimmt aber an keiner Reaktion teil. Gefahren zeigt es dafür nicht an.")
        h.setWordWrap(True)
        h.setStyleSheet(f"color:{T.GEDAEMPFT};font-size:8.5pt")
        v.addWidget(h)
        z = QHBoxLayout()
        z.addStretch(1)
        ab = QPushButton("Abbrechen")
        ab.clicked.connect(self.reject)
        ok = QPushButton("Anlegen")
        ok.setObjectName("haupt")
        ok.setDefault(True)
        ok.clicked.connect(self._anlegen)
        z.addWidget(ab)
        z.addWidget(ok)
        v.addLayout(z)
        self.zustand.idClicked.connect(self._zustand)
        self._zustand(0)
        self.name.setFocus()

    def _zustand(self, i):
        self.wasser.setEnabled(i != 2)
        self.wasser.setText(("löst sich darin", "mischt sich damit", "löst sich nicht")[i])
        if i == 2:
            self.wasser.setChecked(False)
        self.dichte.setEnabled(i != 2)
        self.dichte.setValue((2.0, 0.9, 1.0)[i])

    def _andere(self):
        c = QColorDialog.getColor(self.eigene_farbe or QColor(FARBEN[max(self.farben.checkedId(), 0)]), self, "Farbe wählen")
        if c.isValid():
            self.eigene_farbe = c
            self.farben.setExclusive(False)
            for b in self.farben.buttons():
                b.setChecked(False)
            self.farben.setExclusive(True)

    def _anlegen(self):
        c = self.eigene_farbe or QColor(FARBEN[max(self.farben.checkedId(), 0)])
        self.schluessel = fo.eigener_stoff(self.formel, self.name.text(), list(fo.ZUSTAND)[self.zustand.checkedId()], (c.redF(), c.greenF(), c.blueF()), self.wasser.isChecked(), self.dichte.value())
        self.accept()
