"""Geführte Versuche: fertiger Aufbau und Schritte, die sich einzeln oder automatisch abspielen lassen."""
from __future__ import annotations

from dataclasses import dataclass, field

from .labor import Gasprobe, Labor, Schuetteln, Umstecken, umfuellen, zugabe
from .stoffe import FEST, chemikalie_portion


@dataclass
class Schritt:
    titel: str
    text: str
    tun: object = None                    # Funktion (labor, geräte)
    bis: object = None                    # Bedingung (labor, geräte), ab der es weitergeht
    dauer: float = 4.0                    # sonst: sichtbare Sekunden
    tempo: float = 1.0
    licht: float = None                   # Raumlicht, None = unverändert


@dataclass
class Versuch:
    key: str
    name: str
    kurz: str
    aufbau: object                        # Funktion (labor) -> dict der Geräte
    schritte: list
    kamera: tuple = ((0, 10, 0), 70, 0.0, 0.22)   # Ziel, Abstand, Drehung, Neigung
    farbe: str = "#35D0BA"
    hinweis: str = field(default="")
    zeigen: str = ""                      # Gerät, das ausgewählt wird


def _ein(g, key, menge, konz=None, t=22.0):
    """Ohne Animation einfüllen."""
    p = chemikalie_portion(key, menge, konz)
    g.inhalt.zugeben(p, t)
    g.inhalt.schwebe = 0.0


def _rein(ziel, key, menge, konz=None):
    return lambda l, d: zugabe(l, d[ziel], key, menge, konz)


def _wert(name, **werte):
    return lambda l, d: d[name].werte.update(werte)


def _mehr(*f):
    def tu(l, d):
        for g in f:
            g(l, d)
    return tu


# ---------------------------------------------------------------------- Aufbauten
def a_titration(l):
    p = l.neu("heizplatte", 0, -2)
    b = l.neu("becher250")
    l.stecke(b, p)
    s = l.neu("stativ", -11, -2)
    s.werte["hoehe"] = 44.5
    u = l.neu("buerette")
    l.stecke(u, s)
    m = l.neu("phmeter")
    l.stecke(m, b)
    _ein(b, "wasser", 80)
    _ein(u, "naoh", 50, 0.1)
    return dict(platte=p, becher=b, stativ=s, buerette=u, ph=m)


def a_destillation(l):
    d = l.neu("dreifuss", -21, 0)
    b = l.neu("brenner")
    l.stecke(b, d)
    k = l.neu("rund250")
    l.stecke(k, d)
    a = l.neu("aufsatz")
    l.stecke(a, k)
    t = l.neu("thermometer")
    l.stecke(t, a)
    q = l.neu("kuehler")
    l.stecke(q, a)
    v = l.neu("vorstoss")
    l.stecke(v, q)
    l.lagen()
    e = l.neu("erlen100", float(v.M[0, 3]), float(v.M[2, 3]))
    return dict(kolben=k, brenner=b, aufsatz=a, thermometer=t, kuehler=q, vorlage=e)


def a_zylinder(l):
    s = l.neu("schale", 14, 5)
    z = l.neu("zylinder", 0, 0)
    return dict(zylinder=z, schale=s)


def a_garten(l):
    b = l.neu("becher600", 0, 0)
    _ein(b, "wasserglas", 520)
    return dict(becher=b)


def a_goldregen(l):
    p = l.neu("heizplatte", -12, -3)
    w = l.neu("becher250")
    l.stecke(w, p)
    _ein(w, "wasser", 170, t=88.0)
    p.t_ist = 150.0
    p.werte["soll"] = 140.0
    r = l.neu("reagenz")
    l.stecke(r, w)
    _ein(r, "pbno3", 4, 0.02)
    _ein(r, "wasser", 8)
    k = l.neu("becher250", 10, 1)
    _ein(k, "wasser", 130, t=3.0)
    l.stuecke_einwerfen(k, "Eis", 2.0)
    return dict(platte=p, bad=w, glas=r, eis=k)


def a_flamme(l):
    b = l.neu("brenner", 0, 0)
    m = l.neu("magnesia")
    l.stecke(m, b)
    return dict(brenner=b, stab=m)


def a_wasserstoff(l):
    k = l.neu("dreihals", -14, 0)
    t = l.neu("tropf")
    l.stecke(t, k, "Schliff")
    g = l.neu("gasab")
    p = l.neu("kolbenprober", 16, 4)
    s = l.neu("stopfen")
    l.verbinden(s, k, 1)
    l.verbinden(g, k, 2)
    l.schlauch(g, p)
    _ein(t, "hcl", 60, 2.0)
    return dict(kolben=k, tropf=t, gasab=g, prober=p)


def a_kalkwasser(l):
    k = l.neu("erlen250", -12, 0)
    l.stuecke_einwerfen(k, "Marmor", 12 / FEST["Marmor"].M)
    g = l.neu("gasab", 2, 13)
    b = l.neu("becher250", 9, 0)
    _ein(b, "kalkw", 150)
    l.schlauch(g, b)
    return dict(kolben=k, gasab=g, becher=b)


