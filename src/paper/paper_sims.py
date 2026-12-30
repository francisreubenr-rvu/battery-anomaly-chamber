"""Simulation studies for the IEEE paper.

Every number produced here is a simulation result from stated, assumed parameters
(Table III of the paper). Weather profiles are real NASA POWER hourly values.
Outputs: figs/*.pdf (vector, IEEE column width) and results.json.
"""
import json, os, subprocess
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.optimize import curve_fit

os.makedirs("figs", exist_ok=True)
COL = 3.5
plt.rcParams.update({
    "font.family": "Liberation Serif", "font.size": 8, "axes.labelsize": 8, "axes.titlesize": 8,
    "legend.fontsize": 6.8, "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.alpha": 0.25, "lines.linewidth": 1.1,
    "savefig.bbox": "tight", "savefig.pad_inches": 0.02, "pdf.fonttype": 42,
})
C1, C2, C3, C4, GR = "#1f4e79", "#c0504d", "#4f8a3a", "#d08a1e", "#7f7f7f"
R = {}
rng = np.random.default_rng(2026)
def save(fig, n): fig.savefig(f"figs/{n}.pdf"); plt.close(fig)

# ------------------------------------------------------------------ chamber model (Section IV-A)
P = dict(Tamb=27.0, C=400.0, Rth=2.5, Ph=14.4, cap=0.60, Gice=0.15, tau_s=30.0)
def chamber(sp, C=None, Rth=None, Tamb=None, mode="pid", kp=6.0, ki=0.012, kd=40.0, noise=0.08, dt=1.0):
    C = C or P["C"]; Rth = Rth or P["Rth"]; Tamb = P["Tamb"] if Tamb is None else Tamb
    n = len(sp); T = np.empty(n); Ts = np.empty(n); T[0] = Ts[0] = Tamb
    integ, prev, meas, u, on = 0.0, Tamb, Tamb, 0.0, False
    for i in range(1, n):
        if i % 2 == 0:
            meas = round(Ts[i - 1] + rng.normal(0, noise), 1); e = sp[i] - meas
            if mode == "pid":
                uu = kp * e + ki * integ + kd * (prev - meas) / 2.0; u = min(100.0, max(-100.0, uu))
                if u == uu or np.sign(e) != np.sign(uu): integ += 2.0 * e
            else:
                on = True if e > 0.5 else (False if e < -0.5 else on)
                u = 100.0 if on else (-100.0 if e < -1.5 else 0.0)
            prev = meas
        ph = P["Ph"] * P["cap"] * u / 100 if u > 2 else 0.0
        pc = P["Gice"] * max(T[i - 1], 0) * (-u / 100) if u < -2 else 0.0
        T[i] = T[i - 1] + dt * (ph - pc - (T[i - 1] - Tamb) / Rth) / C
        Ts[i] = Ts[i - 1] + dt * (T[i] - Ts[i - 1]) / P["tau_s"]
    return T

def metrics(t, y, t0, t1, target, start):
    s = (t >= t0) & (t < t1); ys, ts = y[s], t[s] - t0; span = target - start
    k = np.where((ys - start) / span >= 0.9)[0]; rise = ts[k[0]] / 60 if len(k) else np.nan
    over = max(0.0, ys.max() - target) if span > 0 else max(0.0, target - ys.min())
    out = np.abs(ys - target) > 0.5; settle = ts[np.where(out)[0][-1]] / 60 if out.any() else 0.0
    if out[-1]: settle = np.nan
    return rise, over, settle, float(np.sqrt(np.mean((ys[-600:] - target) ** 2)))

# 1. baseline step response
t = np.arange(0, 3 * 3600, 1.0); sp = np.where(t < 3600, 35.0, np.where(t < 7200, 40.0, 45.0))
Tp, To = chamber(sp), chamber(sp, mode="onoff")
fig, ax = plt.subplots(figsize=(COL, 2.0))
ax.plot(t / 60, sp, "k--", lw=0.8, label="Setpoint"); ax.plot(t / 60, To, color=C2, lw=0.8, label="On/off ($\\pm$0.5 K)"); ax.plot(t / 60, Tp, color=C1, label="PID")
ax.set_xlabel("Time (min)"); ax.set_ylabel("Air temperature ($^\\circ$C)"); ax.legend(loc="lower right"); save(fig, "step")
R["step"] = {}
for name, y in [("pid", Tp), ("onoff", To)]:
    R["step"][name] = [list(map(lambda v: None if np.isnan(v) else round(float(v), 2), metrics(t, y, a, a + 3600, b, s))) for a, b, s in [(0, 35, 27), (3600, 40, 35), (7200, 45, 40)]]
