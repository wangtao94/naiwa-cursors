#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["pillow"]
# ///

import argparse
import json
import os
import re
import struct
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image


CURSORS = {
    "normal_select": "default left_ptr arrow top_left_arrow",
    "text_select": "text xterm ibeam",
    "link_select": (
        "pointer hand hand1 hand2 pointing_hand openhand "
        "e29285e634086352946a0e7090d73106 9d800788f1b08800ae810202380a0822"
    ),
    "working_in_background": (
        "progress left_ptr_watch half-busy 00000000000000020006000e7e9ffc3f "
        "08e8e1c95fe2fc01f976f1e063a24ccd 3ecb610c1bf2410f44200f48c40d3599"
    ),
    "busy": "wait watch",
    "vertical_resize": (
        "ns-resize v_double_arrow sb_v_double_arrow n-resize s-resize top_side "
        "bottom_side row-resize split_v size_ver "
        "00008160000006810000408080010102 2870a09082c103050810ffdffffe0204"
    ),
    "horizontal_resize": (
        "ew-resize h_double_arrow sb_h_double_arrow e-resize w-resize left_side "
        "right_side col-resize split_h size_hor "
        "028006030e0e7ebffc7f7070c0600140 14fef782d02440884392942c11205230"
    ),
    "diagonal_resize_nwse": (
        "nwse-resize bd_double_arrow nw-resize se-resize top_left_corner "
        "bottom_right_corner size_fdiag c7088f0f3e6c8088236ef8e1e3e70000"
    ),
    "diagonal_resize_nesw": (
        "nesw-resize fd_double_arrow ne-resize sw-resize top_right_corner "
        "bottom_left_corner size_bdiag fcf1c3c7cd4491d801f1e1c78f100000"
    ),
    "move": (
        "move fleur all-scroll all-resize size_all grab grabbing closedhand dnd-move "
        "4498f0e0c1937ffe01fd06f973665830 9081237383d90e509aa00f00170e968f"
    ),
    "help_select": (
        "help question_arrow whats_this left_ptr_help "
        "d9ce0ab605698f320427677b458ad60b 5c6cd98b3f3ebcb1f9c7f1c204630408"
    ),
    "unavailable": (
        "not-allowed no-drop crossed_circle circle forbidden dnd-no-drop "
        "03b6e0fcb3499374a867c041f52298f0"
    ),
    "alternate_select": "up_arrow center_ptr sb_up_arrow up-arrow",
    "precision_select": "crosshair cross tcross cross_reverse diamond_cross plus",
    "handwriting": "pencil draft",
    "location_select": "pin",
    "person_select": "person",
}
FILE_HEADER = struct.Struct("<4sIII")
TOC_ENTRY = struct.Struct("<III")
IMAGE_HEADER = struct.Struct("<IIIIIIIII")
FILE_VERSION = 0x00010000
IMAGE_TYPE = 0xFFFD0002


def parse_sizes(value):
    try:
        sizes = [int(size) for size in value.split(",")]
    except ValueError:
        raise argparse.ArgumentTypeError("尺寸必须是以逗号分隔的整数") from None
    if any(not 1 <= size <= 1024 for size in sizes) or len(set(sizes)) != len(sizes):
        raise argparse.ArgumentTypeError("尺寸必须在 1–1024 之间且不能重复")
    return sizes


def write_cursor(path, master, hotspot, sizes):
    with Image.open(master) as source:
        image = source.convert("RGBA")
    with path.open("wb") as cursor:
        cursor.write(FILE_HEADER.pack(b"Xcur", FILE_HEADER.size, FILE_VERSION, len(sizes)))
        offset = FILE_HEADER.size + len(sizes) * TOC_ENTRY.size
        for size in sizes:
            cursor.write(TOC_ENTRY.pack(IMAGE_TYPE, size, offset))
            offset += IMAGE_HEADER.size + size * size * 4
        for size in sizes:
            xhot, yhot = (min(size - 1, max(0, round(value * size / 256))) for value in hotspot)
            cursor.write(IMAGE_HEADER.pack(
                IMAGE_HEADER.size, IMAGE_TYPE, size, 1, size, size, xhot, yhot, 0
            ))
            rgba = image.resize((size, size), Image.Resampling.LANCZOS).tobytes()
            pixels = bytearray(len(rgba))
            for i in range(0, len(rgba), 4):
                red, green, blue, alpha = rgba[i:i + 4]
                pixels[i:i + 4] = (
                    (blue * alpha + 127) // 255,
                    (green * alpha + 127) // 255,
                    (red * alpha + 127) // 255,
                    alpha,
                )
            cursor.write(pixels)


