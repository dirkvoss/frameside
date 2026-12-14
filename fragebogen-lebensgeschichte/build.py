# -*- coding: utf-8 -*-
"""Rebuild 'Fragebogen zur Lebensgeschichte' as a fillable A4 PDF.
Coordinates are given in pixels of an 826x1169 preview of the scan
(origin top-left, y = text baseline) and converted to PDF points."""
import sys
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.pdfbase.pdfmetrics import stringWidth

W, H = A4
S = W / 826.0
FS = 12            # body font size
ANS = 10           # answer font size
X0, XQ, XR = 88, 152, 728   # number column, question column, right margin
JA, NEIN = 605, 680         # checkbox columns
FONTS = {"R": "Times-Roman", "B": "Times-Bold", "I": "Times-Italic"}

out = sys.argv[1] if len(sys.argv) > 1 else "fragebogen.pdf"
RECORD = out.endswith(".json")   # Layout aufzeichnen (Grundlage für die Word-Version)
if RECORD:
    from recorder import Recorder
    c = Recorder(out)
else:
    c = canvas.Canvas(out, pagesize=A4)
c.setTitle("Fragebogen zur Lebensgeschichte")
c.setAuthor("")
c.setSubject("Fragebogen zur Lebensgeschichte")
form = c.acroForm
page_no = 0
fcount = 0


def X(px): return px * S
def Y(py): return H - py * S


def fname(prefix="F"):
    global fcount
    fcount += 1
    return "S%02d_%s%02d" % (page_no, prefix, fcount)


def text(x, y, t, f="R", size=FS):
    """t: str or list of (str, fontkey). returns end x in px."""
    segs = [(t, f)] if isinstance(t, str) else t
    xx = X(x)
    for s, fk in segs:
        c.setFont(FONTS[fk], size)
        c.drawString(xx, Y(y), s)
        xx += stringWidth(s, FONTS[fk], size)
    return xx / S


def justified(x, y, width, t, size=FS):
    if RECORD:
        c.just(X(x), Y(y), t, FONTS["R"], size)
        return
    words = t.split(" ")
    tw = sum(stringWidth(w, FONTS["R"], size) for w in words)
    gap = (X(width) - tw) / (len(words) - 1)
    xx = X(x)
    c.setFont(FONTS["R"], size)
    for w in words:
        c.drawString(xx, Y(y), w)
        xx += stringWidth(w, FONTS["R"], size) + gap


def dots(x1, x2, y, tip="", field=True, size=FS):
    """dotted leader from x1 to x2 (px) on baseline y, with a text field on top"""
    dw = stringWidth(".", FONTS["R"], size)
    n = int((X(x2) - X(x1)) / dw)
    c.setFont(FONTS["R"], size)
    c.drawRightString(X(x2), Y(y), "." * n)
    if field:
        form.textfield(name=fname("T"), tooltip=tip, x=X(x1), y=Y(y) - 2.5,
                       width=X(x2) - X(x1), height=13, fontName=FONTS["R"],
                       fontSize=ANS, borderWidth=0, fillColor=colors.transparent,
                       textColor=colors.black)


def field(x1, y1, x2, y2, tip=""):
    """free-text (multi-line) answer area, px coords top-left / bottom-right"""
    form.textfield(name=fname("A"), tooltip=tip, x=X(x1), y=Y(y2),
                   width=X(x2) - X(x1), height=(y2 - y1) * S,
                   fontName=FONTS["R"], fontSize=ANS, borderWidth=0,
                   fillColor=colors.transparent, textColor=colors.black,
                   fieldFlags="multiline")


def box(x, y, label=None, tip=""):
    """checkbox whose left edge is at x, sitting on baseline y; label follows"""
    sz = 8.2
    form.checkbox(name=fname("C"), tooltip=(tip + " " + (label or "")).strip(),
                  x=X(x), y=Y(y) - 0.6, size=sz, buttonStyle="cross",
                  borderWidth=0.7, borderColor=colors.black,
                  fillColor=colors.white, textColor=colors.black,
                  forceBorder=True)
    if label:
        text(x + 17, y, label)


def janein(y, tip="", ja=JA, nein=NEIN):
    box(ja, y, "ja", tip)
    box(nein, y, "nein", tip)


def scale(x1, x2, y, tip=""):
    """line with end dots; invisible radio buttons along it to set a cross"""
    c.setLineWidth(0.9)
    c.line(X(x1), Y(y), X(x2), Y(y))
    for xx in (x1, x2):
        c.circle(X(xx), Y(y), 1.5, stroke=0, fill=1)
    grp = fname("Skala")
    n = 21
    for i in range(n):
        cx = x1 + (x2 - x1) * i / (n - 1)
        form.radio(name=grp, tooltip=tip, value="%02d" % i, selected=False,
                   x=X(cx) - 4.5, y=Y(y) - 4.5, size=9, buttonStyle="cross",
                   shape="square", borderWidth=0, borderColor=colors.transparent,
                   fillColor=colors.transparent, textColor=colors.black)


