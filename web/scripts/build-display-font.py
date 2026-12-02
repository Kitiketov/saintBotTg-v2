"""Build the decorative uppercase alphabet from the Figma SVG exports."""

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
UNITS_PER_EM = 1000
SCALE = 10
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
    return width, outline


def main():
    font = FontBuilder(UNITS_PER_EM, isTTF=False)
    mapping = {ord(letter): f"uni{ord(letter):04X}" for letter in ALPHABET}
    font.setupGlyphOrder([".notdef", "space", *mapping.values()])
    font.setupCharacterMap({32: "space", **mapping})
    metrics = {".notdef": (500, 0), "space": (330, 0)}
    charstrings = {
        name: T2CharStringPen(advance, None).getCharString()
        for name, (advance, _) in metrics.items()
    }

    transform = (SCALE, 0, 0, -SCALE, 0, UNITS_PER_EM)
    for code, name in mapping.items():
        width, outline = read_outline(ASSETS / "glyphs" / "letters" / f"{code:x}.svg")
        advance = round(width * SCALE) + TRACKING
        bounds = BoundsPen(None)
        outline.draw(TransformPen(bounds, transform))
        charstring = T2CharStringPen(advance, None)
        outline.draw(TransformPen(charstring, transform))
        charstrings[name] = charstring.getCharString()
        metrics[name] = (advance, round(bounds.bounds[0]))

    font.setupHorizontalMetrics(metrics)
    font.setupHorizontalHeader(ascent=1000, descent=-240)
    font.setupNameTable(
        {
            "familyName": "Kotanta Display",
            "styleName": "Regular",
            "uniqueFontIdentifier": "Kotanta Display Regular 1.0",
            "fullName": "Kotanta Display Regular",
            "psName": "KotantaDisplay-Regular",
        }
    )
    font.setupOS2(sTypoAscender=1000, sTypoDescender=-240, usWinAscent=1000, usWinDescent=240)
    font.setupPost()
    font.setupCFF("KotantaDisplay-Regular", {}, charstrings, {})
    font.font["head"].created = font.font["head"].modified = 2082844800
    font.font.recalcTimestamp = False
    font.font.flavor = "woff2"
    font.save(ASSETS / "kotanta-display.woff2")


if __name__ == "__main__":
    main()
