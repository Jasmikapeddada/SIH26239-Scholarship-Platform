"""Scan and phone-camera effects. Every parameter that was used is returned, and so is the geometric transform,
so the position of each field stays known after the page was rotated, tilted, cropped or resized."""

from __future__ import annotations

import io
from typing import Any

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

RESAMPLE = Image.Resampling.BICUBIC


def homography(src: np.ndarray, dst: np.ndarray) -> np.ndarray:
    """The 3x3 transform that moves four source corners to four target corners."""
    rows, values = [], []
    for (x, y), (u, v) in zip(src, dst, strict=True):
        rows += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
        values += [u, v]
    return np.append(np.linalg.solve(np.array(rows, float), np.array(values, float)), 1).reshape(3, 3)


def move(h: np.ndarray, box: tuple[float, ...]) -> list[list[float]]:
    x0, y0, x1, y1 = box
    points = np.array([[x0, y0, 1], [x1, y0, 1], [x1, y1, 1], [x0, y1, 1]], float) @ h.T
    return np.round(points[:, :2] / points[:, 2:], 1).tolist()


def _desk(size: tuple[int, int], rng: np.random.Generator) -> Image.Image:
    base = np.array([[92, 70, 52], [120, 120, 124], [58, 62, 70], [168, 150, 126], [205, 205, 200]][rng.integers(5)], float)
    w, h = size
    grain = np.repeat(rng.normal(0, 7, (h, 1)), w, axis=1) + rng.normal(0, 3, (h, w))
    return Image.fromarray(np.clip(base + grain[..., None], 0, 255).astype(np.uint8))


def _warp(image: Image.Image, corners: np.ndarray, background: Image.Image) -> tuple[Image.Image, np.ndarray]:
    w, h = image.size
    transform = homography(np.array([[0, 0], [w, 0], [w, h], [0, h]], float), corners)
    inverse = np.linalg.inv(transform)
    data = tuple((inverse / inverse[2, 2]).ravel()[:8])
    size = background.size
    page = image.transform(size, Image.Transform.PERSPECTIVE, data, RESAMPLE)
    mask = Image.new("L", image.size, 255).transform(size, Image.Transform.PERSPECTIVE, data, Image.Resampling.BILINEAR)
    background.paste(page, (0, 0), mask)
    return background, transform


def rotate(image: Image.Image, degrees: float, rng: np.random.Generator, on_desk: bool) -> tuple[Image.Image, np.ndarray]:
    w, h = image.size
    a = np.radians(degrees)
    turn = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    corners = np.array([[0, 0], [w, 0], [w, h], [0, h]], float) @ turn.T
    corners -= corners.min(axis=0)
    size = tuple(int(v) for v in np.ceil(corners.max(axis=0) - 1e-6))
    return _warp(image, corners, _desk(size, rng) if on_desk else Image.new("RGB", size, "white"))


def tilt(image: Image.Image, amount: float, rng: np.random.Generator) -> tuple[Image.Image, np.ndarray, list[list[float]]]:
    w, h = image.size
    margin = round(0.05 * min(w, h))
    size = (w + 2 * margin, h + 2 * margin)
    corners = np.array([[0, 0], [w, 0], [w, h], [0, h]], float) + margin
    inward = np.array([[1, 1], [-1, 1], [-1, -1], [1, -1]], float)
    shift = rng.uniform(0.1, 1.0, (4, 2)) * amount
    # One side is always clearly further from the camera than the other.
    shift[int(rng.integers(4))] = [amount, amount * 0.6]
    corners += inward * shift * [w, h]
    result, transform = _warp(image, corners, _desk(size, rng))
    return result, transform, np.round(corners, 1).tolist()


def _noise(image: Image.Image, sigma: float, specks: float, rng: np.random.Generator) -> Image.Image:
    data = np.asarray(image, dtype=np.float32) + rng.normal(0, sigma, (image.height, image.width, 1)).astype(np.float32)
    dots = rng.random((image.height, image.width))
    data[dots < specks / 2] = 25
    data[dots > 1 - specks / 2] = 245
    return Image.fromarray(np.clip(data, 0, 255).astype(np.uint8))


