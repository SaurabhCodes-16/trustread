"""Is the page too soft to trust small print? Works on the image alone, before any answer is looked at."""
import cv2
import numpy as np

SOFT_BELOW = 0.5  # chosen on data/dev: sharp pages 0.56 to 0.69, blurred and low-resolution pages 0.32 to 0.46


def sharpness(path):
    """Detail lost when the page is halved, compared with quartered. A page that was already soft loses little."""
    g = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
    if g is None:
        raise FileNotFoundError(path)
    g = g.astype(np.float32)
    h, w = g.shape

    def lost(s):
        small = cv2.resize(g, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
        return float(np.std(g - cv2.resize(small, (w, h), interpolation=cv2.INTER_LINEAR)))

    quarter = lost(0.25)
    return lost(0.5) / quarter if quarter else 0.0  # a blank page has no detail at all


def is_soft(path):
    return sharpness(path) < SOFT_BELOW
