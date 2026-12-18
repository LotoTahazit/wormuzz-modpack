# -*- coding: utf-8 -*-
"""Превью компонентов для страницы выбора в установщиках (WG + Lesta).
Python 3 + Pillow. Выход: <key>.bmp 288x162 рядом со скриптом.
Реальный скриншот shots/<key>.png|jpg заменяет схему (обрезка по центру + подпись)."""
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 288, 162
GOLD, GREEN, RED, WHITE, BLUE, GREY = '#FFD966', '#3CDC46', '#EB2319', '#F5F5F5', '#28AAFF', '#8A9099'
FONTS = r'C:\Windows\Fonts'


def font(size, bold=False, sym=False):
    return ImageFont.truetype(os.path.join(FONTS, 'seguisym.ttf' if sym else 'segoeuib.ttf' if bold else 'segoeui.ttf'), size)


def canvas(title):
    im = Image.new('RGB', (W, H))
    d = ImageDraw.Draw(im)
    for y in range(H):
        c = int(34 - 20 * y / H)
        d.line([(0, y), (W, y)], fill=(c, c + 3, c + 7))
    d.rectangle([0, 0, W - 1, H - 1], outline='#3A4048')
    d.rectangle([0, 0, W, 2], fill=GOLD)
    d.text((10, 7), title, font=font(15, True), fill=GOLD)
    return im, d


def ctext(d, xy, s, size=13, fill=WHITE, bold=False):
    d.text(xy, s, font=font(size, bold, s in '✓✗'), fill=fill, anchor='mm')


def key_cap(d, x, y, s, w=30):
    d.rounded_rectangle([x, y, x + w, y + 26], 4, fill='#2B3038', outline=GREY)
    ctext(d, (x + w / 2, y + 13), s, 13, WHITE, True)