def q(label, y, lines, area_to=None, x=XQ, step=17, tip=None):
    """numbered question: label in number column, lines in question column,
    optional answer area below down to area_to"""
    if label:
        text(X0, y, label)
    for i, ln in enumerate(lines):
        text(x, y + i * step, ln)
    if area_to:
        top = y + (len(lines) - 1) * step + 6
        t = tip or " ".join(l if isinstance(l, str) else "".join(s for s, _ in l)
                            for l in lines)
        field(x, top, XR, area_to, ((label or "") + " " + t).strip())


def heading(num, title, y, x=150):
    text(X0, y, num, "B")
    text(x, y, title, "B")


def new_page():
    global page_no, fcount
    if page_no:
        c.setFont(FONTS["R"], FS)
        c.drawRightString(X(XR + 10), Y(1088), "Seite %d" % page_no)
        c.showPage()
    page_no += 1
    fcount = 0


# ---------------------------------------------------------------- Seite 1
new_page()
c.setLineWidth(1.3)
c.line(X(82), Y(118), X(742), Y(118))
c.setLineWidth(1.0)
c.line(X(82), Y(165), X(742), Y(165))


def underline_field(label, x_label, x1, x2, name, y=147):
    text(x_label, y, label, size=9)
    c.setLineWidth(0.6)
    c.line(X(x1), Y(y + 1), X(x2), Y(y + 1))
    form.textfield(name=name, tooltip=label, x=X(x1 + 1), y=Y(y + 1) + 0.5,
                   width=X(x2) - X(x1 + 1), height=12, fontName=FONTS["R"], fontSize=ANS,
                   borderWidth=0, fillColor=colors.transparent, textColor=colors.black)


underline_field("Name, Vorname", X0, 180, 430, "S01_NameVorname")
underline_field("Datum", 470, 508, 736, "S01_Datum")
c.setFont(FONTS["B"], FS)
c.drawCentredString(X(408), Y(216), "Fragebogen zur Lebensgeschichte")

p1 = ["Dieser Fragebogen soll Ihnen Gelegenheit geben, über das Anfangsgespräch hinaus einen",
      "umfassenden Eindruck von Ihren Problemen und Ihrem lebensgeschichtlichen Hintergrund zu",
      "vermitteln. Indem Sie die folgenden Fragen möglichst vollständig und genau beantworten,",
      "ermöglichen Sie eine gründliche Beschäftigung mit Ihrem Anliegen und erleichtern sogleich"]
for i, ln in enumerate(p1):
    justified(X0, 267 + 17 * i, XR - X0, ln)
text(X0, 267 + 17 * 4, "zu Beginn die therapeutische Zusammenarbeit.")

D = -146   # Abschnitt "Es wird Sie interessieren ..." entfernt: Block rückt nach oben
heading("1.", "Allgemeine Angaben zur eigenen Person", 546 + D, x=136)
text(X0, 582 + D, "aktuelle Wohnsituation (Mehrfachantworten möglich):")
for i, lab in enumerate(["alleinlebend", "mit Eltern/Elternteil", "mit Kind/Kindern",
                         "mit Partner/Partnerin", "mit Freunden/Bekannten",
                         "mit sonstigen Personen"]):
    box(287, 620 + D + 17.6 * i, lab, "Wohnsituation:")
e = text(X0, 782 + D, "Wie zufrieden sind Sie mit Ihrer derzeitigen Wohnsituation? ")
dots(e, XR, 782 + D, "Zufriedenheit Wohnsituation")
q(None, 858 + D, ["Ausbildung und berufliche Tätigkeiten in chronologischer Reihenfolge:"],
  960, x=X0)
text(X0, 993, "Sind Sie mit Ihrer gegenwärtigen beruflichen Situation/")
text(X0, 1010, "Ihrem Studium zufrieden?")
janein(1006, "Zufrieden mit beruflicher Situation/Studium?")

# ---------------------------------------------------------------- Seite 2
new_page()
q(None, 134, ["Wenn nein: Weshalb sind Sie unzufrieden?"], 198, x=X0)
q(None, 221, ["Was waren Ihre früheren Berufsziele?"], 286, x=X0)
q(None, 309, ["Was sind heute Ihre Ziele?"], 395, x=X0)
text(X0, 422, "Wie sieht Ihre finanzielle Situation aus?")
for xx, lab in ((456, "gut"), (538, "mittel"), (638, "schlecht")):
    box(xx, 422, lab, "Finanzielle Situation:")
text(X0, 461, "Kommen Sie mit dem Ihnen zur Verfügung stehenden Geld aus?")
janein(461, "Kommen Sie mit dem Geld aus?", ja=588, nein=660)
text(X0, 524, "Religionszugehörigkeit:")
e = text(303, 524, "(a)  während der Kindheit: ")
dots(e, 712, 524, "Religionszugehörigkeit während der Kindheit")
e = text(303, 552, "(b)  heute: ")
dots(e, 712, 552, "Religionszugehörigkeit heute")
text(X0, 590, "Waren bzw. sind Sie religiös aktiv?")
text(303, 620, "(a)  während der Kindheit:")
janein(620, "Religiös aktiv während der Kindheit?", ja=588, nein=660)
text(303, 645, "(b)  heute")
janein(645, "Religiös aktiv heute?", ja=588, nein=660)
text(303, 688, "Wenn ja: In welcher Form?")
e = text(303, 724, "während der Kindheit: ")
dots(e, 712, 724, "Form religiöser Aktivität während der Kindheit")
e = text(303, 762, "heutzutage: ")
dots(e, 712, 762, "Form religiöser Aktivität heutzutage")

