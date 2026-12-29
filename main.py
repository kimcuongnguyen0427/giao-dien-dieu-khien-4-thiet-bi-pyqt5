# main.py - Chương trình chính. Giao diện: giao_dien.ui -> giao_dien.py (pyuic5)
import csv
import os
import sys
import threading
import time

try:
    import lstm  # phải import trước PyQt5, nếu không torch có thể lỗi DLL trên Windows
except ImportError:
    lstm = None  # chưa cài torch: app vẫn chạy, chỉ thiếu đường dự đoán

import pyqtgraph as pg
from PyQt5 import QtCore, QtGui, QtWidgets
from PyQt5.QtCore import Qt

import du_lieu
from giao_dien import Ui_MainWindow

pg.setConfigOptions(antialias=True)
SO_DIEM = 60  # số điểm giữ trên đồ thị (60 giây)
TEN = ["Đèn", "Máy lạnh", "Máy phun sương", "Còi báo động"]
THU = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật"]
XANH, DO, CAM, LAM = "#2e9e62", "#d8432f", "#e0921a", "#3b82c4"

# Ngưỡng chế độ Tự động (số ví dụ, không phải chuẩn an toàn).
# Mức bật và mức tắt khác nhau để thiết bị không bật tắt liên tục.
NHIET_DO_BAT, NHIET_DO_TAT = 31, 30  # máy lạnh
DO_AM_BAT, DO_AM_TAT = 65, 68        # máy phun sương
GAS_BAT, GAS_TAT = 300, 280          # còi báo động


class LuongFirebase(QtCore.QThread):
    """Đọc Firebase ở luồng riêng để giao diện không bị đơ khi mạng chậm."""
    co_so_lieu = QtCore.pyqtSignal(dict)
    co_thiet_bi = QtCore.pyqtSignal(dict)
    co_loi = QtCore.pyqtSignal(str)

    def run(self):
        da_dong_bo = False
        while not self.isInterruptionRequested():
            try:
                if not da_dong_bo:  # lấy trạng thái thiết bị một lần lúc mở app
                    self.co_thiet_bi.emit(du_lieu.doc("thiet_bi") or {})
                    da_dong_bo = True
                so_lieu = du_lieu.doc("cam_bien")
                if so_lieu:
                    self.co_so_lieu.emit(so_lieu)
                else:
                    self.co_loi.emit("Nhánh cam_bien chưa có dữ liệu")
            except Exception as e:
                self.co_loi.emit(f"Lỗi Firebase: {type(e).__name__}")
            self.msleep(1000)


