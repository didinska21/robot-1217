#!/usr/bin/env python3
"""Bibo's Ta-Da: It Rose - Mostly Sideways!
Pure-stdlib 1024x1024 PNG. One comic idea: a tiny flour-dusted kitchen
robot leans hard one way, proudly holding a tray whose sourdough loaf
leans hard the other way. Deterministic, no network, no Pillow.
"""
import math, os, struct, zlib

SS = 2
W = H = 1024

FONT = {
 'A':["01110","10001","10001","11111","10001","10001","10001"],
 'B':["11110","10001","10001","11110","10001","10001","11110"],
 'C':["01110","10001","10000","10000","10000","10001","01110"],
 'D':["11100","10010","10001","10001","10001","10010","11100"],
 'E':["11111","10000","10000","11110","10000","10000","11111"],
 'F':["11111","10000","10000","11110","10000","10000","10000"],
 'G':["01110","10001","10000","10111","10001","10001","01111"],
 'H':["10001","10001","10001","11111","10001","10001","10001"],
 'I':["01110","00100","00100","00100","00100","00100","01110"],
 'K':["10001","10010","10100","11000","10100","10010","10001"],
 'L':["10000","10000","10000","10000","10000","10000","11111"],
 'M':["10001","11011","10101","10101","10001","10001","10001"],
 'N':["10001","11001","10101","10011","10001","10001","10001"],
 'O':["01110","10001","10001","10001","10001","10001","01110"],
 'P':["11110","10001","10001","11110","10000","10000","10000"],
 'R':["11110","10001","10001","11110","10100","10010","10001"],
 'S':["01111","10000","10000","01110","00001","00001","11110"],
 'T':["11111","00100","00100","00100","00100","00100","00100"],
 'U':["10001","10001","10001","10001","10001","10001","01110"],
 'V':["10001","10001","10001","10001","10001","01010","00100"],
 'W':["10001","10001","10001","10101","10101","10101","01010"],
 'Y':["10001","10001","01010","00100","00100","00100","00100"],
 '0':["01110","10001","10011","10101","11001","10001","01110"],
 '2':["01110","10001","00001","00110","01000","10000","11111"],
 '3':["11110","00001","00001","01110","00001","00001","11110"],
 '6':["01110","10000","10000","11110","10001","10001","01110"],
 ':':["00000","00100","00100","00000","00100","00100","00000"],
 '!':["00100","00100","00100","00100","00100","00000","00100"],
 '-':["00000","00000","00000","01110","00000","00000","00000"],
 '.':["00000","00000","00000","00000","00000","00110","00110"],
 ' ':["00000"]*7,
}

