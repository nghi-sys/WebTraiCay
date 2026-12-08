# -*- coding: utf-8 -*-
"""
WebTraiCay.py - Ứng dụng Web Nhận diện & Khoanh vùng trái cây (Object Detection Custom)
Khóa luận tốt nghiệp - Sinh viên: Huỳnh Lý Vĩnh Nghi
Công nghệ: Python, Streamlit, Ultralytics YOLO (Detection), Pillow, SQLite3
"""

from pathlib import Path
import streamlit as st
from PIL import Image
from ultralytics import YOLO
import sqlite3
import hashlib
import html
import os

# ============================================================
# 1. CẤU HÌNH TRANG
# ============================================================
st.set_page_config(
    page_title="Nhận diện trái cây đa đối tượng",
    page_icon="🍹",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Danh sách các thư mục chứa mô hình tương ứng với thư mục VS Code của bạn
MODEL_DIRS = {
    "YOLOv8": "modelV8",
    "YOLOv9": "modelV9",
    "YOLOv10": "modelV10",
    "YOLO11": "modelV11"
}

# ============================================================
# 2. HỆ THỐNG CƠ SỞ DỮ LIỆU & XÁC THỰC TÀI KHOẢN (SQLite3)
# ============================================================
DB_PATH = Path(__file__).parent / "users.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY,
            fullname TEXT NOT NULL,
            password TEXT NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

def register_user(username: str, fullname: str, password: str) -> tuple[bool, str]:
    username = username.strip().lower()
    fullname = fullname.strip()
    if not username or not fullname or not password:
        return False, "Vui lòng điền đầy đủ thông tin."
    if len(password) < 6:
        return False, "Mật khẩu phải có ít nhất 6 ký tự."
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    try:
        c.execute(
            "INSERT INTO users (username, fullname, password) VALUES (?, ?, ?)",
            (username, fullname, hash_password(password))
        )
        conn.commit()
        return True, "Đăng ký tài khoản thành công! Vui lòng chuyển sang tab Đăng nhập."
    except sqlite3.IntegrityError:
        return False, "Tên đăng nhập đã tồn tại. Vui lòng chọn tên khác."
    finally:
        conn.close()

def verify_user(username: str, password: str) -> tuple[bool, str]:
    username = username.strip().lower()
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        "SELECT fullname, password FROM users WHERE username = ?",
        (username,)
    )
    row = c.fetchone()
    conn.close()
    if row and row[1] == hash_password(password):
        return True, row[0]
    return False, ""

# Khởi tạo DB và Session State
init_db()
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "username" not in st.session_state:
    st.session_state.username = ""
if "fullname" not in st.session_state:
    st.session_state.fullname = ""

def esc(s) -> str:
    return html.escape(str(s), quote=True)


