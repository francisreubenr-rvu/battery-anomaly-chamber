"""Figure and simulation generator for the battery test chamber report.

All plots from models are labelled "Simulation". Climate data are real
NASA POWER (MERRA-2) hourly point values saved in data/. Placeholder
boxes stand in for every figure that needs real hardware data.
Outputs: figs/*.png and figs/sim_results.json (numbers quoted in the report).
"""
import json, os, subprocess, textwrap
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch

OUT = "figs"
os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({
    "font.family": "Liberation Serif", "font.size": 11, "axes.titlesize": 12,
    "axes.labelsize": 11, "legend.fontsize": 9.5, "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.alpha": 0.25,
    "figure.dpi": 100, "savefig.dpi": 220, "savefig.bbox": "tight",
})
C1, C2, C3, C4, GREY = "#1f4e79", "#c0504d", "#4f8a3a", "#d08a1e", "#7f7f7f"
RES = {}

def save(fig, name):
    fig.savefig(f"{OUT}/{name}.png")
    plt.close(fig)

def sim_tag(ax, txt="Simulation"):
    ax.text(0.99, 0.02, txt, transform=ax.transAxes, ha="right", va="bottom",
            fontsize=9, style="italic", color=GREY,
            bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=GREY, lw=0.6))

# ---------------------------------------------------------------- graphviz diagrams
def dot(name, src):
    with open(f"{OUT}/{name}.dot", "w") as f:
        f.write(src)
    subprocess.run(["dot", "-Tpng", "-Gdpi=220", f"{OUT}/{name}.dot", "-o", f"{OUT}/{name}.png"], check=True)

BASE = 'fontname="Liberation Serif"; node [fontname="Liberation Serif", fontsize=11, shape=box, style="rounded,filled", fillcolor="#f4f1ea", color="#5a5a5a"]; edge [fontname="Liberation Serif", fontsize=9, color="#444444"];'

dot("block_diagram", f"""digraph G {{ {BASE} rankdir=LR; nodesep=0.25; ranksep=0.55;
 subgraph cluster_pwr {{ label="Power path (outside box)"; style=dashed; color="#888888";
   adp [label="12 V adapter"]; fuse [label="Fuse"]; ksd [label="KSD301 60 C\\nthermostat (NC)", fillcolor="#f6d5d3"]; }}
 subgraph cluster_ctl {{ label="Controller"; style=dashed; color="#888888";
   esp [label="ESP32 DevKit\\n(PID, states,\\nsafety, MQTT)", fillcolor="#dbe6f1"]; }}
 subgraph cluster_act {{ label="Actuators"; style=dashed; color="#888888";
   q1 [label="IRLZ44N #1"]; heat [label="10 ohm cement\\nheater + fan"]; q3 [label="Fan MOSFET"]; ice [label="Ice store\\n+ valve fan"]; }}
 subgraph cluster_cell {{ label="Cell bay"; style=dashed; color="#888888";
   cell [label="18650 cell\\nin holder", fillcolor="#e3efd9"]; q2 [label="IRLZ44N #2"]; load [label="10 ohm load\\n(outside box)"]; }}
 subgraph cluster_sns {{ label="Sensors"; style=dashed; color="#888888";
   dht [label="DHT22\\nair T / RH"]; ds [label="DS18B20\\ncell surface T"]; div [label="Voltage divider\\ncell V"]; fsr [label="FSR-402\\nswelling"]; mq [label="MQ-135\\nvapour"]; }}
 subgraph cluster_ui {{ label="Local and remote UI"; style=dashed; color="#888888";
   oled [label="OLED + buzzer\\n+ RGB LED"]; wifi [label="Wi-Fi -> MQTT broker\\n-> dashboard + twin"]; }}
 adp -> fuse -> ksd -> heat; q1 -> heat [label="low side"]; esp -> q1 [label="PWM"]; esp -> q3; q3 -> ice;
 cell -> load; q2 -> load [label="low side"]; esp -> q2;
 dht -> esp; ds -> esp; div -> esp; fsr -> esp; mq -> esp; cell -> div [style=dotted]; cell -> ds [style=dotted]; cell -> fsr [style=dotted];
 esp -> oled; esp -> wifi [dir=both];
}}""")

dot("iot_dataflow", f"""digraph G {{ {BASE} rankdir=LR; ranksep=0.5;
 esp [label="ESP32 node\\n(sensing + control)", fillcolor="#dbe6f1"];
 brk [label="Mosquitto\\nMQTT broker\\n(laptop / RPi)"];
 nr [label="Node-RED\\ndashboard"]; db [label="CSV / InfluxDB\\nlog"];
 tw [label="Python twin\\n(ghost curve,\\nanomaly rules)"]; tg [label="Phone alert\\n(Telegram bot)"];
 om [label="Open-Meteo /\\nNASA POWER\\nhourly data"]; pr [label="Profile builder\\n(Python)"]; phone [label="Phone browser"];
 esp -> brk [label="telemetry, status,\\nalert (QoS 1)"]; brk -> esp [label="setpoint, cmd,\\nprofile"];
 brk -> nr; nr -> brk [label="slider, start/stop"]; brk -> db; brk -> tw; tw -> brk [label="twin, anomaly"];
 nr -> tg; om -> pr -> brk; phone -> nr;
}}""")