class MainWindow(QtWidgets.QMainWindow):
    bao_loi = QtCore.pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)
        self.dung_firebase = bool(du_lieu.FIREBASE_URL)

        # ===== 1. ĐIỀU KHIỂN 4 THIẾT BỊ =====
        self.trang_thai = [False] * 4
        self.cong_tac = [getattr(self.ui, f"congTac{i}") for i in range(1, 5)]
        for i in range(4):
            getattr(self.ui, f"bieuTuong{i + 1}").loai = i
            # Bấm công tắc thứ i -> gọi hàm dieu_khien với thiết bị i
            self.cong_tac[i].clicked.connect(lambda bat, i=i: self.dieu_khien(i, bat))
            self.hien_thiet_bi(i)
        self.ui.btnBangTay.clicked.connect(self.doi_che_do)
        self.ui.btnTuDong.clicked.connect(self.doi_che_do)

        # ===== 2. ĐỒNG HỒ ĐO VÀ ĐỒ THỊ =====
        self.ui.dongHoNhietDo.cau_hinh("Nhiệt độ", "°C", 20, 40, [(24, LAM, "Lạnh"), (31, XANH, "Bình thường"), (40, DO, "Nóng")])
        self.ui.dongHoDoAm.cau_hinh("Độ ẩm", "%", 30, 90, [(65, CAM, "Khô"), (80, XANH, "Bình thường"), (90, LAM, "Ẩm")])
        self.ui.dongHoGas.cau_hinh("Khí gas", "ppm", 0, 500, [(300, XANH, "An toàn"), (400, CAM, "Cảnh báo"), (500, DO, "Nguy hiểm")], 0)
        self.ds_nhiet_do, self.ds_gas = [], []
        self.bo_du_doan = lstm.BoDuDoan() if lstm and os.path.exists(lstm.FILE_MODEL) else None
        self.dt_nhiet_do = self.tao_do_thi(self.ui.layoutNhietDo, self.ui.chuThichNhietDo, "#c93a2b", NHIET_DO_BAT, bool(self.bo_du_doan))
        self.dt_gas = self.tao_do_thi(self.ui.layoutGas, self.ui.chuThichGas, "#1f5fb8", GAS_BAT, False)

        # ===== 3. ĐỒNG HỒ GIỜ THẬT (lấy giờ của máy tính) =====
        self.timer_gio = QtCore.QTimer(self)
        self.timer_gio.timeout.connect(self.cap_nhat_gio)
        self.timer_gio.start(200)
        self.cap_nhat_gio()

        # ===== 4. NGUỒN DỮ LIỆU =====
        self.bao_loi.connect(self.ghi_nhat_ky)
        self.timer = QtCore.QTimer(self)
        if self.dung_firebase:
            self.luong = LuongFirebase()
            self.luong.co_so_lieu.connect(self.nhan_so_lieu)
            self.luong.co_thiet_bi.connect(self.dong_bo_thiet_bi)
            self.luong.co_loi.connect(self.ghi_nhat_ky)
            self.luong.start()
        else:
            self.phong = du_lieu.PhongGiaLap()
            self.timer.timeout.connect(self.doc_gia_lap)
            self.timer.start(1000)
            self.doc_gia_lap()
        self.ghi_nhat_ky(f"Dữ liệu: {'Firebase' if self.dung_firebase else 'giả lập'}   |   LSTM: {'đã nạp' if self.bo_du_doan else 'chưa có'}")

    # ---------- Thiết bị ----------
    def dieu_khien(self, i, bat, tu_dong=False):
        """Bật/tắt thiết bị thứ i (0..3)."""
        self.trang_thai[i] = bat
        self.hien_thiet_bi(i)
        self.ghi_nhat_ky(f"{TEN[i]}: {'tự ' if tu_dong else ''}{'bật' if bat else 'tắt'}")
        if self.dung_firebase:
            threading.Thread(target=self.gui_lenh, args=(i, bat), daemon=True).start()

    def hien_thiet_bi(self, i):
        """Cập nhật thẻ thiết bị và hình căn phòng theo trạng thái."""
        bat = self.trang_thai[i]
        tu_dong = self.ui.btnTuDong.isChecked() and i > 0  # đèn luôn bấm tay
        self.cong_tac[i].setChecked(bat)
        self.cong_tac[i].setEnabled(not tu_dong)
        getattr(self.ui, f"bieuTuong{i + 1}").dat(bat)
        chu = getattr(self.ui, f"ttTB{i + 1}")
        chu.setText(("Tự bật" if bat else "Tự tắt") if tu_dong else ("Đang bật" if bat else "Đang tắt"))
        chu.setStyleSheet(f"font-size: 13px; color: {'#17693d' if bat else '#5b6780'};")
        the = getattr(self.ui, f"theTB{i + 1}")
        the.setProperty("bat", bat)
        the.style().unpolish(the)
        the.style().polish(the)
        self.ui.canPhong.bat[i] = bat
        self.ui.canPhong.update()

    def doi_che_do(self):
        tu_dong = self.ui.btnTuDong.isChecked()
        for i in range(4):
            self.hien_thiet_bi(i)
        self.ghi_nhat_ky(f"Chế độ {'Tự động' if tu_dong else 'Bằng tay'}")
        if tu_dong and self.ds_nhiet_do:
            self.tu_dong_dieu_khien(*self.moi_nhat)

    def tu_dong_dieu_khien(self, nhiet_do, do_am, gas):
        """So số liệu với ngưỡng rồi tự bật/tắt. Ở giữa hai mức thì giữ nguyên."""
        luat = [(1, nhiet_do > NHIET_DO_BAT, nhiet_do < NHIET_DO_TAT),
                (2, do_am < DO_AM_BAT, do_am > DO_AM_TAT),
                (3, gas > GAS_BAT, gas < GAS_TAT)]
        for i, can_bat, can_tat in luat:
            if can_bat and not self.trang_thai[i]:
                self.dieu_khien(i, True, True)
            elif can_tat and self.trang_thai[i]:
                self.dieu_khien(i, False, True)

    def gui_lenh(self, i, bat):
        try:
            du_lieu.ghi("thiet_bi", {f"tb{i + 1}": int(bat)})
        except Exception as e:
            self.bao_loi.emit(f"Chưa gửi được lệnh {TEN[i]}: {type(e).__name__}")

    def dong_bo_thiet_bi(self, tt):
        for i in range(4):
            self.trang_thai[i] = bool(tt.get(f"tb{i + 1}", 0))
            self.hien_thiet_bi(i)

    # ---------- Cảm biến ----------
    def doc_gia_lap(self):
        """Mỗi giây lấy số liệu giả lập, có tính đến máy lạnh đang bật hay tắt."""
        self.nhan_so_lieu(self.phong.buoc(time.time(), self.trang_thai[1]))

    def nhan_so_lieu(self, s):
        try:
            nhiet_do, do_am, gas = float(s["nhiet_do"]), float(s["do_am"]), float(s["gas"])
        except (KeyError, TypeError, ValueError):
            self.ghi_nhat_ky("cam_bien thiếu nhiet_do, do_am hoặc gas")
            return
        self.moi_nhat = (nhiet_do, do_am, gas)
        self.ui.dongHoNhietDo.dat(nhiet_do)
        self.ui.dongHoDoAm.dat(do_am)
        self.ui.dongHoGas.dat(gas)
        self.ui.canPhong.nhiet_do, self.ui.canPhong.do_am = nhiet_do, do_am
        self.ui.canPhong.update()
        self.ds_nhiet_do = (self.ds_nhiet_do + [nhiet_do])[-SO_DIEM:]
        self.ds_gas = (self.ds_gas + [gas])[-SO_DIEM:]
        doan = []
        if self.bo_du_doan and len(self.ds_nhiet_do) >= lstm.SO_VAO:
            doan = self.bo_du_doan.doan(self.ds_nhiet_do)
        self.ve(self.dt_nhiet_do, self.ds_nhiet_do, NHIET_DO_BAT, doan)
        self.ve(self.dt_gas, self.ds_gas, GAS_BAT)
        if self.dung_firebase:
            self.luu_csv(nhiet_do, do_am, gas)
        if self.ui.btnTuDong.isChecked():
            self.tu_dong_dieu_khien(nhiet_do, do_am, gas)

    def luu_csv(self, *gia_tri):
        """Lưu số liệu để sau này huấn luyện lại LSTM."""
        file = lstm.FILE_CSV if lstm else "du_lieu.csv"
        moi = not os.path.exists(file)
        with open(file, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if moi:
                w.writerow(["thoi_gian", "nhiet_do", "do_am", "gas"])
            w.writerow([int(time.time()), *gia_tri])

    # ---------- Đồ thị ----------
    def tao_do_thi(self, layout, chu_thich, mau, nguong, co_du_doan):
        g = pg.PlotWidget(background="w")
        g.setStyleSheet("border: none;")
        layout.addWidget(g)
        g.setMouseEnabled(False, False)
        g.setMenuEnabled(False)
        g.hideButtons()
        g.showGrid(y=True, alpha=0.15)
        g.setXRange(-59, 12 if co_du_doan else 3, 0.01)
        font = QtGui.QFont("Segoe UI")
        font.setPixelSize(12)
        for ten in ("left", "bottom"):
            truc = g.getAxis(ten)
            truc.setPen("#c3ccd8")
            truc.setTextPen("#44516a")
            truc.setTickFont(font)
        g.getAxis("left").setWidth(40)
        moc = [(x, f"{x} s") for x in range(-50, 0, 10)] + [(0, "Hiện tại")]
        g.getAxis("bottom").setTicks([moc + ([(10, "+10 s")] if co_du_doan else [])])
        nen = QtGui.QColor(mau)
        nen.setAlpha(28)
        do_duoc = g.plot(pen=pg.mkPen(mau, width=2.4), fillLevel=0, brush=nen)
        g.addItem(pg.InfiniteLine(nguong, 0, pen=pg.mkPen("#7a4b00", width=1.4, style=Qt.DashLine)))
        du_doan = g.plot(pen=pg.mkPen("#e08600", width=2.6, style=Qt.DashLine))
        chu = f'<span style="color:{mau}">━</span> Đo được &nbsp; <span style="color:#7a4b00">┅</span> Ngưỡng {nguong}'
        if co_du_doan:
            chu += ' &nbsp; <span style="color:#d97c00">┅</span> LSTM dự đoán'
        chu_thich.setText(chu)
        return g, do_duoc, du_doan

    def ve(self, do_thi, ds, nguong, doan=()):
        g, do_duoc, du_doan = do_thi
        do_duoc.setData(list(range(1 - len(ds), 1)), ds)
        if doan:
            du_doan.setData(list(range(len(doan) + 1)), [ds[-1], *doan])
        tat_ca = [*ds, *doan, nguong]
        le = (max(tat_ca) - min(tat_ca)) * 0.12 + 0.05
        g.setYRange(min(tat_ca) - le, max(tat_ca) + le, 0)

    # ---------- Giờ và nhật ký ----------
    def cap_nhat_gio(self):
        t = time.localtime()
        self.ui.lblGio.setText(time.strftime("%H:%M:%S", t))
        self.ui.lblNgay.setText(f"{THU[t.tm_wday]}, {time.strftime('%d/%m/%Y', t)}")
        gio = t.tm_hour + t.tm_min / 60
        if gio != self.ui.canPhong.gio:  # bầu trời ngoài cửa sổ đổi theo giờ
            self.ui.canPhong.gio = gio
            self.ui.canPhong.update()

    def ghi_nhat_ky(self, chu):
        self.ui.lblNhatKy.setText(f"{time.strftime('%H:%M:%S')}   {chu}")

    def closeEvent(self, su_kien):
        if self.dung_firebase:
            self.luong.requestInterruption()
            self.luong.wait(12000)
        super().closeEvent(su_kien)


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    cua_so = MainWindow()
    cua_so.show()
    sys.exit(app.exec_())
