# du_lieu.py - Lấy dữ liệu: từ Firebase (qua REST API) hoặc giả lập
# Chạy riêng "python du_lieu.py" để đẩy số liệu giả lên Firebase thay cho ESP32.
import math
import random
import time

import requests

# Dán địa chỉ Realtime Database của bạn vào đây, ví dụ:
# "https://ten-project-default-rtdb.firebaseio.com"
# Để trống "" thì chương trình dùng số liệu giả lập.
FIREBASE_URL = ""


def gia_lap(t):
    """Số liệu giả tại giây thứ t: dao động chậm + nhiễu nhỏ."""
    return {
        "nhiet_do": round(30 + 2 * math.sin(2 * math.pi * t / 120) + random.gauss(0, 0.1), 2),
        "do_am": round(68 - 5 * math.sin(2 * math.pi * t / 120) + random.gauss(0, 0.3), 1),
        "gas": round(270 + 40 * math.sin(2 * math.pi * t / 90) + random.gauss(0, 4)),
    }


class PhongGiaLap:
    """Căn phòng giả lập: bật máy lạnh thì nhiệt độ hạ dần, tắt thì ấm dần lên lại."""
    NHIET_DO_DAT = 24    # nhiệt độ cài trên máy lạnh
    GIAY_LAM_LANH = 25   # số càng lớn thì lạnh càng chậm
    GIAY_AM_LAI = 40     # số càng lớn thì ấm lại càng chậm

    def __init__(self):
        self.do_lanh = 0.0  # 0 = chưa lạnh chút nào, 1 = đã bằng nhiệt độ cài

    def buoc(self, t, may_lanh_bat):
        """Tính số liệu cho 1 giây tiếp theo."""
        if may_lanh_bat:
            self.do_lanh += (0.95 - self.do_lanh) / self.GIAY_LAM_LANH
        else:
            self.do_lanh -= self.do_lanh / self.GIAY_AM_LAI
        s = gia_lap(t)
        s["nhiet_do"] = round(s["nhiet_do"] + (self.NHIET_DO_DAT - s["nhiet_do"]) * self.do_lanh, 2)
        return s


def _url(nhanh):
    return f"{FIREBASE_URL.rstrip('/')}/{nhanh}.json"


def doc(nhanh):
    """GET: đọc một nhánh, trả về dict (hoặc None nếu nhánh chưa có gì)."""
    r = requests.get(_url(nhanh), timeout=5)
    r.raise_for_status()
    return r.json()


def ghi(nhanh, gia_tri):
    """PATCH: chỉ cập nhật các khóa được gửi, không xóa khóa khác."""
    r = requests.patch(_url(nhanh), json=gia_tri, timeout=5)
    r.raise_for_status()


if __name__ == "__main__":
    if not FIREBASE_URL:
        raise SystemExit("Bạn chưa điền FIREBASE_URL ở đầu file du_lieu.py")
    phong = PhongGiaLap()
    while True:
        thiet_bi = doc("thiet_bi") or {}  # tb2 là máy lạnh
        so_lieu = phong.buoc(time.time(), bool(thiet_bi.get("tb2", 0)))
        ghi("cam_bien", so_lieu)
        print("Đã gửi:", so_lieu)
        time.sleep(1)
