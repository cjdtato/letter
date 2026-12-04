"""Synthesizes a soft solo-piano loop (public-domain Canon-in-D chord
progression) and writes public/music.mp3.  Needs numpy, scipy, ffmpeg.
Usage: python tools/make_piano.py public/music.mp3"""
import sys, subprocess, numpy as np
from scipy.signal import fftconvolve, butter, lfilter
from scipy.io import wavfile

SR = 44100
BPM = 60                    # slow and tender
BEAT = 60 / BPM
BAR = 4 * BEAT
rng = np.random.default_rng(7)

def hz(m): return 440.0 * 2 ** ((m - 69) / 12)
NOTE = {'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}
def midi(n):                # 'F#4' -> 66
    s = NOTE[n[0]]; i = 1
    while n[i] in '#b': s += 1 if n[i] == '#' else -1; i += 1
    return 12 * (int(n[i:]) + 1) + s

def piano(m, dur, vel):
    f0 = hz(m)
    n = int((dur + 3.0) * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    base = 3.2 * (0.6 + 0.4 * 2 ** (-(m - 40) / 24))     # lower notes ring longer
    for det in (-0.6, 0.0, 0.7):                          # 3 slightly detuned strings
        for k in range(1, 14):
            f = k * f0 * np.sqrt(1 + 0.0004 * k * k) * 2 ** (det / 1200)
            if f > 12000: break
            a = 1.0 / k ** 1.35
            if k in (2, 3): a *= 1.15
            tau = base / (1 + 0.55 * k)
            out += a * np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28)) * np.exp(-t / tau)
    atk = np.minimum(1, t / 0.004)
    out *= atk
    # hammer thump
    th = rng.normal(0, 1, n) * np.exp(-t / 0.012) * 0.05
    out += th
    # release when the key is let go
    rel = np.where(t > dur, np.exp(-(t - dur) / 0.35), 1.0)
    out *= rel
    # brighter when louder
    b, a_ = butter(1, min(0.45, (1800 + 5000 * vel) / (SR / 2)))
    out = lfilter(b, a_, out)
    return out * vel / 3.0

CH = [  # (bass, chord tones for arpeggio low->high, melody note)
 ('D2','D3', ['A3','D4','F#4','A4'],'F#5'),
 ('A1','A2', ['A3','C#4','E4','A4'],'E5'),
 ('B1','B2', ['B3','D4','F#4','B4'],'D5'),
 ('F#1','F#2',['A3','C#4','F#4','A4'],'C#5'),
 ('G1','G2', ['B3','D4','G4','B4'],'B4'),
 ('D2','D3', ['A3','D4','F#4','A4'],'A4'),
 ('G1','G2', ['B3','D4','G4','B4'],'B4'),
 ('A1','A2', ['A3','C#4','E4','A4'],'C#5'),
]
CYCLES = 2
L = int(len(CH) * 2 * BAR * CYCLES * SR)
buf = np.zeros((L + 6 * SR, 2))

def put(m, start, dur, vel, pan=0.5):
    s = piano(m, dur, vel)
    i = int((start + rng.normal(0, 0.008)) * SR)
    i = max(i, 0)
    e = min(len(buf), i + len(s)); s = s[:e - i]
    buf[i:e, 0] += s * (1 - pan); buf[i:e, 1] += s * pan

pat = [0, 1, 2, 3, 2, 1, 2, 1]       # eighth-note arpeggio shape
for cyc in range(CYCLES):
    for ci, (b1, b2, tones, mel) in enumerate(CH):
        t0 = (cyc * len(CH) + ci) * 2 * BAR
        for bar in range(2):
            tb = t0 + bar * BAR
            put(midi(b1), tb, BAR * 1.0, 0.85, 0.35)
            put(midi(b2), tb + 2 * BEAT, BAR * .5, 0.5, 0.4)
            for j, p in enumerate(pat):
                v = (0.42 if j % 2 == 0 else 0.3) * (0.9 + 0.2 * rng.random())
                m = midi(tones[p])
                put(m, tb + j * BEAT / 2, BEAT * 1.6, v, 0.35 + 0.3 * (p / 3))
            if cyc == 1:             # second time round, the melody sings on top
                put(midi(mel), tb, BAR * (0.95 if bar == 0 else .9), 0.62, 0.6)
                if bar == 1: put(midi(mel) + (0), tb + 2 * BEAT, 2 * BEAT, 0.5, 0.6)
# final cycle melody on cycle 0 is just a soft top note once per chord
for ci, (_, _, _, mel) in enumerate(CH):
    put(midi(mel), ci * 2 * BAR, BAR * 1.9, 0.4, 0.62)

# reverb (synthetic hall)
n = int(2.6 * SR); tt = np.arange(n) / SR
ir = rng.normal(0, 1, (n, 2)) * np.exp(-tt / 0.7)[:, None]
b, a = butter(2, 5000 / (SR / 2)); ir = lfilter(b, a, ir, axis=0); ir[0] = 0
wet = np.stack([fftconvolve(buf[:, c], ir[:, c])[:len(buf)] for c in range(2)], 1)
mix = buf + 0.045 * wet
# seamless loop: fold the tail back onto the start
tail = mix[L:]; mix = mix[:L].copy(); mix[:len(tail)] += tail[:L]
mix /= np.abs(mix).max() / 0.7
wavfile.write('/tmp/piano.wav', SR, (mix * 32767).astype(np.int16))
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', '/tmp/piano.wav',
                '-codec:a', 'libmp3lame', '-b:a', '128k', sys.argv[1]], check=True)
print('wrote', sys.argv[1], round(L / SR), 'seconds')