dot("state_diagram", f"""digraph G {{ {BASE} rankdir=LR; node [shape=ellipse, style=filled]; ranksep=0.6;
 boot [label="BOOT\\nself-test", fillcolor="#eeeeee"]; idle [label="IDLE"]; heat [label="HEAT", fillcolor="#f6d5d3"];
 soak [label="SOAK\\n(hold)", fillcolor="#e3efd9"]; cool [label="COOL", fillcolor="#dbe6f1"]; trip [label="TRIP\\n(latched)", fillcolor="#f2b8b5", penwidth=2];
 boot -> idle [label="sensors OK"]; boot -> trip [label="sensor fail"];
 idle -> heat [label="start, e < -band"]; idle -> cool [label="start, e > +band"];
 heat -> soak [label="|e| < 0.5 K"]; cool -> soak [label="|e| < 0.5 K"]; soak -> heat [label="setpoint up"]; soak -> cool [label="setpoint down"];
 soak -> idle [label="profile done"]; heat -> trip [label="limit / stale"]; cool -> trip [label="limit / stale"]; soak -> trip [label="limit / gas / swell"];
 trip -> idle [label="manual reset\\nafter cool-down"];
}}""")

dot("flowchart", f"""digraph G {{ {BASE} rankdir=TB; ranksep=0.28; nodesep=0.3;
 s [label="Power on", shape=oval, fillcolor="#eeeeee"]; init [label="Init GPIO, PWM 20 kHz, I2C, 1-Wire,\\nWi-Fi, MQTT (LWT), load config"];
 st [label="Self-test: read every sensor,\\ncheck ranges, MQ-135 warm-up timer"]; ok [label="All sensors valid?", shape=diamond, fillcolor="#fff7e0"];
 loop [label="Every 2 s: read DHT22, DS18B20,\\nADC (cell V, FSR, MQ-135, 32-sample mean)"];
 safe [label="Safety check: T_cell <= 55 C, T_air <= 55 C,\\nV_cell >= 3.0 V, data fresh, gas and FSR rules", fillcolor="#f6d5d3"];
 sok [label="Within limits?", shape=diamond, fillcolor="#fff7e0"]; trip [label="TRIP: heater, load, fans off\\nexcept circulation fan; buzzer; red LED;\\npublish alert; latch", fillcolor="#f2b8b5"];
 sp [label="Update setpoint\\n(manual or replay interpolation,\\nrate limit, clamp 20 to 45 C)"]; pid [label="PID -> u in [-100, +100] %\\nheater PWM (cap 60 %) or ice fan"];
 cellb [label="Cell task: rest / discharge / pulse,\\nIR step, coulomb count"]; pub [label="Publish telemetry JSON,\\nupdate OLED and RGB"];
 s -> init -> st -> ok; ok -> trip [label="no"]; ok -> loop [label="yes"]; loop -> safe -> sok; sok -> trip [label="no"]; sok -> sp [label="yes"];
 sp -> pid -> cellb -> pub; pub -> loop [label="next cycle"];
}}""")

dot("pid_loop", f"""digraph G {{ {BASE} rankdir=LR; ranksep=0.35;
 r [label="Setpoint\\nT_set(t)", shape=plaintext, style=""]; sum [label="+/-", shape=circle, fillcolor="#ffffff"];
 pid [label="PID\\nKp, Ki, Kd\\nanti-windup", fillcolor="#dbe6f1"]; split [label="Split range\\nu>0: heater\\nu<0: ice fan\\ndeadband", fillcolor="#fff7e0"];
 plant [label="Chamber air\\nC dT/dt = P_h - P_c\\n- (T - T_amb)/R", fillcolor="#e3efd9"]; sen [label="DHT22\\n(0.5 Hz, 0.1 C)"]; y [label="T_air", shape=plaintext, style=""];
 r -> sum; sum -> pid [label="e"]; pid -> split [label="u"]; split -> plant [label="P_h, P_c"]; plant -> y; plant -> sen; sen -> sum [label="measured T"];
}}""")

dot("replay_pipeline", f"""digraph G {{ {BASE} rankdir=TB; ranksep=0.45; nodesep=0.4;
 a [label="Pick city + date"]; b [label="Fetch hourly\\nT and RH (API)"]; c [label="Clean, convert\\nto local time"];
 d [label="Time-compress\\nby factor k"]; e [label="Clamp to safe\\nenvelope, rate limit"]; f [label="JSON profile\\nvia MQTT"]; g [label="ESP32 linear\\ninterpolation each 2 s"]; h [label="PID tracks\\nT_set(t)"];
 {{rank=same; a; b; c; d;}} {{rank=same; e; f; g; h;}} a -> b -> c -> d; d -> e; e -> f -> g -> h;
}}""")

