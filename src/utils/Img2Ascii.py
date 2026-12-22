import PIL.Image
import PIL.ImageOps
import numpy as np

PIL.Image.MAX_IMAGE_PIXELS = 25_000_000

_BRAILLE_WEIGHTS = np.array(
    [
        [0x01, 0x08],
        [0x02, 0x10],
        [0x04, 0x20],
        [0x40, 0x80],
    ],
    dtype=np.uint16,
)

_BLOCK_CHARS = ('⠀', '░', '▒', '▓', '█')
_ASCII_CHARS = ' .:-=+*#%@'


def _load_grayscale(filename: str) -> PIL.Image.Image:
    with PIL.Image.open(filename) as raw_im:
        if raw_im.mode in ('RGBA', 'LA') or 'transparency' in raw_im.info:
            rgba = raw_im.convert('RGBA')
            background = PIL.Image.new('RGBA', rgba.size, (0, 0, 0, 255))
            composited = PIL.Image.alpha_composite(background, rgba)
            im = composited.convert('L')
        else:
            im = raw_im.convert('L')
    return PIL.ImageOps.autocontrast(im, cutoff=2)


def _compute_grid(
    orig_w: int,
    orig_h: int,
    max_cols: int = 58,
    max_rows: int = 33,
    max_chars: int = 1970,
    char_aspect: float = 0.5,
) -> tuple[int, int]:
    target_ratio = (orig_h / max(orig_w, 1)) * char_aspect
    target_ratio = max(target_ratio, 1e-6)

    cols = max_cols
    rows = max(1, round(cols * target_ratio))
    if rows > max_rows:
        rows = max_rows
        cols = max(1, round(rows / target_ratio))

    cols = max(1, min(cols, max_cols))
    rows = max(1, min(rows, max_rows))

    while (cols + 1) * rows > max_chars and (cols > 1 or rows > 1):
        if cols == 1:
            rows -= 1
        elif rows == 1:
            cols -= 1
        else:
            ratio_drop_col = rows / (cols - 1)
            ratio_drop_row = (rows - 1) / cols
            if abs(ratio_drop_col - target_ratio) <= abs(ratio_drop_row - target_ratio):
                cols -= 1
            else:
                rows -= 1

    return cols, rows


def _render_braille(im: PIL.Image.Image, cols: int, rows: int) -> str:
    width = cols * 2
    height = rows * 4
    resized = im.resize((width, height), PIL.Image.Resampling.LANCZOS)
    arr = np.asarray(resized, dtype=np.float32).copy()

    # Floyd-Steinberg dithering for crisp detail and midtones
    for y in range(height):
        for x in range(width):
            old_val = arr[y, x]
            new_val = 255.0 if old_val >= 128.0 else 0.0
            arr[y, x] = new_val
            err = old_val - new_val
            if x + 1 < width:
                arr[y, x + 1] += err * (7.0 / 16.0)
            if y + 1 < height:
                if x > 0:
                    arr[y + 1, x - 1] += err * (3.0 / 16.0)
                arr[y + 1, x] += err * (5.0 / 16.0)
                if x + 1 < width:
                    arr[y + 1, x + 1] += err * (1.0 / 16.0)

    binary = (arr >= 128.0).astype(np.uint16)
    cells = binary.reshape(rows, 4, cols, 2).transpose(0, 2, 1, 3)
    masks = np.sum(cells * _BRAILLE_WEIGHTS, axis=(2, 3))

    return '\n'.join(
        ''.join(chr(0x2800 + int(val)) for val in row)
        for row in masks
    )


def _render_blocks(im: PIL.Image.Image, cols: int, rows: int) -> str:
    resized = im.resize((cols * 2, rows * 2), PIL.Image.Resampling.LANCZOS)
    arr = np.asarray(resized, dtype=np.float32)
    cells = arr.reshape(rows, 2, cols, 2)

    means = cells.mean(axis=(1, 3))
    vmin = float(means.min())
    vmax = float(means.max())
    span = vmax - vmin

    left = cells[:, :, :, 0].mean(axis=1)
    right = cells[:, :, :, 1].mean(axis=1)
    top = cells[:, 0, :, :].mean(axis=2)
    bottom = cells[:, 1, :, :].mean(axis=2)

    thresh = 70.0
    n_chars = len(_BLOCK_CHARS)
    lines = []
    for r in range(rows):
        row_chars = []
        for c in range(cols):
            lr = float(left[r, c] - right[r, c])
            tb = float(top[r, c] - bottom[r, c])
            if lr > thresh:
                row_chars.append('▌')
            elif lr < -thresh:
                row_chars.append('▐')
            elif tb > thresh:
                row_chars.append('▀')
            elif tb < -thresh:
                row_chars.append('▄')
            else:
                val = float(means[r, c])
                if span <= 0.0:
                    idx = int((val / 255.0) * (n_chars - 1) + 0.5)
                else:
                    idx = int(((val - vmin) / span) * (n_chars - 1) + 0.5)
                idx = max(0, min(n_chars - 1, idx))
                row_chars.append(_BLOCK_CHARS[idx])
        lines.append(''.join(row_chars))

    return '\n'.join(lines)


def _render_ascii(im: PIL.Image.Image, cols: int, rows: int) -> str:
    resized = im.resize((cols, rows), PIL.Image.Resampling.LANCZOS)
    arr = np.asarray(resized, dtype=np.float32)
    vmin = float(arr.min())
    vmax = float(arr.max())
    span = vmax - vmin
    n_chars = len(_ASCII_CHARS)

    if span <= 0.0:
        idx_arr = np.rint((arr / 255.0) * (n_chars - 1)).astype(np.int32)
    else:
        idx_arr = np.rint(((arr - vmin) / span) * (n_chars - 1)).astype(np.int32)
    idx_arr = np.clip(idx_arr, 0, n_chars - 1)

    return '\n'.join(
        ''.join(_ASCII_CHARS[int(i)] for i in row)
        for row in idx_arr
    )


def ImgToAscii(filename: str, style: str = 'braille') -> list[str]:
    im = _load_grayscale(filename)
    orig_w, orig_h = im.size
    cols, rows = _compute_grid(orig_w, orig_h)

    selected = (style or 'braille').lower()
    if selected == 'blocks':
        art = _render_blocks(im, cols, rows)
    elif selected == 'ascii':
        art = _render_ascii(im, cols, rows)
    else:
        art = _render_braille(im, cols, rows)

    return [art]


def ImgToAsciiCustom(filename: str) -> list[str]:
    return ImgToAscii(filename, style='ascii')
