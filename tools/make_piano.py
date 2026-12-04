"""Synthesizes a slow, tender solo-piano "Happy Birthday" (public-domain
tune, 3/4 waltz feel) and writes public/happy-birthday-v2.mp3.  Needs numpy, scipy, ffmpeg.
Usage: python tools/make_piano.py public/happy-birthday-v2.mp3"""
import sys, subprocess, numpy as np
from scipy.signal import fftconvolve, butter, lfilter
from scipy.io import wavfile

SR = 44100
BPM = 54                    # slow and tender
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


C  = dict(bass=['C2','C3'], tones=['E3','G3','C4'])
G7 = dict(bass=['G1','G2'], tones=['F3','B3','D4'])
F  = dict(bass=['F1','F2'], tones=['A3','C4','F4'])
# Happy Birthday, in 3/4. Each line = 1 pickup beat + 2 bars (7 beats).
# notes: (name, start_beat_in_line, length_in_beats)
LINES = [
 dict(mel=[('G4',0,.75),('G4',.75,.25),('A4',1,1),('G4',2,1),('C5',3,1),('B4',4,3)], bars=[C,G7]),
 dict(mel=[('G4',0,.75),('G4',.75,.25),('A4',1,1),('G4',2,1),('D5',3,1),('C5',4,3)], bars=[G7,C]),
 dict(mel=[('G4',0,.75),('G4',.75,.25),('G5',1,1),('E5',2,1),('C5',3,1),('B4',4,2),('A4',6,1)], bars=[C,G7]),
 dict(mel=[('F5',0,.75),('F5',.75,.25),('E5',1,1),('C5',2,1),('D5',3,1),('C5',4,3)], bars=[C,C], pick=F),
]
PASS = 32                       # 28 beats of tune + a breath
PASSES = 3
TOTAL = PASS * PASSES
L = int(TOTAL * BEAT * SR)
buf = np.zeros((L + 6 * SR, 2))

def put(m, start, dur, vel, pan=0.5):
    s = piano(m, dur, vel)
    i = max(int((start + rng.normal(0, 0.007)) * SR), 0)
    e = min(len(buf), i + len(s)); s = s[:e - i]
    buf[i:e, 0] += s * (1 - pan); buf[i:e, 1] += s * pan

def T(gb):                      # beat -> seconds, easing slower toward the very end
    return (gb + 0.035 * max(0, gb - (TOTAL - 12)) ** 2 * 0.25) * BEAT

for p in range(PASSES):
    for li, ln in enumerate(LINES):
        lb = p * PASS + li * 7                     # global beat of this line's pickup
        if 'pick' in ln:                           # soft F chord under the last line's pickup
            put(midi(ln['pick']['bass'][1]), T(lb), 1.6 * BEAT, 0.35, 0.35)
        for name, st, ln_ in ln['mel']:
            m = midi(name); gb = lb + st
            v = 0.62 + (0.06 if p > 0 else 0) + (0.05 if st == 1 else 0) * (1 if ln_ >= 1 else 0)
            v *= (0.55 if ln_ < 1 else 1.0) if st in (0, .75) else 1.0
            put(m, T(gb), ln_ * BEAT * 1.12, min(v, .82), 0.6)
            if p >= 1 and ln_ >= 1:                # second round: melody doubled an octave down, warm
                put(m - 12, T(gb), ln_ * BEAT * 1.1, 0.30, 0.45)
        for bi, ch in enumerate(ln['bars']):
            mb = lb + 1 + bi * 3                    # downbeat of the bar
            put(midi(ch['bass'][0]), T(mb), 3 * BEAT, 0.8, 0.35)
            put(midi(ch['bass'][1]), T(mb), 3 * BEAT, 0.5, 0.4)
            for beat in (1, 2):                     # waltz "um-pa-pa", gently rolled
                for k, n in enumerate(ch['tones']):
                    put(midi(n), T(mb + beat) + k * 0.035, BEAT * 1.2, 0.26 + 0.05 * (p > 0), 0.4 + 0.1 * k)
            if p == 2:                              # last round: a little shimmer on top
                put(midi(ch['tones'][2]) + 12, T(mb + 1.5), BEAT, 0.18, 0.7)
# closing chord, spread slowly
end = (PASSES - 1) * PASS + 28
for k, n in enumerate(['C2','C3','G3','C4','E4','G4','C5']):
    put(midi(n), T(end) + k * 0.09, 6 * BEAT, 0.5 if k else 0.7, 0.3 + 0.07 * k)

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
