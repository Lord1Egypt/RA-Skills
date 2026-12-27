"""Orbital instruments. Each rack owns its buffers, effects and random generator."""

import numpy as np
from scipy import signal as sp
from scipy.ndimage import maximum_filter1d

SR = 48_000
TAU = np.pi * 2


def hz(m):
    return 440 * 2 ** ((m - 69) / 12)


def wave(t):
    return np.sin(t * TAU)


def grid(d):
    return np.arange(int(d * SR)) / SR


def norm(x):
    return x / max(1e-8, np.std(x))


def fil(x, fc, kind="low", order=2):
    return sp.sosfilt(sp.butter(order, fc, fs=SR, btype=kind, output="sos"), x)


def bp(x, low, high, order=2):
    return fil(fil(x, low, "high", order), high, "low", order)


def env(t, atk, dec):
    return np.minimum(t / atk, 1) * np.exp(-t / dec)


def hold(t, a, b, start=0):
    return np.clip((t - start) / a, 0, 1) * np.clip((t[-1] - t) / b, 0, 1)


class Rack:
    """Five stereo buses with sidechain ducking and one stereo reverb send."""

    def __init__(self, frames, bpm, seed, loop):
        self.frames = frames
        self.beat = 60 / bpm
        self.loop = loop
        self.rng = np.random.default_rng(seed)
        self.drums, self.bass, self.body, self.air, self.reverb, self.fx = np.zeros(
            (6, 2, frames)
        )
        self.side = np.ones(frames)
        self.gain = 1.0

    def noise(self, t, lo, hi):
        return norm(bp(self.rng.standard_normal(len(t)), lo, hi))

    def put(self, buf, x, at, g=1.0, pan=0, send=0):
        """Schedule one instrument, wrapping its tails only on a looping source."""
        i = round(SR * at)
        v = np.asarray(x)
        if v.ndim == 1:
            v = np.stack((v * np.sqrt(1.0 - pan), v * np.sqrt(1.0 + pan)))
        v = v * (g * self.gain)
        if self.loop:
            i %= self.frames
        elif i < 0:
            v = v[:, -i:]
            i = 0
        while i < self.frames and v.shape[1]:
            n = min(self.frames - i, v.shape[1])
            buf[:, i : i + n] += v[:, :n]
            if send:
                self.reverb[:, i : i + n] += v[:, :n] * send
            if not self.loop:
                break
            v = v[:, n:]
            i = 0

    def duck(self, at, m=0.74, length=0.26):
        t = grid(length)
        i = round(at * SR) + np.arange(len(t)) - 60
        depth = min(0.99, m * self.gain)
        gain = 1 - depth * np.clip(t / 0.0011, 0.0, 1.0) * np.exp(
            -np.maximum(t - 0.016, 0) / 0.074
        ) * np.clip((length - t) / 0.048, 0, 1)
        if self.loop:
            np.minimum.at(self.side, i % self.frames, gain)
        else:
            mask = (i >= 0) & (i < self.frames)
            self.side[i[mask]] = np.minimum(self.side[i[mask]], gain[mask])

    def kick(self, at, v=1):
        t = grid(0.37)
        phase = (
            t * 50
            + 117 * 0.029 * (1 - np.exp(-t / 0.029))
            + 356 * 0.003 * (1 - np.exp(-t / 0.003))
        )
        skin = wave(phase) * env(t, 0.0009, 0.123)
        click = self.noise(t, 1600, 9700) * env(t, 0.00022, 0.0065)
        res = wave(phase * 1.996 + 0.08) * env(t, 0.0013, 0.062)
        x = np.tanh(1.98 * skin + 0.34 * res + 0.117 * click) * hold(t, 0.0003, 0.14)
        self.put(self.drums, x, at, 0.79 * v)
        self.duck(at, 0.80 * v)

    def snare(self, at, v=1, ghost=0):
        t = grid(0.42)
        f = 188 * (1 + ghost * 0.16)
        p = t * f + 76 * 0.027 * (1 - np.exp(-t / 0.027))
        wood = wave(p + 0.08) * env(t, 0.0005, 0.049) + 0.48 * wave(p * 1.51) * env(
            t, 0.00022, 0.023
        )
        sizzle = self.noise(t, 4100, 14200) * env(t, 0.0018, 0.067) * 0.23
        rim = self.noise(t, 870, 8300) * env(t, 0.0003, 0.034) * 0.49
        sm = wood * 0.76 + rim + sizzle
        for dx in [0.008, 0.013, 0.0225]:
            sm += (
                np.roll(self.noise(t, 910, 6100) * env(t, 0.0007, 0.033), int(SR * dx))
                * 0.135
            )
        sm = np.tanh(1.55 * sm) * hold(t, 0.0003, 0.08)
        self.put(self.drums, sm, at, 0.55 * v, -0.03, 0.095 * v)
        self.duck(at, 0.34 * v, 0.16)

    def hat(self, at, v=1, pan=0, length=0.031):
        t = grid(min(0.42, length * 9))
        s = self.noise(t, 6800, 14800)
        m = wave(8130 * t + 0.18) * wave(10842 * t) + 0.26 * wave(7555 * t)
        x = (s * 0.69 + m * 0.39) * env(t, 0.00067, length)
        self.put(
            self.drums,
            fil(x, 5500, "high") * hold(t, 0.0006, 0.03),
            at,
            0.087 * v,
            pan,
            0.05,
        )

    def rim(self, at, g=0.4, pan=0.31):
        t = grid(0.084)
        x = (
            0.35 * wave(1564 * t)
            + 0.88 * wave(812 * t)
            + 0.39 * self.noise(t, 2300, 8500)
        ) * env(t, 0.001, 0.012)
        self.put(self.drums, x, at, g * 0.34, pan, 0.16)

    def ride(self, at, vol=0.16):
        t = grid(1.6)
        for k in [-1, 1]:
            sm = self.noise(t, 6300, 16000) * 0.51 + self.noise(t, 3200, 9000) * 0.26
            res = sum(
                wave(f * t + self.rng.uniform()) for f in [6509, 7767, 9021, 11677]
            )
            xx = env(t, 0.022, 0.283) * (sm + 0.038 * res)
            self.put(self.air, xx, at, vol, k * 0.72, 0.18)

    def stab(self, m, at, d, v=1.0, phase=0):
        t = grid(d)
        f = hz(m)
        sweep = (1 - np.exp(-t / 0.033)) * 0.042
        phi = t * f + sweep + phase
        gate = hold(t, 0.009, min(0.071, d * 0.45))
        # In-phase sub. A slow oscillator pair adds the Reese edge in the upper bass.
        lo = wave(phi) + 0.23 * wave(phi * 2 + 0.09) + 0.055 * wave(phi * 3)
        x = np.tanh(lo * 1.2) * gate
        self.put(self.bass, x, at, 0.536 * v)
        for k in [-1, 1]:
            p = t * (f * 2 + 0.39 * k) + 0.002 * wave(t * 3.1) + sweep
            mid = sum(
                ((-1) ** (n + 1)) * wave(p * n + 0.029 * n) / n for n in range(1, 13)
            )
            dry = np.tanh(mid * 1.58 + 0.42 * wave(p + 2.7 * wave(p * 0.5)))
            change = 0.69 + 0.17 * wave(t / self.beat - 0.14) + 0.13 * np.cos(t * 7)
            mid = bp(dry, 109, 900) * gate * change
            mid += bp(dry, 830, 1990) * (0.63 * env(t, 0.005, 0.068) + 0.092) * gate
            # Parallel metallic edge around the bass notes.
            metallic = wave(
                p * 2.013
                + (0.52 + 0.28 * wave(t * 5.5))
                * wave(p * 1.005 + wave(p * 2.66) * 0.34)
            )
            mid += (
                bp(metallic, 236, 2300) * (0.069 + 0.20 * env(t, 0.016, 0.105)) * gate
            )
            self.put(self.body, mid, at, 0.247 * v, k * 0.65, 0.024)

    def ping(self, m, at, v=0.15, pan=0, bright=0, length=1.5):
        t = grid(length)
        f = hz(m)
        x = 0
        for i, (r, h) in enumerate(
            [
                (1, 0.98),
                (2.003, 0.39),
                (3.001, 0.23),
                (4.011, 0.125),
                (5.02, 0.08),
                (7.077, 0.052),
            ]
        ):
            a = 0.0025 + i * 0.00048
            envl = env(t, a, (0.31 + bright * 0.20) / (1 + 0.35 * i))
            x += h * envl * wave(t * f * r + 0.065 * i + 0.006 * np.sin(t * 7 * i))
        x += 0.34 * wave(f * 0.997 * t + 0.004) * env(t, 0.011, 0.59)
        x = bp(x, 172, 3140)
        x += 0.06 * wave(f * 2.003 * t + wave(f * 3 * t) * 0.21) * env(t, 0.001, 0.2)
        x += 0.023 * self.noise(t, 1900, 12000) * env(t, 0.0002, 0.016)
        x *= hold(t, 0.0009, 0.20)
        self.put(self.body, x, at, v * 0.82, pan, 0.318)
        for j in range(1, 4):
            self.put(
                self.air,
                x,
                at + self.beat * 0.75 * j,
                v * 0.42**j,
                (-1) ** j * 0.57,
                0.21,
            )

    def wash(self, notes, at, d, g=0.1):
        t = grid(d + 0.34)
        for k in [-1, 1]:
            s = np.zeros_like(t)
            for m in notes:
                f = hz(m)
                for j in [1, 2, 3, 5]:
                    p = self.rng.random()
                    s += wave(
                        (f * j * (1 + k * 0.002)) * t
                        + p
                        + 0.039 * np.sin(3 * t + 6 * p)
                    ) * (1 / j**1.65)
            x = bp(s, 115, 2140) * hold(t, 0.19, 0.53)
            self.put(self.air, x, at - 0.105, g, k * 0.87, 0.32)

    def riser(self, peak, d, g=1):
        t = grid(d + 0.76)
        dt = t - d
        for k in [-1, 1]:
            swell = np.exp(np.where(dt <= 0, dt / (d * 0.42), -dt / 0.127))
            pp = np.clip(t / d, 0, 1)
            jet = self.noise(t, 530, 3200) * 0.5 + self.noise(t, 6300, 13900) * 0.21
            phi = (
                0.0017 * wave(t * 0.4)
                + np.cumsum((53 * 2 ** (pp * 3.8)) * (1 + k * 0.01)) / SR
            )
            pad = wave(phi * 2 + 0.01) + 0.58 * wave(phi * 2.997 + 0.27)
            x = (jet + 0.13 * pad) * swell * hold(t, 0.18, 0.13)
            self.put(self.fx, x, peak - d, 0.12 * g, k * 0.71, 0.28)

    def down(self, at, v=1):
        t = grid(1.5)
        z = wave(t * 43.65 + 62 * 0.051 * (1 - np.exp(-t / 0.051))) * env(
            t, 0.0008, 0.39
        )
        self.put(self.fx, z * hold(t, 0.001, 0.23), at, 0.218 * v)
        x = self.noise(t, 180, 1800) * env(t, 0.006, 0.192) + 0.79 * self.noise(
            t, 6500, 11000
        ) * env(t, 0.002, 0.071)
        self.put(self.fx, x * hold(t, 0.0007, 0.2), at, 0.105 * v, 0.17, 0.42)

    def click(self, at, vol=0.13, pan=0.4, m=89):
        t = grid(0.123)
        x = 0.39 * self.noise(t, 2170, 11300) * env(t, 0.00052, 0.011) + wave(
            hz(m) * t
        ) * env(t, 0.0009, 0.016)
        self.put(self.air, x, at, vol, pan, 0.30)

    def reese(self, at, mid, d, vol, slide):
        t = grid(d)
        f = hz(mid)
        m = t * f + slide * (np.maximum(t - 0.20, 0)) ** 2
        b = wave(m * 1.015 + 0.01)
        spread = wave(m * 0.994)
        shape = (
            np.tanh(
                3.1
                * wave(
                    m * 2.001 + 0.27 * b + 0.11 * wave(4 * m) + 0.05 * wave(m * 2.38)
                )
            )
            + 0.6 * spread
        )
        moog = bp(shape, 169, 1120)
        vib = 0.6 - 0.4 * wave(t / self.beat - 0.18)
        x = moog * hold(t, 0.07, 0.136) * vib**0.61
        self.put(self.body, x, at, vol, 0.02, 0.10)

    def impact(self, at, m, v=1):
        t = grid(1.38)
        # Downward filtered saw-cone above the sub.
        f0 = hz(m)
        for dr in [-1, 1]:
            phase = (
                (f0 + 0.38 * dr) * t
                + f0 * 0.059 * (1.0 - np.exp(-t / 0.037))
                + 0.29 * wave(t * 1.37)
            )
            tx = wave(phase + 0.17 * wave(phase * 1.001))
            pad = bp(np.tanh(tx * 3), 220, 1330)
            self.put(
                self.fx, pad * env(t, 0.015, 0.395), at, 0.094 * v, dr * 0.48, 0.18
            )

    def verb(self, x, seconds, damp):
        t = grid(seconds)
        tap = (
            self.noise(t, 240, 8500)
            * np.exp(-t / damp)
            * np.clip((t - 0.008) / 0.042, 0, 1)
        )
        tap /= np.linalg.norm(tap)
        for a, v in [
            (0.016, 0.14),
            (0.032, 0.21),
            (0.053, 0.21),
            (0.087, 0.21),
            (0.115, 0.12),
        ]:
            tap[int((a + self.rng.random() * 0.007) * SR)] += v
        out = sp.fftconvolve(x, tap)
        if self.loop:
            for i in range(self.frames, len(out), self.frames):
                tail = out[i : i + self.frames]
                out[: len(tail)] += tail
        return out[: self.frames]

    def mix(self):
        for k in range(2):
            self.air[k] += self.verb(self.reverb[k], 2.20, 0.44) * 0.67
            self.air[k] += self.verb(self.reverb[1 - k], 2.76, 0.66) * 0.35

        def hp(x, f):
            if not self.loop:
                return fil(x, f, "high")
            n = min(self.frames, SR // 2)
            return fil(np.concatenate((x[:, -n:], x), axis=-1), f, "high")[:, n:]

        def smooth(x, w):
            mode = "wrap" if self.loop else "edge"
            return sp.fftconvolve(np.pad(x, w, mode=mode), np.ones(w) / w, mode="same")[
                w:-w
            ]

        side = self.side
        mix = (
            self.drums
            + hp(self.bass, 25) * side
            + hp(self.body, 111) * (side * 0.57 + 0.43)
            + self.air * (side * 0.32 + 0.68)
            + hp(self.fx, 30) * (0.89 + 0.11 * side)
        )
        mix = hp(mix, 25)
        # Shared stereo gain keeps a panned transient in its place.
        rms = np.sqrt(np.clip(smooth(np.mean(mix**2, axis=0), int(SR * 0.155)), 0, 1))
        mix *= (1 / (1 + (rms / 0.29) ** 3)) ** 0.112
        mix = np.tanh(mix * 0.99)
        maxi = maximum_filter1d(
            np.max(np.abs(mix), axis=0),
            size=1081,
            mode="wrap" if self.loop else "nearest",
        )
        mix *= smooth(np.minimum(1, 0.843 / np.maximum(maxi, 0.00001)), 997)
        mix *= hold(np.arange(self.frames) / SR, 0.00042, 0.00175)
        return mix.T