class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w*SS, h*SS
        self.buf = bytearray(bytes(bg) * (self.w*self.h))
    def _span(self, y, x0, x1, c):
        if y < 0 or y >= self.h: return
        x0 = max(0, x0); x1 = min(self.w-1, x1)
        if x1 < x0: return
        i = (y*self.w + x0)*3
        self.buf[i:i+(x1-x0+1)*3] = bytes(c)*(x1-x0+1)
    def rect(self, x, y, w, h, c):
        for yy in range(int(y*SS), int((y+h)*SS)):
            self._span(yy, int(x*SS), int((x+w)*SS)-1, c)
    def ellipse(self, cx, cy, rx, ry, c):
        for yy in range(int((cy-ry)*SS), int((cy+ry)*SS)+1):
            t = ((yy/SS)-cy)/ry
            if abs(t) >= 1: continue
            dx = rx*math.sqrt(1-t*t)
            self._span(yy, int((cx-dx)*SS), int((cx+dx)*SS), c)
    def circle(self, cx, cy, r, c): self.ellipse(cx, cy, r, r, c)
    def poly(self, pts, c):
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)*SS), int(max(ys)*SS)+1):
            y = yy/SS; xs = []
            for i in range(len(pts)):
                x1,y1 = pts[i]; x2,y2 = pts[(i+1)%len(pts)]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y-y1)*(x2-x1)/(y2-y1))
            xs.sort()
            for i in range(0, len(xs)-1, 2):
                self._span(yy, int(xs[i]*SS), int(xs[i+1]*SS), c)
    def capsule(self, x1, y1, x2, y2, r, c):
        steps = max(2, int(math.hypot(x2-x1, y2-y1)/3))
        for i in range(steps+1):
            t = i/steps
            self.circle(x1+(x2-x1)*t, y1+(y2-y1)*t, r, c)
    def rot_ellipse(self, cx, cy, rx, ry, deg, c):
        a = math.radians(deg); pts = []
        for i in range(72):
            t = 2*math.pi*i/72
            x, y = rx*math.cos(t), ry*math.sin(t)
            pts.append((cx + x*math.cos(a)-y*math.sin(a),
                        cy + x*math.sin(a)+y*math.cos(a)))
        self.poly(pts, c)
    def rrect(self, x, y, w, h, r, c):
        self.rect(x+r, y, w-2*r, h, c); self.rect(x, y+r, w, h-2*r, c)
        for cx, cy in [(x+r,y+r),(x+w-r,y+r),(x+r,y+h-r),(x+w-r,y+h-r)]:
            self.circle(cx, cy, r, c)
    def text(self, s, cx, cy, scale, c):
        tw = len(s)*6*scale - scale
        x = cx - tw/2; y = cy - 3.5*scale
        for ch in s.upper():
            glyph = FONT.get(ch, FONT[' '])
            for row in range(7):
                for col in range(5):
                    if glyph[row][col] == '1':
                        self.rect(x+col*scale, y+row*scale, scale, scale, c)
            x += 6*scale
    def heart(self, cx, cy, s, c):
        self.circle(cx-s*0.45, cy-s*0.25, s*0.55, c)
        self.circle(cx+s*0.45, cy-s*0.25, s*0.55, c)
        self.poly([(cx-s*0.95,cy),(cx+s*0.95,cy),(cx,cy+s*1.15)], c)
    def save(self, path):
        # box-downsample SSxSS -> 1024, write PNG via zlib/struct
        w, h = self.w//SS, self.h//SS
        raw = bytearray()
        for y in range(h):
            raw.append(0)
            for x in range(w):
                r = g = b = 0
                for dy in range(SS):
                    base = ((y*SS+dy)*self.w + x*SS)*3
                    for dx in range(SS):
                        i = base + dx*3
                        r += self.buf[i]; g += self.buf[i+1]; b += self.buf[i+2]
                n = SS*SS
                raw += bytes((r//n, g//n, b//n))
        def chunk(tag, data):
            return (struct.pack(">I", len(data)) + tag + data +
                    struct.pack(">I", zlib.crc32(tag+data) & 0xffffffff))
        png = (b"\x89PNG\r\n\x1a\n" +
               chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) +
               chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
               chunk(b"IEND", b""))
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "wb") as f: f.write(png)
        return len(png)

# palette
CREAM=(250,231,196); WALL=(246,205,160); MINT=(168,216,196); TEAL=(38,116,116)
DTEAL=(24,78,86); INK=(46,42,58); WHITE=(255,252,244); FLOUR=(255,248,232)
GOLD=(222,150,62); DGOLD=(176,104,38); LGOLD=(244,190,102); PINK=(244,140,140)
RED=(214,72,64); WOOD=(168,106,62); DWOOD=(128,76,42); STEEL=(176,196,200)
BODY=(240,248,246); APRON=(232,96,80)