# ---------------------------------------------------------------- Seite 3
new_page()
heading("2.", "Angaben zur Problematik", 99)
q("(a)", 134, ["Beschreiben Sie bitte mit eigenen Worten Ihre wichtigsten Probleme und Anliegen:"], 368)
q("(b)", 388, ["Schildern Sie bitte kurz die Geschichte und die Entwicklung Ihrer Probleme (vom",
               "Zeitpunkt des Einsetzens bis heute) (inklusive zeitlicher Angaben):"], 615)
q("(c)", 635, ["Wie häufig treten diese Probleme auf?"], 730)
q("(d)", 748, ["Was sind die jeweiligen Folgen für Sie und/oder andere Personen?"], 826)
q("(e)", 844, ["Gibt es Zeiten/Situationen, in denen Ihre Probleme nicht oder nur selten auftreten?"], 1062)

# ---------------------------------------------------------------- Seite 4
new_page()
q("(f)", 99, ["Bitte schätzen Sie durch ein Kreuz auf der folgenden Skala ein, für wie schwer Sie",
              "Ihre Probleme halten:"])
scale(170, 612, 152, "Schwere der Probleme: leicht störend bis total unerträglich")
for yy, l, r in ((170, "leicht", "total"), (181, "störend", "unerträglich")):
    text(166, yy, l, size=8)
    text(585, yy, r, size=8)
q("(g)", 240, ["Was haben Sie bisher unternommen, um Ihre Probleme zu bewältigen?"], 334)
q("(h)", 354, ["Wen haben Sie bis jetzt um Rat gefragt wegen Ihrer momentanen Probleme/ Be-",
               "schwerden?"], 468)
q("(i)", 491, ["Vorbehandlungen?", "Wenn ja: Wann? Wie lange? Wo?"], 618)
janein(491, "Vorbehandlungen?")
q("(j)", 638, ["Nehmen Sie irgendwelche Medikamente?", "Wenn ja:"])
janein(638, "Medikamente?")
text(XQ, 672, "Welche?")
text(350, 672, "Dosierung?")
for i in range(7):
    dots(XQ, XR, 707 + 25 * i, "Medikament %d: Welche? Dosierung?" % (i + 1))
q("(k)", 920, ["Von wem wurden Sie überwiesen/empfohlen?"], 1062)

# ---------------------------------------------------------------- Seite 5
new_page()
heading("3.", "Familie", 102)
for lab, who, y0 in (("(a)", "Vater", 138), ("(b)", "Mutter", 271)):
    text(X0, y0, lab)
    text(XQ, y0, who + ":")
    e = text(240, y0, "Geburtsjahr: ")
    dots(e, 402, y0, who + ": Geburtsjahr")
    e = text(415, y0, "Beruf: ")
    dots(e, XR, y0, who + ": Beruf")
    e = text(240, y0 + 24.5, "Gesundheit: ")
    dots(e, XR, y0 + 24.5, who + ": Gesundheit")
    e = text(240, y0 + 49, "Falls verstorben, Ursache: ")
    dots(e, XR, y0 + 49, who + ": Falls verstorben, Ursache")
    e = text(358, y0 + 73.5, "Wann: ")
    dots(e, 470, y0 + 73.5, who + ": Wann verstorben")
    e = text(476, y0 + 73.5, "Wie alt waren Sie? ")
    dots(e, XR, y0 + 73.5, who + ": Wie alt waren Sie?")
q("(c)", 381, ["Falls Ihre Eltern getrennt leben/geschieden/wiederverheiratet sind, wie alt waren",
               "Sie jeweils?"], 492)
q("(d)", 511, ["Sind Sie bei Ihren Eltern aufgewachsen?",
               "Falls nein: Von wem wurden Sie in welchem Zeitraum erzogen?"], 626, step=18)
janein(511, "Bei den Eltern aufgewachsen?")
text(X0, 644, "(e)")
text(XQ, 644, "Haben Sie Geschwister?")
janein(644, "Geschwister?")
text(XQ, 664, "Falls ja:")
e = text(242, 664, "Anzahl der Brüder: ")
dots(e, 482, 664, "Anzahl der Brüder")
e = text(493, 664, "Alter: ")
dots(e, XR, 664, "Alter der Brüder")
e = text(242, 688, "Anzahl der Schwestern: ")
dots(e, 482, 688, "Anzahl der Schwestern")
e = text(493, 688, "Alter: ")
dots(e, XR, 688, "Alter der Schwestern")
q("(f)", 741, ["Wie würden Sie die Beziehung zwischen Ihnen und Ihren Geschwistern",
               "beschreiben?"])
q(None, 797, ["früher:"], 872, tip="Beziehung zu Geschwistern früher")
q(None, 885, ["heute:"], 926, tip="Beziehung zu Geschwistern heute")
q("(g)", 946, ["Beschreiben Sie die Persönlichkeit Ihres Vaters bzw. der entsprechenden Erziehungs-",
               "person:"], 1062)

