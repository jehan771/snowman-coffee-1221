#!/usr/bin/env python3
"""A snowman patiently queuing for the one drink that could melt him.

Pure-stdlib rasterizer (math/os/struct/zlib), 2x supersampling,
deterministic 1024x1024 PNG to $OUTPUT_DIR/entry.png (default /output).
"""
import math, os, struct, zlib

S = 2                      # supersample factor
W = H = 1024 * S
buf = bytearray(W * H * 3)

def clamp(v): return 0 if v < 0 else 255 if v > 255 else int(v)

def blend(x, y, c, a=1.0):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if a >= 1.0:
            buf[i], buf[i+1], buf[i+2] = c[0], c[1], c[2]
        else:
            buf[i]   = clamp(buf[i]   * (1-a) + c[0]*a)
            buf[i+1] = clamp(buf[i+1] * (1-a) + c[1]*a)
            buf[i+2] = clamp(buf[i+2] * (1-a) + c[2]*a)

def lerp(a, b, t): return tuple(clamp(a[i] + (b[i]-a[i])*t) for i in range(3))

# --- primitives (coords in 1024-space, scaled internally) ---
def rect(x0, y0, x1, y1, c, a=1.0, r=0):
    X0, Y0, X1, Y1, R = int(x0*S), int(y0*S), int(x1*S), int(y1*S), r*S
    for y in range(max(0, Y0), min(H, Y1)):
        for x in range(max(0, X0), min(W, X1)):
            if R:
                dx = max(X0+R-x, x-(X1-R), 0); dy = max(Y0+R-y, y-(Y1-R), 0)
                if dx*dx + dy*dy > R*R: continue
            blend(x, y, c, a)

def ellipse(cx, cy, rx, ry, c, a=1.0, rot=0.0):
    R = max(rx, ry)
    X0, X1 = int((cx-R)*S), int((cx+R)*S)+1
    Y0, Y1 = int((cy-R)*S), int((cy+R)*S)+1
    ca, sa = math.cos(rot), math.sin(rot)
    for y in range(max(0, Y0), min(H, Y1)):
        for x in range(max(0, X0), min(W, X1)):
            px, py = x/S-cx, y/S-cy
            u = (px*ca + py*sa)/rx; v = (-px*sa + py*ca)/ry
            if u*u + v*v <= 1.0:
                blend(x, y, c, a)

def poly(pts, c, a=1.0):
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    X0, X1 = int(min(xs)*S), int(max(xs)*S)+1
    Y0, Y1 = int(min(ys)*S), int(max(ys)*S)+1
    n = len(pts)
    for y in range(max(0, Y0), min(H, Y1)):
        py = y/S
        for x in range(max(0, X0), min(W, X1)):
            px = x/S; inside = False; j = n-1
            for i in range(n):
                xi, yi = pts[i]; xj, yj = pts[j]
                if (yi > py) != (yj > py) and px < (xj-xi)*(py-yi)/(yj-yi)+xi:
                    inside = not inside
                j = i
            if inside: blend(x, y, c, a)

def line(x0, y0, x1, y1, w, c, a=1.0):
    R = w/2 + 2
    X0, X1 = int((min(x0, x1)-R)*S), int((max(x0, x1)+R)*S)+1
    Y0, Y1 = int((min(y0, y1)-R)*S), int((max(y0, y1)+R)*S)+1
    dx, dy = x1-x0, y1-y0; L2 = dx*dx + dy*dy or 1
    for y in range(max(0, Y0), min(H, Y1)):
        for x in range(max(0, X0), min(W, X1)):
            px, py = x/S, y/S
            t = max(0.0, min(1.0, ((px-x0)*dx + (py-y0)*dy)/L2))
            ddx, ddy = px-(x0+t*dx), py-(y0+t*dy)
            if ddx*ddx + ddy*ddy <= (w/2)**2:
                blend(x, y, c, a)

def curve(pts, w, c, a=1.0):
    for i in range(len(pts)-1):
        line(pts[i][0], pts[i][1], pts[i+1][0], pts[i+1][1], w, c, a)

def bez(p0, p1, p2, n=40):
    out = []
    for i in range(n+1):
        t = i/n
        out.append(((1-t)**2*p0[0] + 2*(1-t)*t*p1[0] + t*t*p2[0],
                    (1-t)**2*p0[1] + 2*(1-t)*t*p1[1] + t*t*p2[1]))
    return out

def steam(cx, cy, h, w, c, a):
    pts = []
    for i in range(41):
        t = i/40
        pts.append((cx + math.sin(t*math.pi*2.2)*22*(0.4+t), cy - t*h))
    curve(pts, w, c, a)

