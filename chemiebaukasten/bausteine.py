"""Bedienelemente: Karten, Kacheln zum Ziehen, Mengenfenster, Regler, Diagramm, Journal."""
from __future__ import annotations

import numpy as np
from PySide6.QtCore import QByteArray, QMimeData, QPoint, QPointF, QRectF, QSettings, QSize, Qt, Signal
from PySide6.QtGui import QColor, QDrag, QFont, QFontMetrics, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QApplication, QDoubleSpinBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QSlider, QToolTip, QVBoxLayout, QWidget

from . import thema as T
from .chemie import Inhalt
from .stoffe import CHEMIKALIEN, FEST, GASE, chemikalie_portion, einheit

MIME = "application/x-chemiebaukasten"
_farben = {}


def stoff_farbe(key):
    """Farbe der Chemikalie im Regal (sRGB) und ob sie fest ist."""
    if key not in _farben:
        c = CHEMIKALIEN[key]
        if c.art == "gas":
            f = np.exp(-np.array(GASE[next(iter(c.teile))][3]) * 5.0) * np.array([0.80, 0.86, 0.92])
            _farben[key] = (QColor.fromRgbF(*[float(x) for x in f]), False)
        elif c.art == "fest":
            _farben[key] = (QColor.fromRgbF(*FEST[next(iter(c.teile))].farbe), True)
        else:
            i = Inhalt()
            i.zugeben(chemikalie_portion(key, 10 if c.art != "tropfen" else 1))
            if c.art == "tropfen":
                i.zugeben(chemikalie_portion("wasser", 25))
            f = np.exp(-np.array(i.gussfarbe()) * 1.6) * 0.92 + 0.03
            if i["Oel"] > 0:
                f = np.array([0.95, 0.80, 0.25])
            _farben[key] = (QColor.fromRgbF(*[float(min(x, 1.0)) for x in f]), False)
    return _farben[key]


class Karte(QFrame):
    """Karte mit Überschrift, einklappbar; der Zustand wird gemerkt."""

    def __init__(self, titel, klappbar=True, offen=True, eltern=None):
        super().__init__(eltern)
        self.setObjectName("karte")
        aussen = QVBoxLayout(self)
        aussen.setContentsMargins(12, 9, 12, 11)
        aussen.setSpacing(8)
        self.kopf = QHBoxLayout()
        self.kopf.setSpacing(6)
        self.titel = titel
        if klappbar:
            self.knopf = QPushButton()
            self.knopf.setObjectName("klapp")
            self.knopf.setCursor(Qt.PointingHandCursor)
            self.knopf.clicked.connect(lambda: self.setze_offen(not self.koerper.isVisibleTo(self)))
            self.kopf.addWidget(self.knopf, 1)
        else:
            l = QLabel(titel.upper())
            l.setObjectName("kicker")
            self.kopf.addWidget(l, 1)
        aussen.addLayout(self.kopf)
        self.koerper = QWidget()
        self.inhalt = QVBoxLayout(self.koerper)
        self.inhalt.setContentsMargins(0, 0, 0, 0)
        self.inhalt.setSpacing(7)
        aussen.addWidget(self.koerper)
        if klappbar:
            self.setze_offen(QSettings().value(f"karte/{titel}", offen, type=bool), False)

    def setze_offen(self, an, merken=True):
        self.koerper.setVisible(an)
        self.knopf.setText(("▾  " if an else "▸  ") + self.titel.upper())
        if merken:
            QSettings().setValue(f"karte/{self.titel}", an)


class Ziehbar(QWidget):
    """Kachel oder Zeile, die sich anklicken oder in die 3D-Ansicht ziehen lässt."""
    geklickt = Signal(str)

    def __init__(self, daten, eltern=None):
        super().__init__(eltern)
        self.daten = daten                # 'geraet:becher250' oder 'stoff:hcl'
        self._start = None
        self._ueber = False
        self.setCursor(Qt.OpenHandCursor)
        self.setFocusPolicy(Qt.TabFocus)

    def ziehbild(self):
        return self.grab()

    def enterEvent(self, e):
        self._ueber = True
        self.update()

    def leaveEvent(self, e):
        self._ueber = False
        self.update()

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._start = e.position().toPoint()

    def mouseMoveEvent(self, e):
        if self._start is None or (e.position().toPoint() - self._start).manhattanLength() < QApplication.startDragDistance():
            return
        self._start = None
        d = QDrag(self)
        m = QMimeData()
        m.setData(MIME, QByteArray(self.daten.encode()))
        d.setMimeData(m)
        b = self.ziehbild()
        d.setPixmap(b)
        r = b.devicePixelRatio()
        d.setHotSpot(QPoint(int(b.width() / r / 2), int(b.height() / r / 2)))
        d.exec(Qt.CopyAction)

    def mouseReleaseEvent(self, e):
        if self._start is not None:
            self._start = None
            self.geklickt.emit(self.daten)

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
            self.geklickt.emit(self.daten)
        else:
            super().keyPressEvent(e)


