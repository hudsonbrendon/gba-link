# The game on the console of the page (docs/img/game.png, 240 by 160): a village of a game that does not exist.
# python3 film/screen.py   (needs Pillow)
import pathlib, random
from PIL import Image, ImageDraw

random.seed(3)
im = Image.new("RGB", (240, 160), (120, 200, 88)); d = ImageDraw.Draw(im); T = 16
def tile(x, y, rows, pal, s=1):
    for j, r in enumerate(rows):
        for i, c in enumerate(r):
            if c in pal: d.rectangle((x + i * s, y + j * s, x + i * s + s - 1, y + j * s + s - 1), pal[c])
for _ in range(150): x, y = random.randrange(240), random.randrange(160); d.point(((x, y), (x + 1, y - 1), (x + 2, y)), (86, 168, 70))
path = [(x, 6) for x in range(15)] + [(7, y) for y in range(3, 10)] + [(8, y) for y in range(3, 10)] + [(3, 5), (12, 5)]
for x, y in path: d.rectangle((x * T, y * T, x * T + 15, y * T + 15), (232, 208, 144))
for x, y in path:
    for dx, dy, box in ((0, -1, (0, 0, 15, 1)), (0, 1, (0, 14, 15, 15)), (-1, 0, (0, 0, 1, 15)), (1, 0, (14, 0, 15, 15))):
        if (x + dx, y + dy) not in path and 0 <= x + dx < 15: d.rectangle([a + b for a, b in zip((x * T, y * T) * 2, box)], (190, 156, 98))
    for _ in range(3): d.point((x * T + random.randrange(2, 14), y * T + random.randrange(2, 14)), (206, 176, 112))
def house(x, y, roof, dark):
    d.rectangle((x + 3, y + 24, x + 60, y + 47), (244, 232, 206)); d.rectangle((x + 3, y + 24, x + 60, y + 27), (196, 170, 134)); d.rectangle((x + 3, y + 45, x + 60, y + 47), (150, 116, 88))
    d.polygon(((x, y + 26), (x + 8, y), (x + 55, y), (x + 63, y + 26)), roof)
    for k in range(4): d.line((x + 7 - k * 2, y + 6 + k * 6, x + 56 + k * 2, y + 6 + k * 6), dark)
    d.line((x, y + 26, x + 63, y + 26), dark, 2); d.rectangle((x + 26, y + 31, x + 37, y + 47), (122, 72, 46)); d.rectangle((x + 28, y + 33, x + 35, y + 47), (160, 100, 60)); d.point((x + 34, y + 40), (255, 220, 100))
    for wx in (9, 45): d.rectangle((x + wx, y + 31, x + wx + 10, y + 40), (90, 70, 80)); d.rectangle((x + wx + 1, y + 32, x + wx + 9, y + 39), (130, 210, 240)); d.line((x + wx + 5, y + 32, x + wx + 5, y + 39), (90, 70, 80))
house(24, 34, (216, 74, 66), (164, 44, 52)); house(168, 34, (76, 116, 216), (48, 78, 164))
def tree(x, y):
    d.ellipse((x + 1, y + 21, x + 18, y + 27), (84, 160, 70)); d.rectangle((x + 7, y + 16, x + 12, y + 25), (124, 82, 48))
    d.ellipse((x - 1, y - 1, x + 20, y + 20), (24, 88, 54)); d.ellipse((x, y, x + 19, y + 18), (46, 142, 66)); d.ellipse((x + 3, y + 2, x + 12, y + 9), (104, 196, 84))
for x, y in ((0, 0), (22, -8), (46, -4), (92, -6), (70, 2), (150, -6), (176, -2), (204, -8), (222, 0), (0, 114), (18, 128), (46, 120), (206, 118), (224, 128), (180, 130)): tree(x, y)
d.rounded_rectangle((60, 118, 102, 150), 8, (60, 130, 200)); d.rounded_rectangle((62, 121, 100, 148), 7, (96, 176, 236))
for x, y in ((68, 128), (82, 136), (74, 142), (88, 126)): d.line((x, y, x + 6, y), (200, 236, 255))
flower = ("..a..", ".aba.", "..a..", "..g..")
for x, y, c in ((148, 118, (255, 96, 120)), (158, 126, (255, 220, 80)), (150, 136, (255, 255, 255)), (166, 114, (255, 96, 120)), (106, 86, (255, 220, 80)), (146, 84, (255, 96, 120)), (152, 90, (255, 255, 255)), (10, 88, (255, 220, 80))): tile(x, y, flower, {"a": c, "b": (240, 160, 40), "g": (40, 120, 50)})
hero = ("....hhhhh...", "...hhhhhhh..", "..hhhhhhhhh.", "..hkfffffkh.", "..hfkffkffh.", "...fffffff..", "...ffrrff...", "..cccccccc..", ".fccyccyccf.", ".fcccyyccc f", "...cccccc...", "...dd..dd...", "...bb..bb...")
d.ellipse((116, 99, 129, 104), (196, 168, 106)); tile(116, 88, hero, {"h": (120, 60, 160), "k": (40, 24, 50), "f": (250, 206, 166), "r": (220, 90, 90), "c": (226, 60, 120), "y": (255, 214, 80), "d": (70, 60, 130), "b": (70, 44, 40)})
im.save(pathlib.Path(__file__).resolve().parent.parent / "docs/img/game.png", optimize=True)
