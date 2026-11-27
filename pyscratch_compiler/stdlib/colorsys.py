def rgb_to_yiq(r, g, b):
    y = 0.30 * r + 0.59 * g + 0.11 * b
    return y, 0.74 * (r - y) - 0.27 * (b - y), 0.48 * (r - y) + 0.41 * (b - y)


def yiq_to_rgb(y, i, q):
    r = y + 0.9468822170900693 * i + 0.6235565819861433 * q
    g = y - 0.27478764629897834 * i - 0.6356910791873801 * q
    b = y - 1.1085450346420322 * i + 1.7090069284064666 * q
    return min(1.0, max(0.0, r)), min(1.0, max(0.0, g)), min(1.0, max(0.0, b))


def _hue(r, g, b, high, difference):
    if r == high:
        angle = (g - b) / difference
    elif g == high:
        angle = 2.0 + (b - r) / difference
    else:
        angle = 4.0 + (r - g) / difference
    return (angle / 6.0) % 1.0


def rgb_to_hsv(r, g, b):
    high, low = max(r, g, b), min(r, g, b)
    difference = high - low
    if difference == 0:
        return 0.0, 0.0, high
    return _hue(r, g, b, high, difference), difference / high, high


def hsv_to_rgb(h, s, v):
    if s == 0.0:
        return v, v, v
    segment = int(h * 6)
    offset = h * 6 - segment
    low = v * (1 - s)
    falling = v * (1 - offset * s)
    rising = v * (1 - (1 - offset) * s)
    return ((v, rising, low), (falling, v, low), (low, v, rising),
            (low, falling, v), (rising, low, v), (v, low, falling))[segment % 6]


def rgb_to_hls(r, g, b):
    high, low = max(r, g, b), min(r, g, b)
    light = (high + low) / 2
    difference = high - low
    if difference == 0:
        return 0.0, light, 0.0
    denominator = high + low if light <= 0.5 else 2.0 - high - low
    return _hue(r, g, b, high, difference), light, difference / denominator


def _component(low, high, hue):
    hue %= 1.0
    if hue < 1 / 6:
        return low + (high - low) * hue * 6.0
    if hue < 0.5:
        return high
    if hue < 2 / 3:
        return low + (high - low) * (2 / 3 - hue) * 6.0
    return low


def hls_to_rgb(h, l, s):
    if s == 0.0:
        return l, l, l
    high = l * (1.0 + s) if l <= 0.5 else l + s - l * s
    low = 2.0 * l - high
    return _component(low, high, h + 1 / 3), _component(low, high, h), _component(low, high, h - 1 / 3)