th = np.arange(0, 7200, 1.0); hp, ho = chamber(np.full_like(th, 40.0)), chamber(np.full_like(th, 40.0), mode="onoff")
R["hold"] = dict(pid=round(float(np.sqrt(np.mean((hp[3600:] - 40) ** 2))), 3), onoff=round(float(np.sqrt(np.mean((ho[3600:] - 40) ** 2))), 3),
                 pid_p2p=round(float(np.ptp(hp[3600:])), 2), onoff_p2p=round(float(np.ptp(ho[3600:])), 2))

# 2. reachable envelope vs ambient
ta = np.linspace(20, 36, 50); fig, ax = plt.subplots(figsize=(COL, 1.9))
for cap, ls in [(0.4, ":"), (0.6, "-"), (1.0, "--")]:
    ax.plot(ta, ta + P["Ph"] * cap * P["Rth"], color=C2, ls=ls, label=f"Max, duty cap {int(cap*100)} %")
ax.plot(ta, ta / (1 + P["Gice"] * P["Rth"]), color=C1, label="Min, ice store")
ax.fill_between(ta, ta / (1 + P["Gice"] * P["Rth"]), np.minimum(ta + P["Ph"] * 0.6 * P["Rth"], 45), color=C3, alpha=0.12, label="Usable band (Li-ion, $\\leq$45 $^\\circ$C)")
ax.axhline(55, color="k", lw=0.6, ls="-."); ax.text(35.8, 56.2, "55 $^\\circ$C limit with a Li-ion cell", fontsize=6.2, ha="right")
ax.set_xlabel("Room temperature ($^\\circ$C)"); ax.set_ylabel("Steady chamber air ($^\\circ$C)"); ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.32), fontsize=6, ncol=2, frameon=False); ax.set_ylim(10, 75)
save(fig, "envelope")
R["envelope"] = dict(max60_at27=round(27 + P["Ph"] * 0.6 * P["Rth"], 1), min_at27=round(27 / (1 + P["Gice"] * P["Rth"]), 1), max100_at27=round(27 + P["Ph"] * P["Rth"], 1))

# 3. robustness of fixed gains to plant mismatch
Cs, Rs = [200, 400, 800], [1.25, 2.5, 5.0]; t3 = np.arange(0, 2 * 3600, 1.0); sp3 = np.full_like(t3, 35.0)
grid = {}
for C in Cs:
    for Rt in Rs:
        y = chamber(sp3, C=C, Rth=Rt); rise, over, settle, rms = metrics(t3, y, 0, 7200, 35.0, 27.0)
        grid[f"{C}_{Rt}"] = dict(rise=None if np.isnan(rise) else round(rise, 1), over=round(over, 2), settle=None if np.isnan(settle) else round(settle, 1), rms=round(rms, 3))
R["robust"] = grid
fig, axs = plt.subplots(1, 2, figsize=(COL, 1.55))
for ax, key, ttl, cmap in [(axs[0], "over", "Overshoot (K)", "Oranges"), (axs[1], "settle", "Settling to $\\pm$0.5 K (min)", "Blues")]:
    M = np.array([[grid[f"{C}_{Rt}"][key] if grid[f"{C}_{Rt}"][key] is not None else np.nan for Rt in Rs] for C in Cs], float)
    ax.imshow(M, cmap=cmap, origin="lower", aspect="auto"); ax.grid(False)
    for i in range(3):
        for j in range(3): ax.text(j, i, "n/s" if np.isnan(M[i, j]) else f"{M[i,j]:.1f}" if key == "settle" else f"{M[i,j]:.2f}", ha="center", va="center", fontsize=6.5)
    ax.set_xticks(range(3)); ax.set_xticklabels(["0.5", "1", "2"]); ax.set_yticks(range(3)); ax.set_yticklabels(["0.5", "1", "2"])
    ax.set_xlabel("$R_{th}$ / nominal"); ax.set_title(ttl)
axs[0].set_ylabel("$C$ / nominal"); fig.tight_layout(w_pad=0.6); save(fig, "robust")

# 4. climate replay
def power(fn, day):
    p = json.load(open(fn))["properties"]["parameter"]; ks = sorted(k for k in p["T2M"] if k.startswith(day))
    return np.array([p["T2M"][k] for k in ks]), np.array([p["RH2M"][k] for k in ks])
