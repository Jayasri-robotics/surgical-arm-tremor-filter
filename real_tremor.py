"""Fixed vs adaptive notch on real essential tremor accelerometry (posture condition).
Data: Zenodo record 19130599, CC BY 4.0."""
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.io import loadmat
from scipy.signal import butter, sosfiltfilt, resample_poly

FS = 100

def biquad(x, s, b, a):
    y = (b[0]*x + b[1]*s[0] + b[2]*s[1] - a[1]*s[2] - a[2]*s[3]) / a[0]
    s[:] = [x, s[0], y, s[2]]
    return y

def coef(kind, f, q):
    w = 2*np.pi*f/FS
    al, c = np.sin(w)/(2*q), np.cos(w)
    b = (1, -2*c, 1) if kind == "notch" else ((1+c)/2, -(1+c), (1+c)/2)
    return b, (1+al, -2*c, 1-al)

def fixed_notch(x, f0):
    s, co = [0.0]*4, coef("notch", f0, 1.5)
    return np.array([biquad(v, s, *co) for v in x])

def adaptive_notch(x, f=6.0):
    s, hs = [0.0]*4, [0.0]*4
    hp = coef("high", 3.0, 0.707)
    last, prev, out = None, 0.0, []
    for i, v in enumerate(x):
        h = biquad(v, hs, *hp)
        if i and prev < 0 <= h:
            cross = (i - 1 + prev/(prev - h)) / FS
            if last is not None and 3 < 1/(cross - last) < 15:
                f += 0.3*(1/(cross - last) - f)
            last = cross
        prev = h
        out.append(biquad(v, s, *coef("notch", f, 1.5)))
    return np.array(out)

band = butter(4, [3, 15], "bandpass", fs=FS, output="sos")

def tremor_rms(y):
    return np.sqrt(np.mean(sosfiltfilt(band, y)[5*FS:]**2))

def prepare(sig, fs):
    a = np.asarray(sig, float)
    if a.ndim == 2:
        if a.shape[0] < a.shape[1]:
            a = a.T
        a = a[:, np.argmax(a.std(axis=0))]   # strongest axis
    a = resample_poly(a, FS, int(fs))
    return a - a.mean()

methods = {"Fixed 8.5 Hz": lambda x: fixed_notch(x, 8.5),
           "Fixed 6 Hz": lambda x: fixed_notch(x, 6.0),
           "Adaptive": adaptive_notch}

records = loadmat("acc_signal_database.mat", simplify_cells=True)["acc_signal_database"]
results = {name: [] for name in methods}
example = None
for r in records:
    x = prepare(r["posture"], r["Fs"])
    if len(x) < 15*FS:
        continue
    before = tremor_rms(x)
    for name, f in methods.items():
        y = f(x)
        results[name].append(100*(1 - tremor_rms(y)/before))
        if name == "Adaptive" and example is None:
            example = (x, y)

n = len(results["Adaptive"])
print(f"Recordings used: {n}")
for name, v in results.items():
    q1, med, q3 = np.percentile(v, [25, 50, 75])
    print(f"{name:14s} median reduction {med:5.1f}%  (middle half {q1:.1f} to {q3:.1f}%)")

fig, ax = plt.subplots(2, 1, figsize=(10, 7))
t = np.arange(len(example[0]))/FS
ax[0].plot(t, example[0], label="recorded", linewidth=0.8)
ax[0].plot(t, example[1], label="adaptive notch", linewidth=0.8)
ax[0].set_xlim(10, 15); ax[0].set_xlabel("time (s)"); ax[0].set_ylabel("acceleration"); ax[0].legend()
ax[1].boxplot(list(results.values()))
ax[1].set_xticklabels(list(results))
ax[1].set_ylabel("tremor band reduction (%)")
fig.suptitle(f"Real essential tremor, posture, {n} recordings")
fig.tight_layout()
fig.savefig("real_tremor.png", dpi=120)