# ---------------------------------------------------------------- Seite 6
new_page()
text(XQ, 113, "Wie würden Sie seine Einstellungen Ihnen gegenüber beschreiben?")
q(None, 149, ["früher:"], 224, tip="Einstellungen des Vaters früher")
q(None, 236, ["heute:"], 296, tip="Einstellungen des Vaters heute")
q("(h)", 318, ["Beschreiben Sie die Persönlichkeit Ihrer Mutter bzw. der entsprechenden Erziehungs-",
               "person:"], 398)
text(XQ, 413, "Wie würden Sie ihre Einstellungen Ihnen gegenüber beschreiben?")
q(None, 448, ["früher:"], 524, tip="Einstellungen der Mutter früher")
q(None, 537, ["heute:"], 606, tip="Einstellungen der Mutter heute")
q("(i)", 628, ["Vermitteln Sie einen Eindruck von der Atmosphäre in Ihrem Elternhaus bzw. dem",
               "Haus, in dem Sie aufgewachsen sind. Wie kamen Ihre Eltern bzw. Erziehungspersonen",
               "miteinander und mit den Kindern aus?"], 762)
q("(j)", 781, ["Gab es regelmäßige gemeinsame Mahlzeiten in der Familie?"])
janein(781, "Regelmäßige gemeinsame Mahlzeiten?")
q("(k)", 815, ["Gab es gemeinsame Aktivitäten bzw. Unternehmungen der", "Familie?",
               "Wenn ja, welche?"], 928)
janein(836, "Gemeinsame Aktivitäten der Familie?")
q("(l)", 946, ["Konnten Sie Ihren Eltern bzw. Erziehungspersonen vertrauen?"], 1062)

# ---------------------------------------------------------------- Seite 7
new_page()
q("(m)", 117, ["Fühlten Sie sich grundsätzlich von Ihren Eltern bzw. Erziehungspersonen geliebt und",
               "akzeptiert?"], 196)
q("(n)", 212, ["Wussten Ihre Eltern in Ihrer Kindheit und Jugend in der Regel,",
               "wo Sie sich aufhielten?", "womit Sie sich beschäftigten?"], step=21)
janein(233, "Wussten Ihre Eltern, wo Sie sich aufhielten?")
janein(254, "Wussten Ihre Eltern, womit Sie sich beschäftigten?")
q("(o)", 314, ["Auf welche Weise sind Sie von Ihren Eltern bestraft worden?"], 404)
q("(p)", 423, ["Auf welche Weise sind Sie von Ihren Eltern belohnt worden?"], 512)
q("(q)", 532, ["Welches Verhältnis haben Sie heute zu Ihrer Familie?"], 634)
q("(r)", 652, ["Gibt es Familienangehörige, die an einer psychischen Störung (auch Suchtprobleme)",
               "oder schweren Krankheit leiden?"])
janein(669, "Familienangehörige mit psychischer Störung oder schwerer Krankheit?")
text(XQ, 693, "Falls ja:")
e = text(222, 693, "Welche Familienmitglieder? ")
dots(e, XR, 693, "Welche Familienmitglieder?")
e = text(222, 718, "Welche Störungen/Krankheiten? ")
dots(e, XR, 718, "Welche Störungen/Krankheiten?")
text(X0, 769, "(s)")
text(XQ, 769, "Beziehungen der Familie zur Außenwelt:")
box(466, 769, "eher offen", "Beziehungen der Familie zur Außenwelt:")
box(595, 769, "eher abgeschottet", "Beziehungen der Familie zur Außenwelt:")
q("(t)", 800, ["Bei der folgenden Frage sind Mehrfachantworten möglich:",
               "Wie waren die Kontakte der Familie speziell"], step=18)
for i, lab in enumerate(["zur Verwandtschaft?", "zu Freunden/Bekannten?", "zur Nachbarschaft?"]):
    yy = 849 + 22 * i
    text(XQ, yy, lab)
    for xx, opt in ((372, "häufig"), (476, "selten"), (576, "gut"), (656, "schlecht")):
        box(xx, yy, opt, "Kontakte der Familie " + lab)
q("(u)", 946, ["Besonderheiten in der Familie, die für die Therapie von Interesse sein könnten:"], 1062)

# ---------------------------------------------------------------- Seite 8
new_page()
heading("4.", "Entwicklungsgeschichte bis heute", 104)
heading("4.1", "Körperliche und psychosoziale Entwicklung", 130)
q("(a)", 160, ["Gesundheitszustand (Krankheiten, Operationen, Unfälle) während der Kindheit und",
               "Jugend:"], 250)
text(X0, 268, "(b)")
e = text(XQ, 268, "Ihre Körpergröße: ")
dots(e, 420, 268, "Körpergröße")
e = text(432, 268, "Ihr Körpergewicht: ")
dots(e, XR, 268, "Körpergewicht")
q("(c)", 302, ["Kreuzen Sie bitte an, was von den folgenden Dingen auf Ihre Kindheit zutrifft:"])
grid = [["Alpträume", "Bettnässen", "Schlafwandeln"],
        ["Daumen lutschen", "Nägel kauen", "Stottern"],
        ["Ängste", "Depressionen", "Schulschwierigkeiten"],
        ["glückliche Kindheit", "unglückliche Kindheit"]]