dT, dRH = power("../report/data/delhi_power.json", "20240528"); bT, bRH = power("../report/data/blr_power.json", "20240429"); hrs = np.arange(24)
R["weather"] = dict(delhi=[float(dT.min()), float(dT.max()), float(dRH.min()), float(dRH.max())], blr=[float(bT.min()), float(bT.max()), float(bRH.min()), float(bRH.max())])
fig, ax = plt.subplots(figsize=(COL, 1.8)); ax2 = ax.twinx()
ax.plot(hrs, dT, "o-", ms=2.2, color=C2, label="Delhi T"); ax.plot(hrs, bT, "s-", ms=2.2, color=C4, label="Bengaluru T")
ax2.plot(hrs, dRH, "o:", ms=2, color=C2, alpha=0.7, label="Delhi RH"); ax2.plot(hrs, bRH, "s:", ms=2, color=C4, alpha=0.7, label="Bengaluru RH")
ax.set_xlabel("Local hour"); ax.set_ylabel("Temperature ($^\\circ$C)"); ax2.set_ylabel("RH (%)"); ax2.grid(False); ax2.spines["right"].set_visible(True)
h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels(); ax.legend(h1 + h2, l1 + l2, fontsize=6, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=4, frameon=False); ax.set_xticks(range(0, 24, 4))
save(fig, "weather")

def replay(prof, k, lo=20.0, hi=45.0, rate=0.5 / 60):
    dur = 24 * 3600 / k; tt = np.arange(0, dur, 1.0); raw = np.interp(tt * k / 3600, hrs, prof)
    clamp = np.clip(raw, lo, hi); sp = clamp.copy(); sp[0] = P["Tamb"]
    for i in range(1, len(sp)): sp[i] = sp[i - 1] + np.clip(clamp[i] - sp[i - 1], -rate, rate)
    y = chamber(sp); w = tt > min(1800, dur * 0.1)
    return tt, raw, clamp, sp, y, float(np.sqrt(np.mean((y[w] - clamp[w]) ** 2))), float(np.sqrt(np.mean((y[w] - raw[w]) ** 2)))
ks = [1, 2, 3, 4, 6, 8, 12, 16, 24]; R["replay"] = {}
for name, prof in [("delhi", dT), ("blr", bT)]:
    R["replay"][name] = {str(k): [round(v, 2) for v in replay(prof, k)[5:]] for k in ks}
# analytic lag estimate: e_rms ~ tau_eff * rms(dT/dt) in chamber time, tau_eff = C*Rth
for name, prof in [("delhi", dT), ("blr", bT)]:
    slope = np.diff(np.clip(prof, 20, 45)) / 3600.0
    R["replay"][name + "_lag_model"] = {str(k): round(float(P["C"] * P["Rth"] * k * np.sqrt(np.mean(slope ** 2))), 2) for k in ks}
fig, ax = plt.subplots(figsize=(COL, 1.85))
for name, col, mk in [("delhi", C2, "o"), ("blr", C4, "s")]:
    ax.plot(ks, [R["replay"][name][str(k)][0] for k in ks], marker=mk, ms=3, color=col, label=f"{'Delhi' if name=='delhi' else 'Bengaluru'}, simulated")
    ax.plot(ks, [R["replay"][name + "_lag_model"][str(k)] for k in ks], ls="--", color=col, lw=0.8, label="first-order lag estimate")
ax.axhline(1.0, color="k", lw=0.6, ls=":"); ax.set_xscale("log"); ax.set_xticks(ks); ax.set_xticklabels(ks)
ax.set_xlabel("Time compression factor $k$"); ax.set_ylabel("RMS tracking error (K)"); ax.legend(fontsize=6); save(fig, "replay_k")
tt, raw, clamp, spd, y4, *_ = replay(dT, 4)
fig, ax = plt.subplots(figsize=(COL, 1.8))
ax.plot(tt / 60, raw, color=GR, ls=":", label="Recorded (compressed)"); ax.plot(tt / 60, spd, "k--", lw=0.8, label="Safe setpoint"); ax.plot(tt / 60, y4, color=C1, label="Chamber air")
ax.set_xlabel("Chamber time (min)"); ax.set_ylabel("Temperature ($^\\circ$C)"); ax.legend(fontsize=6, loc="lower center"); save(fig, "replay_trace")