def draw():
    cv = Canvas(W, H, WALL)
    # arched window behind, warm kitchen
    cv.rrect(212, 70, 600, 640, 290, MINT)
    cv.rrect(242, 100, 540, 580, 260, (196,232,208))
    cv.circle(700, 210, 62, (255,214,120))          # morning sun
    for x in (360, 512, 664): cv.rect(x, 110, 14, 560, TEAL)
    cv.rect(252, 380, 520, 14, TEAL)
    # hanging lamp + shelves with jars (edges only, no clutter centre)
    cv.capsule(120, 0, 120, 92, 6, INK)
    cv.poly([(62,150),(178,150),(140,88),(100,88)], RED)
    cv.circle(120, 158, 20, (255,220,130))
    for sx in (36, 884):
        cv.rect(sx, 300, 104, 14, WOOD)
        cv.rrect(sx+8, 238, 38, 62, 10, TEAL); cv.rrect(sx+56, 252, 38, 48, 10, GOLD)
        cv.rect(sx, 470, 104, 14, WOOD)
        cv.rrect(sx+14, 412, 34, 58, 10, RED); cv.rrect(sx+58, 426, 34, 44, 10, MINT)
    # counter
    cv.rect(0, 800, 1024, 224, WOOD)
    cv.rect(0, 800, 1024, 26, DWOOD)
    for x in range(60, 1024, 150): cv.rect(x, 852, 110, 10, DWOOD)
    cv.ellipse(512, 822, 430, 30, FLOUR)             # flour spill
    cv.ellipse(300, 838, 150, 18, WHITE)
    cv.ellipse(760, 840, 170, 18, WHITE)
    # flour sack + rolling pin on counter
    cv.rrect(96, 690, 118, 122, 26, (238,222,188))
    cv.rrect(96, 690, 118, 34, 16, GOLD)
    cv.text("FLOUR", 155, 762, 4, DWOOD)
    cv.capsule(812, 782, 946, 748, 17, LGOLD)
    cv.capsule(788, 790, 818, 780, 9, DWOOD); cv.capsule(942, 750, 972, 740, 9, DWOOD)

    # ---- THE LOAF: hilariously lopsided, leaning right, on a tray ----
    cv.ellipse(590, 330, 310, 36, STEEL)             # tray
    cv.ellipse(590, 320, 310, 36, (208,226,228))
    cv.rot_ellipse(592, 258, 258, 104, -10, DGOLD)   # crust shadow/base
    cv.rot_ellipse(588, 244, 258, 104, -10, GOLD)
    cv.circle(770, 176, 112, GOLD)                   # tall risen blob (right)
    cv.ellipse(404, 284, 92, 40, GOLD)               # flat sad tail (left)
    cv.circle(748, 150, 78, LGOLD)                   # highlight
    cv.ellipse(548, 216, 138, 50, LGOLD)
    cv.ellipse(588, 306, 200, 22, DGOLD)             # baked bottom crust
    # score marks: short pale slashes, sourdough ear
    for (x, y) in [(716,168),(796,138),(620,202),(512,236)]:
        cv.capsule(x-30, y+12, x+30, y-12, 7, FLOUR)
    # victory flag planted in the tall side
    cv.capsule(806, 96, 806, 16, 5, INK)
    cv.poly([(806,16),(892,38),(806,62)], RED)
    # steam hearts
    cv.heart(430, 96, 30, PINK); cv.heart(560, 62, 22, PINK); cv.heart(676, 84, 17, PINK)

    # ---- BIBO the robot, leaning LEFT to counterbalance ----
    # legs/feet on counter
    cv.capsule(430, 742, 404, 800, 24, TEAL); cv.capsule(520, 742, 548, 800, 24, TEAL)
    cv.ellipse(392, 806, 52, 20, RED); cv.ellipse(562, 806, 52, 20, RED)
    # arms raised to tray (behind body top, hands under tray)
    cv.capsule(368, 620, 262, 384, 24, TEAL)         # left arm up
    cv.capsule(584, 614, 716, 366, 24, TEAL)         # right arm up
    cv.circle(256, 368, 38, WHITE); cv.circle(722, 352, 38, WHITE)  # mitt hands
    cv.circle(256, 368, 38, WHITE); cv.circle(722, 352, 38, WHITE)
    # body: round belly, apron
    cv.ellipse(476, 652, 152, 132, DTEAL)
    cv.ellipse(476, 644, 146, 126, BODY)
    cv.poly([(398,586),(554,586),(586,752),(366,752)], APRON)
    cv.ellipse(476, 700, 92, 62, APRON)
    cv.rrect(428, 688, 96, 58, 14, WHITE)            # apron pocket
    cv.heart(476, 716, 17, RED)
    cv.capsule(398, 586, 476, 540, 10, APRON); cv.capsule(554, 586, 476, 540, 10, APRON)
    # head, tilted proud (drawn as big round, features shifted up-right gaze)
    cv.circle(452, 452, 158, DTEAL)
    cv.circle(452, 444, 150, BODY)
    cv.ellipse(452, 470, 118, 104, (222,242,238))    # face plate
    # ear knobs
    cv.circle(300, 452, 34, GOLD); cv.circle(604, 452, 34, GOLD)
    cv.circle(300, 452, 16, RED); cv.circle(604, 452, 16, RED)
    # chef hat, tipped sideways
    cv.ellipse(398, 306, 118, 44, WHITE)
    cv.circle(330, 272, 58, WHITE); cv.circle(412, 248, 70, WHITE); cv.circle(492, 276, 54, WHITE)
    cv.rrect(306, 292, 196, 40, 18, FLOUR)
    cv.circle(356, 258, 20, FLOUR); cv.circle(452, 238, 16, FLOUR)
    # eyes: huge, looking UP at the loaf
    for ex in (402, 502):
        cv.circle(ex, 448, 42, WHITE)
        cv.circle(ex+10, 430, 21, INK)
        cv.circle(ex+17, 422, 7, WHITE)
    # proud brows + open grin + cheeks
    cv.capsule(366, 398, 430, 386, 8, INK); cv.capsule(470, 386, 534, 398, 8, INK)
    cv.ellipse(452, 524, 40, 30, INK)
    cv.ellipse(452, 508, 42, 22, (222,242,238))
    cv.ellipse(452, 540, 24, 13, PINK)
    cv.circle(356, 508, 30, PINK); cv.circle(548, 508, 30, PINK)
    # flour dusting on robot
    for (x, y, r) in [(360,360,26),(540,372,20),(330,540,22),(574,548,18),
                      (420,640,24),(540,676,18),(452,330,18)]:
        cv.circle(x, y, r, FLOUR)
    cv.circle(402, 448, 42, WHITE); cv.circle(502, 448, 42, WHITE)
    for ex in (402, 502):
        cv.circle(ex+10, 430, 21, INK); cv.circle(ex+17, 422, 7, WHITE)
    # flour handprint on apron
    cv.circle(398, 660, 17, FLOUR)
    for dx in (-20,-7,7,20): cv.circle(398+dx, 634, 8, FLOUR)
    # banner with the joke
    cv.rrect(262, 886, 500, 92, 24, RED)
    cv.rrect(262, 886, 500, 92, 24, RED)
    cv.poly([(262,910),(196,886),(196,978),(262,954)], DGOLD)
    cv.poly([(762,910),(828,886),(828,978),(762,954)], DGOLD)
    cv.text("IT ROSE!", 512, 934, 11, WHITE)
    # sparkle stars around the loaf (ta-da timing)
    for (x, y, s) in [(268,180,20),(920,240,22),(880,420,16),(180,420,15)]:
        cv.poly([(x,y-s),(x+s*0.28,y-s*0.28),(x+s,y),(x+s*0.28,y+s*0.28),
                 (x,y+s),(x-s*0.28,y+s*0.28),(x-s,y),(x-s*0.28,y-s*0.28)], GOLD)
    return cv

if __name__ == "__main__":
    n = draw().save("/output/entry.png")
    print("wrote /output/entry.png", n, "bytes")
