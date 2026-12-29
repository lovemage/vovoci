"""Turn the 16:9 parrot GIF from Gemini into the round floating-button animation.

Usage: python scripts/build-floating-parrot.py parrot.gif
Writes floating_parrot.webp (app) and site/floating-parrot.webp (website).
"""
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageSequence, ImageStat


ROOT = Path(__file__).resolve().parent.parent
RIM_COLOR = (18, 58, 92, 255)


def round_mask(size: int) -> Image.Image:
    scale = 8
    mask = Image.new("L", (size * scale, size * scale), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size * scale - 1, size * scale - 1), fill=255)
    return mask.resize((size, size), Image.LANCZOS)


def read_square_frames(source: Path) -> list[tuple[Image.Image, int]]:
    """Return centre-cropped (frame, duration) pairs."""
    frames = []
    with Image.open(source) as gif:
        for frame in ImageSequence.Iterator(gif):
            rgb = frame.convert("RGB")
            side = min(rgb.size)
            left, top = (rgb.width - side) // 2, (rgb.height - side) // 2
            duration = int(frame.info.get("duration", 0) or 100)
            frames.append((rgb.crop((left, top, left + side, top + side)), duration))
    return frames


def difference(first: Image.Image, second: Image.Image) -> float:
    return sum(ImageStat.Stat(ImageChops.difference(first, second)).mean)


def smoothest_loop(frames: list[tuple[Image.Image, int]]) -> list[tuple[Image.Image, int]]:
    """Trim the ends where the last frame leads back into the first most smoothly."""
    small = [frame.resize((72, 72), Image.LANCZOS) for frame, _duration in frames]
    shortest = max(2, len(frames) * 2 // 3)
    candidates = [
        (difference(small[end], small[start]), start, end)
        for start in range(len(frames))
        for end in range(start + shortest - 1, len(frames))
    ]
    if not candidates:
        return frames
    seam, start, end = min(candidates)
    print(f"loop: frames {start}-{end} of {len(frames)}, seam {seam / 3:.1f}")
    return frames[start : end + 1]


def render(frames: list[Image.Image], size: int) -> list[Image.Image]:
    outer = round_mask(size)
    inset = round(size * 0.04)
    content = size - 2 * inset
    inner = round_mask(content)
    result = []
    for frame in frames:
        disc = Image.new("RGBA", (size, size), RIM_COLOR)
        disc.paste(frame.resize((content, content), Image.LANCZOS), (inset, inset), inner)
        disc.putalpha(outer)
        result.append(disc)
    return result


def save(frames: list[Image.Image], durations: list[int], target: Path) -> None:
    frames[0].save(
        target, save_all=True, append_images=frames[1:], duration=durations, loop=0, quality=88, method=6
    )
    print(f"{target.relative_to(ROOT)}: {len(frames)} frames, {target.stat().st_size // 1024} KB")


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    loop = smoothest_loop(read_square_frames(Path(sys.argv[1])))
    frames = [frame for frame, _duration in loop]
    durations = [duration for _frame, duration in loop]
    save(render(frames, 216), durations, ROOT / "floating_parrot.webp")
    save(render(frames, 240), durations, ROOT / "site" / "floating-parrot.webp")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
