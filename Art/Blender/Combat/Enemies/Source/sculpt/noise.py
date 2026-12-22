"""Procedural 3D noise used to sculpt and paint the monsters (numba, parallel over points)."""
import math
import numpy as np
from numba import njit, prange


@njit(cache=True, inline='always')
def _hash(i, j, k, seed):
    h = (i*374761393 + j*668265263 + k*2147483647 + seed*1274126177) & 0xFFFFFFFF
    h = ((h ^ (h >> 13))*1274126177) & 0xFFFFFFFF
    h = ((h ^ (h >> 16))*2246822519) & 0xFFFFFFFF
    return (h ^ (h >> 15)) & 0xFFFFFFFF


@njit(cache=True, inline='always')
def _grad(h, x, y, z):
    a = (h & 1023)/1023.0*6.283185307; c = ((h >> 10) & 1023)/511.5 - 1.0
    s = math.sqrt(max(0.0, 1.0 - c*c))
    return x*s*math.cos(a) + y*s*math.sin(a) + z*c


@njit(cache=True)
def noise1(x, y, z, seed):
    """Gradient noise, roughly -1..1."""
    i, j, k = math.floor(x), math.floor(y), math.floor(z)
    fx, fy, fz = x - i, y - j, z - k
    i, j, k = int(i), int(j), int(k)
    u = fx*fx*fx*(fx*(fx*6 - 15) + 10); v = fy*fy*fy*(fy*(fy*6 - 15) + 10); w = fz*fz*fz*(fz*(fz*6 - 15) + 10)
    r = 0.0
    for a in (0, 1):
        wa = u if a else 1 - u
        for b in (0, 1):
            wb = v if b else 1 - v
            for c in (0, 1):
                wc = w if c else 1 - w
                r += wa*wb*wc*_grad(_hash(i + a, j + b, k + c, seed), fx - a, fy - b, fz - c)
    return r*1.6


@njit(cache=True, parallel=True)
def fbm(P, freq, octaves=4, seed=0, gain=0.5, ridged=False):
    """Fractal noise at points P (n,3). ridged=True gives sharp crests, 0..1; otherwise about -1..1."""
    n = P.shape[0]; out = np.empty(n, np.float32)
    for q in prange(n):
        a, f, s, t = 1.0, freq, 0.0, 0.0
        for o in range(octaves):
            v = noise1(P[q, 0]*f + 17.3*o, P[q, 1]*f - 9.1*o, P[q, 2]*f + 4.7*o, seed + o)
            if ridged:
                v = 1.0 - min(1.0, abs(v)*1.8); v = v*v
            s += a*v; t += a; a *= gain; f *= 2.03
        out[q] = s/t
    return out


@njit(cache=True, parallel=True)
def cells(P, freq, seed=0):
    """Voronoi: returns (F1, F2, random id 0..1) at points P."""
    n = P.shape[0]; out = np.empty((n, 3), np.float32)
    for q in prange(n):
        x, y, z = P[q, 0]*freq, P[q, 1]*freq, P[q, 2]*freq
        i, j, k = int(math.floor(x)), int(math.floor(y)), int(math.floor(z))
        d1 = d2 = 9.0; best = 0
        for a in range(-1, 2):
            for b in range(-1, 2):
                for c in range(-1, 2):
                    h = _hash(i + a, j + b, k + c, seed)
                    dx = i + a + (h & 1023)/1023.0 - x
                    dy = j + b + ((h >> 10) & 1023)/1023.0 - y
                    dz = k + c + ((h >> 20) & 1023)/1023.0 - z
                    d = dx*dx + dy*dy + dz*dz
                    if d < d1:
                        d2 = d1; d1 = d; best = h
                    elif d < d2:
                        d2 = d
        out[q, 0] = math.sqrt(d1); out[q, 1] = math.sqrt(d2); out[q, 2] = ((best >> 7) & 1023)/1023.0
    return out