# palette
NAVY=(24,42,78); NAVY2=(16,30,60); WALL=(38,58,96)
WARM=(255,166,66); WARM2=(232,116,44); CREAM=(255,236,200)
WOOD=(122,72,40); WOOD2=(94,52,28); FLOOR=(74,60,84); FLOOR2=(66,56,82)
SNOW=(248,251,255); SNOWSH=(190,214,240); SNOWDK=(150,182,222)
RED=(216,48,58); REDDK=(168,32,44); TEAL=(36,150,150); MUST=(238,178,52)
SKIN=(244,196,158); INK=(26,30,48); BROWN=(96,62,36)

def background():
    for y in range(H):
        t = y/H
        c = lerp(NAVY, NAVY2, t) if t < 0.78 else lerp(FLOOR, (36,30,50), (t-0.78)/0.22)
        i = y*W*3
        row = bytes(c) * W
        buf[i:i+W*3] = row
    # warm glow behind counter (right): smooth radial falloff
    for yy in range(0, 860*S, 2):
        for xx in range(430*S, W, 2):
            dx, dy = xx/S-880, (yy/S-420)*1.08
            d = math.sqrt(dx*dx+dy*dy)/460
            if d < 1:
                a = 0.34*(1-d)**2
                blend(xx, yy, WARM, a); blend(xx+1, yy, WARM, a)
                blend(xx, yy+1, WARM, a); blend(xx+1, yy+1, WARM, a)
    # floor boards
    for i in range(9):
        y = 800 + i*28
        line(0, y, 1024, y-14, 3, (30,26,44), .55)
    for i in range(7):
        line(60+i*150, 1024, 260+i*105, 798, 3, (30,26,44), .4)
    # snowy window, left
    rect(52, 92, 292, 372, (120,170,220), 1, 18)
    rect(52, 92, 292, 372, (168,208,244), .35, 18)
    ellipse(122, 352, 64, 26, SNOW); ellipse(240, 356, 48, 22, SNOW)
    ellipse(232, 150, 34, 34, (240,246,255), .9)          # moon
    for (x, y, r) in [(90,150,6),(140,210,5),(200,250,6),(110,290,5),(255,205,5),(170,130,4),(80,240,4)]:
        ellipse(x, y, r, r, (255,255,255), .95)
    rect(164, 92, 180, 372, WOOD2); rect(52, 222, 292, 238, WOOD2)
    rect(44, 84, 300, 100, WOOD); rect(44, 364, 300, 384, WOOD)
    rect(44, 84, 60, 384, WOOD); rect(284, 84, 300, 384, WOOD)
    # hanging lamps
    for (x, y) in [(430, 118), (640, 92), (858, 118)]:
        line(x, 0, x, y-34, 5, INK)
        ellipse(x, y+26, 86, 52, WARM, .16)
        poly([(x-52, y+22), (x+52, y+22), (x+24, y-34), (x-24, y-34)], (34,40,64))
        ellipse(x, y+24, 30, 13, (255,214,130))
    # garland of warm bulbs sagging across the wall
    for (gx0, gx1, gy) in [(300, 596, 66), (742, 1024, 58)]:
        pts = bez((gx0, gy), ((gx0+gx1)/2, gy+64), (gx1, gy), 60)
        curve(pts, 3.5, (20,26,48))
        for i in range(2, 59, 6):
            bx, by = pts[i]
            ellipse(bx, by+13, 17, 17, WARM, .20)
            ellipse(bx, by+13, 7.5, 9, (255,206,120))
            rect(bx-3, by+1, bx+3, by+7, INK)
    # wall clock: he has been waiting a while (hands near the hour)
    ellipse(362, 208, 44, 44, WOOD)
    ellipse(362, 208, 36, 36, CREAM)
    for ang in range(0, 360, 90):
        a = math.radians(ang)
        ellipse(362+28*math.sin(a), 208-28*math.cos(a), 3.5, 3.5, INK)
    line(362, 208, 362, 182, 6, INK)
    line(362, 208, 384, 220, 5, RED)
    ellipse(362, 208, 5, 5, INK)
    # menu board (no text: chalk cup doodle + lines)
    rect(596, 150, 742, 300, (30,52,54), 1, 10)
    rect(588, 142, 750, 158, WOOD); rect(588, 292, 750, 308, WOOD)
    for i, wd in enumerate([104, 78, 92]):
        rect(618, 196+i*34, 618+wd, 206+i*34, CREAM, .75, 5)
    ellipse(706, 182, 17, 12, CREAM, .9)
    line(722, 176, 734, 182, 5, CREAM, .9)