# 5. internal-resistance estimation from the load step
R0, R1, tau1, I = 0.045, 0.020, 30.0, 0.40
tds = np.logspace(-2, 1, 30); fig, ax = plt.subplots(figsize=(COL, 1.85)); R["ir"] = {}
ax.plot(tds * 1000, (R0 + R1 * (1 - np.exp(-tds / tau1))) * 1000, "k", lw=0.9, label="Expected estimate (noise free)")
for sv, col in [(1e-3, C3), (3e-3, C1), (8e-3, C2)]:
    est = (I * (R0 + R1 * (1 - np.exp(-tds[:, None] / tau1))) + rng.normal(0, sv * np.sqrt(2), (len(tds), 400))) / I
    ax.fill_between(tds * 1000, (est.mean(1) - est.std(1)) * 1000, (est.mean(1) + est.std(1)) * 1000, color=col, alpha=0.18, label=f"$\\pm$1$\\sigma$, voltage noise {sv*1000:.0f} mV")
    R["ir"][f"{sv*1000:.0f}mV"] = dict(sigma_mohm=round(float(sv * np.sqrt(2) / I * 1000), 1))
ax.axhline(R0 * 1000, color=GR, ls=":", lw=0.8); ax.set_xscale("log"); ax.set_xlabel("Delay of first sample after switch-on (ms)"); ax.set_ylabel("Estimated $R_0$ (m$\\Omega$)"); ax.legend(fontsize=6, loc="upper left"); ax.set_ylim(0, 110)
save(fig, "ir_bias")
dR = (R0 - R0 * np.exp(1800 * (1 / 313.15 - 1 / 298.15)))  # change 25 to 40 C
R["ir"]["bias_100ms_mohm"] = round(float(R1 * (1 - np.exp(-0.1 / tau1)) * 1000), 2)
R["ir"]["bias_1s_mohm"] = round(float(R1 * (1 - np.exp(-1.0 / tau1)) * 1000), 2)
R["ir"]["dR_25_40_mohm"] = round(float(dR * 1000), 1)
for sv in (3e-3, 8e-3):  # pulses needed so that 2 sigma of the mean < dR/2
    s1 = sv * np.sqrt(2) / I; R["ir"][f"pulses_{sv*1000:.0f}mV"] = int(np.ceil((2 * s1 / (dR / 2)) ** 2))

# 6. thermal fingerprint: naive step fit vs input-aware regression
tauc = 480.0; t6 = np.arange(0, 5400, 1.0); sp6 = np.where(t6 < 300, 30.0, 35.0)
def air_resp():
    y = chamber(np.where(t6 < 300, 30.0, 35.0), Tamb=24.0)  # pre-heated start handled below
    return y
# simulate air from equilibrium at 30 C by starting PID loop from 30
P_save = P["Tamb"]
def chamber_from(T0, sp):
    y = chamber(sp, Tamb=P["Tamb"]); return y
air = np.empty_like(t6); air[:] = 30.0
# closed-loop air response to a 30 -> 35 C step (shifted model run, holding 30 first)
base = chamber(np.concatenate([np.full(3600, 30.0), sp6]))[3600:]
air = base
naive, aware = [], []
for rep in range(150):
    Tc = np.empty_like(t6); Tc[0] = air[0]
    for i in range(1, len(t6)): Tc[i] = Tc[i - 1] + (air[i - 1] - Tc[i - 1]) / tauc
    q = np.round((Tc + rng.normal(0, 0.03, len(Tc))) / 0.0625) * 0.0625  # DS18B20 12-bit
    qa = air + rng.normal(0, 0.1, len(air))
    s = slice(0, len(t6), 2); ts, ys, ya = t6[s], q[s], qa[s]
    f = lambda tt, T0, dT, tau, t0=300.0: T0 + dT * (1 - np.exp(-np.clip(tt - t0, 0, None) / tau))
    try: naive.append(curve_fit(f, ts, ys, p0=[30, 5, 400], maxfev=4000)[0][2])
    except RuntimeError: pass
    # input-aware: discrete first-order model Tc[k+1]-Tc[k] = (Ta[k]-Tc[k]) * h/tau  -> least squares, smoothed derivative
    h = 2.0; w = 15
    yk = np.convolve(ys, np.ones(w) / w, mode="valid"); ak = np.convolve(ya, np.ones(w) / w, mode="valid")
    dy = (yk[2:] - yk[:-2]) / (2 * h); x = (ak - yk)[1:-1]
    aware.append(float(np.dot(x, x) / np.dot(x, dy)))
