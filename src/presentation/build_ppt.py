"""Build the CS2404 project deck on a reconstruction of the RV University SOCSE template.

Background art, logo and footer geometry were taken from the official template PDF
(PPT_template.pdf). All diagrams are native, editable PowerPoint shapes.
"""
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from lxml import etree
import json, copy

T = "tpl/"; F = "../report/figs/"
PR = json.load(open("../paper/results.json"))
NAVY, GOLD, INK, GREY = RGBColor(0x23, 0x30, 0x39), RGBColor(0xD7, 0xAC, 0x54), RGBColor(0x1A, 0x1A, 0x1A), RGBColor(0x66, 0x66, 0x66)
SOFT = {"blue": RGBColor(0xDB, 0xE6, 0xF1), "red": RGBColor(0xF6, 0xD5, 0xD3), "green": RGBColor(0xE3, 0xEF, 0xD9), "sand": RGBColor(0xF4, 0xF1, 0xEA), "yellow": RGBColor(0xFF, 0xF6, 0xC7)}
TNR, CAL = "Times New Roman", "Calibri"

prs = Presentation(); prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]
PLACEHOLDERS = []

# ------------------------------------------------------------------ helpers
def text(slide, x, y, w, h, s, size=18, bold=False, color=INK, font=TNR, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, italic=False):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tf = tb.text_frame; tf.word_wrap = True
    tf.vertical_anchor = anchor; tf.margin_left = tf.margin_right = Inches(0.05)
    lines = s if isinstance(s, list) else [s]
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); p.alignment = align
        r = p.add_run(); r.text = ln; f = r.font; f.size = Pt(size); f.bold = bold; f.italic = italic; f.name = font; f.color.rgb = color
    return tb

def bullets(slide, x, y, w, h, items, size=18, gap=8):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tf = tb.text_frame; tf.word_wrap = True
    for i, it in enumerate(items):
        assert len(it.split()) <= 12, it
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); p.space_after = Pt(gap)
        pPr = p._p.get_or_add_pPr(); pPr.set("marL", str(Emu(Inches(0.3)))); pPr.set("indent", str(-Emu(Inches(0.3))))
        bu = etree.SubElement(pPr, qn("a:buChar")); bu.set("char", "•")
        r = p.add_run(); r.text = it; f = r.font; f.size = Pt(size); f.name = TNR; f.color.rgb = INK
    assert len(items) <= 5
    return tb

def box(slide, x, y, w, h, s, fill="sand", size=13, bold=False, shape=MSO_SHAPE.ROUNDED_RECTANGLE, line=GREY, dash=False, color=INK):
    sh = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid(); sh.fill.fore_color.rgb = SOFT[fill] if isinstance(fill, str) else fill
    sh.line.color.rgb = line; sh.line.width = Pt(1.25 if not dash else 1.5)
    if dash: sh.line.dash_style = 4
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE: sh.adjustments[0] = 0.12
    tf = sh.text_frame; tf.word_wrap = True; tf.margin_left = tf.margin_right = Inches(0.06); tf.margin_top = tf.margin_bottom = Inches(0.03)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    for i, ln in enumerate(s.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); p.alignment = PP_ALIGN.CENTER
        r = p.add_run(); r.text = ln; f = r.font; f.size = Pt(size); f.bold = bold if i == 0 else False; f.name = TNR; f.color.rgb = color
    return sh