# ---------------------------------------------------------------- enclosure sketch
def enclosure():
    fig, ax = plt.subplots(figsize=(7.2, 4.3)); ax.set_axis_off(); ax.set_xlim(0, 30); ax.set_ylim(0, 18)
    ax.add_patch(Rectangle((2, 2), 22, 13, fc="#efe9dc", ec="#555555", lw=1.5))
    ax.add_patch(Rectangle((4.5, 4.5), 17, 8, fc="white", ec="#555555", lw=1.2))
    ax.text(13, 15.5, "Thermocol box (25 to 30 mm wall), lid with foam gasket", ha="center", fontsize=10)
    ax.add_patch(Rectangle((11, 4.6), 7, 0.5, fc="#b9b9b9", ec="#555555")); ax.text(14.5, 3.5, "aluminium tray", ha="center", fontsize=8.5)
    ax.add_patch(FancyBboxPatch((11.8, 5.2), 5.4, 1.4, boxstyle="round,pad=0.05", fc="#cfe3c1", ec="#3d6b2e")); ax.text(14.5, 5.9, "18650 + DS18B20", ha="center", fontsize=8.5)
    ax.add_patch(Rectangle((12.8, 6.65), 3.4, 0.35, fc="#e7c36a", ec="#555555")); ax.text(14.5, 7.3, "FSR-402 under clamp", ha="center", fontsize=8.5)
    ax.add_patch(Rectangle((5, 9.5), 3.2, 1.2, fc="#f2b8b5", ec="#8a2b26")); ax.text(6.6, 11.0, "cement heater", ha="center", fontsize=8.5)
    ax.add_patch(Rectangle((5, 7.6), 2.2, 1.6, fc="#dddddd", ec="#555555")); ax.text(6.1, 8.4, "fan", ha="center", fontsize=8.5)
    ax.annotate("", xy=(11, 8.5), xytext=(7.4, 8.4), arrowprops=dict(arrowstyle="->", color=C2, lw=1.4))
    ax.add_patch(Rectangle((18.8, 9.8), 2.4, 2.2, fc="#dbe6f1", ec="#1f4e79")); ax.text(20, 10.9, "DHT22", ha="center", fontsize=8.5)
    ax.add_patch(Rectangle((8.8, 9.9), 2.8, 1.6, fc="#eeeeee", ec="#555555")); ax.text(10.2, 10.7, "MQ-135", ha="center", fontsize=8.5)
    ax.add_patch(Rectangle((24.6, 4.5), 4.6, 7.5, fc="#dbe6f1", ec="#1f4e79", ls="--")); ax.text(26.9, 12.4, "ice store", ha="center", fontsize=9)
    ax.text(26.9, 8.2, "frozen\nbottle", ha="center", fontsize=8.5)
    ax.annotate("", xy=(21.3, 6.0), xytext=(24.5, 6.0), arrowprops=dict(arrowstyle="->", color=C1, lw=1.4)); ax.text(23, 6.4, "valve fan", ha="center", fontsize=8.5)
    ax.annotate("", xy=(24.5, 10.5), xytext=(21.3, 10.5), arrowprops=dict(arrowstyle="->", color=GREY, lw=1.0)); ax.text(23, 10.9, "return", ha="center", fontsize=8)
    ax.add_patch(Rectangle((5, 4.6), 3.6, 1.6, fc="#f7f0d0", ec="#8a7a2e")); ax.text(6.8, 5.4, "silica / sponge", ha="center", fontsize=8)
    ax.plot([2, 2.0], [13.2, 13.6], color="k"); ax.text(1.0, 13.8, "vent", fontsize=8.5)
    ax.text(13, 0.8, "Electronics, load resistor and 12 V adapter sit outside the box on a tile or metal tray.", ha="center", fontsize=9, style="italic")
    save(fig, "enclosure")

