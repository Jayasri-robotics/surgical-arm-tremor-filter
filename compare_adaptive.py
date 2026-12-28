"""Fixed notch vs frequency-tracking notch on simulated tremor that sweeps 6 -> 12 Hz."""
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

FS, T = 100.0, 40.0
t = np.arange(0, T, 1 / FS)

def biquad(x, s, b, a):
    y = (b[0]*x + b[1]*s[0] + b[2]*s[1] - a[1]*s[2] - a[2]*s[3]) / a[0]
    s[:] = [x, s[0], y, s[2]]
    return y

def notch_coef(f, q=1.5):
    w = 2*np.pi*f/FS
    al, c = np.sin(w)/(2*q), np.cos(w)
    return (1, -2*c, 1), (1 + al, -2*c, 1 - al)

def highpass_coef(f, q=0.707):
    w = 2*np.pi*f/FS
    al, c = np.sin(w)/(2*q), np.cos(w)
    return ((1 + c)/2, -(1 + c), (1 + c)/2), (1 + al, -2*c, 1 - al)

def fixed_notch(x, f0=8.5):
    s, coef = [x[0]]*4, notch_coef(f0)
    return np.array([biquad(v, s, *coef) for v in x])

def adaptive_notch(x, f0=8.5):
    """Estimate tremor frequency from zero crossings, then retune the notch."""
    s, hs = [x[0]]*4, [x[0], x[0], 0.0, 0.0]
    hp = highpass_coef(3.0)
    f, last, prev = f0, None, 0.0
    out, freq = [], []
    for i, v in enumerate(x):
        h = biquad(v, hs, *hp)
        if i > 0 and prev < 0 <= h:
            cross = (i - 1 + prev/(prev - h)) / FS
            if last is not None:
                est = 1/(cross - last)
                if 4 < est < 15:
                    f += 0.3*(est - f)
            last = cross
        prev = h
        out.append(biquad(v, s, *notch_coef(f)))
        freq.append(f)
    return np.array(out), np.array(freq)

intended = 0.9 + 0.3*np.sin(2*np.pi*0.2*t)
true_f = 6 + 6*t/T
noise = np.random.default_rng(1).normal(0, 0.002, t.size)
raw = intended + 0.04*np.sin(2*np.pi*np.cumsum(true_f)/FS) + noise
fixed = fixed_notch(raw)
adapt, est_f = adaptive_notch(raw)

skip = int(2*FS)
rms = lambda y: np.degrees(np.sqrt(np.mean((y[skip:] - intended[skip:])**2)))
names = ["No filter", "Fixed notch (8.5 Hz)", "Adaptive notch"]
errors = [rms(raw), rms(fixed), rms(adapt)]
for n, e in zip(names, errors):
    print(f"{n:22s} RMS error: {e:.2f} deg")

fig, ax = plt.subplots(3, 1, figsize=(10, 9))
ax[0].plot(t, true_f, label="true tremor frequency")
ax[0].plot(t, est_f, label="estimated")
ax[0].set_ylabel("Hz"); ax[0].legend()
for y, n in zip((raw, fixed, adapt), names):
    ax[1].plot(t, np.degrees(y - intended), label=n, linewidth=0.8)
ax[1].set_ylabel("error (deg)"); ax[1].set_xlabel("time (s)"); ax[1].legend(loc="upper left")
ax[2].bar(names, errors)
ax[2].set_ylabel("RMS error (deg)")
fig.suptitle("Simulated tremor sweeping 6 to 12 Hz (one joint)")
fig.tight_layout()
fig.savefig("adaptive_comparison.png", dpi=120)