for r, row in enumerate(grid):
    for col, lab in enumerate(row):
        box((XQ, 351, 555)[col], 338 + 17.6 * r, lab, "Kindheit:")
q("(d)", 438, ["Sonstige Auffälligkeiten während der Kindheit:"], 503)
q("(e)", 519, ["Spiele, Interessen, Hobbys und sportliche Neigungen während der Kindheit und",
               "Jugend:"], 586)
text(X0, 603, "(f)")
for yy, lab in ((603, "Alter bei Schulbeginn:"), (624, "Alter bei Verlassen der Schule:")):
    text(XQ, yy, lab)
    dots(372, 420, yy, lab)
    text(426, yy, "Jahre")
q("(h)", 660, ["Stärken und Schwächen in der Schule:"], 688)
q("(i)", 704, ["Beschreiben Sie kurz Ihre religiöse Erziehung:"], 733)
q("(j)", 749, ["Wie war der Kontakt zu Ihren Mitschülern/Mitschülerinnen?"], 777)
q("(k)", 793, ["Womit konnte oder kann man Sie hänseln? Hatten oder haben Sie einen Spitznamen?"], 822)
q("(l)", 838, ["Fällt es Ihnen schwer, Freundschaften zu schließen?"], 878)
janein(838, "Schwer, Freundschaften zu schließen?")
q("(m)", 893, ["Halten Ihre Freundschaften lange an?"], 928)
janein(893, "Halten Ihre Freundschaften lange an?")
q("(n)", 944, ["Welche Menschen bedeuten Ihnen am meisten in Ihrem Leben?"], 1062)

# ---------------------------------------------------------------- Seite 9
new_page()
heading("4.2", "Sexuelle Entwicklung", 106)
q("(a)", 143, ["Welche Einstellung haben/hatten Ihre Eltern zur Sexualität?"], 238)
q("(b)", 256, ["Wurde bei Ihnen zu Hause über Sexualität gesprochen?", "Wenn ja: In welcher Form?"], 340)
janein(256, "Wurde zu Hause über Sexualität gesprochen?")
q("(c)", 358, ["Wann und durch wen haben Sie zum ersten Mal von sexuellen Dingen erfahren?",
               "Wie wurden Sie aufgeklärt?"], 488)
q("(d)", 506, ["Wann haben Sie zum ersten Mal sexuelle Interessen verspürt?"], 582)
q("(e)", 600, ["Wie würden Sie Ihre ersten sexuellen Erfahrungen beschreiben? (Alter bei erstem",
               "sexuellen Kontakt?)"], 690)
q("(f)", 708, ["Hatten Sie früher oder haben Sie heute Ängste oder Schuldgefühle auf Grund sexueller",
               "Impulse?"], 797)
q("(g)", 815, ["Haben Sie Vergewaltigung, Inzest, sexuellen Missbrauch oder andere unangenehme",
               "sexuelle Erlebnisse gehabt?"], 948)
q("(h)", 966, ["Wie fühlen Sie sich als Mann/Frau?"], 1062)

# ---------------------------------------------------------------- Seite 10
new_page()
q("(i)", 104, ["Sind Sie mit Ihrem momentanen Sexualleben zufrieden?", "Falls nein: Warum nicht?"], 280)
janein(104, "Zufrieden mit dem Sexualleben?")
text(X0, 300, "Zur Menstruation", "B")
text(X0, 337, "(j)")
e = text(XQ, 337, "Alter bei erster Menstruation: ")
dots(e, e + 60, 337, "Alter bei erster Menstruation")
text(e + 66, 337, "Jahre")
q("(k)", 373, ["Wie haben Sie Ihre erste Menstruation erlebt bzw. wie haben Sie darauf reagiert?"], 398)
q("(l)", 413, ["Haben Sie einen regelmäßigen Zyklus?"])
janein(413, "Regelmäßiger Zyklus?")
text(X0, 451, "(m)")
e = text(XQ, 451, "Dauer des Zyklus? ")
dots(e, XR, 451, "Dauer des Zyklus")
q("(n)", 487, ["Empfindungen, Stimmungen und Auffälligkeiten im Zusammenhang mit der",
               "Menstruation:"], 1062)

# ---------------------------------------------------------------- Seite 11
new_page()
heading("5.", "Ehe/Partnerschaft", 106)
heading("5.1", "Falls Sie in einer Ehe oder Partnerschaft leben:", 133)
text(X0, 168, "(a)")
e = text(XQ, 168, "Alter des Partners/der Partnerin: ")
dots(e, e + 70, 168, "Alter des Partners/der Partnerin")
text(e + 76, 168, "Jahre")
text(X0, 212, "(b)")
e = text(XQ, 212, "Seine/ihre Beschäftigung: ")
dots(e, XR, 212, "Seine/ihre Beschäftigung")
text(X0, 247, "(c)")
e = text(XQ, 247, "Wie lange sind Sie als Paar zusammen? ")
dots(e, XR, 247, "Wie lange als Paar zusammen?")
q("(d)", 283, ["Falls verheiratet: Wie lange kannten Sie Ihren Ehepartner vor der Eheschließung?"])
dots(XQ, XR, 318, "Wie lange kannten Sie Ihren Ehepartner vor der Eheschließung?")
text(X0, 354, "5.2", "B")
q(None, 354, [[("Falls Sie nicht in einer Partnerschaft leben", "B"),
               (": Wie erleben Sie diese Situation?", "R")]], 458, x=150)
