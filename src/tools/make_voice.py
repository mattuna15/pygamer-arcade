"""Turn spoken clips into the arcade's 1980s speech-chip voice.

  python src/tools/make_voice.py FOLDER_OF_CLIPS [--pitch HZ] [--out FOLDER]

Each FOLDER/name.* becomes src/board/voice/name.wav. The recording only
supplies the words: it is boiled down to what a speech chip of the day (the
BBC Micro's TMS5220, say) would have stored, ten coarse filter settings, a
loudness and "buzz or hiss" every 25 ms, and then spoken again with a flat
buzzing voice. The result is 8 kHz, 8-bit, with both channels the same
because the PyGamer plays a mono file in the left ear only.

Needs ffmpeg on the PATH. The Space Battle source clips were made with
ElevenLabs.
"""
import argparse
import array
import math
import os
import random
import subprocess
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "board", "voice")

RATE = 8000
FRAME = 200              # 25 ms, as the speech chips used
WINDOW = 240
STEPS = 8                # settings glide to the next frame in this many steps
ORDER = 10
BITS = (7, 7, 6, 6, 5, 5, 5, 5, 4, 4)   # how finely each setting is stored
PITCH = 105.0            # one flat note, like a monster in an arcade
EMPHASIS = 0.9

TRIM = "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.02"
FILTERS = ",".join((TRIM, "areverse", TRIM, "areverse", "highpass=f=120"))


def load(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-af", FILTERS,
                          "-ac", "1", "-ar", str(RATE), "-f", "s16le", "-"],
                         check=True, capture_output=True).stdout
    return [v / 32768.0 for v in array.array("h", raw)]


def quantise(k, bits):
    levels = (1 << bits) - 1
    k = min(max(k, -0.97), 0.97)
    return round((k + 0.97) / 1.94 * levels) / levels * 1.94 - 0.97


def reflection(r):
    """Levinson-Durbin: (reflection coefficients, error power)."""
    a = [0.0] * (ORDER + 1)
    err = r[0]
    ks = [0.0] * ORDER
    for i in range(1, ORDER + 1):
        if err <= 1e-12:
            break
        k = -(r[i] + sum(a[j] * r[i - j] for j in range(1, i))) / err
        ks[i - 1] = k
        a = [a[j] + k * a[i - j] if 0 < j < i else a[j] for j in range(ORDER + 1)]
        a[i] = k
        err *= 1.0 - k * k
    return ks, max(err, 0.0)


def is_voiced(chunk):
    """Does this stretch repeat itself like a vowel (and not hiss)?"""
    mean = sum(chunk) / len(chunk)
    x = [v - mean for v in chunk]
    best = 0.0
    for lag in range(RATE // 400, RATE // 60):
        a = x[:-lag]
        b = x[lag:]
        den = math.sqrt(sum(v * v for v in a) * sum(v * v for v in b))
        if den > 0:
            best = max(best, sum(p * q for p, q in zip(a, b)) / den)
    return best > 0.4


def analyse(x):
    """[(settings, loudness, voiced)] for each frame."""
    emph = [x[0]] + [x[i] - EMPHASIS * x[i - 1] for i in range(1, len(x))]
    window = [0.54 - 0.46 * math.cos(2 * math.pi * i / (WINDOW - 1))
              for i in range(WINDOW)]
    power = sum(w * w for w in window)
    frames = []
    for start in range(0, len(x), FRAME):
        seg = emph[start:start + WINDOW]
        seg += [0.0] * (WINDOW - len(seg))
        s = [v * w for v, w in zip(seg, window)]
        r = [sum(s[i] * s[i - lag] for i in range(lag, WINDOW))
             for lag in range(ORDER + 1)]
        ks, err = reflection(r)
        pitch_chunk = x[start:start + 2 * FRAME]
        voiced = len(pitch_chunk) > FRAME and is_voiced(pitch_chunk)
        ks = [quantise(k, b) for k, b in zip(ks, BITS)]
        frames.append((ks, math.sqrt(err / power), voiced))
    return frames


def synthesise(frames, pitch):
    random.seed(1981)
    period = int(RATE / pitch)
    state = [0.0] * (ORDER + 1)
    out = []
    phase = 0
    last = 0.0
    prev = frames[0]
    for frame in frames:
        ks0, gain0, voiced0 = prev
        ks1, gain1, voiced1 = frame
        for n in range(FRAME):
            if voiced0 == voiced1:       # glide, except between buzz and hiss
                t = (n * STEPS // FRAME + 1) / STEPS
                ks = [a + (b - a) * t for a, b in zip(ks0, ks1)]
                gain = gain0 + (gain1 - gain0) * t
            else:
                ks, gain = ks1, gain1
            if voiced1:
                # one sharp click per pitch period: the buzz
                e = math.sqrt(period) if phase % period == 0 else 0.0
            else:
                e = random.choice((-1.0, 1.0))
            phase += 1
            f = e * gain
            for i in range(ORDER - 1, -1, -1):       # lattice filter
                f -= ks[i] * state[i]
                state[i + 1] = state[i] + ks[i] * f
            state[0] = f
            last = f + EMPHASIS * last
            out.append(last)
        prev = frame
    return out


def save(samples, path):
    peak = max(abs(v) for v in samples) or 1.0
    scale = 0.85 / peak
    data = bytearray()
    for v in samples:
        # lift the quiet parts a little: a tiny speaker and 8 bits need it
        s = v * scale
        s = math.copysign(abs(s / 0.85) ** 0.8 * 0.85, s)
        b = min(max(int(round(s * 127)) + 128, 0), 255)
        data += bytes((b, b))
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(1)
        w.setframerate(RATE)
        w.writeframes(bytes(data))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("folder")
    ap.add_argument("--pitch", type=float, default=PITCH)
    ap.add_argument("--out", default=OUT)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    for name in sorted(os.listdir(args.folder)):
        stem = os.path.splitext(name)[0]
        out = os.path.join(args.out, stem + ".wav")
        frames = analyse(load(os.path.join(args.folder, name)))
        save(synthesise(frames, args.pitch), out)
        print(stem, os.path.getsize(out), "bytes")


if __name__ == "__main__":
    main()
