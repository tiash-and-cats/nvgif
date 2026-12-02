import argparse
from nvgif import NVGIF
from nvgif._core.v5 import NVGIFv5
from PIL import Image, ImageTk
import tkinter as tk

def make_checker(size, square=8, c1=(192, 192, 192), c2=(255, 255, 255)):
    bg = Image.new("RGB", size, c1)
    for y in range(0, size[1], square):
        for x in range(0, size[0], square):
            if (x // square + y // square) % 2 == 0:
                for i in range(square):
                    for j in range(square):
                        if x + i < size[0] and y + j < size[1]:
                            bg.putpixel((x + i, y + j), c2)
    return bg

def view_image(img, title):
    w, h = img.size
    win = tk.Tk()
    win.title(title)
    sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
    scale = min(1, (sw * 0.9) / w, (sh * 0.9) / h)
    size = int(w * scale), int(h * scale)

    canvas = tk.Canvas(win, width=size[0], height=size[1], bg="#888")
    canvas.pack(fill="both", expand=True)
    checker = make_checker(size)
    img = img.convert("RGBA").resize(size, Image.LANCZOS)
    composite = Image.alpha_composite(checker.convert("RGBA"), img)
    tk_img = ImageTk.PhotoImage(composite)
    canvas.create_image(size[0] // 2, size[1] // 2, anchor="center", image=tk_img)
    win.mainloop()

def main():
    parser = argparse.ArgumentParser(
        description="Not Very Good Image Format CLI"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    encode = sub.add_parser("encode", help="Encode PNG to NVGIF")
    encode.add_argument("input", help="Input image file (.png/.jpeg/.bmp/etc.)")
    encode.add_argument("output", help="Output file (.nvg)")
    encode.add_argument(
        "-V", "--version",
        type=int, choices=[1, 2, 3, 4, 5, 6], 
        default=6, help="NVGIF version (default: 6)"
    )
    encode.add_argument(
        "-c", "--compression",
        choices=["none", "rle", "zlib", "rlezlib", "rgb565"], 
        nargs="*", help="Compression type (rlezlib only for v4,"
        " rgb565 and multiple values, e.g. -c rle zlib, for >=v5)"
    )
    encode.add_argument(
        "-a", "--alpha", action="store_true", 
        help="Enable alpha (NVGIF v3+ only)"
    )

    decode = sub.add_parser("decode", help="Convert NVGIF to PNG")
    decode.add_argument("input", help="Input .nvg file")
    decode.add_argument("output", help="Output file (.png)")

    info = sub.add_parser("info", help="Display basic header info from a NVGIF file")
    info.add_argument("input", help="Input image file (.nvg)")

    view = sub.add_parser("view", help="View a still NVGIF")
    view.add_argument("input", help="Input .nvg file")

    args = parser.parse_args()
    nv = NVGIF()

    if args.command == "encode":        nv.encode(
            args.input,
            version=args.version, 
            compression=args.compression, 
            alpha=args.alpha
        ).save(args.output)        print(f"✓ Encoded NVGIF v{args.version}: {args.input} → {args.output}")

    elif args.command == "decode":
        nv.decode(args.input).save(args.output)
        print(f"✓ Decoded NVGIF: {args.input} → {args.output}")

    elif args.command == "info":
        with open(args.input, "rb") as f:
            magic = f.read(3)
            if magic != b"NVG":
                print("✗ Not a valid NVGIF file")
                return
            ver = f.read(1)[0]

            if ver == 1:
                hdr = f.read(4)
                w = int.from_bytes(hdr[0:2], "big")
                h = int.from_bytes(hdr[2:4], "big")
                print(f"NVGIF v1: {w}x{h}")

            elif ver == 2:
                hdr = f.read(5)
                comp = hdr[0]
                w = int.from_bytes(hdr[1:3], "big")
                h = int.from_bytes(hdr[3:5], "big")
                comp_str = {0: "None", 1: "RLE"}[comp]
                print(f"NVGIF v2: {w}x{h}, compression={comp_str}")

            elif ver in (3, 4, 5):
                hdr = f.read(7 if ver < 5 else 7)  # width+height+alpha+comp
                comp = hdr[0]
                alpha = hdr[1]
                w = int.from_bytes(hdr[2:4], "big")
                h = int.from_bytes(hdr[4:6], "big")
                if ver == 4:
                    comp_str = {0: "None", 1: "RLE", 2: "Zlib", 3: "RLE+Zlib"}[comp]
                elif ver == 5:
                    c = []
                    if comp & NVGIFv5.CompressionType.RGB565: c.append("RGB565")
                    if comp & NVGIFv5.CompressionType.RLE: c.append("RLE")
                    if comp & NVGIFv5.CompressionType.ZLIB: c.append("ZLib")
                    comp_str = "+".join(c) if c else "None"
                print(f"NVGIF v{ver}: {w}x{h}, compression={comp_str
                      }, alpha={'Yes' if alpha else 'No'}")

            elif ver == 6:
                hdr = f.read(7)  # comp+alpha+width+height+reserved
                comp = hdr[0]
                alpha = hdr[1]
                w = int.from_bytes(hdr[2:4], "big")
                h = int.from_bytes(hdr[4:6], "big")
                checksum = int.from_bytes(f.read(4), "big")
                c = []
                if comp & NVGIFv5.CompressionType.RGB565: c.append("RGB565")
                if comp & NVGIFv5.CompressionType.RLE: c.append("RLE")
                if comp & NVGIFv5.CompressionType.ZLIB: c.append("ZLib")
                comp_str = "+".join(c) if c else "None"
                print(f"NVGIF v6: {w}x{h}, compression={comp_str
                      }, alpha={'Yes' if alpha else 'No'}, checksum=0x{
                      checksum:08X}")

            else:
                print("✗ Unsupported NVGIF version")
            
    elif args.command == "view":
        img = nv.decode(args.input)
        view_image(img, f"python {__file__} view {args.input}")

if __name__ == "__main__":
    main()