text(X0, 478, "5.3", "B")
q(None, 478, [[("Anmerkungen zur aktuellen familiären Situation:", "B")]], 680, x=150)
heading("5.4", "Die folgenden Fragen können Sie für Ihre aktuelle Partnerschaft oder – falls", 697)
text(150, 714, "passender – für eine frühere bedeutsame Beziehung ausfüllen:", "B")
q("(a)", 748, ["Welche Wunschvorstellungen verbinden Sie mit einer Partnerschaft?"], 864)
q("(b)", 882, ["Bitte beschreiben Sie kurz die Persönlichkeit Ihres Partners/Ihrer Partnerin mit Ihren",
               "eigenen Worten:"], 1062)

# ---------------------------------------------------------------- Seite 12
new_page()
q("(c)", 106, ["In welchen Bereichen besteht Übereinstimmung zwischen Ihnen und Ihrem Partner/",
               "Ihrer Partnerin?"], 226)
q("(d)", 243, ["In welchen Bereichen bestehen Gegensätze?"], 358)
q("(e)", 375, ["Welche konkreten Verhaltensweisen sollte Ihr Partner/Ihre Partnerin Ihrer Meinung",
               "nach abbauen oder entwickeln, um zur Verbesserung der Beziehung beizutragen?"], 503)
q("(f)", 520, ["Welche eigenen Verhaltensweisen würden Sie gerne verändern, um die Beziehung zu",
               "verbessern?"], 637)
q("(g)", 654, ["Wie sollten Sie sich nach Meinung Ihres Partners/Ihrer Partnerin seltener bzw.",
               "häufiger verhalten?"], 783)
q("(h)", 800, ["Wie kommt jede(r) von Ihnen mit den Verwandten/Freunden des anderen aus?"], 913)
q("(i)", 930, ["Möchten Sie noch etwas über eventuelle frühere Ehen/Partnerschaften sagen?"], 1062)

# ---------------------------------------------------------------- Seite 13
new_page()
heading("5.5", "Kinder", 106)
text(XQ, 146, "Haben Sie Kinder?")
janein(146, "Haben Sie Kinder?")
text(XQ, 164, "Wenn ja:")
text(XQ, 196, "Vornamen? (Geschlecht?)")
text(380, 196, "Alter?")
text(545, 196, "Noch im Haushalt lebend?")
for i in range(8):
    dots(XQ, XR, 218 + 26 * i, "Kind %d: Vorname (Geschlecht), Alter, noch im Haushalt lebend?" % (i + 1))
text(XQ, 475, "Hatten Sie schon einmal eine oder mehrere Fehlgeburten?")
janein(475, "Fehlgeburten?")
text(XQ, 493, "Wenn ja, wann?")
dots(285, XR, 493, "Fehlgeburten: wann?")
text(XQ, 609, "Haben Sie schon einmal eine Schwangerschaft abgebrochen?")
janein(609, "Schwangerschaft abgebrochen?")
text(XQ, 634, "Wenn ja, wann?")
dots(285, XR, 634, "Schwangerschaftsabbruch: wann?")

# ---------------------------------------------------------------- Seite 14
new_page()
heading("6.", "Selbstbeschreibung", 106)
q("(a)", 143, ["Unterstreichen/markieren Sie bitte, wie Sie sich selbst sehen:"])
words = [
    "glücklich • unausgeglichen • misstrauisch • sympathisch • dumm • naiv •",
    "verschlossen • attraktiv • pessimistisch • einsam • tatkräftig • verletzbar •",
    "träge • ängstlich • nachdenklich • reizbar • optimistisch • selbstsicher •",
    "intelligent • ausgeglichen • energielos • gesprächig • kritisch",
    "unglücklich • energisch • unattraktiv • teilnahmslos • aggressiv",
    "• gesellig • genau • eifersüchtig • nachlässig • oberflächlich • ruhelos •",
    "anhänglich • wachsam • beständig • unkonzentriert • schutzbedürftig •",
    "uninteressant • unbefangen • ausdauernd • hilflos • eifrig • offen • lebendig",
    "• verträumt • tüchtig • freigebig • verkrampft • fröhlich •",
    "selbstunsicher • neugierig",
]
WORD_BOXES = []   # anklickbare Eigenschaftswörter (werden nach dem Speichern nachbearbeitet)
c.setFont(FONTS["R"], FS)
for i, ln in enumerate(words):
    toks = ln.split()
    yb = Y(181 + 20 * i)
    widths = [stringWidth(t, FONTS["R"], FS) for t in toks]
    gap = 2 * stringWidth(" ", FONTS["R"], FS) + stringWidth(" ", FONTS["R"], FS)
    if sum(widths) + gap * (len(toks) - 1) > X(XR) - X(XQ):
        gap = (X(XR) - X(XQ) - sum(widths)) / (len(toks) - 1)
    xx = X(XQ)
    for t, w in zip(toks, widths):
        c.drawString(xx, yb, t)
        if t != "\u2022":
            nm = "S14_Eigenschaft_" + t
            form.checkbox(name=nm, tooltip="Eigenschaft: " + t, x=xx, y=yb, size=8,
                          buttonStyle="check", borderWidth=0,
                          borderColor=colors.transparent, fillColor=colors.transparent,
                          textColor=colors.black)
            WORD_BOXES.append((nm, xx - 1, yb - 3.2, xx + w + 1, yb + 9.5))
        xx += w + gap