# ============================================================
# 3. TỪ ĐIỂN DỮ LIỆU: BÁCH KHOA TOÀN THƯ & CÔNG THỨC (giữ nguyên)
# ============================================================
RECIPES = {
    "chuoi": {
        "vi_name": "Chuối",
        "icon": "🍌",
        "origin": "Trồng nhiều ở Đồng bằng sông Cửu Long (Tiền Giang, Bến Tre).",
        "nutrition": "Giàu Kali, Vitamin B6, Vitamin C và chất xơ.",
        "benefits": "Tốt cho hệ tiêu hóa, tim mạch và cung cấp năng lượng tức thì.",
        "price": "~15.000 - 25.000 VNĐ/kg",
        "drinks": [
            {
                "name": "Sinh tố chuối sữa tươi",
                "ingredients": [
                    "2 quả chuối chín",
                    "200ml sữa tươi",
                    "3–4 viên đá",
                    "1 thìa mật ong (tùy chọn)"
                ],
                "steps": [
                    "Bóc vỏ chuối, cắt khúc dày khoảng 2 cm.",
                    "Cho chuối, sữa tươi và đá vào máy xay.",
                    "Xay mức cao khoảng 1 phút đến khi mịn. Nếu quá đặc, thêm từng muỗng sữa.",
                    "Nếm, thêm mật ong nếu thích rồi rót ra ly, uống ngay."
                ]
            },
            {
                "name": "Sinh tố chuối yến mạch",
                "ingredients": [
                    "1 quả chuối chín",
                    "3 muỗng canh yến mạch",
                    "200ml sữa hạt",
                    "1 thìa mật ong",
                    "Quế (tùy chọn)"
                ],
                "steps": [
                    "Ngâm yến mạch trong sữa hạt khoảng 5 phút cho mềm.",
                    "Bóc vỏ chuối, cắt khúc.",
                    "Cho chuối và cả phần yến mạch đã ngâm vào máy, xay khoảng 1 phút đến khi mịn.",
                    "Thêm mật ong, rắc chút quế rồi uống ngay."
                ]
            },
            {
                "name": "Sinh tố chuối bơ đậu phộng",
                "ingredients": [
                    "1 quả chuối (nên để đông lạnh)",
                    "1 muỗng canh bơ đậu phộng",
                    "200ml sữa tươi",
                    "Đá viên"
                ],
                "steps": [
                    "Cắt chuối thành khúc, để ngăn đá ít nhất 2 giờ nếu muốn sinh tố đặc và mát.",
                    "Cho chuối, bơ đậu phộng, sữa tươi và vài viên đá vào máy.",
                    "Xay khoảng 1 phút đến khi mịn như kem. Nếu đặc quá, thêm sữa từng muỗng.",
                    "Rót ra ly, rắc ít đậu phộng rang nếu thích."
                ]
            },
            {
                "name": "Sinh tố chuối xoài sữa chua",
                "ingredients": [
                    "1 quả chuối",
                    "1 quả xoài chín",
                    "1 hộp sữa chua",
                    "Đá viên"
                ],
                "steps": [
                    "Gọt vỏ chuối và xoài, cắt miếng vừa. Để riêng vài miếng xoài trang trí.",
                    "Cho chuối, xoài, sữa chua và đá vào máy.",
                    "Xay 1–2 phút đến khi mịn.",
                    "Rót ra ly, đặt miếng xoài lên trên."
                ]
            },
            {
                "name": "Sinh tố chuối cam sữa chua",
                "ingredients": [
                    "1 quả chuối",
                    "100ml nước cam",
                    "1 hộp sữa chua",
                    "1 thìa mật ong"
                ],
                "steps": [
                    "Bóc vỏ chuối, cắt khúc.",
                    "Vắt cam lấy khoảng 100ml nước, bỏ hạt.",
                    "Cho chuối, nước cam, sữa chua và mật ong vào máy, xay khoảng 1 phút.",
                    "Uống ngay để giữ vị tươi."
                ]
            }
        ]
    },
    "dua hau": {
        "vi_name": "Dưa Hấu",
        "icon": "🍉",
        "origin": "Trồng nhiều ở Long An, Tiền Giang, Cần Thơ.",
        "nutrition": "Cung cấp nhiều nước (92%), Vitamin A, Vitamin C và Lycopene.",
        "benefits": "Tốt cho da, mắt và giúp thanh nhiệt cơ thể hiệu quả.",
        "price": "~10.000 - 15.000 VNĐ/kg",
        "drinks": [
            {
                "name": "Nước ép dưa hấu bạc hà",
                "ingredients": [
                    "400g dưa hấu",
                    "8–10 lá bạc hà",
                    "Đá viên",
                    "1 thìa mật ong (tùy chọn)"
                ],
                "steps": [
                    "Gọt vỏ dưa hấu, cắt miếng và nhặt bỏ hạt.",
                    "Cho dưa hấu và bạc hà vào máy xay khoảng 30–40 giây (hoặc cho vào máy ép).",
                    "Lọc qua rây lấy nước, ấn nhẹ cho kiệt.",
                    "Rót ra ly có đá, thêm mật ong nếu thích và trang trí lá bạc hà."
                ]
            },
            {
                "name": "Nước ép dưa hấu dứa mật ong",
                "ingredients": [
                    "400g dưa hấu",
                    "1/2 quả dứa (thơm)",
                    "1 muỗng canh mật ong",
                    "Đá viên"
                ],
                "steps": [
                    "Gọt vỏ dưa hấu, bỏ hạt, cắt miếng. Gọt dứa, bỏ mắt và lõi cứng, cắt miếng.",
                    "Ép hoặc xay dưa hấu cùng dứa (nếu xay, thêm vài muỗng nước).",
                    "Lọc lấy nước, cho mật ong vào khuấy tan.",
                    "Rót ra ly đá."
                ]
            },
            {
                "name": "Nước ép dưa hấu chanh",
                "ingredients": [
                    "1/2 quả dưa hấu nhỏ",
                    "Nước cốt chanh từ 1 quả chanh",
                    "1 muỗng canh đường",
                    "Đá viên"
                ],
                "steps": [
                    "Gọt vỏ, bỏ hạt dưa hấu, cắt miếng rồi xay nhuyễn, lọc qua rây lấy nước.",
                    "Vắt chanh lấy nước cốt (đừng vắt sát vỏ để khỏi đắng).",
                    "Cho nước cốt chanh và đường vào nước dưa hấu, khuấy tan.",
                    "Rót ra ly đá, nếm và chỉnh chua ngọt."
                ]
            },
            {
                "name": "Nước ép dưa hấu cà rốt",
                "ingredients": [
                    "1/4 quả dưa hấu",
                    "1 củ cà rốt",
                    "1 chút muối"
                ],
                "steps": [
                    "Gọt vỏ dưa hấu, bỏ hạt, xay nhuyễn rồi lọc lấy nước.",
                    "Gọt cà rốt, cắt lát dày khoảng 2 cm.",
                    "Cho cà rốt và nước dưa hấu vào máy, xay nhuyễn rồi lọc lại.",
                    "Nêm chút muối, khuấy đều và uống lạnh."
                ]
            },
            {
                "name": "Sinh tố dưa hấu dâu tây hạt chia",
                "ingredients": [
                    "240g dưa hấu (bỏ hạt)",
                    "120g dâu tây",
                    "1/2 quả chuối chín",
                    "120–180ml sữa hạnh nhân không đường",
                    "1 muỗng cà phê hạt chia"
                ],
                "steps": [
                    "Cắt dưa hấu bỏ hạt, dâu tây bỏ cuống, chuối bóc vỏ cắt khúc.",
                    "Cho dưa hấu, dâu tây, chuối và sữa hạnh nhân vào máy, xay khoảng 1 phút đến khi mịn.",
                    "Rót ra ly, rắc hạt chia và khuấy nhẹ."
                ]
            },
            {
                "name": "Sinh tố dưa hấu sữa đặc",
                "ingredients": [
                    "100g dưa hấu",
                    "2 muỗng canh sữa đặc",
                    "Đá viên"
                ],
                "steps": [
                    "Cắt 100g dưa hấu, bỏ hạt.",
                    "Cho dưa hấu, sữa đặc và đá vào máy.",
                    "Xay 1–2 phút đến khi mịn. Nếu quá đặc, thêm chút nước lọc.",
                    "Rót ra ly và uống ngay."
                ]
            }
        ]
    },
    "qua cam": {
        "vi_name": "Cam",
        "icon": "🍊",
        "origin": "Trồng phổ biến ở Vĩnh Long, Hậu Giang (Cam sành).",
        "nutrition": "Rất giàu Vitamin C, Folate, Kali và các chất chống oxy hóa.",
        "benefits": "Tăng cường sức đề kháng, tốt cho hệ miễn dịch và làn da.",
        "price": "~20.000 - 35.000 VNĐ/kg",
        "drinks": [
            {
                "name": "Nước cam sả mật ong",
                "ingredients": [
                    "3 quả cam",
                    "3 cây sả",
                    "300ml nước lọc",
                    "2 muỗng canh mật ong",
                    "Đá viên"
                ],
                "steps": [
                    "Đập dập sả, cắt khúc, đun với 300ml nước sôi khoảng 5 phút rồi để nguội hẳn.",
                    "Vắt cam lấy nước, lọc bỏ hạt.",
                    "Trộn nước cam với nước sả đã nguội, thêm mật ong và khuấy tan.",
                    "Rót ra ly đá."
                ]
            },
            {
                "name": "Nước cam mật ong hạt chia",
                "ingredients": [
                    "3 quả cam",
                    "1 muỗng canh hạt chia (ngâm nở)",
                    "1 muỗng canh mật ong",
                    "Đá viên"
                ],
                "steps": [
                    "Ngâm hạt chia với 3–4 muỗng canh nước khoảng 10–15 phút cho nở.",
                    "Vắt cam lấy nước, lọc bỏ hạt.",
                    "Cho mật ong vào nước cam, khuấy tan.",
                    "Cho đá và hạt chia vào ly, rót nước cam lên và khuấy đều."
                ]
            },
            {
                "name": "Trà cam xí muội",
                "ingredients": [
                    "1 quả cam",
                    "1 túi trà đen hoặc ô long",
                    "1–2 viên xí muội",
                    "15–20ml mật ong",
                    "Đá viên"
                ],
                "steps": [
                    "Ủ trà với khoảng 150ml nước nóng 80°C trong 3–5 phút, bỏ bã và để nguội (nước sôi hẳn sẽ làm trà đắng).",
                    "Vắt cam lấy nước.",
                    "Cho trà, nước cam, xí muội, mật ong và đá vào bình lắc, lắc khoảng 20 giây.",
                    "Rót ra ly, thêm lát cam để trang trí."
                ]
            },
            {
                "name": "Trà cam mật ong",
                "ingredients": [
                    "120ml trà nhài",
                    "1 quả cam",
                    "2 muỗng canh mật ong",
                    "Lá bạc hà",
                    "Đá viên"
                ],
                "steps": [
                    "Pha 120ml trà nhài, để nguội.",
                    "Vắt cam lấy nước.",
                    "Cho trà, nước cam, mật ong và đá vào bình lắc, lắc mạnh 20–30 giây.",
                    "Rót ra ly, thêm lá bạc hà."
                ]
            },
            {
                "name": "Nước ép cam ổi muối",
                "ingredients": [
                    "2 quả cam vàng",
                    "2 quả ổi",
                    "3 muỗng cà phê mật ong",
                    "1/2 muỗng cà phê muối",
                    "200ml nước lọc"
                ],
                "steps": [
                    "Gọt vỏ cam, bỏ hạt. Rửa ổi, cắt miếng.",
                    "Cho cam, ổi, 200ml nước lọc, muối và mật ong vào máy, xay nhuyễn.",
                    "Lọc qua rây để bỏ bã và hạt ổi.",
                    "Uống lạnh."
                ]
            }
        ]
    },
    "qua le": {
        "vi_name": "Lê",
        "icon": "🍐",
        "origin": "Trồng nhiều ở các vùng ôn đới, nhập khẩu hoặc trồng ở Sa Pa, Lạng Sơn.",
        "nutrition": "Nguồn chất xơ dồi dào, Vitamin C, Vitamin K và Đồng.",
        "benefits": "Hỗ trợ tiêu hóa, giảm viêm và nhuận phổi.",
        "price": "~40.000 - 80.000 VNĐ/kg",
        "drinks": [
            {
                "name": "Nước ép lê mật ong",
                "ingredients": [
                    "2 quả lê",
                    "100ml nước lọc",
                    "1 thìa mật ong",
                    "Nước cốt chanh từ 1/2 quả",
                    "Đá viên"
                ],
                "steps": [
                    "Gọt vỏ lê, bỏ lõi, cắt miếng.",
                    "Xay lê với nước lọc khoảng 1–2 phút (hoặc cho vào máy ép).",
                    "Lọc lấy nước, thêm mật ong và nước cốt chanh (giúp lê không bị thâm), khuấy đều.",
                    "Rót ra ly đá và uống ngay."
                ]
            },
            {
                "name": "Nước lê gừng đường phèn",
                "ingredients": [
                    "1 quả lê",
                    "1 củ gừng nhỏ (cắt sợi)",
                    "50g đường phèn",
                    "1 lít nước lọc"
                ],
                "steps": [
                    "Gọt vỏ lê, bỏ lõi, cắt miếng. Cạo vỏ gừng, cắt sợi.",
                    "Cho lê, gừng, đường phèn và 1 lít nước vào nồi.",
                    "Đun lửa nhỏ khoảng 15 phút đến khi lê mềm và đường tan.",
                    "Uống ấm, hoặc để nguội rồi thêm đá."
                ]
            },
            {
                "name": "Nước ép lê dưa hấu gừng",
                "ingredients": [
                    "2 quả lê",
                    "100g dưa hấu",
                    "5g gừng",
                    "Nước cốt chanh",
                    "Đường"
                ],
                "steps": [
                    "Gọt vỏ và bỏ lõi lê. Gọt vỏ dưa hấu. Cạo vỏ gừng, thái lát mỏng.",
                    "Xay lê, gừng, nước cốt chanh và đường với một chút nước khoảng 1–2 phút.",
                    "Thêm dưa hấu, xay tiếp đến khi nhuyễn.",
                    "Lọc bớt bã nếu muốn uống mịn, uống lạnh."
                ]
            },
            {
                "name": "Nước ép lê củ năng",
                "ingredients": [
                    "1 quả lê",
                    "5–7 củ năng",
                    "Đá viên"
                ],
                "steps": [
                    "Gọt vỏ lê, bỏ lõi, cắt miếng. Gọt vỏ củ năng, rửa sạch.",
                    "Ép lê cùng củ năng (hoặc xay với ít nước rồi lọc).",
                    "Rót ra ly đá. Nước ép có vị thanh và bùi nhẹ."
                ]
            },
            {
                "name": "Nước ép lê dứa",
                "ingredients": [
                    "2 quả lê",
                    "1/4 quả dứa",
                    "1 thìa mật ong",
                    "Đá viên"
                ],
                "steps": [
                    "Gọt vỏ lê, bỏ lõi. Gọt dứa, bỏ mắt, cắt miếng.",
                    "Xay hoặc ép cả hai loại.",
                    "Lọc lấy nước, thêm mật ong và đá."
                ]
            }
        ]
    },
    "qua luu": {
        "vi_name": "Lựu",
        "icon": "🍎",
        "origin": "Nhập khẩu chủ yếu hoặc trồng quy mô nhỏ ở Nam Trung Bộ.",
        "nutrition": "Chứa Punicalagins (chất chống oxy hóa cực mạnh), Vitamin C và Kali.",
        "benefits": "Rất tốt cho tim mạch, chống viêm và trẻ hóa làn da.",
        "price": "~50.000 - 100.000 VNĐ/kg",
        "drinks": [
            {
                "name": "Nước ép lựu nguyên chất",
                "ingredients": [
                    "1 quả lựu lớn",
                    "1–2 muỗng cà phê đường (tùy chọn)",
                    "Đá viên"
                ],
                "steps": [
                    "Cắt đôi lựu, ngâm trong tô nước và dùng tay tách hạt (hạt chìm, màng trắng nổi lên để vớt bỏ).",
                    "Cho hạt vào túi lọc hoặc rây rồi ép bằng muỗng để lấy nước. Nếu có máy ép chậm, cho hạt vào ép trực tiếp.",
                    "Nếu dùng máy xay, chỉ xay thật ngắn rồi lọc kỹ để nước không bị chát.",
                    "Thêm đường nếu cần, rót ra ly đá."
                ]
            },
            {
                "name": "Sinh tố lựu sữa tươi mật ong",
                "ingredients": [
                    "1 quả lựu",
                    "250ml sữa tươi không đường",
                    "40ml mật ong",
                    "Đá viên"
                ],
                "steps": [
                    "Tách lấy hạt lựu.",
                    "Cho hạt lựu, sữa tươi, mật ong và đá vào máy, xay ngắn khoảng 30–40 giây để hạt không vỡ nhiều.",
                    "Lọc qua rây để bỏ bã hạt rồi rót ra ly."
                ]
            },
            {
                "name": "Sinh tố lựu sữa chua",
                "ingredients": [
                    "1 quả lựu",
                    "1 hộp sữa chua",
                    "40g sữa đặc",
                    "150ml sữa tươi"
                ],
                "steps": [
                    "Tách lấy hạt lựu.",
                    "Xay hạt lựu cùng sữa chua, sữa đặc và sữa tươi khoảng 30–40 giây.",
                    "Lọc bỏ bã nếu muốn mịn, rót ra ly lạnh."
                ]
            },
            {
                "name": "Sinh tố lựu dâu chuối",
                "ingredients": [
                    "1/2 quả lựu",
                    "1 quả chuối",
                    "3 quả dâu tây",
                    "300ml nước ép táo hoặc cam"
                ],
                "steps": [
                    "Tách hạt lựu, bỏ cuống dâu, bóc vỏ chuối.",
                    "Cho tất cả cùng nước ép táo (hoặc cam) vào máy.",
                    "Xay khoảng 1 phút đến khi mịn, lọc bớt bã hạt lựu nếu muốn."
                ]
            },
            {
                "name": "Soda lựu bạc hà",
                "ingredients": [
                    "100ml nước ép lựu",
                    "150ml soda",
                    "5–6 lá bạc hà",
                    "Đá viên"
                ],
                "steps": [
                    "Cho vài lá bạc hà vào ly, dằm nhẹ để ra mùi thơm.",
                    "Thêm đá và rót 100ml nước ép lựu.",
                    "Rót khoảng 150ml soda lên trên, khuấy nhẹ."
                ]
            },
            {
                "name": "Trà lựu mật ong",
                "ingredients": [
                    "100ml nước ép lựu",
                    "150ml trà xanh pha loãng",
                    "1 thìa mật ong",
                    "Đá viên"
                ],
                "steps": [
                    "Pha trà xanh loãng, để nguội.",
                    "Cho trà, nước ép lựu và mật ong vào ly, khuấy tan.",
                    "Thêm đá và thưởng thức."
                ]
            }
        ]
    },
    "qua nho": {
        "vi_name": "Nho",
        "icon": "🍇",
        "origin": "Thủ phủ nho lớn nhất Việt Nam là Ninh Thuận.",
        "nutrition": "Giàu Vitamin C, K, chất chống oxy hóa Resveratrol.",
        "benefits": "Tốt cho tim mạch, bảo vệ mắt và cải thiện trí nhớ.",
        "price": "~50.000 - 150.000 VNĐ/kg",
        "drinks": [
            {
                "name": "Nước ép nho tươi",
                "ingredients": [
                    "200g nho",
                    "100ml nước lọc",
                    "Nước cốt chanh từ 1/2 quả",
                    "1 muỗng cà phê đường",
                    "Đá viên"
                ],
                "steps": [
                    "Ngâm nho trong nước muối loãng 5 phút, rửa lại và tách trái.",
                    "Cho nho cùng 100ml nước lọc vào máy xay khoảng 2–3 phút.",
                    "Lọc qua rây lấy nước, ấn nhẹ cho kiệt.",
                    "Thêm nước cốt chanh, đường và đá, khuấy đều."
                ]
            },
            {
                "name": "Soda nho chanh",
                "ingredients": [
                    "100g nho tươi",
                    "390ml soda",
                    "1 quả chanh",
                    "2 muỗng canh đường",
                    "Đá viên"
                ],
                "steps": [
                    "Rửa nho, xay nhuyễn khoảng 2–3 phút rồi cho ra ly.",
                    "Vắt chanh lấy nước cốt, cho cùng đường vào ly và khuấy tan.",
                    "Thêm đá, rót soda từ từ và khuấy nhẹ."
                ]
            },
            {
                "name": "Soda nho hạt chia",
                "ingredients": [
                    "300g nho",
                    "4 muỗng cà phê hạt chia",
                    "20ml nước đường",
                    "Nước cốt chanh từ 1/2 quả",
                    "200ml soda",
                    "Đá viên"
                ],
                "steps": [
                    "Ngâm hạt chia với nước khoảng 10 phút cho nở.",
                    "Xay nho và lọc lấy nước.",
                    "Trộn nước nho với nước đường và nước cốt chanh.",
                    "Cho hạt chia và đá vào ly, rót hỗn hợp vào rồi thêm soda."
                ]
            },
            {
                "name": "Sinh tố nho xanh sữa",
                "ingredients": [
                    "200g nho xanh",
                    "200ml sữa tươi không đường",
                    "Đường",
                    "Đá viên"
                ],
                "steps": [
                    "Rửa nho xanh, tách trái.",
                    "Cho nho, sữa tươi, đường và đá vào máy.",
                    "Xay 1–2 phút, nếm và chỉnh độ ngọt."
                ]
            },
            {
                "name": "Sinh tố nho xanh chuối",
                "ingredients": [
                    "150g nho xanh",
                    "1 quả chuối",
                    "200ml sữa tươi",
                    "Đá viên"
                ],
                "steps": [
                    "Rửa nho xanh, bóc vỏ chuối.",
                    "Cho nho, chuối, sữa tươi và đá vào máy.",
                    "Xay khoảng 1 phút đến khi sánh mịn."
                ]
            }
        ]
    },
    "qua tao": {
        "vi_name": "Táo",
        "icon": "🍎",
        "origin": "Chủ yếu là trái cây nhập khẩu (Mỹ, New Zealand, Nam Phi).",
        "nutrition": "Chứa nhiều chất xơ hòa tan (Pectin), Vitamin C và Polyphenol.",
        "benefits": "Hỗ trợ giảm cân, tốt cho hệ tiêu hóa và sức khỏe tim mạch.",
        "price": "~60.000 - 120.000 VNĐ/kg",
        "drinks": [
            {
                "name": "Nước ép táo tươi nguyên chất",
                "ingredients": [
                    "2 quả táo",
                    "100ml nước lọc",
                    "Vài giọt chanh (tùy chọn)",
                    "Đá viên"
                ],
                "steps": [
                    "Rửa táo, bỏ lõi, cắt miếng (có thể giữ vỏ hoặc gọt tùy thích).",
                    "Xay táo với 100ml nước khoảng 1 phút, hoặc cho vào máy ép.",
                    "Lọc qua rây lấy nước.",
                    "Vắt vài giọt chanh để nước không bị thâm, thêm đá."
                ]
            },
            {
                "name": "Trà táo quế mật ong",
                "ingredients": [
                    "1 quả táo",
                    "1 thanh quế",
                    "1 túi trà đen",
                    "300ml nước",
                    "1 thìa mật ong"
                ],
                "steps": [
                    "Cắt táo miếng nhỏ, bỏ lõi.",
                    "Đun táo cùng quế và 300ml nước, sôi nhỏ lửa 8–10 phút.",
                    "Tắt bếp, cho túi trà đen vào ủ 3 phút rồi vớt ra.",
                    "Để bớt nóng còn ấm rồi mới cho mật ong, khuấy tan.",
                    "Rót ra ly, ăn kèm miếng táo."
                ]
            },
            {
                "name": "Nước ép táo cam",
                "ingredients": [
                    "2 quả táo",
                    "1 quả cam",
                    "2 muỗng cà phê đường",
                    "Đá viên"
                ],
                "steps": [
                    "Rửa táo, bỏ lõi, cắt miếng. Gọt vỏ cam, bỏ hạt.",
                    "Xay hoặc ép cả hai (nếu xay thì thêm chút nước).",
                    "Lọc lấy nước, thêm đường và đá, khuấy đều."
                ]
            },
            {
                "name": "Nước ép táo gừng chanh",
                "ingredients": [
                    "1 quả táo",
                    "Nước cốt chanh từ 1/2 quả",
                    "1 nhánh gừng",
                    "Đường tùy khẩu vị",
                    "Khoảng 1/3 cốc nước lọc"
                ],
                "steps": [
                    "Cắt táo miếng, bỏ lõi. Cạo vỏ gừng, thái lát mỏng.",
                    "Cho táo, gừng, nước cốt chanh, đường và nước lọc vào máy, xay nhuyễn.",
                    "Lọc qua rây lấy nước.",
                    "Để ngăn mát khoảng 30 phút hoặc thêm đá."
                ]
            },
            {
                "name": "Sinh tố táo sữa chua",
                "ingredients": [
                    "1 quả táo",
                    "1 hộp sữa chua",
                    "Đá viên",
                    "Lá bạc hà"
                ],
                "steps": [
                    "Gọt vỏ táo, bỏ lõi, cắt miếng.",
                    "Cho táo, sữa chua và đá vào máy, xay khoảng 1 phút.",
                    "Rót ra ly, trang trí lá bạc hà."
                ]
            },
            {
                "name": "Sinh tố táo yến mạch",
                "ingredients": [
                    "1 quả táo",
                    "3 muỗng canh yến mạch",
                    "200ml sữa hạt",
                    "Quế (tùy chọn)"
                ],
                "steps": [
                    "Ngâm yến mạch trong sữa hạt 5–10 phút cho mềm.",
                    "Cho táo cắt miếng (đã bỏ lõi) cùng yến mạch và sữa vào máy.",
                    "Xay khoảng 1 phút đến khi mịn, rắc chút quế."
                ]
            }
        ]
    },
    "qua xoai": {
        "vi_name": "Xoài",
        "icon": "🥭",
        "origin": "Trồng rất nhiều ở Đồng Tháp (Xoài Cao Lãnh), Tiền Giang.",
        "nutrition": "Chứa hàm lượng cao Vitamin A, C, Folate và chất xơ.",
        "benefits": "Tuyệt vời cho thị lực (mắt), tăng cường hệ miễn dịch và tiêu hóa.",
        "price": "~25.000 - 60.000 VNĐ/kg",
        "drinks": [
            {
                "name": "Sinh tố xoài cốt dừa",
                "ingredients": [
                    "1 quả xoài chín",
                    "50ml nước cốt dừa",
                    "1–2 muỗng canh sữa đặc",
                    "Đá viên"
                ],
                "steps": [
                    "Gọt xoài, lấy phần thịt cắt miếng.",
                    "Cho xoài, nước cốt dừa, sữa đặc và đá vào máy.",
                    "Xay 1–2 phút đến khi mịn.",
                    "Rót ra ly, thêm vài miếng xoài lên trên."
                ]
            },
            {
                "name": "Sinh tố xoài sữa chua",
                "ingredients": [
                    "1 quả xoài chín",
                    "1 hộp sữa chua không đường",
                    "100ml sữa tươi không đường",
                    "2 muỗng canh sữa đặc",
                    "Đá viên"
                ],
                "steps": [
                    "Gọt xoài, cắt miếng. Để riêng vài miếng trang trí.",
                    "Cho xoài, sữa chua, sữa tươi, sữa đặc và đá vào máy.",
                    "Xay 1–2 phút (đừng xay quá lâu để đá không tan làm loãng).",
                    "Rót ra ly, đặt miếng xoài lên trên."
                ]
            },
            {
                "name": "Sinh tố xoài chuối",
                "ingredients": [
                    "1 quả xoài chín",
                    "2 quả chuối",
                    "150ml sữa tươi",
                    "Đá viên"
                ],
                "steps": [
                    "Gọt xoài, bóc chuối, cắt miếng vừa.",
                    "Cho xoài, chuối, sữa tươi và đá vào máy.",
                    "Xay 1–2 phút. Nếu dùng trái cây đông lạnh, mở nắp trộn đều giữa chừng."
                ]
            },
            {
                "name": "Sinh tố xoài dứa nước cốt dừa",
                "ingredients": [
                    "1 quả xoài chín",
                    "1/2 quả dứa",
                    "100ml nước cốt dừa",
                    "Đá viên"
                ],
                "steps": [
                    "Gọt xoài, gọt dứa bỏ mắt, cắt miếng.",
                    "Cho xoài, dứa, nước cốt dừa và đá vào máy.",
                    "Xay nhuyễn 1–2 phút. Nếu thấy chua, thêm chút sữa đặc."
                ]
            },
            {
                "name": "Lassi xoài",
                "ingredients": [
                    "1 quả xoài chín",
                    "200ml sữa chua không đường",
                    "1 thìa mật ong",
                    "Bột bạch đậu khấu (tùy chọn)",
                    "Đá viên"
                ],
                "steps": [
                    "Gọt xoài, cắt miếng.",
                    "Cho xoài, sữa chua, mật ong và đá vào máy, xay khoảng 1 phút.",
                    "Rót ra ly, rắc chút bạch đậu khấu và uống lạnh."
                ]
            },
            {
                "name": "Mojito xoài không cồn",
                "ingredients": [
                    "1 quả xoài chín",
                    "8 lá bạc hà",
                    "Nước cốt chanh từ 1/2 quả",
                    "Soda",
                    "1 muỗng canh đường",
                    "Đá viên"
                ],
                "steps": [
                    "Xay nhuyễn thịt xoài.",
                    "Cho bạc hà, đường và nước cốt chanh vào ly, dằm nhẹ tay.",
                    "Thêm đá và xoài xay, rót soda lên trên rồi khuấy nhẹ."
                ]
            }
        ]
    },
    "trai kiwi": {
        "vi_name": "Kiwi",
        "icon": "🥝",
        "origin": "Trái cây nhập khẩu (phổ biến từ New Zealand).",
        "nutrition": "Lượng Vitamin C khổng lồ, Vitamin K, Vitamin E và Kali.",
        "benefits": "Cực kỳ tốt cho da, hỗ trợ điều trị hen suyễn và giảm đông máu.",
        "price": "~100.000 - 200.000 VNĐ/kg",
        "drinks": [
            {
                "name": "Sinh tố kiwi sữa chua",
                "ingredients": [
                    "3 quả kiwi",
                    "1 hộp sữa chua",
                    "1 thìa mật ong",
                    "Đá viên"
                ],
                "steps": [
                    "Gọt vỏ kiwi, cắt miếng.",
                    "Cho kiwi, sữa chua, mật ong và đá vào máy.",
                    "Xay ngắn khoảng 30–40 giây cho hạt kiwi không bị nghiền nát.",
                    "Nếm, chỉnh mật ong rồi rót ra ly."
                ]
            },
            {
                "name": "Sinh tố cam kiwi",
                "ingredients": [
                    "1 quả kiwi",
                    "1 quả cam vàng",
                    "2 muỗng canh mật ong",
                    "Đá viên"
                ],
                "steps": [
                    "Gọt vỏ kiwi, cắt miếng. Vắt cam lấy nước.",
                    "Xay kiwi cùng nước cam, mật ong và đá khoảng 1 phút.",
                    "Uống ngay."
                ]
            },
            {
                "name": "Sinh tố dâu tây kiwi",
                "ingredients": [
                    "1 quả kiwi",
                    "2 chén dâu tây",
                    "1/2 chén nước lọc",
                    "2 muỗng canh đường",
                    "Nước cốt chanh 1 muỗng"
                ],
                "steps": [
                    "Rửa dâu, bỏ cuống. Gọt vỏ kiwi, cắt miếng.",
                    "Cho tất cả vào máy, xay khoảng 1 phút.",
                    "Nếm và chỉnh độ ngọt."
                ]
            },
            {
                "name": "Sinh tố xoài kiwi",
                "ingredients": [
                    "2 quả kiwi",
                    "1 quả xoài chín",
                    "Đá viên"
                ],
                "steps": [
                    "Gọt vỏ kiwi và xoài, cắt miếng.",
                    "Cho vào máy cùng đá, xay đến khi mịn."
                ]
            },
            {
                "name": "Sinh tố kiwi sữa tươi",
                "ingredients": [
                    "1 quả kiwi xanh",
                    "200ml sữa tươi",
                    "3 muỗng canh sữa đặc",
                    "Đá viên"
                ],
                "steps": [
                    "Gọt vỏ kiwi, thái hạt lựu cho dễ xay.",
                    "Cho kiwi, sữa tươi, sữa đặc và đá vào máy, xay ngắn 30–40 giây.",
                    "Rót ra ly và uống ngay."
                ]
            },
            {
                "name": "Mojito kiwi không cồn",
                "ingredients": [
                    "1 quả kiwi",
                    "4 lá bạc hà tươi",
                    "15g đường",
                    "5ml nước cốt chanh",
                    "330ml soda",
                    "Đá viên"
                ],
                "steps": [
                    "Gọt vỏ kiwi, cắt miếng.",
                    "Cho kiwi, bạc hà, đường và nước cốt chanh vào ly, dằm nhẹ.",
                    "Thêm đá, rót soda đầy ly rồi khuấy nhẹ."
                ]
            }
        ]
    },
    "trai thom": {
        "vi_name": "Dứa (Thơm)",
        "icon": "🍍",
        "origin": "Trồng nhiều ở Kiên Giang, Tiền Giang, Thanh Hóa.",
        "nutrition": "Nguồn cung cấp Vitamin C, Mangan và enzyme Bromelain.",
        "benefits": "Hỗ trợ tiêu hóa thức ăn, giảm viêm sưng và tăng đề kháng.",
        "price": "~10.000 - 20.000 VNĐ/quả",
        "drinks": [
            {
                "name": "Nước ép dứa mật ong",
                "ingredients": [
                    "300g dứa",
                    "1–2 thìa mật ong",
                    "50–100ml nước lọc",
                    "Đá viên"
                ],
                "steps": [
                    "Gọt vỏ dứa, bỏ mắt và lõi cứng, cắt miếng.",
                    "Xay với 50–100ml nước khoảng 1 phút, lọc lấy nước.",
                    "Thêm mật ong, khuấy tan.",
                    "Cho đá và uống ngay."
                ]
            },
            {
                "name": "Sinh tố dứa nước cốt dừa bạc hà",
                "ingredients": [
                    "1/2 quả dứa",
                    "100ml sữa dừa (hoặc nước cốt dừa)",
                    "2 muỗng canh sữa đặc",
                    "4 lá bạc hà",
                    "Nước cốt chanh từ 1/2 quả",
                    "Đá viên"
                ],
                "steps": [
                    "Gọt dứa, cắt miếng. Vắt nhẹ nửa quả chanh (đừng ép sát vỏ để khỏi đắng).",
                    "Cho dứa, sữa dừa, sữa đặc, bạc hà, nước chanh và đá vào máy.",
                    "Xay 1–2 phút đến khi mịn, nếm và chỉnh vị."
                ]
            },
            {
                "name": "Sinh tố dứa sữa chua",
                "ingredients": [
                    "1/2 quả dứa",
                    "1 hộp sữa chua",
                    "1 thìa cà phê mật ong",
                    "Đá viên"
                ],
                "steps": [
                    "Gọt dứa, cắt miếng nhỏ.",
                    "Cho dứa, sữa chua, mật ong và đá vào máy.",
                    "Xay khoảng 1 phút đến khi mịn."
                ]
            },
            {
                "name": "Sinh tố dứa chuối",
                "ingredients": [
                    "1/4 quả dứa",
                    "1 quả chuối",
                    "150ml sữa tươi",
                    "Đá viên"
                ],
                "steps": [
                    "Gọt dứa, bóc chuối, cắt miếng.",
                    "Cho dứa, chuối, sữa tươi và đá vào máy.",
                    "Xay khoảng 1 phút. Vị chua ngọt, béo nhẹ."
                ]
            },
            {
                "name": "Nước ép dứa ổi",
                "ingredients": [
                    "1/3 quả dứa",
                    "1 quả ổi"
                ],
                "steps": [
                    "Gọt dứa, cắt miếng. Rửa ổi, cắt miếng.",
                    "Ép cả hai (hoặc xay rồi lọc lấy nước).",
                    "Uống ngay để giữ vị tươi."
                ]
            }
        ]
    }
}

