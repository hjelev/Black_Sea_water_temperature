# Moon phase astronomy for the /moon-phases/ page (build_site.py).
#
# Instants of the principal phases (new moon, first quarter, full moon, last
# quarter) from Jean Meeus, "Astronomical Algorithms" ch. 49 (accurate to well
# under a minute), and the Sun's apparent longitude (ch. 25, low precision) for
# the zodiac sign the Moon is in at each phase. docs/moon.js computes the
# Moon's continuous position in the browser and reads the phase instants
# baked from here.
#
# Python 3.7+ , standard library only.
import datetime
import math

# Phase codes, also used by docs/moon.js: 0 new, 1 first quarter, 2 full,
# 3 last quarter.
NEW, FIRST, FULL, LAST = range(4)

UNIX_EPOCH_JD = 2440587.5
# TT - UT in days (~69 s in the 2020s; the error is a few seconds per decade).
DELTA_T = 69.0 / 86400


def _sin(deg):
    return math.sin(math.radians(deg))


def _cos(deg):
    return math.cos(math.radians(deg))


# (coefficient, E power, M, M', F, Ω) multipliers of each periodic term.
_NEW_TERMS = (
    (-0.40720, 0, 0, 1, 0, 0), (0.17241, 1, 1, 0, 0, 0), (0.01608, 0, 0, 2, 0, 0),
    (0.01039, 0, 0, 0, 2, 0), (0.00739, 1, -1, 1, 0, 0), (-0.00514, 1, 1, 1, 0, 0),
    (0.00208, 2, 2, 0, 0, 0), (-0.00111, 0, 0, 1, -2, 0), (-0.00057, 0, 0, 1, 2, 0),
    (0.00056, 1, 1, 2, 0, 0), (-0.00042, 0, 0, 3, 0, 0), (0.00042, 1, 1, 0, 2, 0),
    (0.00038, 1, 1, 0, -2, 0), (-0.00024, 1, -1, 2, 0, 0), (-0.00017, 0, 0, 0, 0, 1),
    (-0.00007, 0, 2, 1, 0, 0), (0.00004, 0, 0, 2, -2, 0), (0.00004, 0, 3, 0, 0, 0),
    (0.00003, 0, 1, 1, -2, 0), (0.00003, 0, 0, 2, 2, 0), (-0.00003, 0, 1, 1, 2, 0),
    (0.00003, 0, -1, 1, 2, 0), (-0.00002, 0, -1, 1, -2, 0), (-0.00002, 0, 1, 3, 0, 0),
    (0.00002, 0, 0, 4, 0, 0),
)
_FULL_TERMS = (
    (-0.40614, 0, 0, 1, 0, 0), (0.17302, 1, 1, 0, 0, 0), (0.01614, 0, 0, 2, 0, 0),
    (0.01043, 0, 0, 0, 2, 0), (0.00734, 1, -1, 1, 0, 0), (-0.00515, 1, 1, 1, 0, 0),
    (0.00209, 2, 2, 0, 0, 0), (-0.00111, 0, 0, 1, -2, 0), (-0.00057, 0, 0, 1, 2, 0),
    (0.00056, 1, 1, 2, 0, 0), (-0.00042, 0, 0, 3, 0, 0), (0.00042, 1, 1, 0, 2, 0),
    (0.00038, 1, 1, 0, -2, 0), (-0.00024, 1, -1, 2, 0, 0), (-0.00017, 0, 0, 0, 0, 1),
    (-0.00007, 0, 2, 1, 0, 0), (0.00004, 0, 0, 2, -2, 0), (0.00004, 0, 3, 0, 0, 0),
    (0.00003, 0, 1, 1, -2, 0), (0.00003, 0, 0, 2, 2, 0), (-0.00003, 0, 1, 1, 2, 0),
    (0.00003, 0, -1, 1, 2, 0), (-0.00002, 0, -1, 1, -2, 0), (-0.00002, 0, 1, 3, 0, 0),
    (0.00002, 0, 0, 4, 0, 0),
)
_QUARTER_TERMS = (
    (-0.62801, 0, 0, 1, 0, 0), (0.17172, 1, 1, 0, 0, 0), (-0.01183, 1, 1, 1, 0, 0),
    (0.00862, 0, 0, 2, 0, 0), (0.00804, 0, 0, 0, 2, 0), (0.00454, 1, -1, 1, 0, 0),
    (0.00204, 2, 2, 0, 0, 0), (-0.00180, 0, 0, 1, -2, 0), (-0.00070, 0, 0, 1, 2, 0),
    (-0.00040, 0, 0, 3, 0, 0), (-0.00034, 1, -1, 2, 0, 0), (0.00032, 1, 1, 0, 2, 0),
    (0.00032, 1, 1, 0, -2, 0), (-0.00028, 2, 2, 1, 0, 0), (0.00027, 1, 1, 2, 0, 0),
    (-0.00017, 0, 0, 0, 0, 1), (-0.00005, 0, -1, 1, -2, 0), (0.00004, 0, 0, 2, 2, 0),
    (-0.00004, 0, 1, 1, 2, 0), (0.00004, 0, -2, 1, 0, 0), (0.00003, 0, 1, 1, -2, 0),
    (0.00003, 0, 3, 0, 0, 0), (0.00002, 0, 0, 2, -2, 0), (0.00002, 0, -1, 1, 2, 0),
    (-0.00002, 0, 1, 3, 0, 0),
)
# Planetary arguments A1..A14: (constant, rate per lunation, coefficient).
_PLANETARY = (
    (299.77, 0.107408, 0.000325), (251.88, 0.016321, 0.000165),
    (251.83, 26.651886, 0.000164), (349.42, 36.412478, 0.000126),
    (84.66, 18.206239, 0.000110), (141.74, 53.303771, 0.000062),
    (207.14, 2.453732, 0.000060), (154.84, 7.306860, 0.000056),
    (34.52, 27.261239, 0.000047), (207.19, 0.121824, 0.000042),
    (291.34, 1.844379, 0.000040), (161.72, 24.198154, 0.000037),
    (239.56, 25.513099, 0.000035), (331.55, 3.592518, 0.000023),
)