q(None, 403, ["Ergänzungen:"], 528, tip="Selbstbeschreibung: Ergänzungen")
q("(b)", 546, ["Markieren Sie auf der unten stehenden Linie durch ein Kreuz, wo Sie sich zwischen",
               "den folgenden Alternativen einordnen:"])
scale(203, 612, 598, "Selbstbild: ich mag mich nicht bis ich mag mich")
text(140, 624, "ich mag mich")
text(165, 642, "nicht")
text(557, 624, "ich mag mich")
q("(c)", 712, ["Sonstige Angaben zu Ihrem Gesundheitszustand und Ihrer körperlichen Verfassung:"], 808)
q("(d)", 827, ["Würden Sie sagen, dass Sie von irgendetwas abhängig sind (z.B. Alkohol, Arbeit,",
               "Essen, Tabletten, Drogen, Beziehungen, Sexualität, Nikotin, Spiel, Fernsehen,",
               "Internet)?"], 1062)

# ---------------------------------------------------------------- Seite 15
new_page()
q("(e)", 108, ["Gibt es noch Weiteres, das Sie beunruhigt, das Sie aber bisher noch nicht erwähnt",
               "haben?"], 205)
q("(f)", 226, ["Benennen Sie Ihre fünf größten Ängste:"])
for i in range(5):
    yy = 268 + 22 * i
    text(XQ, yy, "%d." % (i + 1))
    form.textfield(name=fname("T"), tooltip="Größte Angst %d" % (i + 1), x=X(172),
                   y=Y(yy) - 3, width=X(XR) - X(172), height=14, fontName=FONTS["R"],
                   fontSize=ANS, borderWidth=0, fillColor=colors.transparent,
                   textColor=colors.black)


def bullets(items, y0, step=39, last_to=None):
    for i, it in enumerate(items):
        lines = it if isinstance(it, list) else [it]
        yy = y0 + step * i
        c.setFont(FONTS["R"], FS)
        c.drawString(X(XQ + 2), Y(yy), "•")
        for k, ln in enumerate(lines):
            text(178, yy + 17 * k, ln)
        top = yy + 17 * (len(lines) - 1) + 5
        bot = last_to if (i == len(items) - 1 and last_to) else yy + step - 13
        field(178, top, XR, bot, " ".join(lines))


q("(g)", 414, ["Bitte ergänzen Sie die folgenden Sätze:"])
bullets(["Ich bin ein Mensch, der ...",
         "Seit meiner Kindheit ...",
         "Eine der Sachen, auf die ich stolz bin, ist ...",
         "Es fällt mir schwer zuzugeben, ...",
         "Eine Art, wie man mir wehtun kann, ist ...",
         "Mutter war immer ...",
         "Was ich von meiner Mutter gebraucht hätte, aber nicht bekommen habe, ist ...",
         "Vater war immer ...",
         "Was ich von meinem Vater gebraucht hätte, aber nicht bekommen habe, ist ...",
         "Wenn ich nicht Angst hätte, “ich selbst” zu sein, ...",
         "Eines der Dinge, über die ich mich ärgere, ...",
         ["Was ich von meinem Partner/meiner Partnerin brauche, aber nie erhalten habe,", "ist ..."]],
        455, last_to=1062)

# ---------------------------------------------------------------- Seite 16
new_page()
bullets(["Der Nachteil beim Erwachsenwerden ist ...",
         "Ein Weg, wie ich mir selber helfen könnte, es aber nicht tue, ist ...",
         "Einer der Vorzüge dabei, mein Problem zu haben, ist ..."], 104)
q("(h)", 228, ["Zählen Sie Situationen auf, in denen Sie sich entspannt und wohl fühlen:"], 290)
q("(i)", 306, ["Wie verbringen Sie den größten Teil Ihrer Freizeit? Was sind Ihre Hobbys/Interessen?"], 380)
q("(j)", 396, ["Wie sieht es in den Situationen aus, in denen Sie mal die Kontrolle über sich selbst",
               "verlieren (z.B. Weinkrampf, Wutanfälle)?"], 462)
q("(k)", 477, ["Welche Körperempfindungen sind besonders angenehm für Sie?"], 520)
q("(l)", 535, ["Welche Körperempfindungen sind besonders unangenehm für Sie?"], 576)
q("(m)", 591, ["Beschreiben Sie eine für Sie sehr angenehme Fantasievorstellung:"], 634)
q("(n)", 649, ["Beschreiben Sie eine für Sie sehr unangenehme Fantasievorstellung:"], 692)
q("(o)", 707, ["Was halten Sie für Ihren irrationalsten Gedanken oder Ihre unvernünftigste Idee?"], 755)
q("(p)", 770, ["Beschreiben Sie eine zwischenmenschliche Situation,",
               "in der Sie sich sehr wohl fühlen:"], 868)
