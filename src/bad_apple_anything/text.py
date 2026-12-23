"""Turn frames into lines of text, for targets that show text."""

from bad_apple_anything.video import Frame, VideoInfo, fit

# Indexed by [top pixel][bottom pixel].
BLOCKS = ((" ", "▄"), ("▀", "█"))
# From black to white.
ASCII_RAMP = " .:-=+*#%@"
# Maps each gray level to the code of its character, for bytes.translate().
ASCII_TABLE = bytes(ord(ASCII_RAMP[gray * len(ASCII_RAMP) // 256]) for gray in range(256))


def blocks_size(info: VideoInfo, columns: int, lines: int) -> tuple[int, int]:
    """Return the largest frame size that render_blocks() can fit in this many characters."""
    width, height = fit((info.width, info.height), (columns, lines * 2))
    return width, max(2, height - height % 2)


def render_blocks(frame: Frame) -> list[str]:
    """Return a black-and-white frame as lines of half-block characters. The height must be even."""
    return [
        "".join(
            BLOCKS[top][bottom] for top, bottom in zip(frame.row(y), frame.row(y + 1), strict=True)
        )
        for y in range(0, frame.height, 2)
    ]


def ascii_size(info: VideoInfo, columns: int, lines: int) -> tuple[int, int]:
    """Return the largest frame size that render_ascii() can fit in this many characters."""
    # A character cell is about twice as tall as it is wide.
    return fit((info.width * 2, info.height), (columns, lines))


def render_ascii(frame: Frame) -> list[str]:
    """Return a gray frame as lines of ASCII characters, one pixel each."""
    text = frame._replace(pixels=frame.pixels.translate(ASCII_TABLE))
    return [text.row(y).decode("ascii") for y in range(text.height)]
