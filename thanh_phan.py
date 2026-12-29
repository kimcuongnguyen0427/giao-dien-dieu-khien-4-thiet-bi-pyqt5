# thanh_phan.py - Các thành phần tự vẽ bằng QPainter: căn phòng, công tắc, đồng hồ, biểu tượng
# Trong giao_dien.ui chúng được gắn bằng chức năng 'Promote to...' của Qt Designer.
import math, random
from PyQt5.QtCore import Qt, QRectF, QPointF, QTimer
from PyQt5.QtGui import (QPainter, QColor, QPen, QBrush, QPainterPath, QLinearGradient,
                         QRadialGradient, QPolygonF, QFont)
from PyQt5.QtWidgets import QWidget, QPushButton

C = QColor
def mau(h, a=255):
    c = QColor(h); c.setAlpha(a); return c
def doc(y0, y1, *ms):
    g = QLinearGradient(0, y0, 0, y1)
    for i, m in enumerate(ms): g.setColorAt(i / (len(ms) - 1), m if isinstance(m, QColor) else C(m))
    return QBrush(g)
def tron(x, y, r, *ms):
    g = QRadialGradient(x, y, r)
    for v, m in ms: g.setColorAt(v, m)
    return QBrush(g)


class CanPhong(QWidget):
    """Căn phòng mô phỏng. Gán bat[0..3] = đèn, máy lạnh, phun sương, còi; gio = giờ trong ngày (0-24)."""
    W, H = 640, 372
    VT_DEN = (366, 66)

    def __init__(self, p=None):
        super().__init__(p)
        self.bat = [False] * 4
        self.nhiet_do, self.do_am, self.gio = 0, 0, 12
        self.goc, self.nhip = 0, 0
        self.t = QTimer(self); self.t.timeout.connect(self._chay); self.t.start(40)

    def _chay(self):
        self.goc = (self.goc + 23) % 360; self.nhip += 1
        if any(self.bat[1:]): self.update()

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        k = QPainterPath(); k.addRoundedRect(QRectF(self.rect()), 10, 10); p.setClipPath(k)
        p.scale(self.width() / self.W, self.height() / self.H); p.setPen(Qt.NoPen)
        den, lanh, suong, coi = self.bat
        self.phong(p); self.cua_so(p); self.tranh(p); self.sofa(p); self.tu(p)
        self.cay_lon(p); self.den_tran(p, den)
        # Tối đi khi tắt đèn, sáng ấm khi bật
        if not den:
            p.fillRect(QRectF(0, 0, self.W, self.H), mau('#0a1330', {'ngay': 62, 'chieu': 118, 'dem': 158}[self.buoi()]))
            self.cua_so(p)
            p.setBrush(tron(115, 120, 230, (0, mau('#7f9bd8', 60)), (1, mau('#7f9bd8', 0)))); p.drawRect(0, 0, 400, 372)
        else:
            self.anh_sang(p)
        self.may_lanh(p, lanh)
        if suong: self.hoi_suong(p)
        self.coi_bao(p, coi); self.cam_bien(p)
        for t, b, x, y in (('Đèn', den, *self.VT_DEN), ('Máy lạnh', lanh, 194, 22), ('Máy phun sương', suong, 452, 316), ('Còi báo động', coi, 500, 18)):
            self.nhan(p, t, b, x, y)

    def anh_sang(self, p):
        g = QLinearGradient(0, 98, 0, 350); g.setColorAt(0, mau('#fff0bd', 130)); g.setColorAt(1, mau('#fff0bd', 0))
        p.setBrush(g); p.drawPolygon(QPolygonF([QPointF(284, 98), QPointF(356, 98), QPointF(500, 350), QPointF(140, 350)]))
        p.setBrush(tron(320, 100, 200, (0, mau('#fff3c4', 170)), (.25, mau('#ffe9a8', 70)), (1, mau('#ffe9a8', 0))))
        p.drawEllipse(QPointF(320, 100), 200, 200)

    def phong(self, p):
        p.setBrush(doc(0, 268, '#efe6d6', '#e2d5bf')); p.drawRect(0, 0, 640, 268)
        p.setBrush(doc(268, 372, '#b98a5c', '#99693f')); p.drawRect(0, 268, 640, 104)
        p.setPen(QPen(mau('#6f4826', 90), 1))
        for x in range(-400, 1041, 80): p.drawLine(QPointF(320 + (x - 320) * .62, 268), QPointF(x, 372))
        for y in (290, 322): p.drawLine(0, y, 640, y)
        p.setPen(Qt.NoPen); p.setBrush(C('#f8f3e9')); p.drawRect(0, 260, 640, 9)
        p.setBrush(mau('#000000', 30)); p.drawRect(0, 269, 640, 3)
        p.setBrush(C('#5d7d84')); p.drawPolygon(QPolygonF([QPointF(190, 312), QPointF(452, 312), QPointF(492, 352), QPointF(150, 352)]))
        p.setBrush(C('#7596a0')); p.drawPolygon(QPolygonF([QPointF(200, 317), QPointF(442, 317), QPointF(474, 347), QPointF(168, 347)]))

    def buoi(self):
        return 'ngay' if 7 <= self.gio < 17 else 'chieu' if 5 <= self.gio < 19 else 'dem'

    def cua_so(self, p):
        """Bầu trời ngoài cửa sổ đổi theo giờ thật."""
        b = self.buoi(); p.save(); p.translate(0, 22)
        p.setBrush(C('#fbf8f1')); p.drawRect(38, 42, 154, 134)
        troi = {'ngay': ('#5aa9e6', '#9fd0f2', '#e3f2fb'), 'chieu': ('#3d4f8f', '#c9788a', '#f6b26b'), 'dem': ('#18285a', '#2f4180', '#4b5f9e')}[b]
        p.setBrush(doc(48, 170, *troi)); p.drawRect(45, 49, 140, 120)
        p.setBrush(C({'ngay': '#ffe27a', 'chieu': '#ffcf8a', 'dem': '#fdf3d0'}[b])); p.drawEllipse(QPointF(158, 70), 9, 9)
        if b == 'ngay':
            p.setBrush(mau('#ffffff', 225))
            for x, y, k in ((72, 76, 1), (136, 92, .7)):
                for dx, rr in ((-11, 7), (0, 10), (11, 7)): p.drawEllipse(QPointF(x + dx * k, y), rr * k, rr * k * .72)
        r = random.Random(4)
        for i in range(9):
            h = r.randint(22, 62); x = 45 + i * 15.6
            p.setBrush(C({'ngay': '#6f8fae', 'chieu': '#453f66', 'dem': '#1a2447'}[b])); p.drawRect(QRectF(x, 169 - h, 14, h))
            p.setBrush(C('#d7e8f5' if b == 'ngay' else '#ffd98a'))
            for a in range(2):
                for c in range(int(h / 10)):
                    if r.random() < .5: p.drawRect(QRectF(x + 3 + a * 6, 172 - h + c * 10, 2.6, 4))
        p.setBrush(C('#fbf8f1')); p.drawRect(112, 49, 6, 120); p.drawRect(45, 100, 140, 4); p.drawRect(32, 174, 166, 8); p.restore()

    def tranh(self, p):
        for x, m in ((236, '#c96f4a'), (376, '#4f7d74')):
            p.setBrush(C('#4a3a2c')); p.drawRect(x, 118, 46, 58)
            p.setBrush(C('#f7f1e4')); p.drawRect(x + 4, 122, 38, 50)
            p.setBrush(C(m)); p.drawEllipse(QPointF(x + 23, 142), 9, 9)
            p.drawPolygon(QPolygonF([QPointF(x + 4, 172), QPointF(x + 18, 154), QPointF(x + 28, 163), QPointF(x + 42, 150), QPointF(x + 42, 172)]))

    def sofa(self, p):
        p.setBrush(mau('#000000', 45)); p.drawEllipse(QRectF(208, 302, 226, 16))
        p.setBrush(C('#3b2a1e'))
        for x in (226, 408): p.drawRect(x, 298, 8, 13)
        p.setBrush(doc(204, 290, '#48688f', '#38537a')); p.drawRoundedRect(QRectF(226, 204, 190, 80), 14, 14)
        p.setBrush(doc(250, 300, '#5a7ca6', '#45658f'))
        p.drawRoundedRect(QRectF(232, 250, 90, 32), 8, 8); p.drawRoundedRect(QRectF(320, 250, 90, 32), 8, 8)
        p.setBrush(C('#3f5d86')); p.drawRoundedRect(QRectF(222, 278, 198, 22), 6, 6)
        p.setBrush(doc(232, 300, '#527299', '#3c5880'))
        p.drawRoundedRect(QRectF(212, 232, 26, 68), 11, 11); p.drawRoundedRect(QRectF(404, 232, 26, 68), 11, 11)
        for x, a, m in ((262, -10, '#e0a458'), (374, 10, '#e8ddcb')):
            p.save(); p.translate(x, 238); p.rotate(a); p.setBrush(C(m)); p.drawRoundedRect(QRectF(-18, -17, 36, 34), 7, 7); p.restore()

    def tu(self, p):
        p.setBrush(mau('#000000', 45)); p.drawEllipse(QRectF(462, 302, 160, 14))
        p.setBrush(C('#5b3d25'))
        for x in (476, 600): p.drawRect(x, 292, 7, 17)
        p.setBrush(doc(234, 296, '#a9774a', '#8c5e37')); p.drawRoundedRect(QRectF(466, 234, 150, 62), 3, 3)
        p.setBrush(C('#bd8a5a')); p.drawRect(462, 230, 158, 7)
        p.setPen(QPen(C('#6d4727'), 1.2)); p.setBrush(Qt.NoBrush); p.drawRect(473, 243, 65, 46); p.drawRect(544, 243, 65, 46); p.setPen(Qt.NoPen)
        p.setBrush(C('#e9d3a8')); p.drawEllipse(QPointF(531, 266), 2.6, 2.6); p.drawEllipse(QPointF(551, 266), 2.6, 2.6)
        # chậu cây
        p.setBrush(C('#dfe3e4')); p.drawPolygon(QPolygonF([QPointF(572, 204), QPointF(602, 204), QPointF(597, 230), QPointF(577, 230)]))
        for a, l, m in ((-52, 42, '#3f7a4e'), (-26, 54, '#4f8f5d'), (0, 60, '#3f7a4e'), (26, 52, '#5a9b68'), (52, 40, '#3f7a4e')):
            p.save(); p.translate(587, 206); p.rotate(a); q = QPainterPath(); q.moveTo(0, 0); q.quadTo(-10, -l * .55, 0, -l); q.quadTo(10, -l * .55, 0, 0)
            p.setBrush(C(m)); p.drawPath(q); p.restore()
        self.may_phun(p)

    def may_phun(self, p):
        q = QPainterPath(); q.moveTo(484, 230); q.cubicTo(478, 206, 488, 186, 504, 182); q.cubicTo(520, 186, 530, 206, 524, 230); q.closeSubpath()
        g = QLinearGradient(480, 0, 528, 0); g.setColorAt(0, C('#ffffff')); g.setColorAt(1, C('#cfd8de')); p.setBrush(g); p.drawPath(q)
        p.setBrush(C('#9aa8b2')); p.drawRect(483, 222, 42, 8); p.drawRoundedRect(QRectF(499, 178, 10, 6), 2, 2)

    def cay_lon(self, p):
        p.setBrush(mau('#000000', 45)); p.drawEllipse(QRectF(76, 316, 84, 13))
        for a, l, m in ((-62, 66, '#3f7a4e'), (-38, 84, '#4f8f5d'), (-14, 98, '#3f7a4e'), (12, 96, '#5a9b68'), (36, 84, '#4f8f5d'), (60, 64, '#3f7a4e')):
            p.save(); p.translate(118, 282); p.rotate(a); q = QPainterPath(); q.moveTo(0, 0); q.quadTo(-15, -l * .6, 0, -l); q.quadTo(15, -l * .6, 0, 0)
            p.setBrush(C(m)); p.drawPath(q); p.setPen(QPen(mau('#ffffff', 50), 1)); p.drawLine(QPointF(0, -6), QPointF(0, -l + 8)); p.setPen(Qt.NoPen); p.restore()
        p.setBrush(doc(276, 322, '#d98b5f', '#b0653d')); p.drawPolygon(QPolygonF([QPointF(92, 280), QPointF(144, 280), QPointF(136, 322), QPointF(100, 322)]))
        p.setBrush(C('#e39a6e')); p.drawRoundedRect(QRectF(88, 274, 60, 9), 2, 2)

    def may_lanh(self, p, b):
        """Máy lạnh treo tường: khi bật thì mở cánh gió, hiện nhiệt độ cài đặt và thổi hơi lạnh."""
        toi = not self.bat[0] and self.buoi() != 'ngay'
        p.setBrush(mau('#000000', 35)); p.drawRoundedRect(QRectF(50, 14, 136, 38), 7, 7)
        p.setBrush(doc(10, 48, '#ffffff', '#dfe6ea') if not toi else doc(10, 48, '#8d9ab4', '#6b7894')); p.drawRoundedRect(QRectF(48, 10, 136, 38), 7, 7)
        p.setBrush(C('#c3cdd4' if not toi else '#56627d')); p.drawRect(QRectF(56, 33, 120, 1.2))
        p.setBrush(C('#33414d')); p.drawRoundedRect(QRectF(60, 38, 112, 6 if b else 2.5), 1.2, 1.2)
        if b:
            p.setBrush(C('#eef3f6' if not toi else '#93a1bd')); p.drawPolygon(QPolygonF([QPointF(62, 44), QPointF(170, 44), QPointF(176, 51), QPointF(68, 51)]))
            f = QFont(self.font()); f.setPixelSize(12); f.setBold(True); p.setFont(f); p.setPen(C('#0c7f93' if not toi else '#c9fbff')); p.drawText(QRectF(142, 15, 36, 15), Qt.AlignCenter, '24°'); p.setPen(Qt.NoPen)
            p.setBrush(Qt.NoBrush)
            for i in range(6):
                d = ((self.nhip * 1.1 + i * 17) % 78) / 78; x = 74 + i * 18 + 34 * d; y = 56 + 92 * d; q = QPainterPath()
                q.moveTo(x, y); q.cubicTo(x + 9, y + 8, x - 1, y + 17, x + 9, y + 27)
                p.setPen(QPen(mau('#e8fbff', int(235 * math.sin(math.pi * min(1, d + .12))) if d < .88 else 0), 2.6, Qt.SolidLine, Qt.RoundCap)); p.drawPath(q)
            p.setPen(Qt.NoPen)

    def den_tran(self, p, b):
        p.setBrush(C('#33383d')); p.drawRect(QRectF(319, 0, 2, 58)); p.drawRoundedRect(QRectF(306, 0, 28, 6), 2, 2)
        p.setBrush(C('#fff7d6' if b else '#a8a69c')); p.drawEllipse(QPointF(320, 95), 12, 11)
        q = QPainterPath(); q.moveTo(308, 58); q.lineTo(332, 58); q.quadTo(338, 78, 360, 96); q.lineTo(280, 96); q.quadTo(302, 78, 308, 58)
        p.setBrush(doc(58, 96, '#2f4a45', '#3f625c')); p.drawPath(q)

    def hoi_suong(self, p):
        for i in range(16):
            t = ((self.nhip * .9 + i * 6.25) % 100) / 100; x = 504 + math.sin(i * 1.7 + t * 3) * 26 * t; r = 5 + 19 * t
            p.setBrush(tron(x, 176 - 92 * t, r, (0, mau('#ffffff', int(125 * (1 - t)))), (1, mau('#ffffff', 0)))); p.drawEllipse(QPointF(x, 176 - 92 * t), r, r)

    def cam_bien(self, p):
        # nhiệt ẩm kế treo tường
        p.setBrush(C('#f4f6f7')); p.drawRoundedRect(QRectF(442, 92, 46, 40), 5, 5); p.setBrush(C('#17333a')); p.drawRoundedRect(QRectF(446, 96, 38, 32), 3, 3)
        f = QFont(self.font()); f.setPixelSize(12); f.setBold(True); p.setFont(f); p.setPen(C('#9ff0d8'))
        p.drawText(QRectF(446, 97, 38, 16), Qt.AlignCenter, f'{self.nhiet_do:.1f}°'); f.setPixelSize(11); p.setFont(f); p.drawText(QRectF(446, 112, 38, 14), Qt.AlignCenter, f'{self.do_am:.0f}%'); p.setPen(Qt.NoPen)

    def coi_bao(self, p, b):
        x, y = 584, 78; sang = b and (self.nhip // 8) % 2 == 0
        if b:
            p.setBrush(tron(x, y, 230, (0, mau('#ff2a1f', 190 if sang else 110)), (.3, mau('#ff2a1f', 85 if sang else 40)), (1, mau('#ff2a1f', 0)))); p.drawRect(0, 0, 640, 372)
        p.setBrush(C('#d9dee1')); p.drawRoundedRect(QRectF(x - 20, y + 10, 40, 11), 3, 3)
        q = QPainterPath(); q.moveTo(x - 14, y + 10); q.lineTo(x - 14, y - 4); q.cubicTo(x - 14, y - 22, x + 14, y - 22, x + 14, y - 4); q.lineTo(x + 14, y + 10); q.closeSubpath()
        p.setBrush(doc(y - 20, y + 10, '#ff8f80' if b else '#c25a50', '#ee2418' if b else '#8e2b25')); p.drawPath(q)
        p.setBrush(mau('#ffffff', 110)); p.drawRoundedRect(QRectF(x - 9, y - 10, 4, 15), 2, 2)

    def nhan(self, p, t, b, x, y):
        f = QFont(self.font()); f.setPixelSize(12); f.setBold(True); p.setFont(f); w = p.fontMetrics().horizontalAdvance(t) + 32
        p.setBrush(mau('#0f1c33', 215)); p.drawRoundedRect(QRectF(x, y, w, 23), 5, 5)
        p.setBrush(C('#46d17f' if b else '#8593ab')); p.drawEllipse(QPointF(x + 12, y + 11.5), 4, 4)
        p.setPen(C('#ffffff')); p.drawText(QRectF(x + 22, y, w, 23), Qt.AlignVCenter, t); p.setPen(Qt.NoPen)


class CongTac(QPushButton):
    """Công tắc gạt ON/OFF. Là QPushButton có checkable nên dùng clicked, setChecked như nút thường."""
    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing); p.setPen(Qt.NoPen); b = self.isChecked()
        if not self.isEnabled(): p.setOpacity(.6)
        p.setBrush(C('#1e9e5a' if b else '#aab4c3')); p.drawRoundedRect(QRectF(0, 0, 76, 34), 17, 17)
        x = 59 if b else 17; p.setBrush(mau('#000000', 40)); p.drawEllipse(QPointF(x, 18.5), 13, 13); p.setBrush(C('white')); p.drawEllipse(QPointF(x, 17), 13, 13)
        f = QFont(self.font()); f.setPixelSize(14); f.setBold(True); p.setFont(f); p.setPen(C('white') if b else C('#26334a'))
        p.drawText(QRectF(8, 0, 36, 34) if b else QRectF(33, 0, 38, 34), Qt.AlignCenter, 'ON' if b else 'OFF')