class GeraeteKachel(Ziehbar):
    def __init__(self, typ, eltern=None):
        super().__init__("geraet:" + typ.key, eltern)
        self.typ = typ
        self.bild = QPixmap(T.asset("vorschau", typ.key + ".png"))
        self.setFixedSize(84, 98)
        self.setToolTip(f"<b>{typ.name}</b><br>{typ.text}<br><span style='color:{T.GEDAEMPFT}'>Auf den Tisch ziehen oder anklicken</span>")
        self.setAccessibleName(typ.name)

    def ziehbild(self):
        b = QPixmap(QSize(92, 92) * self.devicePixelRatioF())
        b.setDevicePixelRatio(self.devicePixelRatioF())
        b.fill(Qt.transparent)
        p = QPainter(b)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.drawPixmap(QRectF(0, 0, 92, 92), self.bild, QRectF(self.bild.rect()))
        p.end()
        return b

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        p.setPen(QPen(QColor(T.AMBER if self._ueber else T.TEAL if self.hasFocus() else T.LINIE), 1))
        p.setBrush(QColor(T.KARTE2 if self._ueber else T.FELD))
        p.drawRoundedRect(r, 6, 6)
        p.drawPixmap(QRectF(12, 5, 60, 60), self.bild, QRectF(self.bild.rect()))
        f = QFont(self.font())
        f.setPointSizeF(7.4)
        while f.pointSizeF() > 5.8 and max(QFontMetrics(f).horizontalAdvance(w) for w in self.typ.name.split()) > 77:
            f.setPointSizeF(f.pointSizeF() - 0.2)
        p.setFont(f)
        p.setPen(QColor(T.TEXT))
        p.drawText(QRectF(3, 64, 78, 32), Qt.AlignCenter | Qt.TextWordWrap, self.typ.name)


class StoffZeile(Ziehbar):
    def __init__(self, key, eltern=None):
        super().__init__("stoff:" + key, eltern)
        self.key, self.c = key, CHEMIKALIEN[key]
        self.setFixedHeight(34)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        t = f"<b>{self.c.name}</b> ({self.c.formel})"
        if self.c.text:
            t += "<br>" + self.c.text
        if self.c.gefahr:
            t += f"<br><span style='color:{T.AMBER}'>⚠ {self.c.gefahr}</span>"
        self.setToolTip(t + f"<br><span style='color:{T.GEDAEMPFT}'>Auf ein Gefäß ziehen oder anklicken</span>")
        self.setAccessibleName(self.c.name)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 1, -0.5, -1)
        p.setPen(QPen(QColor(T.AMBER if self._ueber else T.TEAL if self.hasFocus() else T.LINIE), 1))
        p.setBrush(QColor(T.KARTE2 if self._ueber else T.FELD))
        p.drawRoundedRect(r, 5, 5)
        f, fest = stoff_farbe(self.key)
        p.setPen(QPen(QColor(T.LINIE2), 1))
        p.setBrush(f)
        m = self.height() / 2
        if self.c.art == "gas":                           # Wolke für Gase
            w = QPainterPath()
            w.setFillRule(Qt.WindingFill)
            for x, y, q in ((7, m - 1, 9), (12, m - 7, 11), (18, m - 3, 9)):
                w.addEllipse(QRectF(x, y, q, q))
            w.addRoundedRect(QRectF(9, m + 1, 16, 7), 3.5, 3.5)
            w = w.simplified()
        elif fest:                                        # Häufchen für Festes, Tropfen für Flüssiges
            w = QPainterPath(QPointF(8, m + 7))
            w.quadTo(QPointF(11, m - 9), QPointF(17, m - 8))
            w.quadTo(QPointF(23, m - 9), QPointF(26, m + 7))
            w.closeSubpath()
        else:
            w = QPainterPath(QPointF(17, m - 10))
            w.cubicTo(QPointF(19, m - 4), QPointF(24, m), QPointF(24, m + 3))
            w.arcTo(QRectF(10, m - 4, 14, 14), 0, -180)
            w.cubicTo(QPointF(10, m), QPointF(15, m - 4), QPointF(17, m - 10))
        p.drawPath(w)
        fo = QFont(self.font())
        fo.setPointSizeF(8.8)
        p.setFont(fo)
        fk = QFont(fo)
        fk.setPointSizeF(7.8)
        form = QFontMetrics(fk).horizontalAdvance(self.c.formel)
        warn = 13 if self.c.gefahr else 0
        platz = self.width() - 34 - 10 - warn - min(form, 96)
        p.setPen(QColor(T.TEXT))
        p.drawText(QRectF(34, 0, platz, self.height()), Qt.AlignVCenter | Qt.AlignLeft, QFontMetrics(fo).elidedText(self.c.name, Qt.ElideRight, int(platz)))
        p.setFont(fk)
        p.setPen(QColor(T.GEDAEMPFT))
        p.drawText(QRectF(self.width() - 8 - warn - 96, 0, 96, self.height()), Qt.AlignVCenter | Qt.AlignRight, QFontMetrics(fk).elidedText(self.c.formel, Qt.ElideRight, 96))
        if warn:
            x = self.width() - 13
            d = QPainterPath(QPointF(x, m - 5))
            d.lineTo(QPointF(x + 5, m + 4))
            d.lineTo(QPointF(x - 5, m + 4))
            d.closeSubpath()
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(T.AMBER))
            p.drawPath(d)