def a_heber(l):
    a, b = l.neu("becher600", -11, 0), l.neu("becher600", 10, 0)
    a.werte["heben"] = 13.0
    _ein(a, "wasser", 420)
    _ein(a, "tinte", 1)
    l.lagen()
    return dict(oben=a, unten=b, schlauch=l.schlauch(a, b))


def a_ueberdruecken(l):
    k, w, b = l.neu("erlen250", -22, 0), l.neu("erlen250", -2, 0), l.neu("becher250", 17, 0)
    l.stuecke_einwerfen(k, "Marmor", 14 / FEST["Marmor"].M)
    _ein(w, "wasser", 190)
    _ein(w, "tinte", 1)
    g, d = l.neu("gasab", -14, 13), l.neu("doppel")
    l.stecke(d, w)
    l.lagen()
    l.schlauch(d, b, "lang")
    l.schlauch(g, d, art_b="kurz")
    return dict(kolben=k, flasche=w, becher=b, gasab=g)


def a_becher(vol="becher100"):
    def bau(l):
        return dict(becher=l.neu(vol, 0, 0))
    return bau


def a_elektrolyse(l):
    b = l.neu("becher250", -9, 2)
    n = l.neu("netzgeraet", 10, -4)
    n.ziel = b
    _ein(b, "na2so4l", 200, 0.5)
    return dict(becher=b, netz=n)


def a_kupfer(l):
    b = l.neu("becher250", -9, 2)
    n = l.neu("netzgeraet", 10, -4)
    n.ziel = b
    _ein(b, "cuso4l", 200, 0.1)
    return dict(becher=b, netz=n)


def a_rainbow(l):
    s = l.neu("staender", 0, 0)
    d = dict(staender=s)
    for i in range(6):
        r = l.neu("reagenz")
        l.stecke(r, s)
        _ein(r, "wasser", 12)
        d[f"r{i}"] = r
    return d


def a_filter(l):
    b = l.neu("becher250", -14, 1)
    _ein(b, "cuso4l", 60, 0.2)
    e = l.neu("erlen250", 5, 0)
    t = l.neu("trichter")
    l.stecke(t, e)
    return dict(becher=b, kolben=e, trichter=t)


def a_kristallwasser(l):
    d = l.neu("dreifuss", 0, 0)
    b = l.neu("brenner")
    l.stecke(b, d)
    s = l.neu("abdampf")
    l.stecke(s, d)
    _ein(s, "cuso4", 18)
    return dict(dreifuss=d, brenner=b, schale=s)


def a_scheide(l):
    s = l.neu("stativ", -11, -2)
    s.werte["hoehe"] = 33.0
    t = l.neu("scheide")
    l.stecke(t, s)
    a = l.neu("becher250", 0, -2)
    b = l.neu("becher250", 13, 3)
    return dict(stativ=s, scheide=t, unten=a, oben=b)


def a_platte(vol="becher250"):
    def bau(l):
        p = l.neu("heizplatte", 0, -2)
        b = l.neu(vol)
        l.stecke(b, p)
        t = l.neu("thermometer")
        l.stecke(t, b)
        return dict(platte=p, becher=b, thermometer=t)
    return bau


def a_spiegel(l):
    p = l.neu("heizplatte", -9, -3)
    w = l.neu("becher250")
    l.stecke(w, p)
    _ein(w, "wasser", 180, t=62.0)
    p.t_ist = 80.0
    p.werte["soll"] = 75.0
    s = l.neu("staender", 12, 3)
    r = l.neu("reagenz")
    l.stecke(r, s, "Platz 3")
    return dict(platte=p, bad=w, staender=s, glas=r)


def a_magnesium(l):
    d = l.neu("dreifuss", 0, 0)
    b = l.neu("brenner")
    l.stecke(b, d)
    t = l.neu("tiegel")
    l.stecke(t, d)
    l.stuecke_einwerfen(t, "Mg_s", 0.3 / FEST["Mg_s"].M)
    return dict(dreifuss=d, brenner=b, tiegel=t)