def _shadow(image: Image.Image, strength: float, rng: np.random.Generator) -> tuple[Image.Image, float]:
    w, h = image.size
    angle = float(rng.uniform(0, 2 * np.pi))
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    ramp = (x / w - 0.5) * np.cos(angle) + (y / h - 0.5) * np.sin(angle)
    light = 1 - strength / (1 + np.exp(-(ramp - 0.05) * 14))
    return Image.fromarray(np.clip(np.asarray(image) * light[..., None], 0, 255).astype(np.uint8)), round(np.degrees(angle), 1)


def _motion_blur(image: Image.Image, length: int) -> Image.Image:
    size = 5
    kernel = [0.0] * (size * size)
    for i in range(size):
        kernel[size * (size // 2) + i] = 1 / size
    for _ in range(max(1, length // size)):
        image = image.filter(ImageFilter.Kernel((size, size), kernel))
    return image


def _recompress(image: Image.Image, quality: int) -> Image.Image:
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", quality=quality)
    return Image.open(io.BytesIO(buffer.getvalue())).convert("RGB")


def apply(image: Image.Image, effect: str, rng: np.random.Generator) -> tuple[Image.Image, np.ndarray, list[dict[str, Any]]]:
    """Returns the changed image, the transform of page positions, and the list of steps with their values."""
    total, steps = np.eye(3), []
    unit = image.width / 1240  # keeps blur strength similar for a card and a full page

    def note(kind: str, **values: Any) -> None:
        steps.append({"type": kind, **values})

    def number(low: float, high: float, digits: int = 2) -> float:
        return round(float(rng.uniform(low, high)), digits)

    def blur(low: float, high: float) -> Image.Image:
        radius = number(low, high)
        note("gaussian_blur", radius=round(radius * unit, 2))
        return image.filter(ImageFilter.GaussianBlur(radius * unit))

    def resize(low: float, high: float) -> Image.Image:
        nonlocal total
        scale = number(low, high)
        size = (round(image.width * scale), round(image.height * scale))
        total = np.diag([size[0] / image.width, size[1] / image.height, 1]) @ total
        note("resize", scale=scale)
        return image.resize(size, RESAMPLE)

    if effect == "rotation":
        quarter_turn = rng.random() < 0.3
        degrees = float(rng.choice([90, 180, 270])) if quarter_turn else number(2.5, 15, 1) * float(rng.choice([-1, 1]))
        on_desk = bool(rng.random() < 0.6)
        image, step = rotate(image, degrees, rng, on_desk)
        total = step @ total
        note("rotation", degrees=degrees, background="desk" if on_desk else "white")
    elif effect == "tilt":
        amount = number(0.05, 0.12, 3)
        image, step, corners = tilt(image, amount, rng)
        total = step @ total
        note("perspective", amount=amount, page_corners=corners)
    elif effect == "blur":
        if rng.random() < 0.65:
            image = blur(1.1, 2.0)
        else:
            length = int(rng.choice([5, 10]))
            image = _motion_blur(image, length)
            note("motion_blur", length=length)
    elif effect == "noise":
        sigma, specks = number(12, 28, 1), number(0.0005, 0.004, 4)
        image = _noise(image, sigma, specks, rng)
        note("noise", sigma=sigma, specks=specks)
    elif effect == "lighting":
        brightness, contrast = (number(0.45, 0.7), number(0.7, 1.0)) if rng.random() < 0.55 else (number(1.2, 1.4), number(0.7, 0.9))
        image = ImageEnhance.Contrast(ImageEnhance.Brightness(image).enhance(brightness)).enhance(contrast)
        note("lighting", brightness=brightness, contrast=contrast)
    elif effect == "shadow":
        strength = number(0.35, 0.65)
        image, angle = _shadow(image, strength, rng)
        note("shadow", strength=strength, angle=angle)
    elif effect == "compression":
        quality = int(rng.integers(12, 28))
        image = _recompress(image, quality)
        note("jpeg_compression", quality=quality)
    elif effect == "photocopy":
        contrast = number(1.2, 1.6)
        image = ImageEnhance.Contrast(image.convert("L").convert("RGB")).enhance(contrast)
        note("grayscale")
        note("contrast", factor=contrast)
        image = _noise(image, 8, 0.002, rng)
        note("noise", sigma=8, specks=0.002)
    elif effect == "zerox":
        # A black-and-white copy from a photocopy shop: no greys left in the paper, toner dirt, and a sheet that was not straight.
        look = str(rng.choice(["normal", "faded", "dark", "copy_of_a_copy"], p=[0.4, 0.2, 0.2, 0.2]))
        degrees = number(0.3, 2.0, 1) * float(rng.choice([-1, 1]))
        gray, step = rotate(image.convert("L").convert("RGB"), degrees, rng, False)
        total = step @ total
        soften = {"normal": 0.5, "faded": 0.6, "dark": 0.7, "copy_of_a_copy": 0.9}[look]
        gray = gray.filter(ImageFilter.GaussianBlur(soften * unit)).convert("L")
        # Tones below "black" become full toner and tones above "white" become clean paper. The synthetic marks have a tone
        # of about 211, so "white" stays above that to keep them on every copy.
        black, white, darkest = {"normal": (70, 225, 15), "faded": (40, 240, 95), "dark": (120, 245, 0), "copy_of_a_copy": (105, 235, 10)}[look]
        data = np.clip((np.asarray(gray, dtype=np.float32) - black) / (white - black), 0, 1) * (250 - darkest) + darkest
        data += rng.normal(0, 7, data.shape)
        h, w = data.shape
        for _ in range(int(rng.integers(25, 90))):
            x, y, r = int(rng.integers(w)), int(rng.integers(h)), int(rng.integers(1, 3))
            data[y : y + r, x : x + r] = 40
        streaks = int(rng.integers(0, 3))
        for _ in range(streaks):
            x = int(rng.integers(w))
            data[:, x : x + 2] -= 45
        edge = number(0.006, 0.02, 3)
        band, left = max(2, round(w * edge)), bool(rng.random() < 0.5)
        shade = np.linspace(0.15, 1, band)
        data[:, :band] *= shade if left else 1
        data[:, w - band :] *= 1 if left else shade[::-1]
        image = Image.fromarray(np.clip(data, 0, 255).astype(np.uint8)).convert("RGB")
        note("rotation", degrees=degrees, background="white")
        note("zerox", look=look, streaks=streaks, dark_edge="left" if left else "right", edge_width=edge)
    elif effect == "low_resolution":
        image = resize(0.5, 0.7)
    elif effect == "combined":
        amount = number(0.03, 0.07, 3)
        image, step, corners = tilt(image, amount, rng)
        total = step @ total
        note("perspective", amount=amount, page_corners=corners)
        degrees = number(2, 7, 1) * float(rng.choice([-1, 1]))
        image, step = rotate(image, degrees, rng, True)
        total = step @ total
        note("rotation", degrees=degrees, background="desk")
        strength = number(0.2, 0.45)
        image, angle = _shadow(image, strength, rng)
        note("shadow", strength=strength, angle=angle)
        image = blur(0.6, 1.1)
        image = _noise(image, 7, 0.0003, rng)
        note("noise", sigma=7, specks=0.0003)
    elif effect == "unreadable":
        # Meant to be impossible to read: the system must ask for a new upload.
        image = resize(0.3, 0.36)
        image = image.filter(ImageFilter.GaussianBlur(image.width / 95))
        note("gaussian_blur", radius=round(image.width / 95, 2))
        image = _noise(image, 24, 0.004, rng)
        note("noise", sigma=24, specks=0.004)
    elif effect != "clean":
        raise ValueError(f"Unknown effect: {effect}")
    return image, total, steps
