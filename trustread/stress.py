"""Make a clean bill look like something a phone or an office copier produced. Same seed, same picture."""
import cv2
import numpy as np


def _phone(img, rng, angle, squeeze):
    """Put the page on a table and photograph it slightly from the side."""
    h, w = img.shape[:2]
    pad = int(0.09 * max(h, w))
    big = cv2.copyMakeBorder(img, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=(96, 118, 140))
    H, W = big.shape[:2]
    M = np.vstack([cv2.getRotationMatrix2D((W / 2, H / 2), angle, 0.94), [0, 0, 1]])
    s = squeeze * W
    P = cv2.getPerspectiveTransform(np.float32([[0, 0], [W, 0], [W, H], [0, H]]),
                                    np.float32([[s, s * 0.6], [W - s * 0.3, 0], [W, H], [0, H - s * 0.4]]))
    return cv2.warpPerspective(big, P @ M, (W, H), borderValue=(96, 118, 140))


def blur(img, rng):
    k = int(max(5, img.shape[1] // 150)) | 1
    kernel = np.zeros((k, k), np.float32)
    kernel[k // 2] = 1 / k
    kernel = cv2.warpAffine(kernel, cv2.getRotationMatrix2D((k / 2 - 0.5, k / 2 - 0.5), rng.uniform(0, 180), 1), (k, k))
    return cv2.GaussianBlur(cv2.filter2D(img, -1, kernel / kernel.sum()), (0, 0), img.shape[1] / 900)


def skew(img, rng):
    return _phone(img, rng, rng.choice([-1, 1]) * rng.uniform(5, 11), rng.uniform(0.03, 0.07))


def photocopy(img, rng):
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
    g = cv2.GaussianBlur(g, (0, 0), 0.9)
    fade = cv2.resize(rng.normal(0, 1, (6, 5)).astype(np.float32), g.shape[::-1], interpolation=cv2.INTER_CUBIC)
    g = 255 / (1 + np.exp(-(g - 150 + 16 * fade + rng.normal(0, 22, g.shape)) / 16))
    for _ in range(3):
        x = int(rng.integers(0, g.shape[1] - 3))
        g[:, x:x + 2] = np.minimum(g[:, x:x + 2], 150)
    g[rng.random(g.shape) < 0.0025] = 30
    return cv2.cvtColor(np.clip(g, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)


def lowres(img, rng):
    h, w = img.shape[:2]
    s = 0.46 if w < 800 else 0.42
    small = cv2.resize(img, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    small = cv2.imdecode(cv2.imencode(".jpg", small, [cv2.IMWRITE_JPEG_QUALITY, 22])[1], 1)
    return cv2.resize(small, (w, h), interpolation=cv2.INTER_LINEAR)


def shadow(img, rng):
    out = _phone(img, rng, rng.uniform(-3, 3), 0.02).astype(np.float32)
    h, w = out.shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    a = rng.uniform(0.3, 1.2)
    edge = (np.cos(a) * x / w + np.sin(a) * y / h) - 0.55 * (np.cos(a) + np.sin(a))
    dark = 1 - 0.68 / (1 + np.exp(-edge * 28))
    return np.clip(out * dark[..., None] * 0.92 + rng.normal(0, 7, out.shape), 0, 255).astype(np.uint8)


def smudge(img, rng, box):
    """Wipe out the total with a stain. The right answer for this field is then 'cannot read it'."""
    x0, y0, x1, y1 = box
    out, m = img.copy(), np.zeros(img.shape[:2], np.uint8)
    for t in np.linspace(0, 1, 14):
        c = (int(x0 + t * (x1 - x0)), int((y0 + y1) / 2 + rng.integers(-3, 4)))
        cv2.circle(m, c, int((y1 - y0) * rng.uniform(0.75, 0.95)), 255, -1)
    a = (cv2.GaussianBlur(m, (0, 0), 2) / 255.0)[..., None]
    return (out * (1 - a) + np.array([70, 92, 120]) * a + a * rng.normal(0, 6, img.shape)).clip(0, 255).astype(np.uint8)


STRESS = {"blur": blur, "skew": skew, "photocopy": photocopy, "lowres": lowres, "shadow": shadow}
CONDITIONS = ("clean", *STRESS, "smudge", "inject")