q(None, 885, ["in der Sie traurig sind oder die Ihnen sehr unangenehm ist:"], 1062,
  tip="Zwischenmenschliche Situation, in der Sie traurig sind oder die Ihnen sehr unangenehm ist")

# ---------------------------------------------------------------- Seite 17
new_page()
q("(q)", 104, ["Stellen Sie sich vor, eine andere Person sollte Sie beschreiben. Was glauben Sie,",
               "würden folgende Menschen über Sie sagen?"])
for y0, y1, lab in ((159, 270, "Ihr Vater:"), (285, 408, "Ihre Mutter:"),
                    (423, 538, "Ihr Partner/Ihre Partnerin:"),
                    (553, 668, "Ihr bester Freund/Ihre beste Freundin:"),
                    (683, 786, "Jemand, der Sie nicht leiden kann:")):
    q(None, y0, [lab], y1, tip="Was würde sagen: " + lab)
q("(r)", 804, ["Bitte schreiben Sie jetzt noch alles auf, was dem Therapeuten/der Therapeutin zum",
               "Verständnis Ihrer Probleme weiterhelfen könnte, aber durch die bisherigen Fragen",
               "noch nicht abgedeckt ist:"], 1062)

# ---------------------------------------------------------------- Seite 18
new_page()
heading("7.", "Zur Therapie bzw. zur Beratung", 102)
q("(a)", 137, ["Wie ist es für Sie, mit einer Therapie bzw. mit psychologischen Gesprächen anzu-",
               "fangen?"], 246)
q("(b)", 263, ["Haben Sie bereits Therapieerfahrungen?",
               "Wenn ja, was war für Sie daran besonders wichtig?"], 372, step=18)
janein(263, "Therapieerfahrungen?")
q("(c)", 390, ["Was erhoffen Sie sich von einer Therapie bzw. von psychologischen Gesprächen?"], 493)
q("(d)", 510, [[("Was würden Sie gerne an Ihrem momentanem ", "R"), ("Verhalten", "I"),
                (" ändern?", "R")]], 600)
q("(e)", 617, [[("Welche ", "R"), ("Gefühle", "I"), (" würden Sie gerne verändern?", "R")]], 722)
q("(f)", 740, ["Welche persönlichen Eigenschaften sollte Ihrer Meinung nach ein guter Therapeut/",
               "eine gute Therapeutin haben?"], 828)
q("(g)", 845, ["Wie würden Sie eine wünschenswerte Beziehung zu einem Therapeuten/einer Thera-",
               "peutin beschreiben?"], 945)
q("(h)", 962, ["Was kann Ihrer Meinung nach Therapie bzw. psychologische Gespräche für Sie",
               "leisten, und wie lange sollte(n) sie dauern?"], 1062)

c.setFont(FONTS["R"], FS)
c.drawRightString(X(XR + 10), Y(1088), "Seite %d" % page_no)
c.showPage()
c.save()
if RECORD:
    sys.exit(0)

# --- Eigenschaftswörter auf Seite 14: Klick unterstreicht/markiert das Wort
from pypdf import PdfReader, PdfWriter
from pypdf.generic import (NameObject, DictionaryObject, StreamObject,
                           ArrayObject, FloatObject, NumberObject)
wr = PdfWriter(clone_from=PdfReader(out))
boxes = {n: b for n, *b in WORD_BOXES}


def ap_stream(content, w, h):
    st = StreamObject()
    st.set_data(content.encode())
    st.update({NameObject("/Type"): NameObject("/XObject"),
               NameObject("/Subtype"): NameObject("/Form"),
               NameObject("/BBox"): ArrayObject([FloatObject(0), FloatObject(0),
                                                 FloatObject(w), FloatObject(h)])})
    return wr._add_object(st)


for page in wr.pages:
    for a in page.get("/Annots", []):
        a = a.get_object()
        nm = a.get("/T")
        if nm not in boxes:
            continue
        x0, y0, x1, y1 = boxes[nm]
        w, h = x1 - x0, y1 - y0
        a[NameObject("/Rect")] = ArrayObject([FloatObject(v) for v in (x0, y0, x1, y1)])
        on = ap_stream("q 0 0 0.75 RG 1.1 w 1 1.6 m %.2f 1.6 l S Q" % (w - 1), w, h)
        off = ap_stream("", w, h)
        a[NameObject("/AP")] = DictionaryObject({
            NameObject("/N"): DictionaryObject({NameObject("/Yes"): on, NameObject("/Off"): off}),
            NameObject("/D"): DictionaryObject({NameObject("/Yes"): on, NameObject("/Off"): off})})
        a[NameObject("/AS")] = NameObject("/Off")
        a[NameObject("/V")] = NameObject("/Off")
        if "/MK" in a:
            del a["/MK"]
        a[NameObject("/F")] = NumberObject(4)
wr.write(out)
print("written", out)