# ---------------------------------------------------------------- wiring diagram
def wiring():
    """Clean wiring diagram drawn with matplotlib primitives (zig-zag resistors, MOSFET boxes)."""
    fig, ax = plt.subplots(figsize=(8.2, 5.8)); ax.set_axis_off(); ax.set_xlim(0, 48); ax.set_ylim(0, 33)
    def W(xs, ys, c="k", lw=1.3): ax.plot(xs, ys, color=c, lw=lw, solid_capstyle="round")
    def R(x, y0, y1, lab, side=1):
        n = 6; ys = np.linspace(y0, y1, 2 * n + 1); xs = [x] + [x + (0.4 if i % 2 else -0.4) for i in range(1, 2 * n)] + [x]
        W(xs, ys); ax.text(x + side * 0.8, (y0 + y1) / 2, lab, ha="left" if side > 0 else "right", va="center", fontsize=8.5)
    def BOX(x, y, w, h, lab, fc="#f4f1ea", fs=8.5):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.15", fc=fc, ec="#555555")); ax.text(x + w / 2, y + h / 2, lab, ha="center", va="center", fontsize=fs)
    def DOT(x, y): ax.plot([x], [y], "o", color="k", ms=4)
    def GND(x, y):
        for i, w in enumerate([0.8, 0.5, 0.25]): W([x - w, x + w], [y - 0.4 * i, y - 0.4 * i])
    BOX(1, 2.5, 6, 27, "ESP32\nDevKit\n(3.3 V\nlogic)", "#dbe6f1", 10)
    pins = {"GPIO25 (PWM)": 27, "GPIO26": 24, "GPIO27": 21.5, "GPIO35 (ADC1)": 16, "GPIO4 (1-Wire)": 9.6, "GPIO16": 7.4, "GPIO33 (ADC1)": 5.3, "GPIO34 (ADC1)": 3.4}
    for p, y in pins.items(): ax.text(7.4, y + 0.35, p, fontsize=7.5)
    # heater branch
    BOX(21, 30, 4, 1.8, "12 V in"); W([25, 26.5], [30.9, 30.9]); BOX(26.5, 30.1, 3.6, 1.6, "2 A fuse"); W([30.1, 31.6], [30.9, 30.9])
    BOX(31.6, 29.9, 8.2, 2.0, "KSD301 60 C (NC)", "#f6d5d3"); W([39.8, 41], [30.9, 30.9]); W([41, 41], [30.9, 29.8])
    R(41, 29.8, 26.8, "10 ohm 10 W heater\n(PWM duty cap 60 %)"); W([41, 41], [26.8, 26.4]); BOX(38.6, 24.4, 4.8, 2.0, "IRLZ44N #1"); W([41, 41], [24.4, 23.4]); GND(41, 23.4)
    W([7, 37], [27, 27]); W([37, 37], [27, 25.4]); W([37, 38.6], [25.4, 25.4]); ax.text(36.6, 27.4, "100 ohm gate R, 10 k pull-down", fontsize=7.5, ha="right")
    # fan branch
    W([7, 21], [24, 24]); BOX(21, 23, 9.5, 2, "Fan MOSFET (ice valve)"); ax.text(25.5, 22.1, "12 V fan with flyback diode", fontsize=7.5, ha="center")
    # cell branch: divider at x=17, cell at x=23, load at x=30
    W([17, 30], [18.8, 18.8]); DOT(17, 18.8); DOT(24, 18.8)
    R(17, 18.8, 16.6, "100 k", side=-1); DOT(17, 16.3); W([17, 17], [16.6, 16.0]); W([7, 17], [16, 16]); R(17, 16.0, 13.6, "100 k", side=-1); W([17, 17], [13.6, 12.4]); GND(17, 12.4)
    BOX(22, 13.4, 4, 3.0, "18650\n(+ up)", "#e3efd9"); W([24, 24], [16.4, 18.8]); W([24, 24], [13.4, 12.4]); GND(24, 12.4)
    R(30, 18.8, 16.4, "10 ohm 10 W\nload (outside)"); W([30, 30], [16.4, 16.0]); BOX(27.6, 14.0, 4.8, 2.0, "IRLZ44N #2"); W([30, 30], [14.0, 12.8]); GND(30, 12.8)
    W([7, 38], [21.5, 21.5]); W([38, 38], [21.5, 15.0]); W([38, 32.4], [15.0, 15.0]); ax.text(38.4, 18.0, "100 ohm gate R,\n10 k pull-down", fontsize=7.5)
    # sensors
    BOX(35, 8.9, 12, 2.2, "DS18B20 (cell), 4.7 k pull-up", "#eeeeee", 8); W([7, 35], [9.6, 9.6])
    BOX(35, 6.4, 12, 2.0, "DHT22 air T/RH, 10 k pull-up", "#eeeeee", 8); W([7, 35], [7.4, 7.4])
    BOX(35, 4.6, 12, 1.4, "FSR-402 + 10 k divider", "#eeeeee", 8); W([7, 35], [5.3, 5.3])
    BOX(35, 2.7, 12, 1.4, "MQ-135 AO via 2:1 divider", "#eeeeee", 8); W([7, 35], [3.4, 3.4])
    ax.text(24, 0.6, "I2C OLED on GPIO21/22, buzzer GPIO13, RGB LED GPIO17/18/19. All grounds common.", ha="center", fontsize=8.5, style="italic")
    save(fig, "wiring")

# ---------------------------------------------------------------- climate data
def load_power(fn, day):
    p = json.load(open(fn))["properties"]["parameter"]
    ks = sorted(k for k in p["T2M"] if k.startswith(day))
    return np.array([p["T2M"][k] for k in ks]), np.array([p["RH2M"][k] for k in ks])