# ---------------------------------------------------------------------- Versuche
S = Schritt
VERSUCHE = [
    Versuch("titration", "Säure-Base-Titration", "Natronlauge aus der Bürette in Salzsäure tropfen, bis der Indikator umschlägt.", a_titration, [
        S("Säure vorlegen", "20 ml Salzsäure (0,1 mol/l) in das Becherglas geben.", _rein("becher", "hcl", 20, 0.1), dauer=4.5),
        S("Indikator und Rührer", "Ein wenig Phenolphthalein zugeben und den Magnetrührer einschalten. In der Säure bleibt es farblos.",
          _mehr(_rein("becher", "pp", 1), _wert("platte", drehzahl=350)), dauer=4),
        S("Lauge zutropfen", "Hahn öffnen. An der Tropfstelle blitzt es kurz pink auf, verschwindet aber sofort: Die Säure neutralisiert die Lauge.", _wert("buerette", hahn=0.62),
          lambda l, d: d["becher"].inhalt.ph() > 2.75, tempo=2),
        S("Kurz vor dem Umschlag", "Jetzt langsam tropfen lassen. Die Messkurve wird gleich sehr steil.", _wert("buerette", hahn=0.24), lambda l, d: d["becher"].inhalt.ph() > 8.7, tempo=3),
        S("Äquivalenzpunkt", "Hahn schließen: bleibendes Pink. Bei rund 20 ml ist genauso viel Lauge wie Säure im Glas.", _wert("buerette", hahn=0.0), dauer=4),
        S("Überschuss", "Mit weiterer Lauge flacht die Kurve wieder ab.", _wert("buerette", hahn=0.6), lambda l, d: d["becher"].zulauf > 32, tempo=3),
        S("Fertig", "Die typische S-Kurve einer Titration steht rechts im Diagramm (x-Achse auf „Zugabe“ stellen).", _wert("buerette", hahn=0.0), dauer=2)],
        ((0, 27, 0), 98, 0.18, 0.10), "#FF5CA8", zeigen="becher"),
    Versuch("destillation", "Destillation von Ethanol und Wasser", "Kolben, Aufsatz, Liebigkühler und Vorlage: Ethanol siedet zuerst.", a_destillation, [
        S("Wasser einfüllen", "80 ml Wasser in den Rundkolben, dazu etwas rote Farbe. Sie bleibt später im Kolben zurück.",
          lambda l, d: (_ein(d["kolben"], "wasser", 80), _ein(d["kolben"], "rot", 1)), dauer=1.5),
        S("Ethanol einfüllen", "40 ml Ethanol dazu, beide mischen sich vollständig.", lambda l, d: _ein(d["kolben"], "ethanol", 40), dauer=1.5),
        S("Erhitzen", "Bunsenbrenner an. Zeitraffer 10×, bis das Gemisch siedet.", _wert("brenner", gas=0.8, luft=0.85), lambda l, d: d["kolben"].inhalt.siedet > 0.15, tempo=10),
        S("Dampf steigt auf", "Der ethanolreiche Dampf erreicht das Thermometer, im Kühler schlägt er sich nieder und tropft in die Vorlage.", _wert("brenner", gas=0.5),
          lambda l, d: d["vorlage"].inhalt.volumen() > 12, tempo=5),
        S("Destillat ansehen", "Im Destillat sind über 70 % Ethanol, der rote Farbstoff blieb im Kolben. Vorlage anklicken und Inhalt ansehen.", None,
          lambda l, d: d["vorlage"].inhalt.volumen() > 26, tempo=5),
        S("Brenner aus", "Fertig. Je länger man destilliert, desto mehr Wasser kommt mit und desto höher steigt die Temperatur.", _wert("brenner", gas=0.0), dauer=3)],
        ((-6, 21, 0), 98, 0.0, 0.12), "#FFB84D", zeigen="vorlage"),
    Versuch("elefant", "Elefantenzahnpasta", "Kaliumiodid zersetzt Wasserstoffperoxid schlagartig, Spülmittel macht daraus eine Schaumsäule.", a_zylinder, [
        S("Wasserstoffperoxid", "40 ml Wasserstoffperoxid (30 %) in den Messzylinder.", _rein("zylinder", "h2o2", 40, 9.8), dauer=5),
        S("Spülmittel und Farbe", "Etwas Spülmittel hält später den Sauerstoff fest, dazu Farbe.", _mehr(_rein("zylinder", "spueli", 5), _rein("zylinder", "rot", 0.4)), dauer=6),
        S("Kaliumiodid", "Der Katalysator macht aus 40 ml Flüssigkeit mehrere Liter Sauerstoffschaum. Er wird heiß und dampft.", _rein("zylinder", "ki", 2), dauer=9),
        S("Glimmspanprobe", "Ein glimmender Span flammt im Gas hell auf: reiner Sauerstoff.", lambda l, d: l.ablaeufe.append(Gasprobe(d["zylinder"], False)), dauer=4)],
        ((0, 17, 0), 92, 0.15, 0.20), "#FF8A5C", "In echt ist 30-prozentiges Peroxid stark ätzend.", "zylinder"),
    Versuch("garten", "Chemischer Garten", "Aus Salzkristallen wachsen in Wasserglas bunte Röhren nach oben.", a_garten, [
        S("Kupfersulfat", "Kristalle in das Wasserglas streuen. Nach ein paar Sekunden sprießen hellblaue Röhren.", _rein("becher", "cuso4k", 2), dauer=4),
        S("Eisen(III)-chlorid", "Rostbraune Triebe.", _rein("becher", "fecl3", 1.6), dauer=3), S("Cobaltchlorid", "Blauviolett.", _rein("becher", "cocl2", 1.6), dauer=3),
        S("Nickelsulfat", "Grün.", _rein("becher", "niso4", 1.6), dauer=3), S("Calciumchlorid", "Weiß.", _rein("becher", "cacl2k", 1.6), dauer=3),
        S("Wachsen lassen", "Um jeden Kristall bildet sich eine Haut aus Metallsilicat. Wasser dringt ein, die Haut platzt oben auf, und die nächste Schicht entsteht.", None, dauer=22, tempo=2)],
        ((0, 7, 0), 40, 0.12, 0.10), "#35D0BA", zeigen="becher"),
    Versuch("goldregen", "Goldregen", "Blei(II)-iodid löst sich in der Hitze und fällt beim Abkühlen als goldene Plättchen aus.", a_goldregen, [
        S("Kaliumiodid zugeben", "Zur Bleinitrat-Lösung kommt Kaliumiodid: sofort fällt gelbes Blei(II)-iodid aus.", _rein("glas", "kil", 2, 0.08), dauer=4),
        S("Im Wasserbad erhitzen", "Bei über 80 °C löst sich der Niederschlag vollständig, die Lösung wird klar.", None, lambda l, d: d["glas"].inhalt["PbI2"] < 2e-6, tempo=10),
        S("Ins Eiswasser stellen", "Beim Abkühlen kristallisiert Blei(II)-iodid in glitzernden Plättchen aus.", lambda l, d: l.ablaeufe.append(Umstecken(d["glas"], d["eis"], art="bad")), dauer=22, tempo=2)],
        ((2, 9, 0), 46, 0.05, 0.14), "#FFD23F", "Bleisalze sind giftig.", "glas"),
    Versuch("flammen", "Flammenfärbung", "Salze färben die Brennerflamme, jedes Metall hat seine eigene Farbe.", a_flamme, [
        S("Brenner an", "Rauschende blaue Flamme mit viel Luft.", _wert("brenner", gas=0.85, luft=0.95), dauer=2.5, licht=0.45),
        S("Lithium", "Karminrot.", _rein("stab", "licl", 1), dauer=4), S("Natrium", "Kräftig gelb, schon kleinste Spuren reichen.", _rein("stab", "nacl", 1), dauer=4),
        S("Kalium", "Blassviolett.", _rein("stab", "kcl", 1), dauer=4), S("Strontium", "Tiefrot, die Farbe roter Feuerwerkssterne.", _rein("stab", "srcl2", 1), dauer=4),
        S("Barium", "Fahlgrün.", _rein("stab", "bacl2", 1), dauer=4), S("Kupfer", "Blaugrün.", _rein("stab", "cuso4", 1), dauer=4),
        S("Brenner aus", "Fertig.", _wert("brenner", gas=0.0), dauer=1, licht=1.0)], ((1, 12, 0), 46, 0.0, 0.08), "#FF5C5C", zeigen="stab"),
    Versuch("wasserstoff", "Wasserstoff herstellen und nachweisen", "Zink und Salzsäure entwickeln Wasserstoff, der Kolbenprober misst sein Volumen.", a_wasserstoff, [
        S("Zink einwerfen", "5 g Zinkgranalien liegen im Kolben.", lambda l, d: l.stuecke_einwerfen(d["kolben"], "Zn_s", 5 / 65.38), dauer=2),
        S("Säure zutropfen", "Hahn am Tropftrichter öffnen. Am Zink steigen Blasen auf, der Stempel wandert nach rechts.", _wert("tropf", hahn=0.75),
          lambda l, d: sum(d["prober"].gas.values()) > 99, tempo=2),
        S("Hahn schließen", "100 ml Gas sind aufgefangen, am Anfang war noch Luft dabei.", _wert("tropf", hahn=0.0), dauer=2),
        S("Knallgasprobe", "Mit der Flamme pfeift und knallt es: Wasserstoff.", lambda l, d: l.ablaeufe.append(Gasprobe(d["prober"], True)), dauer=4)],
        ((1, 15, 0), 82, 0.0, 0.16), "#7FB4FF", zeigen="prober"),
    Versuch("kalkwasser", "Kohlenstoffdioxid und Kalkwasser", "Marmor und Salzsäure liefern CO₂, es trübt Kalkwasser.", a_kalkwasser, [
        S("Säure auf Marmor", "Der Kalk schäumt auf, Kohlenstoffdioxid entweicht.", _rein("kolben", "hcl", 60, 1.0), dauer=4.2),
        S("Stopfen aufsetzen", "Das Gas strömt durch den Schlauch in das Kalkwasser.", lambda l, d: l.ablaeufe.append(Umstecken(d["gasab"], d["kolben"], "Schliff")), dauer=3),
        S("Kalkwasser wird trüb", "Calciumcarbonat fällt aus: der Nachweis für Kohlenstoffdioxid.", None, dauer=12, tempo=3),
        S("Weiter einleiten", "Mit viel CO₂ löst sich ein Teil des Kalks wieder als Hydrogencarbonat. So entsteht hartes Wasser.", None, dauer=14, tempo=8)],
        ((0, 9, 0), 58, 0.0, 0.16), "#D9DEE5", zeigen="becher"),
    Versuch("heber", "Heber: mit dem Schlauch umfüllen", "Einmal angesaugt, läuft die Flüssigkeit von selbst in das tiefere Gefäß.", a_heber, [
        S("Ansaugen", "Der Schlauch muss ganz gefüllt sein. In echt nimmt man dafür einen Peleusball, nie den Mund.", lambda l, d: d["schlauch"].ansaugen(l), dauer=3),
        S("Der Heber läuft", "Die Flüssigkeit steigt erst über den Rand und läuft dann abwärts, solange der Spiegel rechts tiefer liegt.", None, dauer=10, tempo=2),
        S("Gefäß absenken", "Jetzt stehen beide Gläser auf dem Tisch: Der höhere Spiegel bestimmt die Richtung, bis beide gleich hoch sind.", _wert("oben", heben=0.0), dauer=10, tempo=3)],
        ((0, 14, 0), 72, 0.0, 0.14), "#4FA8E0", zeigen="oben"),
    Versuch("ueberdruecken", "Flüssigkeit mit Gasdruck fördern", "Kohlenstoffdioxid drückt gefärbtes Wasser durch das lange Glasrohr ins Becherglas.", a_ueberdruecken, [
        S("Säure auf Marmor", "Im linken Kolben entsteht Kohlenstoffdioxid.", _rein("kolben", "hcl", 70, 2.0), dauer=4.5),
        S("Stopfen aufsetzen", "Jetzt kann das Gas nur noch durch den Schlauch in den mittleren Kolben.", lambda l, d: l.ablaeufe.append(Umstecken(d["gasab"], d["kolben"], "Schliff")), dauer=3),
        S("Der Druck steigt", "Das Gas drückt auf die Flüssigkeit. Sie weicht durch das lange Rohr aus und fließt ins Becherglas.", None, lambda l, d: d["flasche"].inhalt.volumen() < 52, tempo=2),
        S("Gas kommt nach", "Ist das Rohr frei, perlt Kohlenstoffdioxid durch das Becherglas.", None, dauer=6)],
        ((-2, 11, 0), 76, 0.0, 0.14), "#8FD0C4", zeigen="flasche"),
    Versuch("silberbaum", "Silberbaum", "An Kupferdraht wachsen Silbernadeln, die Lösung wird blau.", a_becher("becher100"), [
        S("Silbernitrat einfüllen", "90 ml farblose Silbernitrat-Lösung.", _rein("becher", "agno3", 90, 0.1), dauer=5.5),
        S("Kupfer hineinstellen", "Kupfer ist unedler als Silber und gibt Elektronen ab.", _rein("becher", "kupfer", 4), dauer=3),
        S("Kristalle wachsen", "Silber scheidet sich in feinen Nadeln ab, Kupfer(II)-Ionen färben die Lösung blau.", None, dauer=26, tempo=3)],
        ((0, 4.2, 0), 26, 0.15, 0.10), "#C8CDD6", zeigen="becher"),
    Versuch("nagel", "Verkupferter Nagel", "Eisen verdrängt Kupfer aus der Lösung.", a_becher("becher100"), [
        S("Kupfersulfat einfüllen", "Blaue Lösung vorlegen.", _rein("becher", "cuso4l", 80, 0.1), dauer=5), S("Nägel hineinstellen", "Zwei Eisennägel.", _rein("becher", "nagel", 6), dauer=3),
        S("Kupfer scheidet sich ab", "Rotbraunes Kupfer überzieht die Nägel, das Blau verblasst, weil Eisen(II) in Lösung geht.", None, dauer=22, tempo=5)],
        ((0, 4.2, 0), 26, 0.15, 0.12), "#C97B4A", zeigen="becher"),
    Versuch("elektrolyse", "Elektrolyse von Wasser", "Strom zerlegt Wasser in Wasserstoff und Sauerstoff, ein Indikator zeigt Säure und Lauge.", a_elektrolyse, [
        S("Indikator zugeben", "Bromthymolblau ist in der neutralen Lösung grün.", _rein("becher", "btb", 5), dauer=5),
        S("Strom einschalten", "Am Minuspol perlt doppelt so viel Gas wie am Pluspol. Dort wird die Lösung blau (basisch), am Pluspol gelb (sauer).", _wert("netz", volt=12.0), dauer=14),
        S("Strom aus", "Mischen sich die Bereiche, entsteht wieder Grün: Säure und Lauge neutralisieren sich.", _wert("netz", volt=0.0), dauer=10)],
        ((-1, 8, 0), 52, 0.0, 0.18), "#57B7FF", zeigen="becher"),
    Versuch("verkupfern", "Kupfer abscheiden mit Strom", "An der Kathode wächst eine Kupferschicht, die Lösung verblasst.", a_kupfer, [
        S("Strom einschalten", "Kupfer-Ionen nehmen am Minuspol Elektronen auf und werden zu Metall.", _wert("netz", volt=9.0), dauer=22, tempo=30),
        S("Strom aus", "Die linke Elektrode ist jetzt verkupfert.", _wert("netz", volt=0.0), dauer=2)], ((-1, 8, 0), 52, 0.0, 0.18), "#C97B4A", zeigen="becher"),
    Versuch("luminol", "Leuchtendes Luminol", "Chemolumineszenz: kaltes blaues Licht aus dem Kolben.", a_becher("erlen250"), [
        S("Luminol-Lösung", "100 ml alkalische Luminol-Lösung.", _rein("becher", "luminol", 100), dauer=5.5), S("Wasserstoffperoxid", "Das Oxidationsmittel, noch passiert nichts.", _rein("becher", "h2o2", 5, 0.9), dauer=4),
        S("Licht aus, Katalysator dazu", "Rotes Blutlaugensalz startet die Reaktion: Die Lösung leuchtet blau.", _rein("becher", "kfecn3", 5, 0.02), dauer=16, licht=0.04),
        S("Licht an", "Das Leuchten klingt langsam ab.", None, dauer=3, licht=1.0)], ((0, 7.5, 0), 40, 0.1, 0.15), "#3D7BFF", zeigen="becher"),
    Versuch("bluebottle", "Blue-Bottle-Versuch", "Schütteln färbt blau, Stehen entfärbt wieder.", a_becher("erlen250"), [
        S("Lauge und Traubenzucker", "Verdünnte Natronlauge mit Traubenzucker.", _mehr(_rein("becher", "naoh", 100, 0.1), _rein("becher", "naohs", 2), _rein("becher", "zucker", 6)), dauer=11),
        S("Methylenblau", "Ein paar Tropfen färben alles blau.", _rein("becher", "mb", 1.5), dauer=4), S("Stehen lassen", "Der Traubenzucker entfärbt das Methylenblau.", None, lambda l, d: d["becher"].inhalt["MBox"] < 4e-7, tempo=3),
        S("Schütteln", "Luftsauerstoff löst sich und macht den Farbstoff wieder blau.", lambda l, d: l.ablaeufe.append(Schuetteln(d["becher"])), dauer=4),
        S("Wieder stehen lassen", "Das Spiel lässt sich viele Male wiederholen.", None, lambda l, d: d["becher"].inhalt["MBox"] < 4e-7, tempo=3)], ((0, 7.5, 0), 42, 0.1, 0.15), "#3D7BFF", zeigen="becher"),
    Versuch("rotkohl", "Rotkohl-Regenbogen", "Der Küchenindikator zeigt sechs verschiedene pH-Werte.", a_rainbow, [
        S("Sechs Lösungen", "Von links: Salzsäure, Essig, Wasser, Natron, Ammoniak, Natronlauge.",
          lambda l, d: (_ein(d["r0"], "hcl", 2, 1.0), _ein(d["r1"], "essig", 3), _ein(d["r3"], "natron", 0.3), _ein(d["r4"], "nh3", 2), _ein(d["r5"], "naoh", 3, 3.0)), dauer=2),
        S("Rotkohlsaft zugeben", "Jedes Glas bekommt gleich viel Saft.", lambda l, d: [zugabe(l, d[f"r{i}"], "rotkohl", 1.2) for i in range(6)], dauer=6),
        S("Farben vergleichen", "Rot im Sauren, violett bis blau um pH 7, grün bis gelb im Basischen.", None, dauer=4)], ((0, 8.5, 0), 46, 0.0, 0.14), "#B06CFF", zeigen="r0"),
    Versuch("filtration", "Fällen und Filtrieren", "Kupferhydroxid ausfällen und mit dem Filter abtrennen.", a_filter, [
        S("Natronlauge zugeben", "Es fällt hellblaues, flockiges Kupferhydroxid aus.", _rein("becher", "naoh", 30, 1.0), dauer=6),
        S("In den Filter gießen", "Der Niederschlag bleibt im Filterpapier, das klare Filtrat läuft in den Kolben.", lambda l, d: umfuellen(l, d["becher"], d["trichter"], 55),
          lambda l, d: d["kolben"].inhalt.volumen() > 40, tempo=1),
        S("Rest filtrieren", "Kurz aufschütteln und den Rest hinterher.", lambda l, d: (l.ablaeufe.append(Schuetteln(d["becher"], 1.0)), umfuellen(l, d["becher"], d["trichter"], 40)), dauer=16)],
        ((-3, 11, 0), 58, 0.05, 0.22), "#57B7FF", zeigen="kolben"),
    Versuch("kristallwasser", "Kupfersulfat und Kristallwasser", "Erhitzen macht das blaue Salz weiß, ein Schuss Wasser bringt das Blau zurück.", a_kristallwasser, [
        S("Erhitzen", "Das Kristallwasser entweicht als Dampf, das Salz wird weiß.", _wert("brenner", gas=0.75, luft=0.9), lambda l, d: d["schale"].inhalt["CuSO4H"] < 6e-4, tempo=10),
        S("Abkühlen", "Brenner aus und warten.", _wert("brenner", gas=0.0), lambda l, d: d["schale"].inhalt.t < 45, tempo=20),
        S("Wasser zugeben", "Das weiße Salz wird sofort wieder blau und erwärmt sich deutlich: der Nachweis für Wasser.", _rein("schale", "wasser", 5), dauer=8)],
        ((0, 16.0, 0), 38, 0.1, 0.70), "#3D7BFF", zeigen="schale"),
    Versuch("ioduhr", "Ioduhr", "Erst passiert nichts, dann wird die Lösung schlagartig blauschwarz.", a_becher("becher250"), [
        S("Lösung A", "Kaliumiodid, etwas Thiosulfat, Stärke und Essigsäure.",
          lambda l, d: (_ein(d["becher"], "kil", 50, 0.2), _ein(d["becher"], "thio", 6, 0.1), _ein(d["becher"], "staerke", 3), _ein(d["becher"], "essig", 20)), dauer=2),
        S("Wasserstoffperoxid zugeben", "Es entsteht langsam Iod, das Thiosulfat fängt es sofort wieder ab.", _rein("becher", "h2o2", 40, 0.9), dauer=4),
        S("Warten …", "Ist das Thiosulfat verbraucht, schlägt die Farbe in einem Augenblick um.", None, lambda l, d: d["becher"].inhalt["I2"] > 4e-5, tempo=1)], ((0, 6, 0), 40, 0.1, 0.18), "#5060C8", zeigen="becher"),
    Versuch("scheidetrichter", "Öl und Wasser trennen", "Schütteln, warten, unten ablassen.", a_scheide, [
        S("Wasser einfüllen", "80 ml Wasser mit blauer Tinte.", _mehr(_rein("scheide", "wasser", 80), _rein("scheide", "tinte", 0.6)), dauer=8), S("Öl einfüllen", "70 ml Speiseöl. Es ist leichter und schwimmt oben.", _rein("scheide", "oel", 70), dauer=6),
        S("Kräftig schütteln", "Es entsteht eine trübe Emulsion.", lambda l, d: l.ablaeufe.append(Schuetteln(d["scheide"], 2.4)), dauer=3.5),
        S("Phasen trennen sich", "Die Tröpfchen fließen zusammen, die Grenze wird scharf.", None, lambda l, d: d["scheide"].inhalt.emulsion < 0.05, tempo=3),
        S("Wasser ablassen", "Hahn öffnen und schließen, wenn die Grenze am Hahn ankommt.", _wert("scheide", hahn=0.95), lambda l, d: d["scheide"].inhalt.v_wasser() < 0.6, tempo=2),
        S("Hahn schließen", "Das Öl bleibt im Scheidetrichter.", _wert("scheide", hahn=0.0), dauer=2)], ((0, 20, 0), 74, 0.1, 0.10), "#FFD23F", zeigen="scheide"),
    Versuch("cobalt", "Farbwechsel mit Wärme", "Cobaltchlorid in Salzsäure: kalt rosa, heiß blau.", a_platte("becher250"), [
        S("Cobaltchlorid lösen", "In Wasser ist die Lösung rosa.", _mehr(lambda l, d: _ein(d["becher"], "wasser", 60), _rein("becher", "cocl2", 2.5), _wert("platte", drehzahl=300)), dauer=8, tempo=3),
        S("Salzsäure zugeben", "Chlorid-Ionen schieben das Gleichgewicht Richtung Blau.", _rein("becher", "hcl", 60, 3.0), dauer=6),
        S("Erwärmen", "Mit der Temperatur kippt die Farbe von Rosa über Violett nach Blau.", _wert("platte", soll=260.0), lambda l, d: d["becher"].inhalt.t > 82, tempo=8),
        S("Abkühlen", "Von der Heizplatte nehmen und Eis hinein: Die Farbe kehrt zurück.", _mehr(_wert("platte", soll=0.0), lambda l, d: l.ablaeufe.append(Umstecken(d["becher"], None, ort=(15.0, 6.0))), _rein("becher", "eis", 60)), dauer=16, tempo=3)], ((0, 11, 0), 52, 0.05, 0.2), "#FF5CA8", zeigen="becher"),
    Versuch("vulkan", "Natron-Vulkan", "Natron, Spülmittel und Essig schäumen über.", a_becher("erlen100"), [
        S("Natron und Spülmittel", "Ein gehäufter Löffel Natron und etwas Spülmittel in den Kolben.", _mehr(_rein("becher", "natron", 12), _rein("becher", "spueli", 5), _rein("becher", "rot", 1)), dauer=7),
        S("Essig dazu", "Säure und Natron setzen Kohlenstoffdioxid frei, der Schaum quillt aus dem Hals.", _rein("becher", "essig", 60, 2.0), dauer=12),
        S("Gasprobe", "Ein brennender Span erlischt im Kohlenstoffdioxid.", lambda l, d: l.ablaeufe.append(Gasprobe(d["becher"], True)), dauer=4)], ((0, 6, 0), 56, 0.1, 0.28), "#FF5C5C", zeigen="becher"),
    Versuch("kristalle", "Kristalle aus heißer Lösung", "Kaliumnitrat löst sich heiß sehr gut und kristallisiert beim Abkühlen in Nadeln.", a_platte("becher250"), [
        S("Kaliumnitrat in Wasser", "60 g Kaliumnitrat in 80 ml Wasser: kalt löst sich nur ein Teil, die Lösung kühlt stark ab.",
          _mehr(lambda l, d: _ein(d["becher"], "wasser", 80), _rein("becher", "kno3", 60), _wert("platte", drehzahl=500)), dauer=7),
        S("Erhitzen und rühren", "Heiß löst sich alles.", _wert("platte", soll=240.0), lambda l, d: d["becher"].inhalt["KNO3"] < 1e-3 and d["becher"].inhalt.t > 50, tempo=10),
        S("Abkühlen", "Heizung und Rührer aus. Unter etwa 45 °C wachsen lange Nadeln.", _wert("platte", soll=0.0, drehzahl=0.0), lambda l, d: d["becher"].inhalt.t < 30, tempo=100)],
        ((0, 11, 0), 48, 0.05, 0.22), "#D9DEE5", zeigen="becher"),
    Versuch("waermekissen", "Heißes Eis (Taschenwärmer)", "Eine übersättigte Natriumacetat-Lösung erstarrt am Impfkristall und wird heiß.", a_platte("becher100"), [
        S("Natriumacetat schmelzen", "80 g Natriumacetat-Trihydrat mit wenig Wasser erhitzen, bis alles klar ist.",
          _mehr(lambda l, d: (_ein(d["becher"], "naac", 80), _ein(d["becher"], "wasser", 12)), _wert("platte", soll=200.0, drehzahl=300)),
          lambda l, d: d["becher"].inhalt["NaAc"] < 1e-5 and d["becher"].inhalt.t > 60, tempo=10),
        S("Abkühlen lassen", "Die Lösung bleibt flüssig, obwohl längst zu viel Salz gelöst ist.", _wert("platte", soll=0.0, drehzahl=0.0), lambda l, d: d["becher"].inhalt.t < 30, tempo=100),
        S("Impfkristall", "Ein Körnchen genügt: Die Kristallisation läuft durch das ganze Glas, das Thermometer steigt.", _rein("becher", "naac", 0.3), dauer=14)], ((0, 10, 0), 42, 0.05, 0.22), "#FFB84D", zeigen="becher"),
    Versuch("spiegel", "Silberspiegel", "Traubenzucker reduziert Silber-Ionen, das Reagenzglas wird zum Spiegel.", a_spiegel, [
        S("Tollens-Reagenz", "10 ml ammoniakalische Silberlösung.", _rein("glas", "tollens", 10), dauer=4), S("Traubenzucker", "Etwas Traubenzucker zugeben.", _rein("glas", "zucker", 0.6), dauer=3),
        S("Ins Wasserbad", "Bei etwa 60 °C legt sich metallisches Silber an die Glaswand.", lambda l, d: l.ablaeufe.append(Umstecken(d["glas"], d["bad"], art="bad")), lambda l, d: d["glas"].inhalt.spiegel > 0.97, tempo=5),
        S("Herausnehmen", "Ein glänzender Silberspiegel.", lambda l, d: l.ablaeufe.append(Umstecken(d["glas"], d["staender"], "Platz 3")), dauer=5)], ((2, 11, 0), 50, 0.0, 0.14), "#C8CDD6", "Tollens-Reagenz nie aufbewahren.", "glas"),
    Versuch("magnesium", "Magnesium verbrennen", "Gleißend weißes Licht und weißes Magnesiumoxid.", a_magnesium, [
        S("Tiegel erhitzen", "Bis zur Entzündung muss der Tiegel glühen.", _wert("brenner", gas=1.0, luft=1.0), lambda l, d: d["tiegel"].inhalt.brennt > 0, tempo=10, licht=0.55),
        S("Magnesium brennt", "Nicht in die Flamme sehen, so hell ist sie in echt.", None, lambda l, d: d["tiegel"].inhalt["Mg_s"] < 1e-5, tempo=1),
        S("Brenner aus", "Übrig bleibt weißes Magnesiumoxid.", _wert("brenner", gas=0.0), dauer=4, licht=1.0)], ((0, 14, 0), 48, 0.1, 0.30), "#FFFFFF", zeigen="tiegel"),
]
NACH_KEY = {v.key: v for v in VERSUCHE}


