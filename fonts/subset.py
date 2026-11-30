"""頁で使う字だけに書体を絞って、woff2 を作り直す (index.html の文を替えた後に回す)。

    pip install fonttools brotli
    python3 fonts/subset.py <元の TTF を置いた場所>

元の TTF (どれも SIL Open Font License 1.1・https://github.com/google/fonts の ofl/ の下):
IBMPlexSansJP-Regular / -SemiBold (ibmplexsansjp)・IBMPlexMono-Regular / -Medium (ibmplexmono)・
ShipporiMincho-SemiBold / -Bold (shipporimincho)。

絞った書体は元の書体の改変に当たる。IBM Plex は予約された名前 (Plex) を改変した物に使えないので、
中の名前を Hakari Sans JP / Hakari Mono に替える。しっぽり明朝に予約された名前は無いが、揃えて Hakari Mincho にする。
字の形は変えていない。回さなくても頁は動く (足りない字は端末の書体で出る)。
"""

from __future__ import annotations

import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent
SITE = HERE.parent
SOURCES = [SITE / "index.html", SITE / "style.css"]
ALWAYS = "".join(chr(c) for c in range(0x20, 0x7F)) + "、。・「」（）〜ー…—“”→↗"
FEATURES = ["kern", "liga", "ccmp", "locl", "mark", "mkmk", "palt", "tnum"]
FONTS = [  # (元のファイル, 出すファイル, 中の名前, 太さの名前, 元の書体の名前, 和文を持つか)
    ("IBMPlexSansJP-Regular.ttf", "hakari-sans-jp-400.woff2", "Hakari Sans JP", "Regular", "IBM Plex Sans JP", True),
    ("IBMPlexSansJP-SemiBold.ttf", "hakari-sans-jp-600.woff2", "Hakari Sans JP", "SemiBold", "IBM Plex Sans JP", True),
    ("ShipporiMincho-SemiBold.ttf", "hakari-mincho-600.woff2", "Hakari Mincho", "SemiBold", "Shippori Mincho", True),
    ("ShipporiMincho-Bold.ttf", "hakari-mincho-700.woff2", "Hakari Mincho", "Bold", "Shippori Mincho", True),
    ("IBMPlexMono-Regular.ttf", "hakari-mono-400.woff2", "Hakari Mono", "Regular", "IBM Plex Mono", False),
    ("IBMPlexMono-Medium.ttf", "hakari-mono-500.woff2", "Hakari Mono", "Medium", "IBM Plex Mono", False),
]


def rename(font: TTFont, family: str, style: str, origin: str) -> None:
    """名前の表を替える。著作権 (0)・ライセンス (13・14) は残し、ほかの名前は捨てる。"""
    names = font["name"]
    keep: dict[int, str | None] = {0: None, 13: None, 14: None}
    for record in list(names.names):
        if record.nameID in keep and keep[record.nameID] is None:
            keep[record.nameID] = record.toUnicode()
    names.names = []
    full = f"{family} {style}"
    values = {
        1: family,
        2: style,
        3: f"{full}; subset",
        4: full,
        6: full.replace(" ", ""),
        10: f"Subset of {origin}, renamed as the SIL Open Font License asks for modified versions.",
    }
    for name_id, text in {**{k: v for k, v in keep.items() if v}, **values}.items():
        names.setName(text, name_id, 3, 1, 0x409)


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    src = Path(sys.argv[1])
    chars = set(ALWAYS)
    for path in SOURCES:
        chars |= set(path.read_text(encoding="utf-8"))
    text = "".join(sorted(c for c in chars if c >= " "))
    for source, out, family, style, origin, japanese in FONTS:
        options = subset.Options()
        options.flavor = "woff2"
        options.layout_features = FEATURES
        options.name_IDs = ["*"]
        options.notdef_outline = True
        found = next(iter(src.rglob(source)), None)
        if found is None:
            raise SystemExit(f"{source} が {src} の下に無い")
        font = subset.load_font(str(found), options)
        subsetter = subset.Subsetter(options)
        subsetter.populate(text=text if japanese else "".join(c for c in text if c < "　"))
        subsetter.subset(font)
        rename(font, family, style, origin)
        wanted = set(text) if japanese else {c for c in text if c < "ɐ"}
        missing = sorted(wanted - {chr(c) for c in font.getBestCmap()} - {" ", "　"})
        subset.save_font(font, str(HERE / out), options)
        print(
            f"{out}: {(HERE / out).stat().st_size / 1024:.0f} KB・{len(font.getBestCmap())} 字"
            + (f"・この書体に無い字 {len(missing)} ({''.join(missing[:40])})" if missing else "")
        )


if __name__ == "__main__":
    main()