dT, dRH = load_power("data/delhi_power.json", "20240528")
bT, bRH = load_power("data/blr_power.json", "20240429")
hours = np.arange(24)
RES["delhi"] = dict(tmin=float(dT.min()), tmax=float(dT.max()), rhmin=float(dRH.min()), rhmax=float(dRH.max()))
RES["blr"] = dict(tmin=float(bT.min()), tmax=float(bT.max()), rhmin=float(bRH.min()), rhmax=float(bRH.max()))

def climate_fig():
    fig, axs = plt.subplots(1, 2, figsize=(7.6, 3.2), sharex=True)
    for ax, T, RH, ttl in [(axs[0], dT, dRH, "Delhi, 28 May 2024"), (axs[1], bT, bRH, "Bengaluru, 29 April 2024")]:
        ax.plot(hours, T, "o-", color=C2, ms=3, label="Air temperature (C)")
        ax.set_ylabel("Temperature (C)"); ax.set_xlabel("Local hour"); ax.set_title(ttl)
        ax2 = ax.twinx(); ax2.plot(hours, RH, "s--", color=C1, ms=3, label="RH (%)"); ax2.set_ylabel("Relative humidity (%)"); ax2.grid(False)
        ax2.spines["right"].set_visible(True); ax.set_xticks(range(0, 24, 4))
        h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels(); ax.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=8)
    fig.text(0.5, -0.03, "Data: NASA POWER hourly point data (MERRA-2 based), 2 m temperature and humidity.", ha="center", fontsize=8.5, style="italic")
    fig.tight_layout(); save(fig, "climate_profiles")

# ---------------------------------------------------------------- chamber model
T_AMB, CTH, RTH = 27.0, 400.0, 2.5          # C, J/K, K/W  (assumed, see Table 5.6)
PH_MAX, DUTY_CAP, GICE = 14.4, 0.60, 0.15   # W, -, W/K
TAU_S, DT = 30.0, 1.0                        # sensor lag (s), step (s)
rng = np.random.default_rng(7)

def chamber_sim(setp, mode="pid", kp=6.0, ki=0.012, kd=40.0, t_amb=T_AMB):
    n = len(setp); T = np.empty(n); Ts = np.empty(n); u_log = np.zeros(n)
    T[0] = Ts[0] = t_amb; integ = 0.0; prev_meas = t_amb; heat_on = False; meas = t_amb; u = 0.0
    for i in range(1, n):
        if i % 2 == 0:  # DHT22 can be read every 2 s
            meas = round(Ts[i - 1] + rng.normal(0, 0.08), 1)
            e = setp[i] - meas
            if mode == "pid":
                deriv = -(meas - prev_meas) / 2.0
                u_unsat = kp * e + ki * integ + kd * deriv
                u = float(np.clip(u_unsat, -100, 100))
                if u == u_unsat or np.sign(e) != np.sign(u_unsat):
                    integ += e * 2.0
            else:
                if e > 0.5: heat_on = True
                elif e < -0.5: heat_on = False
                u = 100.0 if heat_on else (-100.0 if e < -1.5 else 0.0)
            prev_meas = meas
        u_log[i] = u
        p_h = PH_MAX * DUTY_CAP * max(u, 0) / 100 if u > 2 else 0.0
        p_c = GICE * max(T[i - 1] - 0.0, 0) * (-u / 100) if u < -2 else 0.0
        dTdt = (p_h - p_c - (T[i - 1] - t_amb) / RTH) / CTH
        T[i] = T[i - 1] + dTdt * DT
        Ts[i] = Ts[i - 1] + (T[i] - Ts[i - 1]) * DT / TAU_S
    return T, Ts, u_log

def step_metrics(t, y, sp, t0, t1, target):
    seg = (t >= t0) & (t < t1); ys = y[seg]; ts = t[seg] - t0; start = ys[0]; span = target - start
    try: rise = ts[np.where((ys - start) / span >= 0.9)[0][0]]
    except IndexError: rise = np.nan
    over = max(0.0, (ys.max() - target) if span > 0 else (target - ys.min()))
    band = np.abs(ys - target) > 0.5; settle = ts[np.where(band)[0][-1]] if band.any() else 0.0
    last = ys[-600:]
    return dict(rise_min=round(float(rise) / 60, 1), overshoot_K=round(float(over), 2), settle_min=round(float(settle) / 60, 1),
                rms_hold_K=round(float(np.sqrt(np.mean((last - target) ** 2))), 2))