def draw_mods(d):
    for i, s in enumerate(['F10', 'Винтик', 'Светофор', 'Отметки', 'Попадания', 'Резерв']):
        x, y = 14 + (i % 3) * 90, 40 + (i // 3) * 58
        d.rounded_rectangle([x, y, x + 80, y + 48], 6, fill='#252A31', outline=GOLD if i == 0 else GREY)
        ctext(d, (x + 40, y + 24), s, 13, WHITE, True)


def draw_f10(d):
    d.rounded_rectangle([20, 34, 268, 58], 4, fill='#1A1D21', outline=GREY)
    ctext(d, (144, 46), 'Т-34  ·  ИС-7  ·  [ Leopard 1 ]  ·  E 100', 12, GOLD, True)
    d.rounded_rectangle([104, 66, 184, 154], 6, fill='#1E2328', outline=GOLD, width=2)
    ctext(d, (144, 90), 'F10', 22, GOLD, True)
    ctext(d, (144, 118), 'Случайный', 12, GOLD)
    ctext(d, (144, 136), 'танк', 12, GOLD)


def draw_wintik(d):
    for i, s in enumerate(['Ремкомпл.', 'Аптечка', 'Огнетуш.']):
        x = 20 + i * 86
        d.rounded_rectangle([x, 44, x + 76, 92], 6, fill='#252A31', outline=GREEN if i == 0 else GREY, width=2 if i == 0 else 1)
        ctext(d, (x + 38, 68), s, 12)
    key_cap(d, 74, 104, 'ПРОБЕЛ', 140)
    ctext(d, (144, 148), 'чинит модуль одним нажатием', 11, GREY)


def draw_traffic(d):
    d.rounded_rectangle([30, 32, 78, 154], 10, fill='#15181C', outline=GREY)
    for i, c in enumerate([RED, '#5A4A10', '#123A16']):
        d.ellipse([40, 40 + i * 38, 68, 68 + i * 38], fill=c)
    ctext(d, (180, 74), 'ТЫ ЗАСВЕЧЕН!', 20, RED, True)
    ctext(d, (180, 104), 'рядом 3 противника', 13)
    ctext(d, (180, 126), 'звук + миникарта', 12, GREY)


def draw_clearshot(d):
    # миникарта: враг на линии огня из твоего ствола горит и мигает голубым
    d.rectangle([18, 34, 150, 148], fill='#1A2A18', outline=GREY)
    for i in range(1, 4):
        d.line([(18 + i * 33, 34), (18 + i * 33, 148)], fill='#2A3A28')
        d.line([(18, 34 + i * 28), (150, 34 + i * 28)], fill='#2A3A28')
    d.ellipse([40, 110, 52, 122], fill=GREEN)  # свой
    d.line([(46, 116), (116, 56)], fill=GOLD, width=1)
    d.ellipse([98, 38, 134, 74], outline=BLUE, width=2)  # голубая вспышка
    d.ellipse([104, 44, 128, 68], outline='#1C6EA8', width=1)
    d.ellipse([108, 48, 124, 64], fill=RED)  # враг — горит
    d.ellipse([111, 51, 121, 61], fill='#FF8A80')
    d.ellipse([70, 64, 82, 76], fill='#7A2A24')  # враг за камнем — без подсветки
    ctext(d, (218, 66), 'есть прострел', 14, WHITE, True)
    ctext(d, (218, 90), 'враг мигает', 12, GREY)
    ctext(d, (218, 108), 'голубым', 13, BLUE, True)
    ctext(d, (218, 136), 'видно только тебе', 11, GREY)


def draw_gunmarks(d):
    d.rectangle([30, 62, 250, 78], fill='#5C6168')
    d.rectangle([250, 56, 270, 84], fill='#4A4F55')
    for x in (200, 214):
        d.rectangle([x, 60, x + 6, 80], fill=WHITE)
    d.rectangle([30, 108, 258, 124], outline=GREY)
    d.rectangle([31, 109, 31 + int(226 * 0.874), 123], fill=GOLD)
    ctext(d, (144, 98), '87,4%  →  3-я отметка', 13, WHITE, True)
    ctext(d, (144, 142), 'осталось ~1 240 урона в среднем', 11, GREY)


def draw_hits(im, d):
    src = os.path.join(HERE, '..', '..', 'Цветные попадания', 'preview_hit_colors.png')
    if os.path.isfile(src):
        p = Image.open(src).convert('RGB')
        p.thumbnail((W - 20, 102))
        im.paste(p, ((W - p.width) // 2, 30))
    for i, (s, c) in enumerate([('пробил', RED), ('не пробил', GREEN), ('фугас', WHITE), ('рикошет', BLUE)]):
        x = 12 + i * 69
        d.ellipse([x, 142, x + 10, 152], fill=c)
        d.text((x + 14, 139), s, font=font(11), fill=WHITE)


def draw_hits_lesta(d):
    for i, c in enumerate([(140, 0, 0), (0, 150, 0), (150, 120, 0), (70, 64, 60)]):
        x = 22 + i * 64
        d.ellipse([x, 48, x + 50, 98], fill=c, outline=GREY)
    ctext(d, (144, 122), 'палитра ProTanki damagestickers', 13)
    ctext(d, (144, 144), 'вместо серых следов на броне', 11, GREY)



def draw_dispersion(d):
    d.ellipse([54, 36, 234, 148], outline=GREY, width=1)
    d.ellipse([84, 52, 204, 132], outline=GOLD, width=2)
    d.ellipse([114, 70, 174, 114], outline=GREEN, width=2)
    d.line([(144, 40), (144, 150)], fill='#3A4048')
    d.line([(60, 92), (228, 92)], fill='#3A4048')
    ctext(d, (144, 92), '•', 10, GREEN)
    ctext(d, (144, 150), 'круг сведения / разброса', 11, GREY)

def draw_xpfilter(d):
    rows = [('Премиум  Т-54 обл.', True), ('Награда  M4 Revalorisé', True), ('Обычный  Т-34-85', False), ('Обычный  Leopard 1', False)]
    for i, (s, ok) in enumerate(rows):
        y = 32 + i * 27
        d.rounded_rectangle([14, y, 274, y + 23], 4, fill='#252A31' if ok else '#1A1D21')
        d.text((24, y + 2), s, font=font(13, ok), fill=WHITE if ok else '#5A6068')
        ctext(d, (256, y + 11), '✓' if ok else '✗', 15, GREEN if ok else RED, True)
    ctext(d, (144, 150), 'Ctrl+Shift+X — выключить фильтр', 11, GOLD)


def draw_baldist(d):
    d.arc([20, 50, 268, 230], 200, 340, fill=GREY, width=1)
    d.ellipse([124, 66, 164, 106], outline=GREEN, width=2)
    d.line([(144, 58), (144, 114)], fill=GREEN)
    d.line([(116, 86), (172, 86)], fill=GREEN)
    ctext(d, (144, 126), '412 м', 18, GOLD, True)
    key_cap(d, 30, 112, 'E')
    ctext(d, (144, 150), 'держи E — дистанция зафиксирована', 11, GREY)


def draw_noelevate(d):
    for i, (t, ok) in enumerate([('Было', False), ('Стало', True)]):
        x = 10 + i * 140
        ctext(d, (x + 64, 38), t, 13, GREEN if ok else RED, True)
        d.rectangle([x + 10, 112, x + 54, 134], fill='#5C6168')
        d.rectangle([x + 98, 60, x + 112, 134], fill='#7A5A40')
        d.line([(x + 50, 116), (x + 128, 116) if ok else (x + 92, 62)], fill=GREEN if ok else RED, width=4)
    ctext(d, (144, 150), 'ствол не задирается в стену', 11, GREY)


def draw_nidin(d):
    pts = [[(50, 50), (50, 90), (50, 130)], [(144, 50), (144, 90), (144, 130)], [(238, 50), (238, 90), (238, 130)]]
    best = [1, 0, 2]
    for c in range(2):
        d.line([pts[c][best[c]], pts[c + 1][best[c + 1]]], fill=GOLD, width=3)
    for c, col in enumerate(pts):
        for r, (x, y) in enumerate(col):
            hot = r == best[c]
            d.ellipse([x - 12, y - 12, x + 12, y + 12], fill=GOLD if hot else '#2B3038', outline=GREY)


def draw_advisor(d):
    for i, (k, v, c) in enumerate([('Роль:', 'ПТ-снайпер', GOLD), ('Подходит тебе:', 'да', GREEN),
                                   ('Ставь:', 'Досылатель  +10% DPM', WHITE), ('Не ставь:', 'Турбину  −2% DPM', RED)]):
        d.text((16, 34 + i * 30), k, font=font(13), fill=GREY)
        d.text((128, 34 + i * 30), v, font=font(13, True), fill=c)


def draw_smartcoach(d):
    d.rectangle([12, 34, 120, 142], fill='#24301F', outline=GREY)
    for i in range(1, 4):
        d.line([(12 + i * 27, 34), (12 + i * 27, 142)], fill='#3A4636')
        d.line([(12, 34 + i * 27), (120, 34 + i * 27)], fill='#3A4636')
    d.ellipse([24, 122, 34, 132], fill=GREEN)
    d.ellipse([78, 58, 96, 76], outline=GOLD, width=3)
    d.line([(29, 127), (87, 67)], fill=GOLD, width=2)
    for i, (t, c) in enumerate([('ПТ-снайпер: займи G5.', GOLD), ('Держи прострел G5→H5.', WHITE),
                                ('Фланг падает — откат F5.', RED)]):
        d.text((128, 52 + i * 26), t, font=font(11, True), fill=c)
    ctext(d, (144, 150), 'метка видна только тебе', 11, GREY)


def draw_xvm(d):
    for i, (a, b) in enumerate([('Ally_One', 'Enemy_Ace'), ('wormuZZ', 'Enemy_Two'), ('Ally_Three', 'Enemy_3')]):
        y = 38 + i * 36
        d.rectangle([10, y, 138, y + 28], fill='#16301A')
        d.rectangle([150, y, 278, y + 28], fill='#3A1614')
        d.text((16, y + 5), a, font=font(13, True), fill=GREEN)
        d.text((156, y + 5), b, font=font(13, True), fill=RED)
        if i != 1:
            d.text((262, y + 1), '•', font=font(22, True), fill=GOLD)
    ctext(d, (144, 150), '• — враг сейчас в засвете', 11, GREY)


def draw_tach(d):
    for i in range(10):
        r, g = (235 - i * 20, 40 + i * 19)
        d.rectangle([20 + i * 25, 70, 42 + i * 25, 94], fill=(r, g, 40))
    d.polygon([(214, 64), (224, 64), (219, 100)], fill=WHITE)
    ctext(d, (144, 48), 'ТАЩИШЬ!', 20, GREEN, True)
    ctext(d, (144, 120), 'урон · фраги · ассист · танкование', 12)
    ctext(d, (144, 142), 'перетаскивается мышью', 11, GREY)



def draw_responsive(d):
    cx, cy = 144, 88
    d.line([(cx, 40), (cx, 136)], fill=GREY, width=1)
    d.line([(70, cy), (218, cy)], fill=GREY, width=1)
    d.ellipse([cx - 36, cy - 36, cx + 36, cy + 36], outline=GOLD, width=2)
    d.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=GREEN)
    ticks = [(192, 56), (210, 88), (192, 120), (96, 56), (78, 88), (96, 120), (144, 48), (144, 128)]
    for i, (x0, y0) in enumerate(ticks):
        d.ellipse([x0 - 3, y0 - 3, x0 + 3, y0 + 3], fill=GOLD if i % 2 == 0 else GREEN)
    ctext(d, (144, 150), 'частота обновления ×N', 11, GREY)



def draw_reserve(d):
    for i, s in enumerate(['Т-54', 'Объект 140', 'Е 100', 'Leopard 1']):
        x = 10 + i * 69
        d.rounded_rectangle([x, 62, x + 64, 112], 5, fill='#252A31', outline=GREY)
        ctext(d, (x + 32, 87), s, 10, WHITE, True)
    ctext(d, (144, 40), 'в обычной карусели резерва нет', 11, GREEN)
    d.rounded_rectangle([10, 120, 100, 144], 4, fill='#000000', outline='#666666')
    ctext(d, (55, 132), 'Резерв: 2', 13, WHITE, True)
    ctext(d, (190, 132), 'ПКМ по танку — «В резерв»', 11, GREY)


def draw_capture(d):
    ctext(d, (144, 37), 'захватывают нашу базу: 60%', 12)
    d.rounded_rectangle([24, 45, 264, 55], 4, fill='#2B3038', outline=GREY)
    d.rectangle([26, 47, 26 + int(236 * 0.6), 53], fill=GOLD)
    y0 = 74
    pts = []
    for i in range(4):
        x = 24 + i * 60
        pts += [(x, y0), (x + 18, y0), (x + 23, y0 - 13), (x + 28, y0 + 6), (x + 33, y0), (x + 60, y0)]
    d.line(pts, fill=GREEN, width=2)
    ctext(d, (144, 94), 'таймер · сердцебиение · «банкрот»', 12)
    ctext(d, (144, 151), 'выбор — в «Настройка модификаций»', 11, GREY)


CARDS = {
    'mods': ('Игровые моды', draw_mods), 'f10': ('F10 — случайный танк', draw_f10),
    'wintik': ('Винтик — авторемонт', draw_wintik), 'traffic': ('Опасный светофор', draw_traffic),
    'clearshot': ('Прострел на миникарте', draw_clearshot),
    'gunmarks': ('Отметки на ствол', draw_gunmarks), 'hits': ('Цветные следы попаданий', draw_hits),
    'dispersion': ('Круг сведения', draw_dispersion),
    'responsive': ('Быстрый отклик прицела', draw_responsive),
    'hits_lesta': ('Цветные следы попаданий', draw_hits_lesta),
    'xpfilter': ('Фильтр «Курс обмена»', draw_xpfilter), 'baldist': ('Фиксация дистанции (E)', draw_baldist),
    'noelevate': ('Без задирания пушки', draw_noelevate), 'nidin': ('NIDIN — полевая модернизация', draw_nidin),
    'advisor': ('Советник по танку', draw_advisor), 'smartcoach': ('Позиция на старте', draw_smartcoach), 'xvm': ('XVM + EXPROMT_MAX', draw_xvm),
    'expromt': ('EXPROMT_MAX — уши и логи', draw_xvm), 'tach': ('Тащометр', draw_tach),
    'capture': ('Звуки: захват базы', draw_capture),
    'reserve': ('Танки в резерве', draw_reserve),
}


def shot(key, title):
    for ext in ('png', 'jpg'):
        p = os.path.join(HERE, 'shots', key + '.' + ext)
        if os.path.isfile(p):
            s = Image.open(p).convert('RGB')
            k = max(W / s.width, H / s.height)
            s = s.resize((round(s.width * k), round(s.height * k)), Image.LANCZOS)
            im = s.crop(((s.width - W) // 2, (s.height - H) // 2, (s.width + W) // 2, (s.height + H) // 2))
            d = ImageDraw.Draw(im)
            d.rectangle([0, 0, W, 26], fill='#101317')
            d.text((10, 4), title, font=font(15, True), fill=GOLD)
            return im


for key, (title, fn) in CARDS.items():
    im = shot(key, title)
    if im is None:
        im, d = canvas(title)
        fn(im, d) if fn is draw_hits else fn(d)
    im.save(os.path.join(HERE, key + '.bmp'))
    print(key)