def phase_jd(k):
    """Julian Day (UT) of the phase with lunation number k (integer = new
    moon, +0.25 first quarter, +0.5 full, +0.75 last quarter; k = 0 is the
    new moon of 2000-01-06)."""
    t = k / 1236.85
    jde = (2451550.09766 + 29.530588861 * k + 0.00015437 * t ** 2
           - 0.000000150 * t ** 3 + 0.00000000073 * t ** 4)
    e = 1 - 0.002516 * t - 0.0000074 * t ** 2
    m = 2.5534 + 29.10535670 * k - 0.0000014 * t ** 2 - 0.00000011 * t ** 3
    mp = (201.5643 + 385.81693528 * k + 0.0107582 * t ** 2 + 0.00001238 * t ** 3
          - 0.000000058 * t ** 4)
    f = (160.7108 + 390.67050284 * k - 0.0016118 * t ** 2 - 0.00000227 * t ** 3
         + 0.000000011 * t ** 4)
    om = 124.7746 - 1.56375588 * k + 0.0020672 * t ** 2 + 0.00000215 * t ** 3
    frac = round((k % 1) * 4) % 4
    terms = (_NEW_TERMS, _QUARTER_TERMS, _FULL_TERMS, _QUARTER_TERMS)[frac]
    for coef, epow, cm, cmp, cf, com in terms:
        jde += coef * e ** epow * _sin(cm * m + cmp * mp + cf * f + com * om)
    if frac in (FIRST, LAST):
        w = (0.00306 - 0.00038 * e * _cos(m) + 0.00026 * _cos(mp)
             - 0.00002 * _cos(mp - m) + 0.00002 * _cos(mp + m) + 0.00002 * _cos(2 * f))
        jde += w if frac == FIRST else -w
    a1 = 299.77 + 0.107408 * k - 0.009173 * t ** 2
    jde += 0.000325 * _sin(a1)
    for const, rate, coef in _PLANETARY[1:]:
        jde += coef * _sin(const + rate * k)
    return jde - DELTA_T