def counter():
    # back shelf with cups
    rect(806, 238, 1010, 254, WOOD)
    for i, c in enumerate([RED, TEAL, MUST, CREAM]):
        x = 826 + i*48
        rect(x, 204, x+30, 238, c, 1, 5)
        line(x+30, 212, x+40, 220, 6, c)
    # barista behind counter
    ellipse(968, 348, 40, 44, SKIN)
    ellipse(968, 312, 44, 28, BROWN)                      # hair
    rect(926, 324, 1012, 346, BROWN, 1, 14)
    ellipse(954, 350, 5, 7, INK); ellipse(984, 350, 5, 7, INK)
    curve(bez((956, 372), (969, 381), (982, 372)), 5, (150,84,60))
    ellipse(942, 366, 9, 6, (244,150,140), .8); ellipse(994, 366, 9, 6, (244,150,140), .8)
    poly([(920, 470), (1024, 470), (1008, 396), (936, 396)], TEAL)   # shirt
    poly([(944, 470), (998, 470), (990, 402), (952, 402)], CREAM)   # apron
    # counter body
    rect(742, 470, 1024, 800, WOOD, 1, 0)
    for i in range(5):
        rect(766+i*54, 500, 800+i*54, 768, WOOD2, .55, 8)
    rect(724, 442, 1024, 478, (160,102,58), 1, 8)         # top slab
    rect(724, 442, 1024, 456, (196,136,80), 1, 8)
    rect(742, 782, 1024, 800, WARM, .28)
    # small takeaway cups waiting on the counter
    for (x, c) in [(762, CREAM), (796, MUST)]:
        poly([(x, 404), (x+26, 404), (x+22, 444), (x+4, 444)], c)
        rect(x-2, 396, x+28, 406, RED, 1, 4)
    # THE big steaming cup on the counter, centre-right
    steam(852, 356, 128, 17, (255,244,224), .92)
    steam(900, 356, 142, 15, (255,230,196), .85)
    ellipse(862, 186, 14, 13, (255,150,150), .95)   # steam heart: he can smell it
    ellipse(888, 186, 14, 13, (255,150,150), .95)
    poly([(851, 194), (899, 194), (875, 224)], (255,150,150), .95)
    poly([(806, 362), (940, 362), (920, 446), (826, 446)], RED)
    poly([(806, 362), (940, 362), (934, 392), (812, 392)], REDDK)
    ellipse(873, 362, 67, 15, (92,52,28))                 # coffee surface
    ellipse(873, 360, 50, 10, (128,78,42))
    curve(bez((940, 378), (986, 392), (926, 430)), 15, RED)   # handle
    ellipse(873, 412, 21, 21, CREAM)                      # heart-ish badge
    poly([(873, 430), (856, 408), (890, 408)], CREAM)

def person(x, y, s, coat, hat, skin=SKIN, look_back=False, shiver=False):
    """Small bundled-up queuer. (x,y)=feet centre, s=height scale ~1."""
    ellipse(x, y+6, 52*s, 13*s, (10,14,30), .35)          # shadow
    poly([(x-40*s, y), (x+40*s, y), (x+30*s, y-118*s), (x-30*s, y-118*s)], coat)
    rect(x-40*s, y-16*s, x+40*s, y, lerp(coat, INK, .25), 1, 6*s)
    line(x, y-118*s, x, y-18*s, 5*s, lerp(coat, INK, .3))
    # legs/boots
    rect(x-30*s, y-4*s, x-6*s, y+8*s, INK, 1, 4*s)
    rect(x+8*s, y-4*s, x+34*s, y+8*s, INK, 1, 4*s)
    # arm holding own cup / in pocket
    line(x+26*s, y-104*s, x+52*s, y-58*s, 17*s, coat)
    ellipse(x+54*s, y-54*s, 10*s, 10*s, skin)
    # head
    hy = y-152*s
    ellipse(x, hy, 34*s, 38*s, skin)
    ellipse(x, hy-26*s, 37*s, 24*s, hat)                  # beanie
    rect(x-38*s, hy-34*s, x+38*s, hy-16*s, lerp(hat, INK, .2), 1, 8*s)
    ellipse(x, hy-52*s, 11*s, 11*s, CREAM)                # pompom
    ex = -12*s if look_back else 10*s
    ellipse(x+ex-11*s, hy+2*s, 4.5*s, 6*s, INK)
    ellipse(x+ex+13*s, hy+2*s, 4.5*s, 6*s, INK)
    if look_back:  # surprised O mouth, turned toward snowman
        ellipse(x-16*s, hy+20*s, 7*s, 9*s, (120,60,50))
        line(x-26*s, hy-12*s, x-12*s, hy-17*s, 5*s, BROWN)
        line(x+2*s, hy-17*s, x+16*s, hy-12*s, 5*s, BROWN)
    else:
        curve(bez((x+2*s, hy+18*s), (x+12*s, hy+24*s), (x+22*s, hy+17*s)), 4.5*s, (150,84,60))
    ellipse(x+22*s, hy+14*s, 9*s, 6*s, (244,150,140), .75)
    # scarf
    rect(x-30*s, y-122*s, x+30*s, y-104*s, MUST if coat != MUST else RED, 1, 8*s)
    if shiver:
        for dx in (-58, 58):
            curve([(x+dx*s, y-120*s), (x+(dx-8)*s, y-92*s), (x+dx*s, y-64*s)], 5*s, (170,210,245), .9)

