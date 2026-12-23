"""Draws the logo from scratch and writes docs/logo.svg, docs/logo.png and cs2trans/icon.ico. Needs Edge and ffmpeg.

Everything is original: the soldiers are built from plain shapes, and the letters are drawn here. No game artwork or font is used.
"""
import math
import struct
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
OR, BL, W = "#fba919", "#27348b", "#ffffff"


class Fig:
    def __init__(s,bg): s.bg,s.o=bg,[]
    def add(s,shape,gap=2.2): # each part gets a thin gap in the background colour where it lies over another
        if gap: s.o.append(f'<g fill="{s.bg}" stroke="{s.bg}" stroke-width="{gap*2}" stroke-linejoin="round" stroke-linecap="round">{shape}</g>')
        s.o.append(f'<g fill="{W}">{shape}</g>')
    def limb(s,*pts):
        out=""
        for (x,y,r),(u,v,q) in zip(pts,pts[1:]):
            a=math.atan2(v-y,u-x); d=math.hypot(u-x,v-y); b=math.acos(max(-1,min(1,(r-q)/d)))
            P=lambda cx,cy,rr,t:f"{cx+rr*math.cos(t):.1f} {cy+rr*math.sin(t):.1f}"
            out+=f'<path d="M{P(x,y,r,a+b)}L{P(u,v,q,a+b)}L{P(u,v,q,a-b)}L{P(x,y,r,a-b)}Z"/>'
        return out+"".join(f'<circle cx="{x}" cy="{y}" r="{r}"/>' for x,y,r in pts)
    def boot(s,x,y): return f'<path transform="translate({x} {y})" d="M-6 -7 H5 L7 0 Q17 1 18 8 H-7 Z"/>'
    def rifle(s,x,y,a,k=1):
        return (f'<g transform="translate({x} {y}) rotate({a}) scale({k})"><path d="M-30 -5 L-11 -5 V2 L-19 3 L-28 9 H-31 Z M-13 -6 H16 V3 H-13 Z M15 -5 H35 V1.5 H15 Z M34 -3.4 H50 V-.6 H34 Z M47 -4.5 H53 V.6 H47 Z M-4 2 H3 L-1 13 H-8 Z M7 2 H14 L18 15 L11 17 Z M-2 -11 H10 V-7.5 H-2 Z M1 -8 H3 V-5 H1 Z M6 -8 H8 V-5 H6 Z M30 -9 H32 V-4 H30 Z"/></g>')
    def head(s,x,y,a=0):
        face=f'<path d="M-7 -2 H9 L11 3 L9.5 5 L9 10 Q6 13 0 12 L-1 17 H-10 L-8 6 Z"/>'
        helm=f'<path d="M-13 3 V-3 Q-12 -15 1 -15 Q12 -15 13 -4 L16 -2 V1 H4 L2 3 L1 9 Q-3 12 -7 9 L-9 5 Z"/>'
        g=lambda z:f'<g transform="translate({x} {y}) rotate({a})">{z}</g>'
        s.add(g(face)); s.add(g(helm),1.3); s.o.append(g(f'<circle cx="-3" cy="4" r="2.6" fill="{s.bg}"/><path d="M-12 -4 Q0 -7 13 -5" fill="none" stroke="{s.bg}" stroke-width="1.3"/>'))
def kneel(bg):
    f=Fig(bg)
    f.add('<path d="M36 160 Q30 161 29 168 L27 190 Q28 195 35 195 L46 194 L50 164 Z"/>')                        # pack
    f.add(f.limb((50,205,11.5),(43,241,8))+f.limb((43,241,7.5),(25,244,5))+'<path d="M27 238 L16 236 Q13 243 15 250 H31 Z"/>')   # rear leg
    f.add(f.limb((60,170,9),(82,185,6.3))+f.limb((82,185,6),(101,171,4.6)))                                             # far arm
    f.add(f.limb((57,171,13.5),(51,202,12)))                                                                     # body
    f.add('<path d="M64 183 h9 q3 0 3 3 v9 q0 3 -3 3 h-11 z"/>',1.6)
    f.add(f.limb((53,206,12),(84,207,9.2))+f.limb((84,207,8.6),(83,238,6)) + f.boot(83,242))                       # front leg
    f.o.append(f'<path d="M76 200 Q86 203 92 212" fill="none" stroke="{bg}" stroke-width="1.8"/>')
    f.head(69,148,3)
    f.add(f.rifle(80,166,0,.86))
    f.add(f.limb((53,170,8.6),(57,190,6.6))+f.limb((57,190,6.2),(76,174,5)))                                             # near arm
    return "".join(f.o)