def arrow(slide, a, b, side_a="r", side_b="l", label=None, color=GREY):
    def pt(sh, side):
        x, y, w, h = sh.left, sh.top, sh.width, sh.height
        return {"r": (x + w, y + h // 2), "l": (x, y + h // 2), "t": (x + w // 2, y), "b": (x + w // 2, y + h)}[side]
    (x1, y1), (x2, y2) = pt(a, side_a), pt(b, side_b)
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, x1, y1, x2, y2); c.line.color.rgb = color; c.line.width = Pt(1.5)
    ln = c.line._get_or_add_ln(); te = etree.SubElement(ln, qn("a:tailEnd")); te.set("type", "triangle"); te.set("w", "med"); te.set("len", "med")
    if label:
        text(slide, Emu((x1 + x2) // 2).inches - 0.8, Emu((y1 + y2) // 2).inches - 0.32, 1.6, 0.3, label, size=10, color=GREY, align=PP_ALIGN.CENTER, italic=True)
    return c

def placeholder(slide, x, y, w, h, s):
    PLACEHOLDERS.append((len(prs.slides), s)); return box(slide, x, y, w, h, s, fill="yellow", size=13, bold=True, shape=MSO_SHAPE.RECTANGLE, line=RGBColor(0x8A, 0x7A, 0x2E), dash=True, color=RGBColor(0x5A, 0x4D, 0x10))

def reserved(slide, x, y, w, h, s):
    PLACEHOLDERS.append((len(prs.slides), s.replace("\n", " "))); return box(slide, x, y, w, h, s, fill=RGBColor(0xF3, 0xF4, 0xF6), size=13, bold=False, shape=MSO_SHAPE.RECTANGLE, line=GREY, dash=True, color=GREY)

def table(slide, x, y, w, rows, widths, size=12, head_size=None, row_h=0.36):
    nr, nc = len(rows), len(rows[0])
    gt = slide.shapes.add_table(nr, nc, Inches(x), Inches(y), Inches(w), Inches(row_h * nr)).table
    tot = sum(widths)
    for j, wd in enumerate(widths): gt.columns[j].width = Inches(w * wd / tot)
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            c = gt.cell(i, j); c.text = ""; tf = c.text_frame; tf.word_wrap = True
            c.margin_left = c.margin_right = Inches(0.05); c.margin_top = c.margin_bottom = Inches(0.02)
            p = tf.paragraphs[0]; r = p.add_run(); r.text = str(val)
            f = r.font; f.size = Pt(head_size or size) if i == 0 else Pt(size); f.name = TNR; f.bold = i == 0
            f.color.rgb = RGBColor(0xFF, 0xFF, 0xFF) if i == 0 else INK
            c.fill.solid(); c.fill.fore_color.rgb = NAVY if i == 0 else (RGBColor(0xFB, 0xF8, 0xF1) if i % 2 else RGBColor(0xFF, 0xFF, 0xFF))
            if str(val).startswith("[INSERT"): f.bold = True; f.color.rgb = RGBColor(0x5A, 0x4D, 0x10); c.fill.fore_color.rgb = SOFT["yellow"]; PLACEHOLDERS.append((len(prs.slides), val))
    return gt

def slide_number_field(paragraph):
    r = etree.SubElement(paragraph._p, qn("a:fld")); r.set("id", "{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}"); r.set("type", "slidenum")
    rpr = etree.SubElement(r, qn("a:rPr")); rpr.set("lang", "en-US"); rpr.set("sz", "1600")
    sf = etree.SubElement(rpr, qn("a:solidFill")); c = etree.SubElement(sf, qn("a:srgbClr")); c.set("val", "FFFFFF")
    lat = etree.SubElement(rpr, qn("a:latin")); lat.set("typeface", CAL)
    t = etree.SubElement(r, qn("a:t")); t.text = "‹#›"

def frame(title, notes):
    """Content slide in the template style: soft background, logo, centred title, navy footer bar."""
    s = prs.slides.add_slide(BLANK)
    s.shapes.add_picture(T + "bg_content.jpg", 0, 0, prs.slide_width, prs.slide_height)
    s.shapes.add_picture(T + "logo.png", Inches(11.55), Inches(0.12), Inches(1.75))
    bar = s.shapes.add_shape(MSO_SHAPE.ROUND_2_SAME_RECTANGLE, 0, Inches(6.82), prs.slide_width, Inches(0.63)); bar.adjustments[0] = 0.5
    bar.fill.solid(); bar.fill.fore_color.rgb = NAVY; bar.line.fill.background()
    g = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, Inches(7.445), prs.slide_width, Inches(0.055)); g.fill.solid(); g.fill.fore_color.rgb = GOLD; g.line.fill.background()
    text(s, 4.67, 6.93, 4.0, 0.42, "SOCSE, RV University", size=16, color=RGBColor(0xFF, 0xFF, 0xFF), font=CAL, align=PP_ALIGN.CENTER)
    nb = s.shapes.add_textbox(Inches(12.2), Inches(6.93), Inches(0.8), Inches(0.42)); p = nb.text_frame.paragraphs[0]; p.alignment = PP_ALIGN.CENTER; slide_number_field(p)
    text(s, 1.2, 0.32, 10.2, 0.7, title.upper(), size=28, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    s.notes_slide.notes_text_frame.text = notes
    return s

def picture(s, f, x, y, w=None, h=None, tag=None):
    pic = s.shapes.add_picture(F + f, Inches(x), Inches(y), Inches(w) if w else None, Inches(h) if h else None)
    if tag: text(s, x, Emu(pic.top + pic.height).inches + 0.02, Emu(pic.width).inches, 0.3, tag, size=11, color=GREY, italic=True, align=PP_ALIGN.CENTER)
    return pic

# ------------------------------------------------------------------ 1. title
s = prs.slides.add_slide(BLANK)
s.shapes.add_picture(T + "bg_title.jpg", 0, 0, prs.slide_width, prs.slide_height)
s.shapes.add_picture(T + "logo.png", Inches(11.45), Inches(0.12), Inches(1.85))
for y0, y1 in [(6.985, 7.12), (7.19, 7.235), (7.48, 7.5)]:
    r = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, Inches(y0), prs.slide_width, Inches(y1 - y0)); r.fill.solid(); r.fill.fore_color.rgb = NAVY; r.line.fill.background()
text(s, 0.55, 1.85, 10.6, 1.3, ["PROJECT TOPIC:", "IoT-Based Battery Environmental Test Chamber with", "Climate Replay and In-Chamber Health Monitoring"], size=26, bold=True)
tb = s.shapes.add_textbox(Inches(0.55), Inches(3.55), Inches(6), Inches(0.5)); p = tb.text_frame.paragraphs[0]
for t_, b in [("PROJECT GROUP ID: ", True), ("2", True)]:
    r = p.add_run(); r.text = t_; r.font.size = Pt(18); r.font.bold = b; r.font.name = TNR
text(s, 0.5, 4.15, 6.5, 0.4, "Presentation By:", size=18, bold=True)
team = [("Francis Reuben R", "1RUA25CSE0168"), ("Avaneesh Rajesh Shetty", "1RUA25CSE0096"), ("Mohammed Affan Khan", "1RUA25CSE0265"), ("Vivek Gowda BN", "1RUA25CSE0530")]
for i, (n, u) in enumerate(team):
    text(s, 0.5, 4.5 + i * 0.36, 3.6, 0.36, n, size=18); text(s, 4.0, 4.5 + i * 0.36, 3.2, 0.36, "USN: " + u, size=18, color=RGBColor(0x8A, 0x20, 0x10) if "INSERT" in u else INK)
text(s, 8.85, 4.5, 2, 0.4, "Guide:", size=18, bold=True)
text(s, 9.9, 4.85, 3.2, 1.5, ["Dr. Sheela S", "Assistant Professor", "School of CSE (SoCSE)", "R V University, Bengaluru"], size=18, align=PP_ALIGN.CENTER)
text(s, 0.55, 6.35, 8, 0.4, "CS2404 Internet of Things, 2025-2026", size=14, italic=True)
s.notes_slide.notes_text_frame.text = ("Good morning. We are presenting our CS2404 IoT project, an IoT-based battery environmental test chamber. "
    "It is a small insulated box, run by an ESP32, that holds one battery cell at a chosen temperature and watches it while it is stressed. "
    "The four of us built it under the guidance of Dr. Sheela S.")

# ------------------------------------------------------------------ 2. agenda
s = frame("Agenda", "This is the order of our talk, which follows the school template. We start with why battery temperature matters and the problem we found. "
    "Then we cover our objectives, method, the new ideas in the project, the papers we built on and our parts list. We finish with the conclusion and references.")
items = ["INTRODUCTION", "PROBLEM DEFINITION", "OBJECTIVES OF PROJECT", "METHODOLOGY", "INNOVATIONS OF THE PROJECT", "LITERATURE REVIEW", "SOFTWARE & HARDWARE REQUIREMENTS", "CONCLUSION", "REFERENCES"]
tb = s.shapes.add_textbox(Inches(0.75), Inches(1.35), Inches(8), Inches(5.3)); tf = tb.text_frame
for i, it in enumerate(items):
    p = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); p.space_after = Pt(10)
    pPr = p._p.get_or_add_pPr(); pPr.set("marL", str(Emu(Inches(0.3)))); pPr.set("indent", str(-Emu(Inches(0.3)))); etree.SubElement(pPr, qn("a:buChar")).set("char", "•")
    r = p.add_run(); r.text = it; r.font.size = Pt(18); r.font.name = TNR

# ------------------------------------------------------------------ 3. introduction
s = frame("Introduction", "Battery capacity, internal resistance, ageing and safety all change with temperature. "
    "Phones, e-scooters and EV packs in India sit through summer days above 45 degrees Celsius in the north and humid days on the coast. "
    "Labs test cells inside climate chambers wired to cyclers, but that equipment is far beyond a student budget. "
    "The graph shows two real days from NASA POWER data, Delhi in the May 2024 heatwave and a Bengaluru summer day.")
bullets(s, 0.6, 1.35, 5.6, 4.8, ["Battery capacity, resistance and ageing all depend on temperature",
    "Heat speeds ageing; cold charging plates lithium on the anode",
    "Above about 70 °C, runaway reactions in Li-ion cells begin",
    "Indian summers push phones and EV packs past 45 °C",
    "Lab climate chambers and cyclers are beyond student budgets"], size=18)
picture(s, "p_weather.png", 6.5, 1.35, w=6.3, tag="Real hourly data: Delhi 28 May 2024, Bengaluru 29 April 2024 (NASA POWER)")

# ------------------------------------------------------------------ 4. problem definition
s = frame("Problem Definition", "There is a gap between expensive lab equipment and the cheap testers students build. "
    "Commercial climate chambers are accurate, but a benchtop one is listed at about 1.5 to 3 lakh rupees, and the battery cycler is bought separately on top of that. "
    "The ESP32 testers in recent papers measure cells only at room temperature, so their readings mix with the day's weather. "
    "Our goal is to fill the middle row of this table: a cheap instrument that controls temperature itself.")
bullets(s, 0.6, 1.35, 12, 1.9, ["Benchtop chamber: about Rs 1.5 to 3 lakh, cycler extra",
    "Low-cost ESP32 testers measure only at room temperature",
    "Room-temperature readings mix the cell with the weather"], size=18)
table(s, 1.0, 3.35, 11.3, [["Option", "Controls temperature", "Measures the cell", "Live IoT dashboard", "Cost"],
    ["Commercial chamber + cycler", "Yes", "Yes", "Vendor software", "Rs 1.5 to 3 lakh + cycler"],
    ["ESP32 tester (literature)", "No", "Yes", "Yes", "Low"],
    ["This project", "Yes", "Yes", "Yes", "About Rs 500 in new parts"]], [3.2, 2.2, 2.0, 2.2, 2.6], size=15, row_h=0.5)

# ------------------------------------------------------------------ 5. objectives
s = frame("Objectives of Project", "These are the targets we will test the prototype against. "
    "The range is 20 to 45 degrees Celsius rather than 15 to 55, because our model shows the ice store cannot pull the box much below 20 at room temperature, and we cap the chamber at 45 with a Li-ion cell inside for safety. "
    "Air readings come every 2 seconds because the DHT22 cannot be read faster, while cell voltage can be logged every second. "
    "Cost counts only the new parts, since the ESP32 and sensors were reused from our earlier project.")
table(s, 0.8, 1.35, 11.7, [["Objective", "Target", "How we check it"],
    ["Air temperature range at 25 to 28 °C room", "About 20 °C to 45 °C", "Logged step tests"],
    ["Holding at a setpoint", "Within ±0.5 °C", "RMS error over 30 minutes"],
    ["Logging rate", "Cell voltage 1 s, air 2 s", "CSV timestamps"],
    ["Alert on a fault", "Within 5 s of the rule firing", "Injected fault, MQTT timestamp"],
    ["Cost of new parts", "Under Rs 650", "Bill of materials"]], [4.4, 3.3, 4.0], size=16, row_h=0.62)
text(s, 0.8, 5.35, 11.7, 0.9, "Hardware cutoff opens at about 60 °C even if the software fails.", size=16, italic=True, color=GREY, align=PP_ALIGN.CENTER)

# ------------------------------------------------------------------ 6. methodology 1: block diagram
s = frame("Methodology (1 of 2)", "This is the block diagram of the whole system. "
    "The ESP32 in the centre reads five sensors and drives the heater, the ice valve fan and the discharge load through MOSFETs. "
    "Heater power passes through a fuse and a 60 degree bimetal thermostat first, so it is cut even if the code hangs. "
    "Everything is published over Wi-Fi with MQTT to a Node-RED dashboard and to a Python model on the laptop.")
esp = box(s, 5.35, 3.05, 2.6, 1.15, "ESP32\nPID, states, safety, MQTT", "blue", size=14, bold=True)
sens = [box(s, 0.5, 1.25 + i * 1.02, 3.0, 0.78, t, "sand", 13) for i, t in enumerate(["DHT22\nair temperature, RH", "DS18B20\ncell surface temperature", "Voltage divider\ncell voltage (ADC1)", "FSR-402\nswelling", "MQ-135\nvapour (change only)"])]
for b_ in sens: arrow(s, b_, esp, "r", "l")
pw = [box(s, 9.1, 1.2, 1.6, 0.6, "12 V supply", "sand", 12), box(s, 10.95, 1.2, 1.9, 0.6, "Fuse + KSD301\n60 °C cutoff", "red", 11)]
arrow(s, pw[0], pw[1])
heat = box(s, 9.6, 2.25, 3.2, 0.72, "IRLZ44N + 10 ohm heater\nPWM, duty cap 60 %", "red", 12)
arrow(s, pw[1], heat, "b", "t")
ice = box(s, 9.6, 3.2, 3.2, 0.72, "Fan valve\nfrozen-bottle cold store", "blue", 12)
load = box(s, 9.6, 4.15, 3.2, 0.72, "IRLZ44N + 10 ohm load\ncell discharge, I = V/R", "green", 12)
ui = box(s, 9.6, 5.1, 3.2, 0.72, "OLED, buzzer, RGB LED", "sand", 12)
for b_ in (heat, ice, load, ui): arrow(s, esp, b_, "r", "l")
cloud = box(s, 4.85, 5.2, 3.6, 0.95, "Wi-Fi to MQTT broker\nNode-RED dashboard + Python twin", "green", 12, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
arrow(s, esp, cloud, "b", "t")

# ------------------------------------------------------------------ 7. methodology 2: states + test plan
s = frame("Methodology (2 of 2)", "The firmware moves between these states every two seconds. "
    "It heats or cools until the error is inside half a degree, then soaks, and any safety rule sends it to a latched trip state that needs a manual reset. "
    "On the right is our test plan: a cutoff test with no cell, step tests of the chamber, discharge at 25 and 40 degrees, and resistance from the voltage step when the load switches on. "
    "Each condition will be repeated at least three times.")
st = {}
st["boot"] = box(s, 0.4, 1.55, 1.45, 0.62, "BOOT\nself-test", "sand", 12, shape=MSO_SHAPE.OVAL)
st["idle"] = box(s, 2.3, 1.55, 1.45, 0.62, "IDLE", "sand", 13, shape=MSO_SHAPE.OVAL)
st["heat"] = box(s, 4.25, 1.0, 1.45, 0.62, "HEAT", "red", 13, shape=MSO_SHAPE.OVAL)
st["cool"] = box(s, 4.25, 2.15, 1.45, 0.62, "COOL", "blue", 13, shape=MSO_SHAPE.OVAL)
st["soak"] = box(s, 2.3, 3.2, 1.6, 0.62, "SOAK (hold)", "green", 13, shape=MSO_SHAPE.OVAL)
st["trip"] = box(s, 4.3, 3.55, 1.45, 0.72, "TRIP\nlatched", RGBColor(0xF2, 0xB8, 0xB5), 13, bold=True, shape=MSO_SHAPE.OVAL)
arrow(s, st["boot"], st["idle"]); arrow(s, st["idle"], st["heat"], "r", "l"); arrow(s, st["idle"], st["cool"], "r", "l")
arrow(s, st["heat"], st["soak"], "b", "t"); arrow(s, st["cool"], st["soak"], "l", "t")
arrow(s, st["soak"], st["trip"], "r", "l"); arrow(s, st["cool"], st["trip"], "b", "t")
text(s, 0.4, 4.45, 5.6, 1.9, ["Error inside ±0.5 K moves to SOAK.", "Limit, stale data, gas or swelling moves to TRIP.", "TRIP clears only by hand after cool-down."], size=14, color=GREY)
table(s, 6.4, 1.15, 6.5, [["Test", "What we measure", "Stage"],
    ["Cutoff, no cell", "Trip temperature and time", "V1"],
    ["Chamber steps", "Rise, overshoot, settling", "V1"],
    ["Discharge 25 vs 40 °C", "V-Ah curve, capacity", "V1"],
    ["Load-step resistance", "R0 = ΔV / I, averaged", "V1"],
    ["Ghost curve", "Model vs measured voltage", "V1"],
    ["Climate replay", "Tracking error", "Final"]], [2.4, 2.8, 1.0], size=14, row_h=0.55)

# ------------------------------------------------------------------ 8. innovations
s = frame("Innovations of the Project", "These five ideas are what make this more than a heater in a box. "
    "Climate replay takes real hourly weather for any city and day and plays it back faster; our simulation shows a four-fold speed-up keeps the error under 1 degree, so a Delhi heatwave day takes about 6 hours. "
    "Squeezing it into 2 hours raised the simulated error to about 3 degrees, so we do not claim that. "
    "The chamber also watches the cell for gas, swelling and heat, measures how fast the cell warms as a fingerprint, and draws a model's predicted voltage over the real one.")
cards = [("Climate replay", "Real hourly weather, any city and day.\nDelhi heatwave day in about 6 h.", "red"),
         ("In-chamber sentinel", "Gas, swelling and surface heat\nwatched while the cell is stressed.", "sand"),
         ("Thermal fingerprint", "How fast the cell warms after\na 5 K step: a cheap health sign.", "blue"),
         ("Ghost curve twin", "RC model voltage drawn over the\nreal voltage; drift raises an alert.", "green"),
         ("Very low cost", "Reused sensors from our earlier\nproject; new parts about Rs 500.", "yellow")]
for i, (h_, b_, c_) in enumerate(cards):
    x = 0.45 + (i % 3) * 4.2; y = 1.3 + (i // 3) * 2.65
    if i >= 3: x += 2.1
    box(s, x, y, 3.95, 2.3, h_ + "\n" + b_, c_, size=15, bold=True)

# ------------------------------------------------------------------ 9. literature review
s = frame("Literature Review", "These six papers shaped our design, and every one is real with a DOI in our references. "
    "Acosta-Rivera and Phantanaikasem built cheap ESP32 testers but tested only at room temperature. "
    "Xu built a temperature-aware cell model, but needed lab equipment; OpenTCC and Garrido-Lopez built cheap chambers, but not for batteries. "
    "Fatmawati's 2026 chamber is the closest to ours, but it holds one tropical band, while we replay any recorded day and add a model.")
table(s, 0.45, 1.2, 12.45, [["Paper", "Method", "Gap we address"],
    ["Acosta-Rivera et al., 2025 [1]", "ESP32 tester, MQTT, Node-RED, 200 cycles", "Room temperature only"],
    ["Phantanaikasem et al., 2024 [2]", "ESP32 capacity tester, about 1.7 % error", "No climate control"],
    ["Xu et al., 2019 [3]", "Temperature-dependent RC model, 5 to 45 °C", "Needs lab chamber and cycler"],
    ["Sánchez et al. (OpenTCC), 2020 [4]", "Open low-cost chamber, 20 to 55 °C", "Not for batteries, slow cooling"],
    ["Garrido-López et al., 2025 [5]", "ESP32 Peltier chamber replays cold-chain data", "Food, not batteries"],
    ["Fatmawati et al., 2026 [6]", "Low-cost battery chamber, tropical band", "No any-day replay, no model"]], [3.6, 5.0, 3.85], size=15, row_h=0.62)

# ------------------------------------------------------------------ 10. software and hardware
s = frame("Software & Hardware Requirements", "Most of the hardware was already bought for our earlier sentinel project, so the new parts cost about 500 rupees. "
    "One warning: a 10 ohm resistor on 12 volts dissipates 14.4 watts, above its 10 watt rating, so the firmware limits the heater to 60 percent duty. "
    "On the software side we use the Arduino IDE or PlatformIO for the ESP32, Mosquitto as the MQTT broker, Node-RED for the phone dashboard and Python for the model and weather replay. "
    "The prices are typical online listings from Indian component shops, so the final bill may move by a few rupees.")
table(s, 0.45, 1.2, 8.1, [["Component", "Role", "Approx. cost (Rs)"],
    ["ESP32, DS18B20, MQ-135, FSR-402, OLED", "Control and sensing", "Owned"],
    ["DHT22", "Air temperature and humidity", "about 250"],
    ["2 x IRLZ44N MOSFET", "Switch heater and load", "about 80"],
    ["2 x 10 ohm 10 W cement resistor", "Heater and discharge load", "about 40"],
    ["KSD301 60 °C thermostat", "Hardware cutoff", "54"],
    ["Thermocol box", "Insulated chamber", "about 50"],
    ["2 A fuse and holder", "Over-current protection", "about 24"],
    ["12 V 2 A adapter, fans, ice bottle", "Power, airflow, cooling", "Salvaged"],
    ["18650 (Samsung 25R)", "Cell under test", "585 new / salvaged"]], [3.6, 3.1, 1.6], size=13, row_h=0.5)
box(s, 8.85, 1.2, 4.05, 4.3, "Software\nArduino IDE / PlatformIO (ESP32)\nEclipse Mosquitto (MQTT)\nNode-RED dashboard + alerts\nPython: NumPy, SciPy, Matplotlib\nOpen-Meteo / NASA POWER data\nGitHub for version control", "blue", size=15, bold=True)

# ------------------------------------------------------------------ 11. circuit
s = frame("Circuit / Wiring Diagram", "This is the wiring, drawn as editable blocks. "
    "The heater line runs from 12 volts through a 2 amp fuse and the KSD301 thermostat to the heater and its low-side MOSFET on GPIO25. "
    "The cell discharges through a second 10 ohm resistor and MOSFET on GPIO27, and a 100k to 100k divider brings its voltage to GPIO35. "
    "We use only ADC1 pins because ADC2 cannot be read while Wi-Fi is on.")
e = box(s, 0.45, 1.25, 1.9, 5.25, "ESP32\nDevKit\n\nGPIO25 PWM\nGPIO26\nGPIO27\nGPIO35 ADC1\nGPIO4 1-Wire\nGPIO16\nGPIO33 / 34 ADC1\nGPIO21 / 22 I2C", "blue", size=12, bold=True)
a1 = box(s, 3.2, 1.2, 1.4, 0.55, "12 V in", "sand", 12); a2 = box(s, 4.95, 1.2, 1.4, 0.55, "2 A fuse", "sand", 12)
a3 = box(s, 6.7, 1.2, 2.0, 0.55, "KSD301 60 °C NC", "red", 12); a4 = box(s, 9.05, 1.2, 2.0, 0.55, "10 ohm heater", "red", 12)
a5 = box(s, 11.35, 1.2, 1.6, 0.55, "IRLZ44N #1", "sand", 12)
for x_, y_ in [(a1, a2), (a2, a3), (a3, a4), (a4, a5)]: arrow(s, x_, y_)
g1 = box(s, 3.2, 2.2, 9.75, 0.5, "GPIO25 to IRLZ44N #1 gate through 100 ohm; 10 k pull-down keeps heater off at boot", "sand", 12)
c1 = box(s, 3.2, 3.15, 1.8, 0.75, "18650 cell\n3.0 to 4.2 V", "green", 12); c2 = box(s, 5.4, 3.15, 2.2, 0.75, "10 ohm 10 W load\n(outside box)", "green", 12)
c3 = box(s, 8.0, 3.15, 1.8, 0.75, "IRLZ44N #2\ngate: GPIO27", "sand", 12); c4 = box(s, 10.2, 3.15, 2.75, 0.75, "100k / 100k divider\nto GPIO35 + 100 nF", "sand", 12)
arrow(s, c1, c2); arrow(s, c2, c3); arrow(s, e, g1, "r", "l"); arrow(s, e, c1, "r", "l")
text(s, 3.2, 3.95, 9.7, 0.35, "Cell + feeds both the load and the divider; current computed as I = V / 10 ohm", size=12, italic=True, color=GREY)
sn = [("DS18B20 on cell\nGPIO4, 4.7 k pull-up", 3.2), ("DHT22 air T/RH\nGPIO16, 10 k pull-up", 5.65), ("FSR-402 divider\nGPIO33", 8.1), ("MQ-135 via 2:1 divider\nGPIO34", 10.55)]
sb = [box(s, x_, 4.55, 2.35, 0.8, t_, "sand", 12) for t_, x_ in sn]
arrow(s, sb[0], e, "l", "r")
lastbar = box(s, 3.2, 5.65, 9.75, 0.6, "Ice valve fan MOSFET on GPIO26 with flyback diode; OLED on I2C; buzzer GPIO13; RGB LED GPIO17 to 19", "sand", 12)

arrow(s, e, lastbar, "r", "l")

# ------------------------------------------------------------------ 12. safety
s = frame("Safety", "A heater beside a lithium cell is dangerous, so we designed safety first. "
    "The firmware trips at 55 degrees on the cell or the air and latches until someone resets it. "
    "The bimetal thermostat cuts the heater at about 60 degrees even if the ESP32 freezes. "
    "We never charge in V1, never run abuse tests, never leave it running alone, and we will get lab permission before the first run.")
bullets(s, 0.6, 1.35, 6.5, 4.8, ["Cell surface at or below 50 °C; software trip at 55 °C",
    "Chamber never above 55 °C with a Li-ion cell inside",
    "KSD301 cuts heater at 60 °C, plus a 2 A fuse",
    "No charging in V1; no abuse tests of any kind",
    "Never unattended; tile tray, sand bucket, extinguisher nearby"], size=17)
box(s, 7.6, 1.3, 5.3, 4.9, "", "red", size=12, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
text(s, 7.75, 1.38, 5.0, 0.4, "Layer 3: people and procedure", size=14, bold=True, align=PP_ALIGN.CENTER)
box(s, 8.0, 1.9, 4.5, 4.0, "", "yellow", size=12)
text(s, 8.15, 1.98, 4.2, 0.4, "Layer 2: KSD301 + fuse (hardware)", size=14, bold=True, align=PP_ALIGN.CENTER)
box(s, 8.4, 2.6, 3.7, 3.0, "Layer 1: firmware\nLimits checked every 2 s\nLatched TRIP state\nWatchdog restart", "green", size=14, bold=True)
text(s, 0.6, 6.25, 12, 0.4, "UN 38.3, IEC 62133 and IEC 60068-2-78 are context only; we claim no compliance.", size=13, italic=True, color=GREY)

# ------------------------------------------------------------------ 13. V1 status and results
s = frame("V1 Prototype Status and Results", "These two graphs come from our models, not from hardware, and are labelled Simulation. "
    "On the left, PID holds the setpoint far better than simple on and off control, with about " + str(round(PR["hold"]["pid"], 2)) + " against " + str(round(PR["hold"]["onoff"], 2)) + " degrees of RMS error at 40 degrees. "
    "On the right, a Delhi heatwave day is replayed at four times speed with about " + str(PR["replay"]["delhi"]["4"][0]) + " degrees of error; the peak above 45 is clipped for safety. "
    "The grey frames on the right and below are kept for our prototype photo, dashboard screenshot and measured graphs from the V1 bench tests.")
picture(s, "p_step.png", 0.45, 1.2, w=4.2, tag="Simulation: PID vs on/off steps")
picture(s, "p_replay_trace.png", 4.85, 1.2, w=4.2, tag="Simulation: Delhi day replayed at 4x")
reserved(s, 9.3, 1.2, 3.6, 1.65, "Prototype photo\n(V1 bench test)")
reserved(s, 9.3, 3.0, 3.6, 1.65, "Dashboard screenshot\n(V1 bench test)")
reserved(s, 0.45, 4.75, 8.6, 1.85, "Measured step response and 25 vs 40 °C discharge\n(V1 bench test)")
reserved(s, 9.3, 4.8, 3.6, 1.8, "Cutoff test: trip °C and time\n(V1 bench test)")

# ------------------------------------------------------------------ 14. future scope
s = frame("Future Scope", "V1 proves the core loop: heat, measure, log and stop safely. "
    "By the December 2026 exam we add humidity control, a current sensor with a constant-current load, and charging that is only allowed between 15 and 45 degrees and always attended. "
    "We will run full climate replay, fit the model to our own measurements, and switch on the anomaly alerts. "
    "Further ahead, a Peltier stage could reach sub-zero tests, which the ice store cannot.")
table(s, 0.8, 1.25, 11.7, [["Area", "V1 (this week)", "Final system (December 2026)"],
    ["Humidity", "Measured only", "Sponge and silica gel with fans, dew-point guard"],
    ["Cell measurement", "Fixed 10 ohm load, I = V/R", "Current sensor, constant-current load"],
    ["Charging", "None", "Temperature-gated charging, always attended"],
    ["Climate replay", "Setpoint from phone", "Full weather replay with profiles"],
    ["Model and alerts", "Assumed parameters", "Fitted model, live anomaly alerts"]], [2.6, 3.6, 5.5], size=16, row_h=0.66)

# ------------------------------------------------------------------ 15. conclusion
s = frame("Conclusion", "To sum up, we turned our earlier sentinel into a closed-loop test instrument for about 500 rupees of new parts. "
    "Our simulations show it can hold roughly 20 to 45 degrees, control within a fraction of a degree and replay real weather at up to four times speed. "
    "They also showed where cheap parts fall short, such as noisy single readings of internal resistance. "
    "Hardware tests over the next weeks will confirm or correct these numbers.")
bullets(s, 0.6, 1.35, 7.2, 4.8, ["Sentinel prototype became a closed-loop battery test chamber",
    "Holds about 20 to 45 °C from a phone",
    "Replays real weather; logs voltage, heat, gas, swelling",
    "Layered safety: firmware, hardware cutoff, procedure",
    "Hardware tests will replace simulated numbers next"], size=18)
for i, (big, small) in enumerate([("Rs 500", "new parts"), ("0.03 K", "simulated PID hold error"), ("4x", "replay speed under 1 K error")]):
    box(s, 8.4, 1.35 + i * 1.65, 4.4, 1.4, big + "\n" + small, ["green", "blue", "yellow"][i], size=16, bold=True)

# ------------------------------------------------------------------ 16. references
s = frame("References", "These are the main sources, in IEEE style; the full list is in our report and paper. "
    "Every one is a real publication with a DOI or an official web page. "
    "Numbers 1 to 6 match the literature review table.")
refs = ['[1] B. P. Acosta-Rivera et al., "Cycling-induced degradation analysis of lithium-ion batteries under static and dynamic charging," World Electr. Veh. J., vol. 16, no. 8, 411, 2025, doi: 10.3390/wevj16080411.',
    '[2] P. Phantanaikasem, A. Pannawan, C. Jamroen, T. Suttikul, "Low-cost battery capacity tester with online monitoring for educational use," iEECON, 2024, doi: 10.1109/iEECON60677.2024.10537917.',
    '[3] Y. Xu et al., "State of charge estimation for lithium-ion batteries based on temperature-dependent second-order RC model," Electronics, vol. 8, no. 9, 1012, 2019, doi: 10.3390/electronics8091012.',
    '[4] C. Sánchez, P. Dessì, M. Duffy, P. N. L. Lens, "OpenTCC: An open source low-cost temperature-control chamber," HardwareX, vol. 7, e00099, 2020, doi: 10.1016/j.ohx.2020.e00099.',
    '[5] J. M. Garrido-López et al., "Reproducing cold-chain conditions in real time using a controlled Peltier-based climate system," Sensors, vol. 25, no. 21, 6689, 2025, doi: 10.3390/s25216689.',
    '[6] U. D. Fatmawati et al., "Low-cost environmental chamber for battery calendar aging under tropical conditions," TELKOMNIKA, vol. 24, no. 3, pp. 1014-1026, 2026, doi: 10.12928/telkomnika.v24i3.27666.',
    '[7] X. Feng et al., "Thermal runaway mechanism of lithium ion battery for electric vehicles: A review," Energy Storage Mater., vol. 10, pp. 246-267, 2018, doi: 10.1016/j.ensm.2017.05.013.',
    '[8] S. Ma et al., "Temperature effect and thermal impact in lithium-ion batteries: A review," Prog. Nat. Sci. Mater. Int., vol. 28, no. 6, pp. 653-666, 2018, doi: 10.1016/j.pnsc.2018.11.002.',
    '[9] NASA Langley Research Center, "POWER hourly point API." [Online]. Available: https://power.larc.nasa.gov/docs/services/api/temporal/hourly/']
tb = s.shapes.add_textbox(Inches(0.5), Inches(1.15), Inches(12.3), Inches(5.6)); tf = tb.text_frame; tf.word_wrap = True
for i, r_ in enumerate(refs):
    p = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); p.space_after = Pt(4)
    r = p.add_run(); r.text = r_; r.font.size = Pt(12.5); r.font.name = TNR

# ------------------------------------------------------------------ 17. thank you
s = frame("Thank You", "Thank you for listening. We are happy to take questions on the design, the safety rules or the simulation results. "
    "If there is time, we can show the live dashboard and the chamber holding a setpoint.")
text(s, 1.5, 2.4, 10.3, 1.2, "Questions?", size=44, bold=True, align=PP_ALIGN.CENTER)
text(s, 1.5, 3.7, 10.3, 0.9, "IoT-Based Battery Environmental Test Chamber", size=20, italic=True, align=PP_ALIGN.CENTER, color=GREY)

prs.save("Battery_Test_Chamber_Presentation.pptx")
json.dump(PLACEHOLDERS, open("placeholders.json", "w"), indent=0)
print("slides", len(prs.slides), "placeholders", PLACEHOLDERS)