def rope_line():
    # stanchions + sagging red rope: sells THE LINE at thumbnail size
    posts = [(128, 930), (330, 872), (548, 818), (726, 764)]
    for i in range(len(posts)-1):
        (x0, y0), (x1, y1) = posts[i], posts[i+1]
        curve(bez((x0, y0-96), ((x0+x1)/2, (y0+y1)/2-58), (x1, y1-96)), 13, RED)
        curve(bez((x0, y0-100), ((x0+x1)/2, (y0+y1)/2-62), (x1, y1-100)), 5, (240,110,110))
    for (x, y) in posts:
        ellipse(x, y+4, 30, 9, (10,14,30), .4)
        rect(x-6, y-104, x+6, y, (196,164,84), 1, 5)
        ellipse(x, y-108, 13, 13, (232,198,110))
        ellipse(x, y, 28, 9, (160,128,62))

def snowman():
    cx = 408
    ellipse(cx, 918, 196, 34, (10,14,30), .38)            # shadow
    ellipse(cx+6, 910, 188, 30, (150,200,238), .85)      # melt puddle
    ellipse(cx-90, 902, 70, 16, (190,226,252), .9)
    ellipse(cx+120, 920, 62, 14, (190,226,252), .8)
    # body: three balls, warm light from the right
    for (cy, r) in [(792, 142), (596, 112), (414, 92)]:
        ellipse(cx, cy, r, r*0.94, SNOW)
        ellipse(cx+r*0.46, cy+r*0.24, r*0.54, r*0.64, SNOWSH, .38)
        ellipse(cx-r*0.34, cy-r*0.34, r*0.5, r*0.42, (255,255,255), .9)
        ellipse(cx+r*0.74, cy-r*0.08, r*0.2, r*0.55, (255,196,130), .30)  # warm rim
    # buttons
    for (y, r) in [(566, 11), (620, 11), (748, 12), (806, 12)]:
        ellipse(cx+16, y, r, r, INK)
        ellipse(cx+12, y-4, 3.5, 3.5, (255,255,255), .8)
    # twig arms: left drooping patiently, right holding coins out
    line(cx-96, 580, cx-196, 664, 13, BROWN)
    line(cx-196, 664, cx-232, 624, 8, BROWN)
    line(cx-196, 664, cx-238, 676, 8, BROWN)
    line(cx+96, 566, cx+204, 500, 13, BROWN)
    line(cx+204, 500, cx+244, 462, 8, BROWN)
    line(cx+204, 500, cx+252, 512, 8, BROWN)
    # little purse dangling from the right twig, one coin peeking out: ready to pay
    line(cx+206, 498, cx+196, 528, 6, BROWN)
    ellipse(cx+198, 524, 14, 14, (244,196,64))
    ellipse(cx+198, 524, 8.5, 8.5, (252,220,110))
    poly([(cx+168, 534), (cx+224, 534), (cx+215, 588), (cx+177, 588)], (150,64,140))
    rect(cx+164, 524, cx+228, 542, (110,44,104), 1, 8)
    ellipse(cx+196, 533, 7.5, 7.5, (244,196,64))
    # scarf (red, with tail)
    rect(cx-88, 478, cx+92, 524, RED, 1, 22)
    rect(cx-88, 478, cx+92, 496, (240,96,96), 1, 16)
    poly([(cx+52, 516), (cx+102, 516), (cx+96, 640), (cx+48, 624)], RED)
    for i in range(4):
        line(cx+54+i*12, 632-i*3, cx+52+i*12, 656-i*3, 6, REDDK)
    rect(cx+50, 566, cx+100, 584, MUST)
    # face: longing gaze up-right toward the cup
    ellipse(cx+30, 392, 16, 20, (255,255,255))            # wide longing eyes
    ellipse(cx+80, 388, 14, 18, (255,255,255))
    ellipse(cx+38, 384, 8.5, 11, INK)                     # pupils up-right, on the cup
    ellipse(cx+87, 381, 7.5, 10, INK)
    ellipse(cx+41, 379, 3, 4, (255,255,255))
    ellipse(cx+90, 376, 2.6, 3.4, (255,255,255))
    curve(bez((cx+8, 356), (cx+30, 344), (cx+52, 354)), 8, BROWN)   # hopeful brows
    curve(bez((cx+60, 350), (cx+80, 340), (cx+98, 350)), 8, BROWN)
    # carrot nose pointing at the coffee
    poly([(cx+44, 408), (cx+168, 432), (cx+42, 440)], (240,124,36))
    poly([(cx+44, 408), (cx+168, 432), (cx+46, 426)], (252,160,70))
    line(cx+86, 420, cx+88, 434, 5, (200,92,28))
    line(cx+118, 426, cx+119, 436, 5, (200,92,28))
    # small patient smile + rosy cheek
    curve(bez((cx+18, 458), (cx+48, 476), (cx+78, 456)), 8, (90,60,70))
    ellipse(cx-38, 440, 20, 13, (248,160,160), .85)
    ellipse(cx+96, 438, 15, 10, (248,160,160), .7)
    # sweat / melt drops: the heat is already getting to him
    for (x, y, s) in [(cx-104, 372, 13), (cx-128, 428, 10), (cx+118, 336, 11)]:
        poly([(x, y-s*1.5), (x-s*0.75, y+s*0.5), (x+s*0.75, y+s*0.5)], (140,205,250))
        ellipse(x, y+s*0.45, s*0.75, s*0.7, (140,205,250))
        ellipse(x-s*0.25, y+s*0.2, s*0.22, s*0.3, (255,255,255), .9)
    # drip off the chin
    line(cx+66, 486, cx+66, 512, 7, (160,215,250), .95)
    ellipse(cx+66, 522, 8, 11, (160,215,250))
    # a couple of snow sparkles on the body
    for (x, y) in [(cx-70, 700), (cx+60, 820), (cx-40, 560)]:
        line(x-9, y, x+9, y, 4, (255,255,255), .95)
        line(x, y-9, x, y+9, 4, (255,255,255), .95)