YA=lambda c:f'<path transform="translate(63 53)" fill="{c}" fill-rule="evenodd" d="M19 28 V-28 H-2 Q-20 -28 -20 -11 Q-20 1 -9 5 L-22 28 H-9 L2 7 H8 V28 Z M8 -18 V-3 H0 Q-8 -3 -8 -10.5 Q-8 -18 0 -18 Z"/>'
A=lambda c:f'<path transform="translate(193 53)" fill="{c}" fill-rule="evenodd" d="M-25 28 L-6 -28 H6 L25 28 H13 L9 15 H-9 L-13 28 Z M-6 5 H6 L0 -14 Z"/>'
bub=lambda x,c:f'<path d="M{x+20} 10 H{x+92} Q{x+104} 10 {x+104} 22 V84 Q{x+104} 97 {x+92} 97 H{x+66} L{x+52} 113 L{x+38} 97 H{x+20} Q{x+8} 97 {x+8} 84 V22 Q{x+8} 10 {x+20} 10 Z" fill="{c}" stroke="#fff" stroke-width="5" stroke-linejoin="round"/>'


def svg(inside):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256"><rect width="128" height="256" fill="{OR}"/>'
            f'<rect x="128" width="128" height="256" fill="{BL}"/>{inside}</svg>')


soldier = lambda bg: f'<g transform="translate(125.5 250) scale(1.1) translate(-126 -250)">{kneel(bg)}</g>'
FULL = svg(bub(7, BL) + YA("#fff") + bub(137, OR) + A(BL) + soldier(OR) + f'<g transform="translate(256 0) scale(-1 1)">{soldier(BL)}</g>')
big = lambda x, shape: f'<g transform="translate({x} 128) scale(1.12 1.75) translate({-x} -59)">{shape}</g>'  # soldiers cannot be seen at this size
SMALL = svg(big(63, bub(7, BL) + YA("#fff")) + big(193, bub(137, OR) + A(BL)))
letter = lambda x, to, shape: f'<g transform="translate({to} 128) scale(2.4 3.2) translate({-x} -53)">{shape}</g>'  # nor bubbles at this one
TINY = svg(letter(63, 64, YA("#fff")) + letter(193, 192, A("#fff")))


def render(picture, sizes, folder):
    page, big = folder / "logo.html", folder / "big.png"
    page.write_text(f'<body style="margin:0">{picture.replace("<svg ", "<svg width=1024 height=1024 style=display:block ", 1)}', "utf-8")
    subprocess.run([EDGE, "--headless", "--disable-gpu", f"--user-data-dir={folder / 'edge'}", "--default-background-color=00000000", "--hide-scrollbars",
                    "--window-size=1024,1024", f"--screenshot={big}", page.as_uri()], check=True, capture_output=True, timeout=60)
    result = {}
    for size in sizes:
        out = folder / f"{size}.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(big), "-vf", f"scale={size}:{size}:flags=area,format=rgba", str(out)], check=True)
        result[size] = out.read_bytes()
    return result


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        images = {**render(FULL, (256, 128, 64, 48), Path(t)), **render(SMALL, (32,), Path(t)), **render(TINY, (24, 16), Path(t))}
    (ROOT / "docs" / "logo.svg").write_text(FULL, "utf-8", newline="\n")
    (ROOT / "docs" / "logo.png").write_bytes(images[256])
    head, body, at = struct.pack("<HHH", 0, 1, len(images)), b"", 6 + 16 * len(images)
    for size, data in images.items():
        head += struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(data), at + len(body))
        body += data
    (ROOT / "cs2trans" / "icon.ico").write_bytes(head + body)