LABEL_MAPPING = {
    "chuoi": "chuoi",
    "dua hau": "dua hau",
    "qua cam": "qua cam",
    "qua le": "qua le",
    "qua luu": "qua luu",
    "qua nho": "qua nho",
    "qua tao": "qua tao",
    "qua xoai": "qua xoai",
    "trai kiwi": "trai kiwi",
    "trai thom": "trai thom"
}


# ============================================================
# 4. GIAO DIỆN (CSS)
# Giữ nguyên bảng màu gốc (cam - hồng, xanh lá); nền/chữ theo chế độ sáng - tối
# Phông chữ: Be Vietnam Pro (thiết kế riêng cho tiếng Việt)
# ============================================================
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700;800&display=swap');

    /* Màu giữ nguyên như bản gốc (cam - hồng, xanh lá). Nền và chữ lấy theo chế độ sáng/tối của Streamlit. */
    :root {
        --accent-a: #ff7a18;
        --accent-b: #ff2e63;
        --ok: #16a34a;
        --surface: rgba(128, 128, 128, 0.08);
        --line: rgba(128, 128, 128, 0.28);
        --muted: rgba(128, 128, 128, 0.95);
    }

    .stApp, .stApp p, .stApp label, .stApp li, .stApp input, .stApp textarea,
    .stApp button, .stApp h1, .stApp h2, .stApp h3, .stApp h4,
    .stApp [data-baseweb="tab"], .stApp [data-baseweb="select"] {
        font-family: 'Be Vietnam Pro', system-ui, -apple-system, 'Segoe UI', sans-serif;
    }
    #MainMenu, footer { visibility: hidden; }
    .block-container { padding-top: 2rem; padding-bottom: 3rem; max-width: 1200px; }

    /* ---------- Banner đầu trang ---------- */
    .hero {
        background: var(--surface);
        border: 1px solid var(--line);
        border-radius: 20px;
        padding: 1.8rem 2rem 1.6rem;
        margin-bottom: 1.4rem;
    }
    .hero-title {
        font-size: 2rem; font-weight: 800; line-height: 1.25;
        letter-spacing: -0.02em; margin-bottom: 0.5rem;
        background: linear-gradient(90deg, var(--accent-a), var(--accent-b));
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        display: inline-block;
    }
    .hero-sub { font-size: 1rem; line-height: 1.6; color: var(--muted); max-width: 60ch; margin-bottom: 1.1rem; }
    .chip-row { display: flex; flex-wrap: wrap; gap: 0.45rem; }
    .fruit-chip {
        border: 1px solid var(--line);
        border-radius: 999px;
        padding: 0.22rem 0.8rem;
        font-size: 0.88rem; font-weight: 500;
    }

    /* ---------- Nút bấm (giữ gradient gốc) ---------- */
    div.stButton > button, [data-testid="stFormSubmitButton"] > button {
        width: 100%;
        border-radius: 999px;
        padding: 0.7rem 1.2rem;
        font-size: 1.05rem;
        font-weight: 700;
        color: #ffffff;
        border: none;
        background: linear-gradient(90deg, var(--accent-a), var(--accent-b));
        box-shadow: 0 4px 14px rgba(255, 46, 99, 0.35);
        transition: all 0.25s ease;
    }
    div.stButton > button:hover, [data-testid="stFormSubmitButton"] > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 20px rgba(255, 46, 99, 0.5);
        color: #ffffff;
    }
    div.stButton > button:focus-visible, [data-testid="stFormSubmitButton"] > button:focus-visible {
        outline: 3px solid rgba(255, 122, 24, 0.5); outline-offset: 2px;
    }

    /* ---------- Tabs, ô tải ảnh, ô nhập ---------- */
    [data-baseweb="tab-list"] { gap: 0.4rem; }
    [data-baseweb="tab"] { font-weight: 600; padding: 0.6rem 1rem; }
    [data-baseweb="tab-highlight"] { background-color: var(--accent-b) !important; height: 3px; }
    [data-testid="stFileUploaderDropzone"] {
        border: 1.5px dashed var(--line);
        border-radius: 14px;
        padding: 1.4rem;
    }
    [data-testid="stForm"] { border: none; padding: 0; }
    [data-testid="stTextInput"] input { border-radius: 10px; }
    [data-testid="stImage"] img { border-radius: 14px; border: 1px solid var(--line); }
    [data-testid="stVerticalBlockBorderWrapper"] { border-radius: 18px; }

    /* ---------- Thanh bên ---------- */
    .profile { display: flex; align-items: center; gap: 0.8rem; margin-bottom: 0.9rem; }
    .avatar {
        width: 42px; height: 42px; border-radius: 50%;
        background: linear-gradient(135deg, var(--accent-a), var(--accent-b));
        color: #ffffff;
        display: flex; align-items: center; justify-content: center;
        font-weight: 700; font-size: 1.1rem; flex-shrink: 0;
    }
    .profile-name { font-weight: 700; line-height: 1.25; }
    .profile-user { font-size: 0.85rem; color: var(--muted); }
    .side-label { font-weight: 700; font-size: 0.95rem; margin: 0.3rem 0 0.4rem; }
    .side-note { font-size: 0.85rem; color: var(--muted); line-height: 1.5; }
    .model-ok, .model-bad {
        display: flex; align-items: center; gap: 0.5rem;
        border-radius: 10px; padding: 0.55rem 0.8rem;
        font-size: 0.9rem; font-weight: 600; margin-top: 0.5rem;
    }
    .model-ok { background: rgba(22, 163, 74, 0.15); color: var(--ok); }
    .model-bad { background: rgba(255, 46, 99, 0.15); color: var(--accent-b); }
    .dot { width: 9px; height: 9px; border-radius: 50%; background: currentColor; flex-shrink: 0; }

    /* ---------- Thẻ thống kê ---------- */
    .stat {
        background: var(--surface);
        border: 1px solid var(--line);
        border-radius: 14px;
        padding: 0.9rem 1.1rem;
        margin-bottom: 0.8rem;
        text-align: center;
    }
    .stat .label { color: var(--muted); font-size: 0.85rem; }
    .stat .value { font-size: 1.5rem; font-weight: 800; color: var(--accent-b); letter-spacing: -0.01em; }
    .stat.green .value { color: var(--ok); }

    /* ---------- Thẻ trái cây ---------- */
    .fruit-card {
        background: var(--surface);
        border: 1px solid var(--line);
        border-radius: 16px;
        padding: 1rem 1.2rem;
        margin: 1.2rem 0 0.4rem;
        display: flex; align-items: center; gap: 1rem;
    }
    .fruit-icon {
        width: 56px; height: 56px; border-radius: 14px;
        background: rgba(255, 122, 24, 0.15);
        display: flex; align-items: center; justify-content: center;
        font-size: 2rem; flex-shrink: 0;
    }
    .fruit-body { flex: 1; min-width: 0; }
    .fruit-name { font-size: 1.25rem; font-weight: 700; }
    .conf-row { display: flex; align-items: center; gap: 0.7rem; margin-top: 0.35rem; }
    .conf-bar { flex: 1; height: 8px; background: var(--line); border-radius: 999px; overflow: hidden; }
    .conf-bar span { display: block; height: 100%; background: linear-gradient(90deg, var(--ok), #4ade80); border-radius: 999px; }
    .conf-val { font-weight: 700; color: var(--ok); font-size: 0.95rem; min-width: 3.4rem; text-align: right; }
    .conf-cap { font-size: 0.8rem; color: var(--muted); }

    .fact-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 0.8rem; margin-top: 0.4rem; }
    .fact {
        background: var(--surface);
        border: 1px solid var(--line);
        border-left: 4px solid var(--accent-a);
        border-radius: 12px;
        padding: 0.8rem 1rem;
    }
    .fact.price { border-left-color: var(--accent-b); }
    .fact-label { font-size: 0.82rem; font-weight: 700; color: var(--muted); margin-bottom: 0.2rem; }
    .fact-text { line-height: 1.55; font-size: 0.95rem; }

    /* ---------- Thẻ công thức ---------- */
    .drink {
        background: var(--surface);
        border: 1px solid var(--line);
        border-radius: 14px;
        padding: 1rem 1.2rem;
        margin: 0.6rem 0;
    }
    .drink-name { font-weight: 700; font-size: 1.05rem; margin-bottom: 0.2rem; }
    .drink-from { font-size: 0.85rem; color: var(--muted); margin-bottom: 0.6rem; }
    .ing-row { display: flex; flex-wrap: wrap; gap: 0.4rem; margin-bottom: 0.7rem; }
    .ing {
        border: 1px solid var(--line);
        border-radius: 8px; padding: 0.2rem 0.65rem;
        font-size: 0.88rem; font-weight: 500;
    }
    .ing.hit {
        background: linear-gradient(90deg, var(--accent-a), var(--accent-b));
        border-color: transparent; color: #ffffff; font-weight: 600;
    }
    .steps-label { font-weight: 700; font-size: 0.9rem; margin-bottom: 0.3rem; }
    ol.steps { margin: 0; padding-left: 1.3rem; }
    ol.steps li { line-height: 1.55; font-size: 0.95rem; margin: 0.28rem 0; padding-left: 0.2rem; }
    ol.steps li::marker { color: var(--accent-b); font-weight: 700; }

    /* ---------- Trạng thái trống ---------- */
    .empty {
        border: 1.5px dashed var(--line);
        border-radius: 14px;
        padding: 2rem 1.2rem;
        text-align: center;
        color: var(--muted);
        line-height: 1.6;
    }
    .empty b { color: inherit; opacity: 1; }

    .auth-title { font-size: 1.35rem; font-weight: 800; letter-spacing: -0.01em; }
    .auth-sub { color: var(--muted); font-size: 0.92rem; margin: 0.2rem 0 0.6rem; }
    .foot { text-align: center; color: var(--muted); font-size: 0.85rem; margin-top: 2rem; }

    @media (max-width: 720px) {
        .fact-grid { grid-template-columns: 1fr; }
        .hero { padding: 1.4rem 1.3rem; }
        .hero-title { font-size: 1.55rem; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ============================================================
# 5. HÀM HIỂN THỊ (HTML)
# ============================================================
def fruit_chips() -> str:
    chips = "".join(
        f'<span class="fruit-chip">{r["icon"]} {esc(r["vi_name"])}</span>'
        for r in RECIPES.values()
    )
    return f'<div class="chip-row">{chips}</div>'

def hero(title: str, subtitle: str) -> str:
    return (
        '<div class="hero">'
        f'<div class="hero-title">{esc(title)}</div>'
        f'<div class="hero-sub">{esc(subtitle)}</div>'
        f'{fruit_chips()}'
        '</div>'
    )

def metric_card(label: str, value: str, css_class: str = "") -> str:
    return (
        f'<div class="stat {css_class}">'
        f'<div class="label">{esc(label)}</div>'
        f'<div class="value">{esc(value)}</div></div>'
    )

def fruit_card(recipe: dict, conf: float) -> str:
    width = max(0.0, min(conf, 100.0))
    return (
        '<div class="fruit-card">'
        f'<div class="fruit-icon">{recipe["icon"]}</div>'
        '<div class="fruit-body">'
        f'<div class="fruit-name">{esc(recipe["vi_name"])}</div>'
        '<div class="conf-row">'
        f'<div class="conf-bar"><span style="width:{width:.1f}%"></span></div>'
        f'<div class="conf-val">{conf:.1f}%</div>'
        '</div>'
        '<div class="conf-cap">Độ tin cậy của mô hình</div>'
        '</div></div>'
    )

def facts_html(recipe: dict) -> str:
    items = [
        ("Nguồn gốc / Vùng trồng", recipe["origin"], ""),
        ("Dưỡng chất", recipe["nutrition"], ""),
        ("Lợi ích sức khỏe", recipe["benefits"], ""),
        ("Giá tham khảo", recipe["price"], "price"),
    ]
    cells = "".join(
        f'<div class="fact {cls}"><div class="fact-label">{label}</div>'
        f'<div class="fact-text">{esc(text)}</div></div>'
        for label, text, cls in items
    )
    return f'<div class="fact-grid">{cells}</div>'

def steps_html(steps) -> str:
    """Hiển thị các bước làm dạng danh sách đánh số (nhận cả chuỗi lẫn danh sách)."""
    if isinstance(steps, str):
        steps = [steps]
    items = "".join(f"<li>{esc(s)}</li>" for s in steps)
    return f'<div class="steps-label">Cách làm</div><ol class="steps">{items}</ol>'

def drink_html(drink: dict, from_fruit: str = "", highlight=None) -> str:
    highlight = [h.lower() for h in (highlight or [])]
    chips = ""
    for ing in drink["ingredients"]:
        hit = any(h in ing.lower() for h in highlight)
        chips += f'<span class="ing{" hit" if hit else ""}">{esc(ing)}</span>'
    origin = f'<div class="drink-from">Làm từ {esc(from_fruit)}</div>' if from_fruit else ""
    return (
        '<div class="drink">'
        f'<div class="drink-name">{esc(drink["name"])}</div>'
        f'{origin}'
        f'<div class="ing-row">{chips}</div>'
        f'{steps_html(drink["steps"])}'
        '</div>'
    )

def empty_state(title: str, text: str) -> str:
    return f'<div class="empty"><b>{esc(title)}</b><br>{esc(text)}</div>'

# ============================================================
# 6. GIAO DIỆN ĐĂNG NHẬP / ĐĂNG KÝ (NẾU CHƯA ĐĂNG NHẬP)
# ============================================================
if not st.session_state.logged_in:
    st.markdown("<div style='height: 1.5rem'></div>", unsafe_allow_html=True)
    col_info, col_auth = st.columns([1.15, 1], gap="large")

    with col_info:
        st.markdown(
            hero(
                "Phân Loại & Nhận diện trái cây",
                "Chụp một bức ảnh, hệ thống khoanh vùng từng loại trái cây, "
                "cho biết dinh dưỡng và gợi ý món nước có thể pha.",
            ),
            unsafe_allow_html=True,
        )

    with col_auth:
        with st.container(border=True):
            st.markdown(
                '<div class="auth-title">Chào mừng bạn</div>'
                '<div class="auth-sub">Đăng nhập hoặc tạo tài khoản để bắt đầu.</div>',
                unsafe_allow_html=True,
            )
            auth_tab1, auth_tab2 = st.tabs(["Đăng nhập", "Đăng ký"])

            with auth_tab1:
                with st.form("login_form"):
                    login_user = st.text_input("Tên đăng nhập", placeholder="Nhập tên đăng nhập")
                    login_pass = st.text_input("Mật khẩu", type="password", placeholder="Nhập mật khẩu")
                    submit_login = st.form_submit_button("Đăng nhập")

                    if submit_login:
                        ok, fullname = verify_user(login_user, login_pass)
                        if ok:
                            st.session_state.logged_in = True
                            st.session_state.username = login_user.strip().lower()
                            st.session_state.fullname = fullname
                            st.rerun()
                        else:
                            st.error("Sai tên đăng nhập hoặc mật khẩu. Hãy kiểm tra lại và thử lần nữa.")

            with auth_tab2:
                with st.form("register_form"):
                    reg_fullname = st.text_input("Họ và tên", placeholder="Ví dụ: Nguyễn Văn A")
                    reg_user = st.text_input("Tên đăng nhập", placeholder="Viết liền, không dấu. Ví dụ: nguyenvana")
                    reg_pass = st.text_input("Mật khẩu", type="password", placeholder="Tối thiểu 6 ký tự")
                    reg_pass_confirm = st.text_input("Xác nhận mật khẩu", type="password", placeholder="Nhập lại mật khẩu")
                    submit_reg = st.form_submit_button("Tạo tài khoản")

                    if submit_reg:
                        if reg_pass != reg_pass_confirm:
                            st.error("Mật khẩu xác nhận chưa khớp. Hãy nhập lại.")
                        else:
                            ok, msg = register_user(reg_user, reg_fullname, reg_pass)
                            if ok:
                                st.success(msg)
                            else:
                                st.error(msg)

    st.stop()  # Dừng render phần bên dưới nếu chưa đăng nhập

# ============================================================
# 7. HÀM HỖ TRỢ (OBJECT DETECTION) - giữ nguyên logic
# ============================================================
@st.cache_resource(show_spinner="Đang tải mô hình AI...")
def load_model(path: str):
    return YOLO(path)

def normalize_label(label: str) -> str:
    clean_lbl = label.strip().lower().replace("_", " ").replace("-", " ")
    return LABEL_MAPPING.get(clean_lbl, clean_lbl)

def predict_detection(model, image: Image.Image, conf_threshold: float, iou_threshold: float):
    results = model.predict(image, conf=conf_threshold, iou=iou_threshold, verbose=False)
    res = results[0]
    img_plotted = res.plot()[..., ::-1]

    detected_items = []
    for box in res.boxes:
        cls_id = int(box.cls[0])
        conf = float(box.conf[0]) * 100
        cls_name = model.names[cls_id]

        box_coords = box.xyxy[0].tolist()
        if box_coords[1] < 10 and (cls_name == "trai thom" or cls_name == "dua hau"):
            continue

        detected_items.append((cls_name, conf))

    return img_plotted, detected_items

# ============================================================
# 8. SIDEBAR - TÀI KHOẢN, CHỌN MÔ HÌNH & TINH CHỈNH
# ============================================================
with st.sidebar:
    initial = esc((st.session_state.fullname.strip() or "?")[0].upper())
    st.markdown(
        '<div class="profile">'
        f'<div class="avatar">{initial}</div>'
        '<div>'
        f'<div class="profile-name">{esc(st.session_state.fullname)}</div>'
        f'<div class="profile-user">@{esc(st.session_state.username)}</div>'
        '</div></div>',
        unsafe_allow_html=True,
    )
    if st.button("Đăng xuất"):
        st.session_state.logged_in = False
        st.session_state.username = ""
        st.session_state.fullname = ""
        st.rerun()
    st.divider()

    st.markdown('<div class="side-label">Mô hình AI</div>', unsafe_allow_html=True)
    selected_model_name = st.selectbox(
        "Chọn phiên bản YOLO",
        options=list(MODEL_DIRS.keys()),
        index=0,
    )

    selected_dir = MODEL_DIRS[selected_model_name]
    MODEL_PATH = Path(__file__).parent / selected_dir / "best.pt"

    if MODEL_PATH.exists():
        st.markdown(
            f'<div class="model-ok"><span class="dot"></span>Đang dùng {esc(selected_model_name)}</div>',
            unsafe_allow_html=True,
        )
        st.caption(f"Tệp mô hình: {selected_dir}/best.pt")
    else:
        st.markdown(
            f'<div class="model-bad"><span class="dot"></span>Không tìm thấy best.pt trong {esc(selected_dir)}/</div>',
            unsafe_allow_html=True,
        )

    st.divider()

    st.markdown('<div class="side-label">Tinh chỉnh thông số</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="side-note">Giảm Confidence nếu mô hình bị sót quả. '
        'Tăng IOU nếu mô hình xóa nhầm các quả đứng sát nhau.</div>',
        unsafe_allow_html=True,
    )
    conf_threshold = st.slider("Ngưỡng tự tin (Confidence)", min_value=0.0, max_value=1.0, value=0.15, step=0.05)
    iou_threshold = st.slider("Độ chồng lấp (IOU)", min_value=0.0, max_value=1.0, value=0.60, step=0.05)

    st.divider()
    st.markdown('<div class="side-label">Thông tin đồ án</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="side-note"><b>Đề tài:</b> Nhận diện đa đối tượng (trái cây) và gợi ý món nước<br>'
        '<b>Sinh viên:</b> Huỳnh Lý Vĩnh Nghi</div>',
        unsafe_allow_html=True,
    )

model = None
if MODEL_PATH.exists():
    try:
        model = load_model(str(MODEL_PATH))
    except Exception as e:
        st.sidebar.error(f"Lỗi tải mô hình: {e}")

# ============================================================
# 9. HEADER WEB
# ============================================================
st.markdown(
    hero(
        "Nhận diện trái cây và gợi ý món nước",
        "Tải ảnh lên để AI khoanh vùng từng loại trái cây, tra cứu dinh dưỡng và xem công thức pha chế.",
    ),
    unsafe_allow_html=True,
)

# ============================================================
# 10. GIAO DIỆN TABS (Nhận diện & Lọc)
# ============================================================
tab1, tab2 = st.tabs(["Phân tích hình ảnh", "Bộ lọc nguyên liệu"])

with tab1:
    col_left, col_right = st.columns(2, gap="large")

    with col_left:
        st.subheader("Ảnh đầu vào")
        uploaded_files = st.file_uploader(
            "Chọn một hoặc nhiều ảnh trái cây",
            type=["jpg", "jpeg", "png", "webp"],
            accept_multiple_files=True,
        )

        if uploaded_files:
            st.caption(f"Đã tải lên {len(uploaded_files)} ảnh.")
            for file in uploaded_files:
                try:
                    img_prev = Image.open(file).convert("RGB")
                    st.image(img_prev, caption=file.name, use_container_width=True)
                except Exception as e:
                    st.error(f"Không đọc được ảnh {file.name}: {e}")
        else:
            st.markdown(
                empty_state("Chưa có ảnh nào", "Kéo thả hoặc chọn ảnh ở khung phía trên để bắt đầu."),
                unsafe_allow_html=True,
            )

    with col_right:
        st.subheader(f"Kết quả từ {selected_model_name}")

        run_clicked = bool(uploaded_files) and st.button("Nhận diện và phân tích")

        if not uploaded_files:
            st.markdown(
                empty_state("Kết quả sẽ hiện ở đây", "Tải ảnh lên rồi bấm Nhận diện và phân tích."),
                unsafe_allow_html=True,
            )

        if run_clicked:
            if model is None:
                st.error("Chưa tải được mô hình. Hãy kiểm tra tệp best.pt ở thanh bên trái.")
            else:
                with st.spinner(f"{selected_model_name} đang quét và khoanh vùng..."):

                    if len(uploaded_files) == 1:
                        try:
                            image = Image.open(uploaded_files[0]).convert("RGB")

                            img_plotted, detected_items = predict_detection(model, image, conf_threshold, iou_threshold)

                            st.image(img_plotted, caption=f"{selected_model_name} đã khoanh vùng", use_container_width=True)

                            valid_fruits = {}
                            for cls_name, conf in detected_items:
                                k = normalize_label(cls_name)
                                if k in RECIPES:
                                    if k not in valid_fruits or conf > valid_fruits[k]:
                                        valid_fruits[k] = conf

                            if not valid_fruits:
                                st.warning("Không có loại trái cây nào trong ảnh khớp với danh sách hỗ trợ. Thử giảm ngưỡng Confidence hoặc dùng ảnh rõ hơn.")
                            else:
                                best_conf = max(valid_fruits.values())
                                s1, s2 = st.columns(2)
                                with s1:
                                    st.markdown(metric_card("Số loại trái cây", str(len(valid_fruits))), unsafe_allow_html=True)
                                with s2:
                                    st.markdown(metric_card("Độ tin cậy cao nhất", f"{best_conf:.1f}%"), unsafe_allow_html=True)

                                for f_key, conf in valid_fruits.items():
                                    recipe = RECIPES.get(f_key)
                                    st.markdown(fruit_card(recipe, conf), unsafe_allow_html=True)

                                    info_tab, drink_tab = st.tabs(["Thông tin dinh dưỡng", "Công thức pha chế"])

                                    with info_tab:
                                        st.markdown(facts_html(recipe), unsafe_allow_html=True)

                                    with drink_tab:
                                        drinks = recipe["drinks"]
                                        for drink in drinks[:2]:
                                            st.markdown(drink_html(drink), unsafe_allow_html=True)
                                        if len(drinks) > 2:
                                            with st.expander(f"Xem thêm {len(drinks) - 2} công thức"):
                                                for drink in drinks[2:]:
                                                    st.markdown(drink_html(drink), unsafe_allow_html=True)
                                        st.caption("Công thức mang tính gợi ý, có thể chỉnh lượng đường và đá theo khẩu vị.")
                        except Exception as e:
                            st.error(f"Lỗi khi xử lý ảnh: {e}")

                    else:
                        results_data = []
                        annotated_results = []

                        for file in uploaded_files:
                            try:
                                img = Image.open(file).convert("RGB")
                                img_plotted, detected_items = predict_detection(model, img, conf_threshold, iou_threshold)

                                valid_keys = sorted({
                                    normalize_label(cls_name)
                                    for cls_name, _ in detected_items
                                    if normalize_label(cls_name) in RECIPES
                                })

                                vi_names_str = ", ".join([RECIPES[k]["vi_name"] for k in valid_keys]) if valid_keys else "Trống"
                                short_name = file.name if len(file.name) <= 22 else f"{file.name[:12]}...{file.name[-7:]}"

                                results_data.append({
                                    "Tên file": short_name,
                                    "Số đối tượng": len(valid_keys),
                                    "Trái cây phát hiện": vi_names_str
                                })
                                annotated_results.append((short_name, img_plotted, vi_names_str))
                            except Exception as e:
                                st.error(f"Lỗi khi xử lý {file.name}: {e}")

                        st.markdown("#### Thống kê nhận diện hàng loạt")
                        st.dataframe(
                            results_data,
                            use_container_width=True,
                            hide_index=True,
                            column_config={
                                "Tên file": st.column_config.TextColumn("Tên file", width="small"),
                                "Số đối tượng": st.column_config.NumberColumn("Số đối tượng", width="small"),
                                "Trái cây phát hiện": st.column_config.TextColumn("Trái cây phát hiện", width="medium"),
                            },
                        )

                        st.markdown("#### Ảnh đã khoanh vùng")
                        for fname, img_plotted, vi_names_str in annotated_results:
                            st.image(
                                img_plotted,
                                caption=f"{fname} — Phát hiện: {vi_names_str}",
                                use_container_width=True,
                            )

# ================= TAB 2: BỘ LỌC NGUYÊN LIỆU =================
with tab2:
    st.subheader("Tìm món nước theo nguyên liệu có sẵn")
    all_ingredients = ["sữa tươi", "sữa đặc", "mật ong", "đá viên", "nước cốt chanh", "đường", "sữa chua", "sữa hạt", "yến mạch", "lá bạc hà", "quế", "muối", "soda", "nước cốt dừa", "bơ đậu phộng", "sả", "trà đen", "hạt chia", "gừng", "xí muội", "sữa hạnh nhân", "trà xanh"]

    selected_ingredients = st.multiselect("Chọn các nguyên liệu bạn có trong nhà", options=all_ingredients, default=["mật ong", "đá viên"])

    if st.button("Lọc công thức phù hợp"):
        matched = []
        for fruit_key, data in RECIPES.items():
            for drink in data["drinks"]:
                drink_ings_str = " ".join(drink["ingredients"]).lower()
                if any(ing in drink_ings_str for ing in selected_ingredients):
                    matched.append((data, drink))

        if not matched:
            st.warning("Không có món nước nào khớp với nguyên liệu đã chọn. Hãy thử chọn thêm nguyên liệu.")
        else:
            st.success(f"Tìm thấy {len(matched)} món nước phù hợp. Nguyên liệu bạn đã chọn được tô đậm.")
            cols = st.columns(2, gap="medium")
            for i, (data, drink) in enumerate(matched):
                with cols[i % 2]:
                    st.markdown(
                        drink_html(drink, from_fruit=f"{data['icon']} {data['vi_name']}", highlight=selected_ingredients),
                        unsafe_allow_html=True,
                    )

st.markdown(
    f'<div class="foot">Khóa luận tốt nghiệp - Huỳnh Lý Vĩnh Nghi | Đang chạy mô hình: {esc(selected_model_name)}</div>',
    unsafe_allow_html=True,
)