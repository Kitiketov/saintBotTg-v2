"""Build the decorative Cyrillic and numeral fonts from the Figma SVG exports."""

from pathlib import Path
from xml.etree import ElementTree

import pathops
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.transformPen import TransformPen
from fontTools.svgLib.path import parse_path

ASSETS = Path(__file__).resolve().parents[1] / "src/shared/assets"
SVG = "{http://www.w3.org/2000/svg}"
ALPHABET = "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ"
# These exports include an extra 24 px above the letter body for the accent.
TOP_EXTENDED_LETTERS = "ЁЙ"
UNITS_PER_EM = 1000
DIGITS = "0123456789"
# The Figma headings use a 2 px gap for the 30 px letter component.
TRACKING = round(2 / 30 * UNITS_PER_EM)


def read_outline(source: Path):
    root = ElementTree.parse(source).getroot()
    x, y, width, height = map(float, root.attrib["viewBox"].split())
    if (x, y) != (0, 0) or any("transform" in node.attrib for node in root.iter()):
        raise ValueError(f"Unexpected SVG coordinate system: {source}")
    (vector,) = list(root.iter(f"{SVG}path"))

    outline = pathops.Path()
    if vector.get("fill-rule") == "evenodd":
        outline.fillType = pathops.FillType.EVEN_ODD
    parse_path(vector.attrib["d"], outline.getPen())
    if any("clip-path" in node.attrib for node in root.iter()):
        (clip,) = list(root.iter(f"{SVG}rect"))
        if (float(clip.attrib["width"]), float(clip.attrib["height"])) != (width, height):
            raise ValueError(f"Unexpected glyph clip: {source}")
        box = pathops.Path()
        box.moveTo(0, 0)
        box.lineTo(width, 0)
        box.lineTo(width, height)
        box.lineTo(0, height)
        box.close()
        outline = pathops.op(outline, box, pathops.PathOp.INTERSECTION)
    else:
        outline = pathops.simplify(outline)
    return width, height, outline


def build_font(characters, family, source_for, tracking, descent, reference_height=None):
    postscript_name = family.replace(" ", "") + "-Regular"
    font = FontBuilder(UNITS_PER_EM, isTTF=False)
    mapping = {ord(char): f"uni{ord(char):04X}" for char in characters}
    font.setupGlyphOrder([".notdef", "space", *mapping.values()])
    font.setupCharacterMap({32: "space", **mapping})
    metrics = {".notdef": (500, 0), "space": (330, 0)}
    charstrings = {
        name: T2CharStringPen(advance, None).getCharString()
        for name, (advance, _) in metrics.items()
    }

    for code, name in mapping.items():
        width, height, outline = read_outline(source_for(chr(code)))
        scale = UNITS_PER_EM / (reference_height or height)
        baseline = height * scale if chr(code) in TOP_EXTENDED_LETTERS else UNITS_PER_EM
        transform = (scale, 0, 0, -scale, 0, baseline)
        advance = round(width * scale) + tracking
        bounds = BoundsPen(None)
        outline.draw(TransformPen(bounds, transform))
        charstring = T2CharStringPen(advance, None)
        outline.draw(TransformPen(charstring, transform))
        charstrings[name] = charstring.getCharString()
        metrics[name] = (advance, round(bounds.bounds[0]))

    font.setupHorizontalMetrics(metrics)
    font.setupHorizontalHeader(ascent=UNITS_PER_EM, descent=descent)
    font.setupNameTable(
        {
            "familyName": family,
            "styleName": "Regular",
            "uniqueFontIdentifier": f"{family} Regular 1.0",
            "fullName": f"{family} Regular",
            "psName": postscript_name,
        }
    )
    font.setupOS2(
        sTypoAscender=UNITS_PER_EM,
        sTypoDescender=descent,
        usWinAscent=UNITS_PER_EM,
        usWinDescent=-descent,
    )
    font.setupPost()
    font.setupCFF(postscript_name, {}, charstrings, {})
    font.font["head"].created = font.font["head"].modified = 2082844800
    font.font.recalcTimestamp = False
    font.font.flavor = "woff2"
    font.save(ASSETS / (family.lower().replace(" ", "-") + ".woff2"))


def digit_source(digit):
    if digit in "01":
        return ASSETS / "home" / f"digit-{digit}.svg"
    return ASSETS / "glyphs" / "digits" / f"{digit}.svg"


def main():
    build_font(
        ALPHABET,
        "Kotanta Display",
        lambda letter: ASSETS / "glyphs" / "letters" / f"{ord(letter):x}.svg",
        tracking=TRACKING,
        descent=-240,
        reference_height=100,
    )
    build_font(DIGITS, "Kotanta Digits", digit_source, tracking=0, descent=0)


if __name__ == "__main__":
    main()
