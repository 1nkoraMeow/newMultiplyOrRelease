"""Synth soundtrack for the Multiply or Release? promo.

60.0 s, 120 BPM (1 beat = 0.5 s), A minor.  Everything generated with numpy:
no samples, no external audio assets - same spirit as the project itself.
"""
import numpy as np
import wave
import os

SR = 48000
DUR = 60.0
N = int(SR * DUR)
BEAT = 0.5
BAR = 2.0

rng = np.random.default_rng(20261121)

# ---------------------------------------------------------------- dsp helpers
def idx(t):
    return int(round(t * SR))


def lp(x, cutoff, order=4):
    n = len(x)
    nfft = 1 << int(np.ceil(np.log2(n)))
    X = np.fft.rfft(x, nfft)
    f = np.fft.rfftfreq(nfft, 1 / SR)
    return np.fft.irfft(X / (1.0 + (f / cutoff) ** (2 * order)), nfft)[:n]


def hp(x, cutoff, order=4):
    n = len(x)
    nfft = 1 << int(np.ceil(np.log2(n)))
    X = np.fft.rfft(x, nfft)
    f = np.fft.rfftfreq(nfft, 1 / SR)
    return np.fft.irfft(X * (1 - 1.0 / (1.0 + (f / cutoff) ** (2 * order))), nfft)[:n]


def fade(x, a=0.005, r=0.02):
    n = len(x)
    na, nr = max(1, int(a * SR)), max(1, int(r * SR))
    e = np.ones(n)
    e[:na] = np.linspace(0, 1, na)
    e[-nr:] *= np.linspace(1, 0, nr)
    return x * e


def saw(freq, n, detune=0.0):
    t = np.arange(n) / SR
    return 2 * ((freq * (1 + detune) * t) % 1.0) - 1


def add(bus, sig, t0, gain=1.0, pan=0.0):
    i = idx(t0)
    if i >= N:
        return
    if i < 0:
        sig = sig[-i:]
        i = 0
    m = min(len(sig), N - i)
    if m <= 0:
        return
    ang = (pan + 1) * np.pi / 4
    s = sig[:m] * gain
    bus[0][i:i + m] += s * np.cos(ang)
    bus[1][i:i + m] += s * np.sin(ang)


def bus():
    return [np.zeros(N), np.zeros(N)]


# ---------------------------------------------------------------- instruments
def kick(g=1.0):
    n = int(0.45 * SR)
    t = np.arange(n) / SR
    f = 45 + 115 * np.exp(-t * 38)
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-t * 6.5)
    click = hp(rng.standard_normal(n), 1800) * np.exp(-t * 260) * 0.25
    return fade(np.tanh((body + click) * 2.2)) * g