def main():
    background()
    counter()
    # queue: person ahead (near counter), SNOWMAN, people behind
    person(652, 812, 1.12, TEAL, RED, look_back=True)
    snowman()
    person(78, 918, 1.02, (70,140,90), TEAL)
    person(188, 952, 1.18, (110,84,180), MUST, shiver=True)
    # wet footprints trailing behind the snowman: he has been shuffling forward
    for (x, y, r) in [(300, 952, 26), (238, 976, 22), (356, 978, 20)]:
        ellipse(x, y, r, r*0.36, (150,200,238), .55)
    rope_line()
    # falling snow inside? no -- warm dust motes in lamp light
    for (x, y, r) in [(500,240,4),(700,330,4),(820,180,4),(380,180,3),(620,470,3)]:
        ellipse(x, y, r, r, (255,220,160), .7)
    # downsample 2x -> 1024
    out = bytearray(1024*1024*3)
    for y in range(1024):
        r0 = (2*y)*W*3; r1 = (2*y+1)*W*3; o = y*1024*3
        for x in range(1024):
            i0 = r0 + 6*x; i1 = r1 + 6*x; j = o + 3*x
            out[j]   = (buf[i0]+buf[i0+3]+buf[i1]+buf[i1+3]) >> 2
            out[j+1] = (buf[i0+1]+buf[i0+4]+buf[i1+1]+buf[i1+4]) >> 2
            out[j+2] = (buf[i0+2]+buf[i0+5]+buf[i1+2]+buf[i1+5]) >> 2
    raw = b''.join(b'\x00' + bytes(out[y*3072:(y+1)*3072]) for y in range(1024))
    def chunk(tag, data):
        c = struct.pack('>I', len(data)) + tag + data
        return c + struct.pack('>I', zlib.crc32(tag+data) & 0xffffffff)
    png = (b'\x89PNG\r\n\x1a\n'
           + chunk(b'IHDR', struct.pack('>IIBBBBB', 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b'IDAT', zlib.compress(raw, 9))
           + chunk(b'IEND', b''))
    d = os.environ.get('OUTPUT_DIR', '/output')
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, 'entry.png'), 'wb') as f:
        f.write(png)

if __name__ == '__main__':
    main()