def verify_cursors(directory, sizes):
    for names in CURSORS.values():
        name, *aliases = names.split()
        path = directory / name
        data = path.read_bytes()
        if FILE_HEADER.unpack_from(data) != (b"Xcur", FILE_HEADER.size, FILE_VERSION, len(sizes)):
            raise ValueError(f"{path} 的 XCursor 文件头不正确")
        offset = FILE_HEADER.size + len(sizes) * TOC_ENTRY.size
        for i, size in enumerate(sizes):
            toc = TOC_ENTRY.unpack_from(data, FILE_HEADER.size + i * TOC_ENTRY.size)
            if toc != (IMAGE_TYPE, size, offset):
                raise ValueError(f"{path} 的 {size}px 图像索引不正确")
            header, kind, subtype, version, width, height, xhot, yhot, delay = (
                IMAGE_HEADER.unpack_from(data, offset)
            )
            if (
                (header, kind, subtype, version, width, height, delay)
                != (IMAGE_HEADER.size, IMAGE_TYPE, size, 1, size, size, 0)
                or xhot >= size or yhot >= size
            ):
                raise ValueError(f"{path} 的 {size}px 图像头或热点不正确")
            offset += IMAGE_HEADER.size + size * size * 4
        if offset != len(data):
            raise ValueError(f"{path} 的像素数据长度不正确")
        for alias in aliases:
            link = directory / alias
            if not link.is_symlink() or os.readlink(link) != name:
                raise ValueError(f"{link} 应为指向 {name} 的相对软链")
    for path in directory.iterdir():
        if path.is_symlink() and not path.exists():
            raise ValueError(f"{path} 的软链目标不存在")


def main():
    parser = argparse.ArgumentParser(description="从 PNG 母版构建奶蛙 XCursor 主题")
    parser.add_argument("--sizes", type=parse_sizes, default="24,32,48,64,96",
                        help="以逗号分隔的尺寸（默认 24,32,48,64,96）")
    parser.add_argument("--output", type=Path, help="主题输出目录（默认 linux/dist/<主题名>）")
    parser.add_argument("--theme-name", default="NaiwaCursors", help="主题名称（默认 NaiwaCursors）")
    parser.add_argument("--verify", action="store_true", help="检查生成的光标和软链")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", args.theme_name):
        parser.error("主题名称须以英文字母或数字开头，只允许英文字母、数字、点、下划线和连字符")

    script_dir = Path(__file__).resolve().parent
    root = script_dir.parent
    dist = script_dir / "dist"
    output = (args.output or dist / args.theme_name).resolve()
    if (args.output is None or output.is_relative_to(root)) and dist not in output.parents:
        parser.error("仓库内的主题必须输出到 linux/dist/ 的子目录")

    try:
        manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
        states = {Path(state["file"]).stem: state for state in manifest["states"]}
        if states.keys() != CURSORS.keys() or len(manifest["states"]) != len(CURSORS):
            raise ValueError("manifest.json 中的状态与 XCursor 映射不一致")
        cursors = output / "cursors"
        if cursors.is_symlink():
            raise ValueError(f"{cursors} 必须是实际目录")
        output.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=output.parent) as temporary:
            staging = Path(temporary)
            staged_cursors = staging / "cursors"
            staged_cursors.mkdir()
            for state_name, names in CURSORS.items():
                name, *aliases = names.split()
                state = states[state_name]
                master = root / "cursor_assets" / "masters" / state["master"]
                write_cursor(staged_cursors / name, master, state["hotspot_256"], args.sizes)
                for alias in aliases:
                    (staged_cursors / alias).symlink_to(name)
            (staging / "index.theme").write_text(
                f"[Icon Theme]\nName={args.theme_name}\n"
                "Comment=奶蛙鼠标光标套装 / Naiwa Cursors\nInherits=Adwaita\n",
                encoding="utf-8",
            )
            cursors.mkdir(parents=True, exist_ok=True)
            for path in staged_cursors.iterdir():
                path.replace(cursors / path.name)
            (staging / "index.theme").replace(output / "index.theme")
        if args.verify:
            verify_cursors(cursors, args.sizes)
            print(f"自检通过，已验证 {len(CURSORS)} 个主光标及其软链")
    except (OSError, ValueError, struct.error) as error:
        parser.exit(1, f"构建失败：{error}\n")
    print(f"主题已构建到 {output}")


if __name__ == "__main__":
    main()