def subh(freq=55.0, dur=0.55, g=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = np.sin(2 * np.pi * freq * t) * np.exp(-t * 3.0)
    s += 0.3 * np.sin(2 * np.pi * freq * 2 * t) * np.exp(-t * 5.0)
    return fade(np.tanh(s * 1.5)) * g


def hat(g=1.0, dur=0.05):
    n = int(dur * SR)
    t = np.arange(n) / SR
    return fade(hp(rng.standard_normal(n), 6500) * np.exp(-t * 55), 0.001, 0.01) * g


def clap(g=1.0):
    n = int(0.25 * SR)
    t = np.arange(n) / SR
    band = hp(lp(rng.standard_normal(n), 5000), 800)
    burst = np.zeros(n)
    for k, off in enumerate((0.0, 0.013, 0.028)):
        j = idx(off)
        burst[j:] += np.exp(-(t[:n - j]) * (55 - k * 10))
    return fade(band * (0.5 * np.exp(-t * 20) + 0.6 * burst)) * g


def pluck(freq, g=1.0, dur=0.5, bright=0.6):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = 0.6 * saw(freq, n) + 0.4 * saw(freq, n, 0.006)
    s = lp(s, 700 + 3000 * bright)
    e = np.exp(-t * (7.0 - 3.0 * bright))
    return fade(s * e, 0.002, 0.03) * g


def stab(freqs, g=1.0, dur=0.35):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = np.zeros(n)
    for f in freqs:
        s += saw(f, n) + saw(f * 1.005, n) * 0.7
    s = lp(s / len(freqs), 2600)
    return fade(s * np.exp(-t * 11)) * g


def pad(freqs, dur, g=1.0, cutoff=1600):
    n = int(dur * SR)
    out = np.zeros(n)
    for f in freqs:
        for det in (-0.008, -0.002, 0.003, 0.009):
            out += saw(f, n, det)
    out = lp(out / (len(freqs) * 4), cutoff)
    a = int(min(0.6, dur * 0.25) * SR)
    r = int(min(0.8, dur * 0.3) * SR)
    e = np.ones(n)
    e[:a] = np.linspace(0, 1, a) ** 0.7
    e[-r:] = np.linspace(1, 0, r) ** 1.5
    return out * e * g


def boom(g=1.0):
    n = int(1.4 * SR)
    t = np.arange(n) / SR
    f = 32 + 70 * np.exp(-t * 7)
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(ph) * np.exp(-t * 2.6)
    s += hp(rng.standard_normal(n), 200) * np.exp(-t * 16) * 0.12
    return fade(np.tanh(s * 1.6)) * g


def riser(dur=1.0, g=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    noise = rng.standard_normal(n)
    out = np.zeros(n)
    for k, fc in enumerate((700, 1800, 5000)):
        out += hp(lp(noise, fc * 1.4), fc * 0.7) * (t / dur) ** (2 + k)
    out *= np.exp(-((t - dur) ** 2) / (2 * (dur * 0.15) ** 2))
    return fade(out, 0.01, 0.05) * g


def whoosh(dur=0.5, g=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = lp(rng.standard_normal(n), 3000) * np.sin(np.pi * t / dur) ** 2
    return fade(out, 0.01, 0.05) * g


def tick(g=1.0):
    n = int(0.02 * SR)
    t = np.arange(n) / SR
    return fade(hp(rng.standard_normal(n), 4000) * np.exp(-t * 400)) * g


# ---------------------------------------------------------------- arrangement
CHORDS = [
    (110.00, [220.00, 261.63, 329.63]),   # Am
    (87.31, [174.61, 220.00, 261.63]),    # F
    (65.41, [196.00, 261.63, 329.63]),    # C
    (98.00, [196.00, 246.94, 293.66]),    # G
]
ARP = [440.00, 523.25, 659.25, 880.00, 659.25, 523.25, 783.99, 587.33]

drums, bassb, padb, arpb, fxb = bus(), bus(), bus(), bus(), bus()
kick_times = []


def chord_at(tt):
    return CHORDS[int(tt // 4.0) % 4]


def section(t0, t1, energy=1.0, arp=True, drums_on=True, stabs=True):
    t = t0
    while t < t1 - 1e-6:
        beat_in_bar = (t - t0) % BAR
        root, notes = chord_at(t)
        on_kick = beat_in_bar < 1e-6 or abs(beat_in_bar - 1.0) < 1e-6
        if drums_on and on_kick:
            add(drums, kick(0.95), t, energy)
            kick_times.append(t)
            add(bassb, subh(root, 0.5, 0.9), t, energy)
        if drums_on and (abs(beat_in_bar - 0.5) < 1e-6 or abs(beat_in_bar - 1.5) < 1e-6):
            add(drums, clap(0.5), t, energy, -0.06)
        if drums_on and abs((t - t0) % 0.5) < 1e-6:
            add(drums, hat(0.3 if int(t / 0.5) % 2 else 0.18), t, energy, 0.22)
        # off-beat bass 8ths
        if drums_on and abs((t * 2) % 1.0) < 1e-6:
            add(bassb, subh(root * 2, 0.22, 0.45), t, energy)
        if arp:
            add(arpb, pluck(ARP[int(round(t / (BEAT / 2))) % len(ARP)], 0.7, 0.3,
                            bright=0.75 if int(t * 8) % 4 else 1.0),
                t, energy, -0.3 + 0.55 * ((int(t * 8) % 4) / 3))
        if stabs and abs(beat_in_bar - 1.5) < 1e-6:
            add(padb, stab(notes, 0.55, 0.3), t, energy, 0.1)
        t += BEAT / 2
    # sustained pads per 4 s
    t = t0
    while t < t1 - 1e-6:
        root, notes = chord_at(t)
        add(padb, pad(notes, min(4.6, t1 - t + 0.6), 1.0, cutoff=1500), t, energy)
        t += 4.0


# intro 0-5
add(padb, pad(CHORDS[0][1], 6.0, 1.15, cutoff=900), 0.0)
add(bassb, subh(55, 5.8, 0.55), 0.0)
add(fxb, riser(3.4, 0.5), 0.0)
add(fxb, whoosh(0.8, 0.55), 4.1)
add(fxb, boom(0.7), 4.7)

# 5-10 sparkle
add(padb, pad(CHORDS[1][1], 5.8, 0.95, cutoff=1200), 5.0)
for k in range(10):
    add(arpb, pluck(ARP[k % len(ARP)] * 2, 0.45, 0.45, 0.9), 5.0 + k * 0.5, 1.0,
        0.35 if k % 2 else -0.2)
add(fxb, riser(0.7, 0.34), 9.3)
add(fxb, whoosh(0.6, 0.7), 9.45)

section(10.0, 33.5, 1.0)
section(41.0, 51.0, 1.05)
section(51.0, 55.9, 1.12)   # montage: keep the energy up through the fast cuts

# break 33.5-41
add(padb, pad(CHORDS[2][1], 8.4, 0.9, cutoff=850), 33.5)
for k in range(8):
    tt = 33.5 + k * 1.0
    if k % 2 == 0:
        add(drums, kick(0.5), tt, 0.7)
        kick_times.append(tt)
        add(bassb, subh(chord_at(tt)[0] * 0.5, 0.7, 0.7), tt, 0.85)
    add(fxb, tick(0.05), tt + 0.5, 1.0, 0.4)
add(fxb, riser(1.3, 0.5), 39.6)
add(fxb, whoosh(0.6, 0.7), 40.3)

# shimmer 46-51
for k in range(20):
    add(arpb, pluck(ARP[k % len(ARP)] * 4, 0.32, 0.18, 1.0), 46.0 + k * 0.25, 1.0,
        0.55 if k % 2 else -0.45)

# montage hits
for tt in (50.98, 52.6, 54.3, 55.98):
    add(fxb, boom(0.65), tt)
    add(fxb, whoosh(0.4, 0.5), tt - 0.28)
    add(drums, clap(0.45), tt, 1.0)

# outro 56-60
add(padb, pad(CHORDS[0][1], 4.4, 1.1, cutoff=2200), 56.0)
add(bassb, subh(55, 4.2, 0.7), 56.0)
add(fxb, boom(0.75), 56.0)
add(arpb, pluck(880, 0.35, 1.6, 0.35), 57.2, 1.0, -0.3)
add(arpb, pluck(659.25, 0.3, 2.0, 0.3), 58.2, 1.0, 0.3)

# ---------------------------------------------------------------- mix
GAIN = {'drums': 0.62, 'bass': 0.60, 'pad': 0.55, 'arp': 0.42, 'fx': 0.55}

# sidechain duck from kick
duck = np.zeros(N)
for kt in kick_times:
    i = idx(kt)
    m = min(int(0.35 * SR), N - i)
    tt = np.arange(m) / SR
    duck[i:i + m] = np.maximum(duck[i:i + m], np.exp(-tt / 0.12))
duck = np.clip(duck, 0, 1)
duck_gain = 1.0 - 0.30 * duck

padL = padb[0] * GAIN['pad'] * duck_gain
padR = padb[1] * GAIN['pad'] * duck_gain
bassL = bassb[0] * GAIN['bass'] * (1.0 - 0.15 * duck)
bassR = bassb[1] * GAIN['bass'] * (1.0 - 0.15 * duck)

L = drums[0] * GAIN['drums'] + bassL + padL + arpb[0] * GAIN['arp'] + fxb[0] * GAIN['fx']
R = drums[1] * GAIN['drums'] + bassR + padR + arpb[1] * GAIN['arp'] + fxb[1] * GAIN['fx']

# stereo width: 12 ms haas on the pad bus
d = idx(0.012)
padw = padR.copy()
padR = padR * 0.85 + np.concatenate([np.zeros(d), padL[:-d]]) * 0.25
padL = padL * 0.85 + np.concatenate([np.zeros(d), padw[:-d]]) * 0.25
L = drums[0] * GAIN['drums'] + bassL + padL + arpb[0] * GAIN['arp'] + fxb[0] * GAIN['fx']
R = drums[1] * GAIN['drums'] + bassR + padR + arpb[1] * GAIN['arp'] + fxb[1] * GAIN['fx']

# simple glue compressor (zero-phase envelope)
def comp(x, thresh=0.18, ratio=2.6):
    env = np.sqrt(np.maximum(lp(x * x, 18.0, 2), 0.0) + 1e-12)
    g = np.ones_like(x)
    over = env > thresh
    g[over] = (thresh / env[over]) ** (1 - 1 / ratio)
    g = lp(g, 40.0, 2)
    return x * g

L = comp(lp(L, 16000, 2))
R = comp(lp(R, 16000, 2))
L = np.tanh(L * 1.15) * 0.92
R = np.tanh(R * 1.15) * 0.92

mix = np.stack([L, R], axis=1)
fi = idx(0.4)
mix[:fi] *= np.linspace(0, 1, fi)[:, None]
fo = idx(1.8)
mix[-fo:] *= np.linspace(1, 0, fo)[:, None] ** 1.4
mix = mix / np.max(np.abs(mix)) * 0.85
pcm = np.clip(mix * 32767, -32768, 32767).astype('<i2')

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'audio.wav')
with wave.open(out, 'wb') as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())

rms = np.sqrt(np.mean(mix ** 2))
print('wrote', out, 'peak', float(np.max(np.abs(mix))), 'rms', float(rms))
