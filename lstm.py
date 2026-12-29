# lstm.py - Mô hình LSTM dự đoán nhiệt độ
# Chạy "python lstm.py" để huấn luyện, kết quả lưu vào lstm.pt
import csv
import os
import random

import torch
from torch import nn

from du_lieu import PhongGiaLap

SO_VAO = 30  # nhìn 30 giá trị gần nhất
SO_RA = 10   # đoán 10 giá trị tiếp theo
THU_MUC = os.path.dirname(os.path.abspath(__file__))  # luôn tìm file cạnh lstm.py
FILE_MODEL = os.path.join(THU_MUC, "lstm.pt")
FILE_CSV = os.path.join(THU_MUC, "du_lieu.csv")  # main.py tự ghi khi đọc từ Firebase


class DuDoan(nn.Module):
    def __init__(self):
        super().__init__()
        self.lstm = nn.LSTM(input_size=1, hidden_size=32, batch_first=True)
        self.ra = nn.Linear(32, SO_RA)

    def forward(self, x):            # x: (số mẫu, SO_VAO, 1)
        y, _ = self.lstm(x)
        return self.ra(y[:, -1])     # lấy đầu ra ở bước thời gian cuối


def nap_du_lieu():
    if os.path.exists(FILE_CSV):
        with open(FILE_CSV, encoding="utf-8") as f:
            ds = [float(dong["nhiet_do"]) for dong in csv.DictReader(f)]
        if len(ds) >= 500:
            print(f"Dùng {len(ds)} mẫu trong {FILE_CSV}")
            return ds
        print(f"{FILE_CSV} mới có {len(ds)} mẫu (cần 500)")
    print("Dùng dữ liệu GIẢ LẬP")
    # Bật/tắt máy lạnh ngẫu nhiên để mô hình học cả lúc phòng lạnh dần và ấm lại
    random.seed(0)
    phong, bat, con_lai, ds = PhongGiaLap(), False, 60, []
    for t in range(12000):
        con_lai -= 1
        if con_lai <= 0:
            bat, con_lai = not bat, random.randint(20, 200)
        ds.append(phong.buoc(t, bat)["nhiet_do"])
    return ds


def cat_cua_so(day):
    """Cắt chuỗi thành các cặp (30 giá trị trước, 10 giá trị sau)."""
    cua_so = day.unfold(0, SO_VAO + SO_RA, 1)
    return cua_so[:, :SO_VAO].unsqueeze(-1), cua_so[:, SO_VAO:]


def huan_luyen(so_vong=30):
    torch.manual_seed(0)
    day = torch.tensor(nap_du_lieu(), dtype=torch.float32)
    moc = int(len(day) * 0.8)                     # 80% đầu để học, 20% cuối để kiểm tra
    tb, dlc = day[:moc].mean(), day[:moc].std().clamp(min=1e-3)
    x, y = cat_cua_so((day[:moc] - tb) / dlc)     # chuẩn hóa
    x_kt, y_kt = cat_cua_so((day[moc:] - tb) / dlc)

    model = DuDoan()
    toi_uu = torch.optim.Adam(model.parameters(), lr=0.005)
    for vong in range(1, so_vong + 1):
        for lo in torch.randperm(len(x)).split(64):
            loi = nn.functional.mse_loss(model(x[lo]), y[lo])
            toi_uu.zero_grad()
            loi.backward()
            toi_uu.step()
        if vong % 5 == 0:
            print(f"Vòng {vong}: loss = {loi.item():.4f}")

    with torch.no_grad():
        sai_lstm = (model(x_kt) - y_kt).abs().mean() * dlc
        sai_giu_nguyen = (x_kt[:, -1] - y_kt).abs().mean() * dlc
    print(f"Sai số trung bình (MAE) của LSTM     : {sai_lstm:.3f} °C")
    print(f"Nếu chỉ đoán 'giữ nguyên giá trị cuối': {sai_giu_nguyen:.3f} °C")
    torch.save({"model": model.state_dict(), "tb": tb, "dlc": dlc}, FILE_MODEL)
    print("Đã lưu", FILE_MODEL)


class BoDuDoan:
    """Nạp mô hình đã học và dự đoán."""
    def __init__(self):
        luu = torch.load(FILE_MODEL, weights_only=True)
        self.tb, self.dlc = luu["tb"], luu["dlc"]
        self.model = DuDoan()
        self.model.load_state_dict(luu["model"])
        self.model.eval()

    def doan(self, ds):
        x = (torch.tensor(ds[-SO_VAO:], dtype=torch.float32) - self.tb) / self.dlc
        with torch.no_grad():
            y = self.model(x.view(1, SO_VAO, 1))[0]
        return (y * self.dlc + self.tb).tolist()


if __name__ == "__main__":
    huan_luyen()