def phases(first_year, last_year):
    """[(unix seconds, phase code)] of every principal phase whose instant
    falls in first_year..last_year (UTC), in time order."""
    start = datetime.datetime(first_year, 1, 1, tzinfo=datetime.timezone.utc).timestamp()
    end = datetime.datetime(last_year + 1, 1, 1, tzinfo=datetime.timezone.utc).timestamp()
    k = math.floor((first_year - 2000) * 12.3685) - 1
    out = []
    while True:
        for q in range(4):
            unix = (phase_jd(k + q / 4) - UNIX_EPOCH_JD) * 86400
            if unix >= end:
                return out
            if unix >= start:
                out.append((int(round(unix)), q))
        k += 1


def sun_longitude(unix):
    """Apparent ecliptic longitude of the Sun in degrees (Meeus ch. 25)."""
    t = ((unix / 86400 + UNIX_EPOCH_JD + DELTA_T) - 2451545.0) / 36525
    l0 = 280.46646 + 36000.76983 * t + 0.0003032 * t ** 2
    m = 357.52911 + 35999.05029 * t - 0.0001537 * t ** 2
    c = ((1.914602 - 0.004817 * t - 0.000014 * t ** 2) * _sin(m)
         + (0.019993 - 0.000101 * t) * _sin(2 * m) + 0.000289 * _sin(3 * m))
    om = 125.04 - 1934.136 * t
    return (l0 + c - 0.00569 - 0.00478 * _sin(om)) % 360