def chamber_figs():
    t = np.arange(0, 4 * 3600, DT)
    sp = np.where(t < 3600, 35.0, np.where(t < 7200, 40.0, np.where(t < 10800, 45.0, 30.0)))
    Tp, Tsp, up = chamber_sim(sp, "pid"); To, Tso, uo = chamber_sim(sp, "onoff")
    fig, axs = plt.subplots(2, 1, figsize=(7.4, 5.4), sharex=True, gridspec_kw=dict(height_ratios=[3, 1.3]))
    axs[0].plot(t / 60, sp, color="k", lw=1, ls="--", label="Setpoint"); axs[0].plot(t / 60, Tp, color=C1, label="PID (air)")
    axs[0].plot(t / 60, To, color=C2, alpha=0.8, label="On/off, 0.5 K hysteresis (air)")
    axs[0].set_ylabel("Chamber air temperature (C)"); axs[0].legend(loc="lower right"); sim_tag(axs[0], "Simulation (assumed parameters, Table 5.6)")
    axs[1].plot(t / 60, up, color=C1, lw=0.8); axs[1].set_ylabel("PID output u (%)"); axs[1].set_xlabel("Time (min)")
    fig.tight_layout(); save(fig, "sim_step_response")
    RES["step_pid"] = {f"{a}_to_{b}": step_metrics(t, Tp, sp, t0, t0 + 3600, b) for a, b, t0 in [(27, 35, 0), (35, 40, 3600), (40, 45, 7200)]}
    RES["step_onoff"] = {f"{a}_to_{b}": step_metrics(t, To, sp, t0, t0 + 3600, b) for a, b, t0 in [(27, 35, 0), (35, 40, 3600), (40, 45, 7200)]}
    RES["cool_45_to_30_pid_min"] = step_metrics(t, Tp, sp, 10800, 14400, 30.0)
    RES["chamber_limits"] = dict(tmax_heater=round(T_AMB + PH_MAX * DUTY_CAP * RTH, 1),
                                 tmin_ice=round((T_AMB / RTH) / (1 / RTH + GICE), 1), tau_min=round(CTH * RTH / 60, 1))
    # holding error histogram at 40 C
    t2 = np.arange(0, 2 * 3600, DT); sp2 = np.full_like(t2, 40.0, dtype=float)
    Tp2, _, _ = chamber_sim(sp2, "pid"); To2, _, _ = chamber_sim(sp2, "onoff")
    ep, eo = Tp2[t2 > 3600] - 40, To2[t2 > 3600] - 40
    fig, ax = plt.subplots(figsize=(6.6, 3.2)); bins = np.linspace(-1.2, 1.2, 49)
    ax.hist(eo, bins, color=C2, alpha=0.6, label=f"On/off (RMS {np.sqrt(np.mean(eo**2)):.2f} K)")
    ax.hist(ep, bins, color=C1, alpha=0.75, label=f"PID (RMS {np.sqrt(np.mean(ep**2)):.2f} K)")
    ax.set_xlabel("Air temperature error at 40 C setpoint (K)"); ax.set_ylabel("Samples (1 s)"); ax.legend(); sim_tag(ax)
    save(fig, "sim_hold_hist")
    RES["hold40"] = dict(pid_rms=round(float(np.sqrt(np.mean(ep ** 2))), 3), onoff_rms=round(float(np.sqrt(np.mean(eo ** 2))), 3),
                         pid_p2p=round(float(ep.max() - ep.min()), 2), onoff_p2p=round(float(eo.max() - eo.min()), 2))

def replay_fig():
    fig, axs = plt.subplots(2, 1, figsize=(7.4, 5.6), sharex=False)
    RES["replay"] = {}
    for ax, k in zip(axs, [4, 12]):
        dur = 24 * 3600 / k; t = np.arange(0, dur, DT); src_h = t * k / 3600
        raw = np.interp(src_h, hours, dT, right=dT[-1])
        sp = np.clip(raw, 20.0, 45.0)
        rate = 0.5 / 60  # K per s limit (0.5 K/min)
        lim = sp.copy()
        for i in range(1, len(lim)):
            lim[i] = lim[i - 1] + np.clip(sp[i] - lim[i - 1], -rate * DT, rate * DT)
        lim[0] = T_AMB
        for i in range(1, len(lim)):
            lim[i] = lim[i - 1] + np.clip(sp[i] - lim[i - 1], -rate * DT, rate * DT)
        Tp, _, _ = chamber_sim(lim, "pid")
        ax.plot(t / 60, raw, color=GREY, ls=":", label="Recorded profile (time-compressed)")
        ax.plot(t / 60, lim, color="k", lw=1, ls="--", label="Safe setpoint (clamp 45 C, 0.5 K/min)")
        ax.plot(t / 60, Tp, color=C1, label="Chamber air (PID)")
        ax.set_title(f"Delhi, 28 May 2024, compression k = {k} (24 h in {dur/3600:.0f} h)")
        ax.set_xlabel("Chamber time (min)"); ax.set_ylabel("Temperature (C)"); ax.legend(loc="lower center", fontsize=8.5); sim_tag(ax)
        warm = t > 1800
        err_sp = Tp[warm] - lim[warm]; err_raw = Tp[warm] - raw[warm]
        RES["replay"][f"k{k}"] = dict(rmse_vs_safe_setpoint=round(float(np.sqrt(np.mean(err_sp ** 2))), 2),
                                      max_abs_vs_safe=round(float(np.abs(err_sp).max()), 2),
                                      rmse_vs_recorded=round(float(np.sqrt(np.mean(err_raw ** 2))), 2), duration_h=round(dur / 3600, 1))
    fig.tight_layout(); save(fig, "sim_replay")