class Spieler:
    """Führt durch die Schritte eines Versuchs."""

    def __init__(self, versuch, labor):
        self.v, self.labor = versuch, labor
        self.g = versuch.aufbau(labor)
        labor.lagen()
        self.nr = -1
        self.t = 0.0
        self.auto = False
        self.laeuft = False
        self.tempo = None                 # Wunsch an die Oberfläche
        self.licht = None

    @property
    def fertig(self):
        return self.nr >= len(self.v.schritte) - 1 and not self.laeuft

    def weiter(self):
        """Nächsten Schritt ausführen."""
        if self.nr >= len(self.v.schritte) - 1:
            return False
        self.nr += 1
        s = self.v.schritte[self.nr]
        self.t, self.laeuft = 0.0, True
        self.tempo, self.licht = s.tempo, s.licht
        if s.tun is not None:
            s.tun(self.labor, self.g)
        return True

    def takt(self, dt):
        """Einmal je Bild. Startet im Automatikbetrieb den nächsten Schritt."""
        if self.laeuft:
            self.t += dt
            s = self.v.schritte[self.nr]
            try:
                ende = s.bis(self.labor, self.g) if s.bis is not None else self.t >= s.dauer
            except (KeyError, AttributeError):
                ende = True
            if (ende and self.t > 0.5 and not self.labor.ablaeufe) or self.t > 150:
                self.laeuft = False
                self.tempo = 1.0
        elif self.auto and not self.weiter():
            self.auto = False


def starte(key, labor=None):
    labor = labor or Labor()
    return Spieler(NACH_KEY[key], labor)