def zodiac_index(unix, phase):
    """Tropical zodiac sign (0 = Aries) of the Moon at a principal phase: the
    Moon is then 0/90/180/270 degrees east of the Sun."""
    return int(((sun_longitude(unix) + 90 * phase) % 360) // 30)


def _last_sunday(year, month):
    day = datetime.date(year, month + 1, 1) - datetime.timedelta(days=1) if month < 12 \
        else datetime.date(year, 12, 31)
    return day - datetime.timedelta(days=(day.weekday() + 1) % 7)


def eu_offset_hours(unix, standard):
    """UTC offset of a European zone with EU summer time (last Sunday of March
    to the last Sunday of October, switching at 01:00 UTC)."""
    utc = datetime.datetime.fromtimestamp(unix, datetime.timezone.utc)
    begin = datetime.datetime.combine(_last_sunday(utc.year, 3), datetime.time(1),
                                      datetime.timezone.utc)
    finish = datetime.datetime.combine(_last_sunday(utc.year, 10), datetime.time(1),
                                       datetime.timezone.utc)
    return standard + (1 if begin <= utc < finish else 0)


# --- The Moon's position, rise and set, eclipses --------------------------
#
# Meeus ch. 47 (abbreviated: the terms below keep the longitude to a few
# arcseconds and the distance to ~10 km), ch. 13 (coordinates), ch. 15 (rise
# and set), ch. 40 (parallax) and ch. 54 (eclipses). docs/moon.js uses the
# same longitude/distance terms.

def _centuries(unix):
    """Julian centuries (TT) since J2000.0."""
    return ((unix / 86400 + UNIX_EPOCH_JD + DELTA_T) - 2451545.0) / 36525


# Moon longitude and distance (Meeus table 47.A): D, M, M', F, Σl (1e-6°), Σr (m).
_LR_TERMS = (
    (0, 0, 1, 0, 6288774, -20905355), (2, 0, -1, 0, 1274027, -3699111),
    (2, 0, 0, 0, 658314, -2955968), (0, 0, 2, 0, 213618, -569925),
    (0, 1, 0, 0, -185116, 48888), (0, 0, 0, 2, -114332, -3149),
    (2, 0, -2, 0, 58793, 246158), (2, -1, -1, 0, 57066, -152138),
    (2, 0, 1, 0, 53322, -170733), (2, -1, 0, 0, 45758, -204586),
    (0, 1, -1, 0, -40923, -129620), (1, 0, 0, 0, -34720, 108743),
    (0, 1, 1, 0, -30383, 104755), (2, 0, 0, -2, 15327, 10321),
    (0, 0, 1, 2, -12528, 0), (0, 0, 1, -2, 10980, 79661),
    (4, 0, -1, 0, 10675, -34782), (0, 0, 3, 0, 10034, -23210),
    (4, 0, -2, 0, 8548, -21636), (2, 1, -1, 0, -7888, 24208),
    (2, 1, 0, 0, -6766, 30824), (1, 0, -1, 0, -5163, -8379),
    (1, 1, 0, 0, 4987, -16675), (2, -1, 1, 0, 4036, -12831),
    (2, 0, 2, 0, 3994, -10445), (4, 0, 0, 0, 3861, -11650),
    (2, 0, -3, 0, 3665, 14403), (0, 1, -2, 0, -2689, -7003),
    (2, 0, -1, 2, -2602, 0), (2, -1, -2, 0, 2390, 10056),
    (1, 0, 1, 0, -2348, 6322), (2, -2, 0, 0, 2236, -9884),
)
# Moon latitude (Meeus table 47.B): D, M, M', F, Σb (1e-6°).
_B_TERMS = (
    (0, 0, 0, 1, 5128122), (0, 0, 1, 1, 280602), (0, 0, 1, -1, 277693),
    (2, 0, 0, -1, 173237), (2, 0, -1, 1, 55413), (2, 0, -1, -1, 46271),
    (2, 0, 0, 1, 32573), (0, 0, 2, 1, 17198), (2, 0, 1, -1, 9266),
    (0, 0, 2, -1, 8822), (2, -1, 0, -1, 8216), (2, 0, -2, -1, 4324),
    (2, 0, 1, 1, 4200), (2, 1, 0, -1, -3359), (2, -1, -1, 1, 2463),
    (2, -1, 0, 1, 2211), (2, -1, -1, -1, 2065), (0, 1, -1, -1, -1870),
    (4, 0, -1, -1, 1828), (0, 1, 0, 1, -1794), (0, 0, 0, 3, -1749),
    (0, 1, -1, 1, -1565), (1, 0, 0, 1, -1491), (0, 1, 1, 1, -1475),
    (0, 1, 1, -1, -1410), (0, 1, 0, -1, -1344), (1, 0, 0, -1, -1335),
    (0, 0, 3, 1, 1107), (4, 0, 0, -1, 1021), (4, 0, -1, 1, 833),
)


def moon_position(unix):
    """(apparent longitude °, latitude °, distance km) of the Moon,
    geocentric, referred to the true equinox of date."""
    t = _centuries(unix)
    lp = 218.3164477 + 481267.88123421 * t - 0.0015786 * t * t
    d = 297.8501921 + 445267.1114034 * t - 0.0018819 * t * t
    m = 357.5291092 + 35999.0502909 * t - 0.0001536 * t * t
    mp = 134.9633964 + 477198.8675055 * t + 0.0087414 * t * t
    f = 93.2720950 + 483202.0175233 * t - 0.0036539 * t * t
    e = 1 - 0.002516 * t - 0.0000074 * t * t
    a1 = 119.75 + 131.849 * t
    a2 = 53.09 + 479264.290 * t
    a3 = 313.45 + 481266.484 * t
    sl = sr = sb = 0.0
    for cd, cm, cmp, cf, l, r in _LR_TERMS:
        arg = cd * d + cm * m + cmp * mp + cf * f
        k = e ** abs(cm)
        sl += l * k * _sin(arg)
        sr += r * k * _cos(arg)
    for cd, cm, cmp, cf, b in _B_TERMS:
        sb += b * e ** abs(cm) * _sin(cd * d + cm * m + cmp * mp + cf * f)
    sl += 3958 * _sin(a1) + 1962 * _sin(lp - f) + 318 * _sin(a2)
    sb += (-2235 * _sin(lp) + 382 * _sin(a3) + 175 * _sin(a1 - f) + 175 * _sin(a1 + f)
           + 127 * _sin(lp - mp) - 115 * _sin(lp + mp))
    return (lp + sl / 1e6 + _nutation_lon(t)) % 360, sb / 1e6, 385000.56 + sr / 1000


def _nutation_lon(t):
    """Nutation in longitude in degrees (Meeus ch. 22, to 0.5")."""
    om = 125.04452 - 1934.136261 * t
    ls = 280.4665 + 36000.7698 * t
    lm = 218.3165 + 481267.8813 * t
    return (-17.20 * _sin(om) - 1.32 * _sin(2 * ls) - 0.23 * _sin(2 * lm)
            + 0.21 * _sin(2 * om)) / 3600


def moon_state(unix):
    """The Moon at an instant, as docs/moon.js moonState(): cycle position
    0..1 (elongation / 360°), illuminated fraction, age in days, distance
    (km) and tropical zodiac sign (0 = Aries)."""
    lon, _lat, dist = moon_position(unix)
    t = _centuries(unix)
    d = 297.8501921 + 445267.1114034 * t - 0.0018819 * t * t
    m = 357.5291092 + 35999.0502909 * t - 0.0001536 * t * t
    mp = 134.9633964 + 477198.8675055 * t + 0.0087414 * t * t
    # Phase angle (Meeus 48.4) → illuminated fraction.
    i = (180 - d % 360 - 6.289 * _sin(mp) + 2.100 * _sin(m) - 1.274 * _sin(2 * d - mp)
         - 0.658 * _sin(2 * d) - 0.214 * _sin(2 * mp) - 0.110 * _sin(d))
    pos = ((lon - sun_longitude(unix)) % 360) / 360
    return {"pos": pos, "illum": (1 + _cos(i)) / 2, "age": pos * 29.530588853,
            "dist": dist, "zodiac": int(lon // 30)}


def _obliquity(t):
    return 23.4392911 - 0.0130042 * t + 0.00256 * _cos(125.04 - 1934.136 * t)


def _equatorial(lon, lat, eps):
    """Ecliptic → (right ascension °, declination °)."""
    ra = math.degrees(math.atan2(_sin(lon) * _cos(eps) - math.tan(math.radians(lat)) * _sin(eps),
                                 _cos(lon)))
    dec = math.degrees(math.asin(_sin(lat) * _cos(eps) + _cos(lat) * _sin(eps) * _sin(lon)))
    return ra % 360, dec


def _sidereal(unix):
    """Greenwich mean sidereal time in degrees (Meeus 12.4)."""
    jd = unix / 86400 + UNIX_EPOCH_JD
    t = (jd - 2451545.0) / 36525
    return (280.46061837 + 360.98564736629 * (jd - 2451545.0) + 0.000387933 * t * t
            - t ** 3 / 38710000) % 360


def _sun_distance_au(unix):
    t = _centuries(unix)
    m = 357.52911 + 35999.05029 * t
    c = (1.914602 - 0.004817 * t) * _sin(m) + 0.019993 * _sin(2 * m) + 0.000289 * _sin(3 * m)
    ecc = 0.016708634 - 0.000042037 * t
    return 1.000001018 * (1 - ecc * ecc) / (1 + ecc * _cos(m + c))


def _altitude(ra, dec, unix, lat, lon):
    h = _sidereal(unix) + lon - ra
    return math.degrees(math.asin(_sin(lat) * _sin(dec) + _cos(lat) * _cos(dec) * _cos(h)))


def moon_altitude(unix, lat, lon):
    """Geocentric altitude of the Moon's centre minus the standard rise/set
    altitude h0 (Meeus ch. 15: parallax, refraction and semidiameter), so the
    Moon's upper limb is on the horizon where this is 0."""
    mlon, mlat, dist = moon_position(unix)
    ra, dec = _equatorial(mlon, mlat, _obliquity(_centuries(unix)))
    h0 = 0.7275 * math.degrees(math.asin(6378.14 / dist)) - 0.5667
    return _altitude(ra, dec, unix, lat, lon) - h0


def sun_altitude(unix, lat, lon):
    """Altitude of the Sun's centre in degrees (no refraction)."""
    ra, dec = _equatorial(sun_longitude(unix), 0.0, _obliquity(_centuries(unix)))
    return _altitude(ra, dec, unix, lat, lon)


def _crossings(func, start, end, step=3600):
    """[(unix, rising?)] where func changes sign in start..end. func must be
    smooth enough to cross at most once per step; each root is refined by
    the Illinois false-position method to well under a second."""
    out = []
    t0, v0 = start, func(start)
    while t0 < end:
        t1 = min(t0 + step, end)
        v1 = func(t1)
        if (v0 < 0) != (v1 < 0):
            a, fa, b, fb, side = t0, v0, t1, v1, 0
            for _ in range(8):
                c = b - fb * (b - a) / (fb - fa)
                fc = func(c)
                if abs(fc) < 1e-4 or b - a < 1:
                    break
                if (fc < 0) == (fb < 0):
                    b, fb = c, fc
                    if side == -1:
                        fa /= 2
                    side = -1
                else:
                    a, fa = c, fc
                    if side == 1:
                        fb /= 2
                    side = 1
            out.append((c, v1 > 0))
        t0, v0 = t1, v1
    return out


_GRID = 7200          # seconds between cached ephemeris points
_EPHEMERIS = {}


def _moon_grid(i):
    """(RA °, Dec °, distance km) of the Moon at unix i * _GRID, cached:
    rise/set and eclipse searches for every day and place share it."""
    if i not in _EPHEMERIS:
        unix = i * _GRID
        lon, lat, dist = moon_position(unix)
        _EPHEMERIS[i] = _equatorial(lon, lat, _obliquity(_centuries(unix))) + (dist,)
    return _EPHEMERIS[i]


def moon_equatorial(unix):
    """(RA °, Dec °, distance km) of the Moon from the cached ephemeris by
    3-point (quadratic) interpolation; off by well under 1"."""
    i = round(unix / _GRID)
    n = unix / _GRID - i
    (r0, d0, k0), (r1, d1, k1), (r2, d2, k2) = (_moon_grid(i - 1), _moon_grid(i),
                                                _moon_grid(i + 1))
    r0 = r1 + (r0 - r1 + 180) % 360 - 180      # unwrap RA around r1
    r2 = r1 + (r2 - r1 + 180) % 360 - 180

    def quad(y0, y1, y2):
        return y1 + n * (y2 - y0) / 2 + n * n * (y2 - 2 * y1 + y0) / 2
    return quad(r0, r1, r2) % 360, quad(d0, d1, d2), quad(k0, k1, k2)


def _moon_altitude_fast(unix, lat, lon):
    """moon_altitude() from the interpolated ephemeris."""
    ra, dec, dist = moon_equatorial(unix)
    h0 = 0.7275 * math.degrees(math.asin(6378.14 / dist)) - 0.5667
    return _altitude(ra, dec, unix, lat, lon) - h0


def moon_rise_set(start, end, lat, lon):
    """(rise unix or None, set unix or None): the first moonrise and moonset
    between start and end (a local calendar day). Below ~60° latitude the
    Moon stays up and down for at least ~6 hours, so 3-hour brackets hold at
    most one crossing each."""
    rise = set_ = None
    for unix, rising in _crossings(lambda u: _moon_altitude_fast(u, lat, lon), start, end,
                                   step=3 * 3600):
        if rising and rise is None:
            rise = unix
        elif not rising and set_ is None:
            set_ = unix
    return rise, set_


# Eclipses (Meeus ch. 54): one per new or full moon near a node.
def _eclipse(k):
    """The eclipse at the new (integer k) or full (k + 0.5) moon of lunation
    k, as a dict, or None."""
    t = k / 1236.85
    f = (160.7108 + 390.67050284 * k - 0.0016118 * t * t - 0.00000227 * t ** 3
         + 0.000000011 * t ** 4)
    if abs(_sin(f)) > 0.36:
        return None
    jde = (2451550.09766 + 29.530588861 * k + 0.00015437 * t * t
           - 0.000000150 * t ** 3 + 0.00000000073 * t ** 4)
    m = 2.5534 + 29.10535670 * k - 0.0000014 * t * t - 0.00000011 * t ** 3
    mp = (201.5643 + 385.81693528 * k + 0.0107582 * t * t + 0.00001238 * t ** 3
          - 0.000000058 * t ** 4)
    om = 124.7746 - 1.56375588 * k + 0.0020672 * t * t + 0.00000215 * t ** 3
    e = 1 - 0.002516 * t - 0.0000074 * t * t
    f1 = f - 0.02665 * _sin(om)
    a1 = 299.77 + 0.107408 * k - 0.009173 * t * t
    solar = k == math.floor(k)
    if solar:
        jde += -0.4075 * _sin(mp) + 0.1721 * e * _sin(m)
    else:
        jde += -0.4065 * _sin(mp) + 0.1727 * e * _sin(m)
    jde += (0.0161 * _sin(2 * mp) - 0.0097 * _sin(2 * f1) + 0.0073 * e * _sin(mp - m)
            - 0.0050 * e * _sin(mp + m) - 0.0023 * _sin(mp - 2 * f1)
            + 0.0021 * e * _sin(2 * m) + 0.0012 * _sin(mp + 2 * f1)
            + 0.0006 * e * _sin(2 * mp + m) - 0.0004 * _sin(3 * mp)
            - 0.0003 * e * _sin(m + 2 * f1) + 0.0003 * _sin(a1)
            - 0.0002 * e * _sin(m - 2 * f1) - 0.0002 * e * _sin(2 * mp - m)
            - 0.0002 * _sin(om))
    p = (0.2070 * e * _sin(m) + 0.0024 * e * _sin(2 * m) - 0.0392 * _sin(mp)
         + 0.0116 * _sin(2 * mp) - 0.0073 * e * _sin(mp + m) + 0.0067 * e * _sin(mp - m)
         + 0.0118 * _sin(2 * f1))
    q = (5.2207 - 0.0048 * e * _cos(m) + 0.0020 * e * _cos(2 * m) - 0.3299 * _cos(mp)
         - 0.0060 * e * _cos(mp + m) + 0.0041 * e * _cos(mp - m))
    gamma = (p * _cos(f1) + q * _sin(f1)) * (1 - 0.0048 * abs(_cos(f1)))
    u = (0.0059 + 0.0046 * e * _cos(m) - 0.0182 * _cos(mp) + 0.0004 * _cos(2 * mp)
         - 0.0005 * _cos(m + mp))
    unix = (jde - DELTA_T - UNIX_EPOCH_JD) * 86400
    g = abs(gamma)
    if solar:
        if g > 1.5433 + u:
            return None
        if g < 0.9972:
            kind = "total" if u < 0 else "annular" if u > 0.0047 else (
                "annular" if u >= 0.00464 * math.sqrt(1 - g * g) else "hybrid")
            mag = None
        else:
            kind, mag = "partial", (1.5433 + u - g) / (0.5461 + 2 * u)
        return {"body": "sun", "kind": kind, "unix": unix, "mag": mag}
    # Meeus' magnitudes are good to ~0.01: keep near misses and let the
    # shadow geometry below decide.
    if (1.5573 + u - g) / 0.5450 < -0.05:
        return None
    return _lunar_eclipse(unix)


def _shadow(unix):
    """(Moon-shadow axis separation, umbra radius, penumbra radius, Moon
    semidiameter), all in degrees; Danjon's 1% enlargement of the shadow."""
    lon, lat, dist = moon_position(unix)
    r_sun = _sun_distance_au(unix)
    par_moon = math.degrees(math.asin(6378.14 / dist))
    par_sun, sd_sun = 8.794 / 3600 / r_sun, 0.2666 / r_sun
    sep = math.degrees(math.acos(max(-1.0, min(1.0, _cos(lat) * _cos(
        lon - sun_longitude(unix) - 180)))))
    base = 1.01 * par_moon + par_sun
    return sep, base - sd_sun, base + sd_sun, math.degrees(math.asin(1737.4 / dist))


def _lunar_eclipse(near):
    """The lunar eclipse around the full moon near unix, from the shadow
    geometry minute by minute, or None. Contacts are in unix seconds."""
    steps = []
    for i in range(-300, 301):
        unix = near + i * 60
        sep, umb, pen, sd = _shadow(unix)
        steps.append((unix, sep, umb, pen, sd))
    best = min(steps, key=lambda s: s[1])
    _u, sep, umb, pen, sd = best
    pen_mag = (pen + sd - sep) / (2 * sd)
    if pen_mag <= 0:
        return None
    umb_mag = (umb + sd - sep) / (2 * sd)

    def span(test):
        inside = [s[0] for s in steps if test(s)]
        return (inside[0], inside[-1]) if inside else None
    kind = "total" if umb_mag >= 1 else "partial" if umb_mag > 0 else "penumbral"
    return {"body": "moon", "kind": kind, "unix": best[0],
            "mag": umb_mag if umb_mag > 0 else pen_mag, "pen_mag": pen_mag,
            "penumbral": span(lambda s: s[1] < s[3] + s[4]),
            "partial": span(lambda s: s[1] < s[2] + s[4]),
            "total": span(lambda s: s[1] < s[2] - s[4])}


def eclipses(first_year, last_year):
    """Every solar and lunar eclipse whose greatest eclipse falls in
    first_year..last_year (UTC), in time order."""
    start = datetime.datetime(first_year, 1, 1, tzinfo=datetime.timezone.utc).timestamp()
    end = datetime.datetime(last_year + 1, 1, 1, tzinfo=datetime.timezone.utc).timestamp()
    k = math.floor((first_year - 2000) * 12.3685) - 1
    out = []
    while True:
        for half in (0, 0.5):
            ecl = _eclipse(k + half)
            if ecl is None:
                continue
            if ecl["unix"] >= end:
                return out
            if ecl["unix"] >= start:
                out.append(ecl)
        k += 1
        if (k - (first_year - 2000) * 12.3685) > (last_year - first_year + 2) * 12.3685:
            return out


def lunar_eclipse_local(ecl, lat, lon):
    """Local view of a lunar eclipse: (start, end, visible) of its main phase
    (umbral for partial/total, penumbral otherwise); visible is 'yes' (the
    Moon is up for all of it), 'part' or 'no'."""
    start, end = ecl["partial"] or ecl["penumbral"]
    ups = [moon_altitude(start + i * (end - start) / 60, lat, lon) > 0 for i in range(61)]
    return start, end, "yes" if all(ups) else "part" if any(ups) else "no"


def solar_eclipse_local(ecl, lat, lon):
    """Local circumstances of a solar eclipse seen from lat/lon with the Sun
    above the horizon: (start, greatest, end, magnitude) to the minute, or
    None when it isn't visible there. Topocentric Moon (Meeus ch. 40/11)."""
    phi = math.radians(lat)
    u = math.atan(0.99664719 * math.tan(phi))
    rho_sin = 0.99664719 * math.sin(u)          # observer, in Earth radii
    rho_cos = math.cos(u)
    seen = []
    for i in range(-240, 241):
        unix = ecl["unix"] + i * 60
        mra, mdec, dist = moon_equatorial(unix)
        sra, sdec = _equatorial(sun_longitude(unix), 0.0, _obliquity(_centuries(unix)))
        theta = math.radians(_sidereal(unix) + lon)
        r = dist / 6378.14
        x = r * _cos(mdec) * _cos(mra) - rho_cos * math.cos(theta)
        y = r * _cos(mdec) * _sin(mra) - rho_cos * math.sin(theta)
        z = r * _sin(mdec) - rho_sin
        topo = math.sqrt(x * x + y * y + z * z)
        sx, sy, sz = _cos(sdec) * _cos(sra), _cos(sdec) * _sin(sra), _sin(sdec)
        sep = math.degrees(math.acos(max(-1.0, min(1.0, (x * sx + y * sy + z * sz) / topo))))
        sd_moon = math.degrees(math.asin(1737.4 / (topo * 6378.14)))
        sd_sun = 0.2666 / _sun_distance_au(unix)
        overlap = sd_sun + sd_moon - sep
        if overlap > 0 and _altitude(sra, sdec, unix, lat, lon) > -0.833:
            seen.append((unix, overlap / (2 * sd_sun)))
    if not seen:
        return None
    best = max(seen, key=lambda s: s[1])
    return seen[0][0], best[0], seen[-1][0], best[1]


def orthodox_easter(year):
    """Gregorian date of Orthodox Easter (Julian computus, Meeus ch. 8;
    valid 1900-2099, when the calendars differ by 13 days)."""
    a, b, c = year % 4, year % 7, year % 19
    d = (19 * c + 15) % 30
    e = (2 * a + 4 * b - d + 34) % 7
    month, day = divmod(d + e + 114, 31)
    return datetime.date(year, month, day + 1) + datetime.timedelta(days=13)