# ---------------------------------------------------------------- cell model (1RC Thevenin)
Q25, R0_25, R1_25, TAU1, B_ARR, ALPHA_Q = 2.5, 0.045, 0.020, 30.0, 1800.0, 0.003
def ocv(z):
    z = np.clip(z, 0, 1)
    return 3.0 + 0.58 * z + 0.62 * z ** 2 - 0.12 * z ** 3 + 0.12 * (1 - np.exp(-40 * z)) - 0.05 * np.exp(-30 * (1 - z)) * 0  # assumed NMC-like shape

def arr(Tc, ref): return ref * np.exp(B_ARR * (1 / (Tc + 273.15) - 1 / 298.15))

def cell_discharge(Tc, r_load=10.0, dt=1.0, v_cut=3.0, fault_t=None, fault_r=0.0):
    q = Q25 * (1 + ALPHA_Q * (Tc - 25)); r0, r1 = arr(Tc, R0_25), arr(Tc, R1_25); c1 = TAU1 / r1
    z, v1, t, out = 1.0, 0.0, 0.0, []
    while True:
        rf = fault_r if (fault_t is not None and t >= fault_t) else 0.0
        voc = ocv(z); i = (voc - v1) / (r_load + r0 + rf); v = voc - v1 - i * (r0 + rf)
        out.append((t, z, i, v))
        if v <= v_cut or t > 12 * 3600: break
        v1 += dt * (-v1 / (r1 * c1) + i / c1); z -= i * dt / (q * 3600); t += dt
    return np.array(out)

def cell_figs():
    z = np.linspace(0, 1, 101); Tg = np.linspace(10, 50, 81)
    fig, axs = plt.subplots(1, 2, figsize=(7.6, 3.1))
    axs[0].plot(z * 100, ocv(z), color=C1); axs[0].set_xlabel("State of charge (%)"); axs[0].set_ylabel("OCV (V)"); axs[0].set_title("Assumed OCV(SoC)"); sim_tag(axs[0], "Model")
    axs[1].plot(Tg, arr(Tg, R0_25) * 1000, color=C2, label="R0"); axs[1].plot(Tg, arr(Tg, R1_25) * 1000, color=C4, label="R1")
    axs[1].set_xlabel("Cell temperature (C)"); axs[1].set_ylabel("Resistance (milliohm)"); axs[1].set_title("Arrhenius-type R(T)"); axs[1].legend(); sim_tag(axs[1], "Model")
    fig.tight_layout(); save(fig, "model_curves")
    d25, d40 = cell_discharge(25), cell_discharge(40)
    fig, ax = plt.subplots(figsize=(6.8, 3.6))
    for dd, Tc, col in [(d25, 25, C1), (d40, 40, C2)]:
        ah = np.cumsum(dd[:, 2]) / 3600
        ax.plot(ah, dd[:, 3], color=col, label=f"Twin at {Tc} C: {ah[-1]*1000:.0f} mAh to 3.0 V")
    ax.set_xlabel("Discharged capacity (Ah)"); ax.set_ylabel("Terminal voltage (V)"); ax.legend(); sim_tag(ax, "Simulation (ghost curve, 10 ohm load)")
    save(fig, "sim_discharge")
    RES["discharge"] = {"25C": dict(mAh=round(float(np.sum(d25[:, 2]) / 3.6)), hours=round(float(d25[-1, 0] / 3600), 2), i_start=round(float(d25[0, 2]), 3), i_end=round(float(d25[-1, 2]), 3)),
                        "40C": dict(mAh=round(float(np.sum(d40[:, 2]) / 3.6)), hours=round(float(d40[-1, 0] / 3600), 2))}
    # IR step method on the model: dV/dI at load switch-on
    RES["ir_model"] = {f"{Tc}C": round(float(arr(Tc, R0_25) * 1000), 1) for Tc in (20, 25, 30, 35, 40, 45)}
    # anomaly demo: synthetic measurement = model + noise + injected 60 mOhm contact fault at 2 h
    clean = cell_discharge(25); flt = cell_discharge(25, fault_t=7200, fault_r=0.06)
    n = min(len(clean), len(flt)); t = clean[:n, 0]
    meas = flt[:n, 3] + rng.normal(0, 0.006, n)
    resid = meas - clean[:n, 3]
    base = resid[(t > 600) & (t < 3600)]; mu, sd = base.mean(), base.std()
    roll = np.convolve(resid, np.ones(30) / 30, mode="same"); thr = mu - 3 * sd
    alarm = np.where((roll < thr) & (t > 3600))[0]; t_alarm = t[alarm[0]] if len(alarm) else np.nan
    fig, axs = plt.subplots(2, 1, figsize=(7.2, 4.8), sharex=True)
    axs[0].plot(t / 3600, clean[:n, 3], color=C1, label="Ghost curve (twin)"); axs[0].plot(t / 3600, meas, color=C2, lw=0.6, alpha=0.7, label="Synthetic measurement")
    axs[0].axvline(2, color=GREY, ls=":"); axs[0].text(2.03, axs[0].get_ylim()[1] - 0.05, "fault injected", fontsize=8.5, va="top", color=GREY)
    axs[0].set_ylabel("Voltage (V)"); axs[0].legend(); sim_tag(axs[0], "Simulation with injected 60 milliohm contact fault")
    axs[1].plot(t / 3600, resid * 1000, color=GREY, lw=0.5, label="Residual"); axs[1].plot(t / 3600, roll * 1000, color="k", lw=1, label="30 s mean")
    axs[1].axhline(thr * 1000, color=C2, ls="--", label="mean minus 3 sigma")
    if not np.isnan(t_alarm): axs[1].axvline(t_alarm / 3600, color=C2, lw=1); axs[1].text(t_alarm / 3600 + 0.05, thr * 1000 - 8, f"alert at {t_alarm/3600:.3f} h", color=C2, fontsize=8.5)
    axs[1].set_ylabel("Residual (mV)"); axs[1].set_xlabel("Time (h)"); axs[1].legend(loc="lower left", fontsize=8)
    fig.tight_layout(); save(fig, "sim_anomaly")
    RES["anomaly"] = dict(sigma_mV=round(float(sd * 1000), 2), threshold_mV=round(float(thr * 1000), 2), alert_delay_s=round(float(t_alarm - 7200), 1) if not np.isnan(t_alarm) else None,
                          step_mV=round(float((meas[(t > 7300) & (t < 7900)].mean() - clean[:n][(t > 7300) & (t < 7900), 3].mean()) * 1000), 1))