class DongHo(QWidget):
    """Đồng hồ cung tròn: vung = [(đến giá trị, màu), ...]."""
    def __init__(self, p=None):
        super().__init__(p); self.cau_hinh('', '', 0, 1, [(1, '#2e9e62', '')])
    def cau_hinh(self, ten, don_vi, lo, hi, vung, le=1):
        self.ten, self.dv, self.lo, self.hi, self.vung, self.le, self.v = ten, don_vi, lo, hi, vung, le, lo
    def dat(self, v): self.v = v; self.update()
    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing); w = self.width(); f = QFont(self.font())
        def chu(px, m, r, s, b=False): f.setPixelSize(px); f.setBold(b); p.setFont(f); p.setPen(C(m)); p.drawText(r, Qt.AlignCenter, s)
        chu(15, '#17233b', QRectF(0, 8, w, 22), self.ten, True)
        cx, cy, r = w / 2, 116, 66; o = QRectF(cx - r, cy - r, 2 * r, 2 * r); goc = lambda v: 180 - 180 * (min(max(v, self.lo), self.hi) - self.lo) / (self.hi - self.lo)
        a = self.lo; tt = None
        for den, m, chu_tt in self.vung:
            p.setPen(QPen(C(m), 13, Qt.SolidLine, Qt.FlatCap)); p.drawArc(o, int(goc(den) * 16), int((goc(a) - goc(den)) * 16)); a = den
            if tt is None and self.v <= den: tt = (m, chu_tt)
        tt = tt or self.vung[-1][1:]
        g = math.radians(goc(self.v)); p.setPen(QPen(C('#17233b'), 3.4, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(cx + (r - 15) * math.cos(g), cy - (r - 15) * math.sin(g)), QPointF(cx + (r + 9) * math.cos(g), cy - (r + 9) * math.sin(g)))
        chu(29, '#17233b', QRectF(0, cy - 36, w, 36), f'{self.v:.{self.le}f}', True); chu(13, '#5b6780', QRectF(0, cy - 3, w, 18), self.dv)
        chu(12, '#5b6780', QRectF(cx - r - 20, cy + 1, 40, 16), str(self.lo)); chu(12, '#5b6780', QRectF(cx + r - 20, cy + 1, 40, 16), str(self.hi))
        nen = {'#2e9e62': '#e2f4ea', '#d8432f': '#fde6e2', '#e0921a': '#fdf0db', '#3b82c4': '#e3eefb'}[tt[0]]; chum = {'#2e9e62': '#17693d', '#d8432f': '#a52616', '#e0921a': '#8a5200', '#3b82c4': '#1f5a92'}[tt[0]]
        p.setPen(Qt.NoPen); p.setBrush(C(nen)); p.drawRoundedRect(QRectF(cx - 52, cy + 22, 104, 24), 5, 5); chu(13, chum, QRectF(cx - 52, cy + 22, 104, 24), tt[1], True)


class BieuTuong(QWidget):
    def __init__(self, p=None): super().__init__(p); self.loai = 0; self.bat = False
    def dat(self, b): self.bat = b; self.update()
    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing); m = C(['#d99100', '#1f6fb5', '#1a8a9a', '#d8432f'][self.loai] if self.bat else '#8290a6')
        p.setPen(QPen(m, 2.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)); p.setBrush(mau(m.name(), 45) if self.bat else Qt.NoBrush); L = lambda a, b, c, d: p.drawLine(QPointF(a, b), QPointF(c, d)); q = QPainterPath()
        if self.loai == 0:
            q.moveTo(15, 28); q.cubicTo(15, 23, 9, 21, 9, 15); q.cubicTo(9, 1, 31, 1, 31, 15); q.cubicTo(31, 21, 25, 23, 25, 28); q.closeSubpath(); p.drawPath(q); L(16, 32.5, 24, 32.5); L(18, 36.5, 22, 36.5)
        elif self.loai == 1:
            p.drawRoundedRect(QRectF(4, 6, 32, 15), 4, 4); L(10, 16, 30, 16); p.setBrush(Qt.NoBrush)
            for x in (12, 20, 28): q = QPainterPath(); q.moveTo(x, 25); q.cubicTo(x + 4, 28, x - 4, 32, x, 36); p.drawPath(q)
        elif self.loai == 2:
            p.drawRoundedRect(QRectF(9, 21, 22, 15), 5, 5); L(9, 30, 31, 30)
            for x in (14, 20, 26): q = QPainterPath(); q.moveTo(x, 16); q.cubicTo(x - 4, 12, x + 4, 9, x, 4); p.setBrush(Qt.NoBrush); p.drawPath(q)
        else:
            q.moveTo(12, 30); q.lineTo(12, 21); q.cubicTo(12, 10, 28, 10, 28, 21); q.lineTo(28, 30); p.drawPath(q); L(8, 34, 32, 34); L(20, 3, 20, 7); L(6, 9, 9, 12); L(34, 9, 31, 12)