class Regler(QWidget):
    """Beschriftung, Schieber und Wert in einer Zeile."""
    geaendert = Signal(float)

    def __init__(self, name, von, bis, wert, einheit_="", n=0, schritt=None, eltern=None):
        super().__init__(eltern)
        self.von, self.bis, self.n, self.einheit = von, bis, n, einheit_
        z = QGridLayout(self)
        z.setContentsMargins(0, 0, 0, 0)
        z.setHorizontalSpacing(8)
        z.setVerticalSpacing(2)
        l = QLabel(name)
        l.setObjectName("klein")
        self.wert_l = QLabel()
        self.wert_l.setObjectName("wert")
        self.wert_l.setAlignment(Qt.AlignRight)
        self.s = QSlider(Qt.Horizontal)
        self.s.setAccessibleName(name)
        self.stufen = int(round((bis - von) / schritt)) if schritt else 200
        self.s.setRange(0, self.stufen)
        self.s.setPageStep(max(1, self.stufen // 10))
        z.addWidget(l, 0, 0)
        z.addWidget(self.wert_l, 0, 1)
        z.addWidget(self.s, 1, 0, 1, 2)
        self.setze(wert)
        self.s.valueChanged.connect(self._neu)

    def wert(self):
        return self.von + (self.bis - self.von) * self.s.value() / self.stufen

    def _text(self):
        self.wert_l.setText(f"{T.zahl(self.wert(), self.n)} {self.einheit}".strip())

    def _neu(self):
        self._text()
        self.geaendert.emit(self.wert())

    def setze(self, w):
        self.s.blockSignals(True)
        self.s.setValue(int(round((w - self.von) / (self.bis - self.von) * self.stufen)))
        self.s.blockSignals(False)
        self._text()


class MengenFenster(QFrame):
    """Kleines Fenster: wie viel, welche Konzentration?"""
    bestaetigt = Signal(float, object)
    zu = Signal()

    def __init__(self, titel, einheit_, vorgabe, maximum, konz=(), konz_vorgabe=None, gefahr="", knopf="Zugeben", chips=None, eltern=None):
        super().__init__(eltern)
        self.setObjectName("popup")
        self.setFixedWidth(268)
        v = QVBoxLayout(self)
        v.setContentsMargins(13, 11, 13, 12)
        v.setSpacing(8)
        k = QHBoxLayout()
        t = QLabel(titel)
        t.setObjectName("titel")
        t.setWordWrap(True)
        k.addWidget(t, 1)
        x = QPushButton("×")
        x.setObjectName("mini")
        x.setFixedSize(24, 22)
        x.setToolTip("Schließen (Esc)")
        x.clicked.connect(self.schliessen)
        k.addWidget(x, 0, Qt.AlignTop)
        v.addLayout(k)
        z = QHBoxLayout()
        self.feld = QDoubleSpinBox()
        n = 2 if maximum <= 10 else 1
        self.feld.setDecimals(n)
        self.feld.setRange(10 ** -n, maximum)
        self.feld.setValue(min(vorgabe, maximum))
        self.feld.setSuffix(" " + einheit_)
        self.feld.setAccessibleName("Menge")
        self.feld.selectAll()
        z.addWidget(self.feld, 1)
        v.addLayout(z)
        c = QHBoxLayout()
        c.setSpacing(5)
        werte = chips or sorted({x for x in (vorgabe / 5, vorgabe / 2, vorgabe, min(vorgabe * 2, maximum))})
        for w in werte[:4]:
            b = QPushButton(self._kurz(w))
            b.setObjectName("chip")
            b.clicked.connect(lambda _=0, w=w: self.feld.setValue(w))
            c.addWidget(b)
        v.addLayout(c)
        self.konz = None
        self.kknoepfe = []
        if len(konz) > 0:
            l = QLabel("KONZENTRATION")
            l.setObjectName("kicker")
            v.addWidget(l)
            q = QHBoxLayout()
            q.setSpacing(5)
            self.konz = konz_vorgabe
            for w in konz:
                b = QPushButton(f"{self._kurz(w)} mol/l")
                b.setObjectName("chip")
                b.setCheckable(True)
                b.setChecked(w == konz_vorgabe)
                b.clicked.connect(lambda _=0, w=w: self._konz(w))
                self.kknoepfe.append((w, b))
                q.addWidget(b)
            v.addLayout(q)
        if gefahr:
            g = QLabel("⚠ " + gefahr)
            g.setObjectName("warnung")
            g.setWordWrap(True)
            v.addWidget(g)
        ok = QPushButton(knopf)
        ok.setObjectName("haupt")
        ok.clicked.connect(self._ok)
        v.addWidget(ok)
        self.feld.setFocus()

    @staticmethod
    def _kurz(w):
        return f"{w:.3g}".replace(".", ",")

    def _konz(self, w):
        self.konz = w
        for x, b in self.kknoepfe:
            b.setChecked(x == w)

    def _ok(self):
        self.bestaetigt.emit(self.feld.value(), self.konz)
        self.schliessen()

    def schliessen(self):
        self.zu.emit()
        self.hide()
        self.deleteLater()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.schliessen()
        elif e.key() in (Qt.Key_Return, Qt.Key_Enter):
            self._ok()
        else:
            super().keyPressEvent(e)


def stoff_fenster(key, rest_ml, eltern):
    """Mengenfenster für eine Chemikalie; rest_ml: freier Platz im Gefäß."""
    c = CHEMIKALIEN[key]
    e = einheit(key)
    grenze = c.maximum if c.art in ("fest", "gas") else max(0.1, min(c.maximum, rest_ml))
    return MengenFenster(c.name, e, min(c.menge, grenze), grenze, c.konz, c.vorgabe if c.konz else None, c.gefahr, "Einleiten" if c.art == "gas" else "Zugeben", eltern=eltern)


class Diagramm(QWidget):
    """Messkurve: Temperatur, pH, Volumen oder Gas über Zeit oder Zugabe."""
    REIHEN = (("Temperatur", "°C", 1, T.AMBER), ("pH-Wert", "", 2, T.TEAL), ("Volumen", "ml", 3, "#7FB4FF"), ("Gas", "ml", 4, "#B06CFF"))

    def __init__(self, eltern=None):
        super().__init__(eltern)
        self.setMinimumHeight(168)
        self.setMouseTracking(True)
        self.daten = []
        self.reihe, self.ueber_zugabe = 0, False
        self.maus = None

    def setze(self, daten):
        self.daten = daten
        self.update()

    def mouseMoveEvent(self, e):
        self.maus = e.position()
        self.update()

    def leaveEvent(self, _e):
        self.maus = None
        QToolTip.hideText()
        self.update()

    @staticmethod
    def _teilung(a, b, n=4):
        s = max(b - a, 1e-9)
        roh = s / n
        p = 10 ** np.floor(np.log10(roh))
        w = next(m for m in (1, 2, 2.5, 5, 10) if m * p >= roh * 0.999) * p
        return np.arange(np.ceil(a / w) * w, b + w * 1e-6, w), w

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        p.setPen(QPen(QColor(T.LINIE), 1))
        p.setBrush(QColor(T.FELD))
        p.drawRoundedRect(r, 5, 5)
        name, einh, idx, farbe = self.REIHEN[self.reihe]
        xi = 5 if self.ueber_zugabe else 0
        q = [(d[xi], d[idx]) for d in self.daten if d[idx] is not None]
        fo = QFont(self.font())
        fo.setPointSizeF(7.6)
        p.setFont(fo)
        feld = QRectF(38, 12, self.width() - 50, self.height() - 38)
        p.setPen(QColor(T.GEDAEMPFT))
        if len(q) < 2:
            p.drawText(r, Qt.AlignCenter, "Noch keine Messwerte")
            return
        a = np.array(q, float)
        x0, x1 = a[:, 0].min(), max(a[:, 0].max(), a[:, 0].min() + (1.0 if xi else 5.0))
        y0, y1 = a[:, 1].min(), a[:, 1].max()
        if idx == 2:
            y0, y1 = 0.0, 14.0
        else:
            d = max(y1 - y0, 4.0 if idx == 1 else 2.0)
            m = (y0 + y1) / 2
            y0, y1 = min(y0, m - d / 2) - d * 0.08, max(y1, m + d / 2) + d * 0.08
            if idx in (3, 4):
                y0 = max(0.0, y0)

        def pt(x, y):
            return QPointF(feld.left() + (x - x0) / (x1 - x0) * feld.width(), feld.bottom() - (y - y0) / (y1 - y0) * feld.height())
        for w in self._teilung(y0, y1)[0]:
            y = pt(x0, w).y()
            p.setPen(QPen(QColor(T.LINIE), 1))
            p.drawLine(QPointF(feld.left(), y), QPointF(feld.right(), y))
            p.setPen(QColor(T.GEDAEMPFT))
            p.drawText(QRectF(0, y - 8, 33, 16), Qt.AlignRight | Qt.AlignVCenter, f"{w:g}".replace(".", ",").replace("-", "−"))
        ws, breite = self._teilung(x0, x1, 4)
        for w in ws:
            x = pt(w, y0).x()
            p.setPen(QPen(QColor(T.LINIE), 1))
            p.drawLine(QPointF(x, feld.bottom()), QPointF(x, feld.bottom() + 3))
            p.setPen(QColor(T.GEDAEMPFT))
            t = f"{w:g}".replace(".", ",") if xi else (f"{int(w) // 60}:{int(w) % 60:02d}")
            p.drawText(QRectF(x - 24, feld.bottom() + 3, 48, 13), Qt.AlignCenter, t)
        p.drawText(QRectF(feld.left(), self.height() - 13, feld.width(), 12), Qt.AlignRight, "Zugabe in ml" if xi else "Laborzeit in min")
        if len(a) > 700:
            a = a[np.linspace(0, len(a) - 1, 700).astype(int)]
        w = QPainterPath(pt(*a[0]))
        for k in a[1:]:
            w.lineTo(pt(*k))
        p.setPen(QPen(QColor(farbe), 2.0, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(Qt.NoBrush)
        p.drawPath(w)
        e = pt(*a[-1])
        p.setPen(QPen(QColor(T.FELD), 2))
        p.setBrush(QColor(farbe))
        p.drawEllipse(e, 4, 4)
        if self.maus is not None and feld.left() <= self.maus.x() <= feld.right():
            i = int(np.argmin(np.abs(a[:, 0] - (x0 + (self.maus.x() - feld.left()) / feld.width() * (x1 - x0)))))
            k = pt(*a[i])
            p.setPen(QPen(QColor(T.LINIE2), 1))
            p.drawLine(QPointF(k.x(), feld.top()), QPointF(k.x(), feld.bottom()))
            p.setBrush(QColor(farbe))
            p.drawEllipse(k, 4, 4)
            s = f"{T.zahl(a[i, 1], 2 if idx == 2 else 1)} {einh}".strip() + (f" bei {T.zahl(a[i, 0], 1)} ml" if xi else f" bei {int(a[i, 0]) // 60}:{int(a[i, 0]) % 60:02d}")
            br = QFontMetrics(fo).horizontalAdvance(s) + 12
            kx = min(max(k.x() - br / 2, feld.left()), feld.right() - br)
            p.setPen(QPen(QColor(T.LINIE2), 1))
            p.setBrush(QColor(T.KARTE2))
            p.drawRoundedRect(QRectF(kx, feld.top() - 6, br, 17), 3, 3)
            p.setPen(QColor(T.TEXT))
            p.drawText(QRectF(kx, feld.top() - 6, br, 17), Qt.AlignCenter, s)


class Farbfeld(QWidget):
    """Zeigt die Farbe des Inhalts."""

    def __init__(self, eltern=None):
        super().__init__(eltern)
        self.setFixedSize(30, 30)
        self.farbe = QColor(T.FELD)

    def setze(self, c):
        if c != self.farbe:
            self.farbe = c
            self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(T.LINIE2), 1))
        p.setBrush(self.farbe)
        p.drawRoundedRect(QRectF(1, 1, 28, 28), 6, 6)