naive, aware = np.array(naive), np.array(aware)
R["fingerprint"] = dict(true_min=tauc / 60, naive_mean=round(float(naive.mean() / 60), 2), naive_std=round(float(naive.std() / 60), 2),
                        aware_mean=round(float(aware.mean() / 60), 2), aware_std=round(float(aware.std() / 60), 2))
fig, axs = plt.subplots(1, 2, figsize=(COL, 1.6), gridspec_kw=dict(width_ratios=[1.5, 1]))
Tc = np.empty_like(t6); Tc[0] = air[0]
for i in range(1, len(t6)): Tc[i] = Tc[i - 1] + (air[i - 1] - Tc[i - 1]) / tauc
axs[0].plot(t6 / 60, sp6, "k--", lw=0.7, label="Setpoint"); axs[0].plot(t6 / 60, air, color=C1, label="Air"); axs[0].plot(t6 / 60, Tc, color=C2, label="Cell surface")
axs[0].set_xlabel("Time (min)"); axs[0].set_ylabel("$^\\circ$C"); axs[0].legend(fontsize=6, loc="lower right")
axs[1].bar([0, 1], [naive.mean() / 60, aware.mean() / 60], yerr=[naive.std() / 60, aware.std() / 60], color=[C4, C1], width=0.6, capsize=2)
axs[1].axhline(tauc / 60, color="k", lw=0.8, ls="--"); axs[1].text(1.45, tauc / 60 + 0.4, "true", fontsize=6, ha="right"); axs[1].set_xticks([0, 1]); axs[1].set_xticklabels(["Step\nfit", "Input-\naware"]); axs[1].set_ylabel("Estimated $\\tau_c$ (min)")
fig.tight_layout(w_pad=0.5); save(fig, "fingerprint")

# 7. anomaly detection Monte Carlo (residual rule)
def residual_runs(n, dur, sig, rf, tf, Iload=0.37, drift=3e-3, tau_d=600.0):
    tt = np.arange(dur); eps = rng.normal(0, sig, (n, dur)); d = np.zeros((n, dur)); a = np.exp(-1 / tau_d)
    xi = rng.normal(0, drift * np.sqrt(1 - a * a), (n, dur))
    for i in range(1, dur): d[:, i] = a * d[:, i - 1] + xi[:, i]
    r = eps + d
    if rf > 0: r[:, tf:] -= Iload * rf
    return r
def detect(r, base=(600, 3600), win=30, ksig=3.0):
    mu = r[:, base[0]:base[1]].mean(1, keepdims=True); sd = r[:, base[0]:base[1]].std(1, keepdims=True)
    m = np.apply_along_axis(lambda x: np.convolve(x, np.ones(win) / win, mode="full")[:len(x)], 1, r)
    return m < (mu - ksig * sd)
dur, tf, nrun = 7200, 5400, 200; sigs, rfs = [3e-3, 6e-3, 10e-3], [0.01, 0.02, 0.04, 0.06, 0.10]
R["anomaly"] = {}; Pd = np.zeros((len(sigs), len(rfs))); FAR = []
for i, sg in enumerate(sigs):
    al = detect(residual_runs(nrun, dur, sg, 0, tf)); FAR.append(float(al[:, 3600:].any(1).mean()))  # any false alarm in 1 h
    for j, rf in enumerate(rfs):
        al = detect(residual_runs(nrun, dur, sg, rf, tf)); hit = al[:, tf:tf + 120].any(1); Pd[i, j] = hit.mean()
R["anomaly"]["Pd"] = Pd.round(3).tolist(); R["anomaly"]["FAR_per_h"] = [round(v, 3) for v in FAR]
fig, ax = plt.subplots(figsize=(COL, 1.8))
for i, (sg, col) in enumerate(zip(sigs, [C3, C1, C2])):
    ax.plot(np.array(rfs) * 1000, Pd[i], "o-", ms=3, color=col, label=f"noise {sg*1000:.0f} mV, false alarm {FAR[i]*100:.0f} %/h")
ax.set_xlabel("Injected contact resistance (m$\\Omega$)"); ax.set_ylabel("Detection within 120 s"); ax.set_ylim(-0.03, 1.03); ax.legend(fontsize=6, loc="lower right")
save(fig, "anomaly")

# 8. diagrams to vector pdf
for d in ["block_diagram", "state_diagram"]:
    subprocess.run(["dot", "-Tpdf", f"../report/figs/{d}.dot", "-o", f"figs/{d}.pdf"], check=True)
json.dump(R, open("results.json", "w"), indent=1)
print(json.dumps(R, indent=1))