def fingerprint_fig():
    t = np.arange(0, 3600, 1.0); step = np.where(t >= 300, 5.0, 0.0)
    fig, ax = plt.subplots(figsize=(6.8, 3.5)); RES["fingerprint"] = {}
    for tau, col, lab in [(480, C1, "reference cell, tau = 8 min"), (560, C4, "added mass or poor airflow, tau = 9.3 min"), (400, C2, "smaller heat capacity, tau = 6.7 min")]:
        y = np.zeros_like(t)
        for i in range(1, len(t)): y[i] = y[i - 1] + (step[i] - y[i - 1]) / tau
        ax.plot(t / 60, 30 + y, color=col, label=lab)
        k63 = np.where(y >= 0.632 * 5)[0][0]; RES["fingerprint"][str(tau)] = round(float((t[k63] - 300) / 60), 2)
    ax.plot(t / 60, 30 + step, color="k", ls="--", lw=1, label="Chamber air step (+5 K)")
    ax.set_xlabel("Time (min)"); ax.set_ylabel("Cell surface temperature (C)"); ax.legend(fontsize=8.5, loc="lower right"); sim_tag(ax, "Simulation (first-order lumped cell)")
    save(fig, "sim_fingerprint")

# ---------------------------------------------------------------- placeholders
def placeholder(name, text, h=3.0):
    fig, ax = plt.subplots(figsize=(6.8, h)); ax.set_axis_off(); ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    ax.add_patch(Rectangle((0.01, 0.02), 0.98, 0.96, fc="#fff6c7", ec="#8a7a2e", lw=1.6, ls="--"))
    ax.text(0.5, 0.5, "\n".join(textwrap.wrap(text, 60)), ha="center", va="center", fontsize=12, color="#5a4d10", weight="bold")
    save(fig, name)

if __name__ == "__main__":
    enclosure(); wiring(); climate_fig(); chamber_figs(); replay_fig(); cell_figs(); fingerprint_fig()
    for item in [("ph_step", "[INSERT measured chamber step response: air and cell temperature vs time for 27 to 35 to 40 C steps, exported from the logged CSV]"),
                   ("ph_discharge", "[INSERT measured discharge curves: terminal voltage vs discharged capacity at about 25 C and about 40 C, 10 ohm load, cut-off 3.0 V]"),
                   ("ph_ir", "[INSERT measured internal resistance vs chamber temperature, with the simulated R0(T) curve overlaid for comparison]"),
                   ("ph_cutoff", "[INSERT measured hardware cutoff test with no cell inside: heater current and KSD301 temperature vs time, trip time marked]"),
                   ("ph_photo", "[INSERT photograph of the V1 prototype: box open, cell bay, heater, fan and sensors labelled]", 3.6),
                   ("ph_dashboard", "[INSERT screenshot of the Node-RED dashboard during a test run: gauges, live charts, setpoint slider, alarm log]", 3.6),
                   ("ph_replay", "[INSERT measured climate replay trace: setpoint, chamber air and cell surface temperature vs chamber time]")]:
        placeholder(*item)
    json.dump(RES, open(f"{OUT}/sim_results.json", "w"), indent=1)
    print(json.dumps(RES, indent=1))
