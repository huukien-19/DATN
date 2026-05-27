from PyQt6 import QtCore, QtGui, QtWidgets, uic
from PyQt6.QtWidgets import *
from PyQt6.QtCore import QTimer
from PyQt6.uic import loadUi
import sys
import random
import secrets
import smtplib
import os
import sqlite3
from datetime import datetime
from PyQt6.QtCore import QEvent
from PyQt6.QtWidgets import QSizePolicy
from PyQt6.QtCore import Qt
from delete import cleanup_users,init_db
import os
import serial
# tạo đường dẫn tương đối
# Lấy đường dẫn của thư mục chứa file script hiện tại
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# Tạo đường dẫn đến file database (nằm trong thư mục con SQLITE)
DB_PATH = os.path.join(BASE_DIR, "GUI.db")

try:
    esp32 = serial.Serial('COM8', 115200, timeout=20)
    print("-> Đã kết nối thành công với ESP32 trên COM7")
except Exception as e:
    print("-> Không thể kết nối với ESP32. Vui lòng kiểm tra cáp hoặc tắt Serial Monitor của VSCode:", e)
    esp32 = None # Nếu lỗi thì gán bằng None để phần mềm không bị crash


#############################################################
################        START_W     #########################
#############################################################
class StartWindow(QMainWindow):
    def __init__(self):
        super(StartWindow, self).__init__()
        uic.loadUi('start.ui', self) # Nạp giao diện start.ui

        # Giả định tên nút trong file .ui của bạn lần lượt là login_btn và signin_btn
        # Nếu chạy bị lỗi lỗi NameError, hãy kiểm tra lại objectName của 2 nút này trong Qt Designer
        self.Login.clicked.connect(self.go_to_login)
        self.Signin.clicked.connect(self.go_to_register)

    def go_to_login(self):
        # Chuyển sang trang Login (Index 1 sau khi xếp lại)
        widget.setCurrentIndex(1)
        if hasattr(widget, 'timer_logout'):
            widget.timer_logout.start()

    def go_to_register(self):
        # Chuyển sang trang Register (Index 4 sau khi xếp lại)
        widget.setCurrentIndex(4)
        if hasattr(widget, 'timer_logout'):
            widget.timer_logout.start()
#############################################################
################        BEGIN_W     #########################
#############################################################
class begin_w(QMainWindow):
    def __init__(self):
        super(begin_w,self).__init__()
        uic.loadUi('begin_1.ui',self)

        self.gui_do.clicked.connect(self.GUI_DO)
        self.lay_do.clicked.connect(self.MO_TU)
        self.tra_tu.clicked.connect(self.TRA_TU)
    
    def GUI_DO(self):
        user_hien_tai = widget.current_user # MSSV người vừa đăng nhập
        
        db = sqlite3.connect(DB_PATH)
        cursor = db.cursor()
        # Tìm xem có dòng nào mà CURRENT_USER_ID là MSSV này không
        cursor.execute("SELECT LOCKER_ID FROM SMART_LOCKER WHERE CURRENT_USER_ID = ?", (user_hien_tai,))
        already_has = cursor.fetchone()
        db.close()
        if already_has:
            tu_dang_giu = already_has[0]
            self.thong_bao_tu.setText(f"* Bạn đang sử dụng tủ {tu_dang_giu}. Vui lòng trả tủ trước khi mượn mới!")
            self.thong_bao_tu.setStyleSheet("color: red;")
            return # Chặn không cho chọn tiếp
        else:
            widget.current_mode = "GUI"
            #self.confirm_action_MOTU()
            QTimer.singleShot(1000, self.go_to_select_tu)
        
    
    def MO_TU(self):
        user_hien_tai = widget.current_user # MSSV người vừa đăng nhập
        
        db = sqlite3.connect(DB_PATH)
        cursor = db.cursor()
        # Tìm xem có dòng nào mà CURRENT_USER_ID là MSSV này không
        cursor.execute("SELECT LOCKER_ID FROM SMART_LOCKER WHERE CURRENT_USER_ID = ?", (user_hien_tai,))
        already_has = cursor.fetchone()
        db.close()
        if already_has:
            tu_dang_giu = already_has[0]
            self.thong_bao_tu.setText(f"* Bạn đang sử dụng tủ {tu_dang_giu}. Đang tiến hành mở tủ {tu_dang_giu}!")
            self.thong_bao_tu.setStyleSheet("color: green;")
            self.confirm_action_MOTU()


            # widget.current_mode = "LAY"
            # widget.setCurrentIndex(2)

    def confirm_action_MOTU(self):
        #locker_id = int(widget.selected_locker)
        user = widget.current_user

        
        with sqlite3.connect(DB_PATH) as db:
            cursor = db.cursor()
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            cursor.execute("SELECT LOCKER_ID FROM SMART_LOCKER WHERE CURRENT_USER_ID = ?", (user,))
            result = cursor.fetchone()

            ## không cho resulf = null (user chưa mượn tủ)
            if not result:
                QMessageBox.warning(self, "Lỗi", "Không tìm thấy tủ!")
                return
            locker_id = result[0]

            # Chế độ lấy đồ: Trả tủ về trống (Available)
            # cursor.execute("UPDATE SMART_LOCKER SET STATUS='Available', CURRENT_USER_ID=NULL, LAST_USED_TIME=? WHERE LOCKER_ID=?", (now,locker_id,))
            # cursor.execute("UPDATE LOCKER_USAGE SET END_TIME=?, STATUS='Completed' WHERE LOCKER_ID=? AND MSSV=? AND END_TIME IS NULL", 
            #             (now, locker_id, user))
            # cursor.execute("UPDATE USER SET LAST_ACTIVE_TIME = ? WHERE MSSV =? ",(now, user,))
            ######################################## DỰA TRÊN TÍN HIỆU TRẢ VỀ CỦA KHÓA ĐIỆN TỬ ĐỂ CẬP NHẬT TRẠNG THÁI ##########################
            cursor.execute("""
                INSERT INTO LOCKER_ACCESS_LOG (LOCKER_ID, MSSV, ACCESS_TIME, ACTION_TYPE)
                VALUES (?, ?, ?, ?)
            """, (locker_id, user, now, 'OPEN'))


            db.commit()
        db.close()
        if esp32 is not None:
        # THAY ĐỔI TẠI ĐÂY: Thêm \n vào cuối chuỗi trước khi encode
            command = f"{locker_id}\n" 
            esp32.write(command.encode()) 
            print(f"Ra lệnh mở khóa vật lý tủ số {locker_id} (Gửi: {command.strip()})...")
        else:
            print(f"CẢNH BÁO: Tủ {locker_id} trên giao diện đã mở, nhưng không kết nối được ESP32!")
        # Hiện thông báo thành công
        QMessageBox.information(self, "Thông báo", f"Mở tủ {locker_id} thành công!")
        QTimer.singleShot(1000, self.go_to_select_tu_MO_TRA_TU)
        # Reset biến và về trang chủ


    def TRA_TU(self):

        user = widget.current_user

        
        with sqlite3.connect(DB_PATH) as db:
            cursor = db.cursor()
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            cursor.execute("SELECT LOCKER_ID FROM SMART_LOCKER WHERE CURRENT_USER_ID = ?", (user,))
            result = cursor.fetchone()
            if not result:
                QMessageBox.warning(self, "Lỗi", "Không tìm thấy tủ!")
                return
            locker_id = result[0]


###############################################################################
            # B1 đọc trạng thái tủ ( ĐANG ĐÓNG -> MỞ )
            # ghi log vào table ACCESS_LOG => OPEN


################################################################################
            # B2 đọc trạng thái tủ ( ĐANG MỞ -> ĐÓNG )
            # ghi log vào table ACCESS_LOG => CLOSE
            # đồng thời cập nhật Trả tủ về trống (Available)
            cursor.execute("UPDATE SMART_LOCKER SET STATUS='Available', CURRENT_USER_ID=NULL, LAST_USED_TIME=? WHERE LOCKER_ID=?", (now,locker_id,))
            cursor.execute("UPDATE LOCKER_USAGE SET END_TIME=?, STATUS='Completed' WHERE LOCKER_ID=? AND MSSV=? AND END_TIME IS NULL", 
                        (now, locker_id, user))
            cursor.execute("UPDATE USER SET LAST_ACTIVE_TIME = ? WHERE MSSV =? ",(now, user,))
            cursor.execute("""
                INSERT INTO LOCKER_ACCESS_LOG (LOCKER_ID, MSSV, ACCESS_TIME, ACTION_TYPE)
                VALUES (?, ?, ?, ?)
            """, (locker_id, user, now, 'OPEN'))



            db.commit()
        db.close()
        # Bổ sung vào cuối hàm TRA_TU trong file Python
        if esp32 is not None:
            command = f"{locker_id}\n" 
            esp32.write(command.encode()) 
            print(f"Ra lệnh mở khóa vật lý tủ số {locker_id} để trả tủ...")
        # Hiện thông báo thành công
        QMessageBox.information(self, "Thông báo", f"Trả tủ {locker_id} thành công!")
        QTimer.singleShot(1000, self.go_to_select_tu_MO_TRA_TU)
        # Reset biến và về trang chủ
        

        



    def go_to_select_tu_MO_TRA_TU(self):
        global login_f
        login_f.reset_form()
        self.reset_form()
        widget.setCurrentIndex(0)
    def go_to_select_tu(self):
        global login_f
        login_f.reset_form()
        self.reset_form()
        widget.setCurrentIndex(3)
    def reset_form(self):
        self.thong_bao_tu.setText("") # Xóa thông báo mượn/trả tủ


#############################################################
################        REGISTER_W     ######################
#############################################################
class register_w(QMainWindow):
    def __init__(self):
        super(register_w,self).__init__()
        uic.loadUi('reg_locker.ui',self)

        self.register_b.clicked.connect(self.reg_form)
        self.back_2.clicked.connect(self.back_form)
        

    def back_form(self):
        widget.setCurrentIndex(0)
        if hasattr(widget, 'timer_logout'):
            widget.timer_logout.stop()


    def reg_form(self):
        nm = self.fullname.text()
        sv = self.mssv_reg.text()
        ml = self.email_reg.text()
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # tránh sinh viên không nhập đầy đủ
        if not nm or not sv or not ml:
            self.thong_bao_reg.setStyleSheet("color: red;")
            self.thong_bao_reg.setText('* Vui lòng nhập đầy đủ thông tin')
            return


        
        db = sqlite3.connect(DB_PATH)
        connection = db.cursor()

        query = "SELECT 1 FROM USER WHERE MSSV=? OR FULLNAME=? OR EMAIL=?"
        connection.execute(query, (sv, nm, ml))
        result = connection.fetchone()

        if result:
            self.thong_bao_reg.setStyleSheet("color: red;")
            self.thong_bao_reg.setText('* Đã tồn tại thông tin')
        else:
            connection.execute(
                "INSERT INTO USER (MSSV, FULLNAME, EMAIL, STATUS, REGISTER_TIME) VALUES (?,?,?,?,?)",
                (sv, nm, ml, 'ACTIVE', now)
            )
            db.commit()

            self.thong_bao_reg.setStyleSheet("color: green;")
            self.thong_bao_reg.setText('* Đăng kí thành công')

            QTimer.singleShot(1000, self.go_to_login)

        db.close()

    def go_to_login(self):
        global login_f
        login_f.reset_form()
        self.reset_form()
        widget.setCurrentIndex(0)


    def reset_form(self):
        self.fullname.clear()
        self.mssv_reg.clear()
        self.email_reg.clear()
        self.thong_bao_reg.setText("")



#############################################################
################        LOGIN_W     #########################
#############################################################
class login_w(QMainWindow):
    def __init__(self):
        super(login_w,self).__init__()
        uic.loadUi('login_2.ui',self)

        # ====== KEYBOARD SETUP ======
        self.keyboard = VirtualKeyboard()
        self.keyboard_container.layout().addWidget(self.keyboard,alignment=Qt.AlignmentFlag.AlignCenter)
        self.keyboard.hide()

        # ====== EVENTS ======
        self.mssv.installEventFilter(self)
        self.back.clicked.connect(self.back_form)
        self.next_1.clicked.connect(self.next_form)
        


    def back_form(self):
        widget.setCurrentIndex(0)
        if hasattr(widget, 'timer_logout'):
            widget.timer_logout.stop()
    

    def next_form(self):
        sv = self.mssv.text()
        
        db = sqlite3.connect(DB_PATH)
        connection = db.cursor()
        
        # MẸO: Chỉnh câu lệnh SQL lấy đầy đủ các cột để kiểm tra trạng thái
        query = "SELECT * from USER where MSSV = ? "
        connection.execute(query,(sv,))
        result = connection.fetchone() # Dùng fetchone lấy 1 dòng cho dễ xử lý dữ liệu

        if result:
            # Giả định cột STATUS nằm ở vị trí cuối hoặc kế cuối trong bảng USER của bạn.
            # Để chắc chắn nhất, ta lấy trạng thái dựa trên tên cột hoặc cấu trúc bảng của bạn.
            # Thông thường nếu bảng có cấu trúc (MSSV, PASSWORD, STATUS, LAST_ACTIVE_TIME...) 
            # Bạn có thể kiểm tra xem giá trị 'INACTIVE' có xuất hiện trong dòng dữ liệu đó không:
            
            # --- THÊM VÀO: Bắt đầu kiểm tra trạng thái INACTIVE ---
            if 'INACTIVE' in result:
                self.thong_bao.setStyleSheet("color: red;")
                self.thong_bao.setText("* Tài khoản bị khóa do lâu ngày không dùng. Vui lòng liên hệ Giảng viên!")
                db.close()
                return # Dừng lại tại đây, không cho chạy code đăng nhập bên dưới
            # -----------------------------------------------------

            # Hiện màu xanh trên thông báo nếu login đúng và ACTIVE
            self.thong_bao.setStyleSheet("color: green;")
            self.thong_bao.setText("* đăng nhập thành công")
            
            # Lưu trạng thái hoạt động của user ( LAST_ACTIVE_TIME)
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            connection.execute(
                "UPDATE USER SET LAST_ACTIVE_TIME=?, STATUS='ACTIVE' WHERE MSSV=?",
                (now, sv)
            )
            db.commit()
            
            # Gán mã số sinh viên của người dùng đang thao tác trên tủ
            widget.current_user = sv
            
            # --- THÊM VÀO: Kích hoạt bộ đếm thời gian tự động logout sau 1 phút ---
            if hasattr(widget, 'timer_logout'):
                widget.timer_logout.start()
            # ---------------------------------------------------------------------
            
            QTimer.singleShot(1000, self.go_to_begin)

        else:
            self.thong_bao.setStyleSheet("color: red;")
            self.thong_bao.setText("* Chưa đăng kí tài khoảng LOCKER")   

        db.close()     


############################## xóa thông báo cho màn hình ##################################
    def go_to_begin(self):
        global select_tu_f
        select_tu_f.reset_form()
        self.reset_form()
        widget.setCurrentIndex(2)

    def reset_form(self):
            self.mssv.clear()        # Xóa nội dung ô nhập MSSV
            self.thong_bao.setText("") # Xóa dòng thông báo



############################# hàm cho bàn phím ######################
    def eventFilter(self, obj, event):
        if obj == self.mssv and event.type() == QEvent.Type.MouseButtonPress:
            print("CLICK MSSV")  # debug
            self.keyboard.show()
            self.keyboard.set_target(self.mssv)
            # nhập cho mssv chỉ là số (number)
            self.keyboard.mode = "NUM"
            self.keyboard.build_keyboard()
        return super().eventFilter(obj, event)

    def mousePressEvent(self, event):
        if self.keyboard.isVisible():
            pos = event.globalPosition().toPoint()

            in_keyboard = self.keyboard.geometry().contains(
                self.keyboard.mapFromGlobal(pos)
            )

            in_input = self.mssv.geometry().contains(
                self.mssv.mapFromGlobal(pos)
            )

            if not in_keyboard and not in_input:
                self.keyboard.hide()

        super().mousePressEvent(event)


        
##################################################################################################
############################################ bàn phím cho giao diện ##############################
##################################################################################################
class VirtualKeyboard(QWidget):
    def __init__(self):
        super().__init__()
        self.target = None

        # ===== MAIN LAYOUT =====
        self.main_layout = QVBoxLayout()
        self.setLayout(self.main_layout)

        self.mode = "ABC"
        self.is_upper = False
        self.main_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setFixedWidth(900)

        # ===== STYLE nền =====
        self.setStyleSheet("""
            QWidget {
                background-color: #dcdcdc;
                border-radius: 20px;
            }
        """)

        self.build_keyboard()

    # ================= BUILD KEYBOARD =================
    def build_keyboard(self):
        # Xóa layout cũ
        while self.main_layout.count():
            item = self.main_layout.takeAt(0)
            if item.layout():
                while item.layout().count():
                    w = item.layout().takeAt(0).widget()
                    if w:
                        w.deleteLater()

        # ===== LAYOUT CHUẨN GIỐNG HÌNH =====
        if self.mode == "ABC":
            rows = [
                ['q','w','e','r','t','y','u','i','o','p','←'],
                ['a','s','d','f','g','h','j','k','l','ENTER'],
                ['SHIFT','z','x','c','v','b','n','m','?'],
                ['123','/','SPACE','.com','OK']
            ]
        else:
            rows = [
                ['1','2','3','4','5','6','7','8','9','0','←'],
                ['-','/',';',':','(',')','$','&','@','ENTER'],
                ['ABC','.','?','!'],
                ['SPACE','OK']
            ]

        for row_index, row_keys in enumerate(rows):
            row_layout = QHBoxLayout()
            row_layout.setSpacing(8)
            row_layout.setContentsMargins(0, 0, 0, 0)

            row_layout.addStretch()

            for key in row_keys:
                btn = QPushButton()
                btn.setText(self.get_display_text(key))

                # ===== SIZE =====
                btn.setFixedHeight(55)

                if key == "SPACE":
                    btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

                elif key == "SHIFT":
                    btn.setFixedWidth(120)

                elif key == "ENTER":
                    btn.setFixedWidth(120)

                elif key == "←":
                    btn.setFixedWidth(100)

                elif key in ["123", ".com", "OK"]:
                    btn.setFixedWidth(90)

                else:
                    btn.setFixedWidth(50)

                # ===== STYLE =====
                if key in ["SHIFT", "←", "OK", "123", "ENTER"]:
                    btn.setStyleSheet(self.special_style())
                else:
                    btn.setStyleSheet(self.normal_style())

                # ===== EVENT =====
                btn.clicked.connect(lambda _, k=key: self.key_pressed(k))

                row_layout.addWidget(btn)

            # 👉 CĂN GIỮA HÀNG (đặt ở đây mới đúng)
            row_layout.addStretch()

            self.main_layout.addLayout(row_layout)

    # ================= STYLE =================
    def normal_style(self):
        return """
            QPushButton {
                background-color: white;
                border-radius: 12px;
                font-size: 16px;
                border: 1px solid #ccc;
            }
            QPushButton:pressed {
                background-color: #bdc3c7;
            }
        """

    def special_style(self):
        return """
            QPushButton {
                background-color: #95a5a6;
                color: white;
                border-radius: 12px;
                font-size: 14px;
            }
            QPushButton:pressed {
                background-color: #7f8c8d;
            }
        """

    # ================= HIỂN THỊ CHỮ HOA =================
    def get_display_text(self, key):
        if len(key) == 1 and self.is_upper:
            return key.upper()
        return key

    # ================= SET TARGET =================
    def set_target(self, widget):
        self.target = widget

    # ================= XỬ LÝ PHÍM =================
    def key_pressed(self, key):
        if not self.target:
            return

        if key == '←':
            self.target.setText(self.target.text()[:-1])

        elif key == 'SPACE':
            self.target.setText(self.target.text() + ' ')

        elif key == 'OK':
            self.hide()

        elif key == 'ENTER':
            self.hide()

        elif key == 'SHIFT':
            self.is_upper = not self.is_upper
            self.build_keyboard()

        elif key == '123':
            self.mode = "NUM"
            self.build_keyboard()

        elif key == 'ABC':
            self.mode = "ABC"
            self.build_keyboard()

        else:
            if self.is_upper:
                key = key.upper()
            self.target.setText(self.target.text() + key)

        if self.mode == "NUM" and key not in ['←','OK','SPACE','ABC','ENTER'] and not key.isdigit():
            return
    


#############################################################
################        SELECT_TU_W     #####################
#############################################################

class select_tu_w(QMainWindow):
    def __init__(self):
        super(select_tu_w,self).__init__()
        uic.loadUi('select_tu.ui',self)
    
    # Danh sách các nút để dễ quản lý
        self.locker_buttons = [self.tu1, self.tu2, self.tu3, self.tu4, self.tu5,
                               self.tu6, self.tu7, self.tu8, self.tu9, self.tu10,
                               self.tu11, self.tu12, self.tu13, self.tu14, self.tu15
                               ] 
        
        # Kết nối các nút (Ví dụ nút 1)
        self.tu1.clicked.connect(lambda: self.highlight_locker(1, self.tu1))
        self.tu2.clicked.connect(lambda: self.highlight_locker(2, self.tu2))
        self.tu3.clicked.connect(lambda: self.highlight_locker(3, self.tu3))
        self.tu4.clicked.connect(lambda: self.highlight_locker(4, self.tu4))
        self.tu5.clicked.connect(lambda: self.highlight_locker(5, self.tu5))
        self.tu6.clicked.connect(lambda: self.highlight_locker(6, self.tu6))
        self.tu7.clicked.connect(lambda: self.highlight_locker(7, self.tu7))
        self.tu8.clicked.connect(lambda: self.highlight_locker(8, self.tu8))
        self.tu9.clicked.connect(lambda: self.highlight_locker(9, self.tu9))
        self.tu10.clicked.connect(lambda: self.highlight_locker(10, self.tu10))
        self.tu11.clicked.connect(lambda: self.highlight_locker(11, self.tu11))
        self.tu12.clicked.connect(lambda: self.highlight_locker(12, self.tu12))
        self.tu13.clicked.connect(lambda: self.highlight_locker(13, self.tu13))
        self.tu14.clicked.connect(lambda: self.highlight_locker(14, self.tu14))
        self.tu15.clicked.connect(lambda: self.highlight_locker(15, self.tu15))

        self.chon_tu.clicked.connect(self.confirm_action)

    # ================= LOAD TRẠNG THÁI =================
    def load_locker_status(self):

        
        user = widget.current_user

        with sqlite3.connect(DB_PATH) as db:
            cursor = db.cursor()
            cursor.execute("SELECT LOCKER_ID, STATUS, CURRENT_USER_ID FROM SMART_LOCKER")
            lockers = cursor.fetchall()

        for locker_id, status, holder in lockers:
            btn = getattr(self, f"tu{locker_id}")

            if status == "Available":
                # Tủ trống
                btn.setEnabled(True)
                btn.setStyleSheet("""
                    background-color: white;
                    color: #00796B;
                    border: 2px solid #00796B;
                    border-radius: 12px;
                    font-weight: bold;
                """)

            else:  # Busy
                if str(holder) == str(user):
                    # Tủ của mình → đỏ
                    btn.setEnabled(True)
                    btn.setStyleSheet("""
                        background-color: #e74c3c;
                        color: white;
                        border: 2px solid #c0392b;
                        border-radius: 12px;
                        font-weight: bold;
                    """)
                else:
                    # Tủ người khác → xanh + khóa
                    btn.setEnabled(False)
                    # btn.setStyleSheet("""
                    #     # background-color: #2ecc71;
                    #     # color: white;
                    #     # border: 2px solid #27ae60;
                    #     # border-radius: 12px;
                    # """)
                    btn.setStyleSheet("""
                        background-color: #e74c3c;
                        color: white;
                        border: 2px solid #c0392b;
                        border-radius: 12px;
                        font-weight: bold;
                    """)

    # ================= KHI MỞ MÀN HÌNH =================
    def showEvent(self, event):
        self.load_locker_status()
        super().showEvent(event)
    # 2. Hàm Qt tự gọi (EVENT)
    # Ví dụ:
    # def mousePressEvent(self, event):
    # 👉 Khi bạn click chuột → Qt tự gọi hàm này
    # 👉 Bạn KHÔNG cần gọi

    def highlight_locker(self, locker_num, button_obj):
            
            
            # Bước 1: Kiểm tra trạng thái tủ trong Database trước khi cho phép chọn
            db = sqlite3.connect(DB_PATH)
            cursor = db.cursor()
            cursor.execute("SELECT STATUS FROM SMART_LOCKER WHERE LOCKER_ID = ?", (locker_num,))
            result = cursor.fetchone()
            db.close()

            status = result[0] if result else "Available"

            # Logic kiểm tra dựa trên chế độ Gửi hay Lấy
            # Nếu đang chọn GỬI đồ mà tủ lại đang BẬN (Busy) -> Không cho chọn
            if widget.current_mode == "GUI" and status == "Busy":
                self.thong_bao_tu.setText(f"* Tủ {locker_num} đang có người sử dụng!")
                self.thong_bao_tu.setStyleSheet("color: red;")
                return 
            
            # Nếu đang chọn LẤY đồ mà tủ lại TRỐNG -> Không có gì để lấy
            if widget.current_mode == "LAY" and status == "Available":
                self.thong_bao_tu.setText(f"* Tủ {locker_num} hiện đang trống!")
                self.thong_bao_tu.setStyleSheet("color: red;")
                return

            # Bước 2: Nếu thỏa mãn điều kiện, tiến hành đổi màu hiển thị
            # Reset tất cả các nút về màu trắng/mặc định (StyleSheet bạn đã chọn)
            for tu in self.locker_buttons:
                # Chỉ reset những nút đang được bật (enabled)
                if tu.isEnabled():
                    tu.setStyleSheet("""
                        QPushButton {
                            background-color: white;
                            color: #00796B;
                            border: 2px solid #00796B;
                            border-radius: 12px;
                            font-weight: bold;
                        }
                    """)

            # Bước 3: Đổi màu nút đang được kích hoạt sang XANH LÁ
            button_obj.setStyleSheet("""
                QPushButton {
                    background-color: #2ecc71; 
                    color: white; 
                    border: 2px solid #27ae60;
                    border-radius: 12px; 
                    font-weight: bold;
                }
            """)
            
            # Bước 4: Lưu số tủ và thông báo cho người dùng
            widget.selected_locker = locker_num
            self.thong_bao_tu.setText(f"Bạn đã chọn tủ số: {locker_num}")
            self.thong_bao_tu.setStyleSheet("color: #00796B;")



    def confirm_action(self):
        locker_id = int(widget.selected_locker)
        mode = widget.current_mode
        user = widget.current_user

        if locker_id is None:
            print("Vui lòng chọn một ô tủ!")
            return

        
        with sqlite3.connect(DB_PATH) as db:
            cursor = db.cursor()
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            if mode == "GUI":
                # Cập nhật tủ thành Busy và ghi log Start_time
                cursor.execute("UPDATE SMART_LOCKER SET STATUS='Busy', CURRENT_USER_ID=? WHERE LOCKER_ID=?", (user, locker_id))
                cursor.execute("INSERT INTO LOCKER_USAGE (MSSV, LOCKER_ID, START_TIME, STATUS) VALUES (?,?,?,?)", 
                                (user, locker_id, now, 'Using'))
                cursor.execute("""
                    INSERT INTO LOCKER_ACCESS_LOG (LOCKER_ID, MSSV, ACCESS_TIME, ACTION_TYPE)
                    VALUES (?, ?, ?, ?)
                """, (locker_id, user, now, 'OPEN'))
                
            else:
                # Chế độ lấy đồ: Trả tủ về trống (Available)
                cursor.execute("UPDATE SMART_LOCKER SET STATUS='Available', CURRENT_USER_ID=NULL WHERE LOCKER_ID=?", (locker_id,))
                cursor.execute("UPDATE LOCKER_USAGE SET END_TIME=?, STATUS='Completed' WHERE LOCKER_ID=? AND MSSV=? AND END_TIME IS NULL", 
                                (now, locker_id, user))


            db.commit()
        db.close()
        if esp32 is not None:
            # THAY ĐỔI TẠI ĐÂY: Thêm \n vào cuối chuỗi trước khi encode
            command = f"{locker_id}\n" 
            esp32.write(command.encode()) 
            print(f"Ra lệnh mở khóa vật lý tủ số {locker_id} (Gửi: {command.strip()})...")
        else:
            print(f"CẢNH BÁO: Tủ {locker_id} trên giao diện đã mở, nhưng không kết nối được ESP32!")
        # Hiện thông báo thành công
        QMessageBox.information(self, "Thông báo", f"Mở tủ {locker_id} thành công!")
        global login_f
        global begin_f
        # Trước khi về trang chủ (Index 0 - Login)
        login_f.reset_form()     # Xóa thông báo "Đăng nhập thành công" cũ
        begin_f.reset_form()     # Xóa các thông báo ở trang Begin
        # Reset biến và về trang chủ
        widget.selected_locker = None
        widget.setCurrentIndex(0)

    def reset_form(self):
        self.thong_bao_tu.setText("") # Xóa dòng thông báo

class InteractionFilter(QtCore.QObject):
    def __init__(self, reset_callback):
        super().__init__()
        self.reset_callback = reset_callback

    def eventFilter(self, obj, event):
        # Nếu phát hiện có hành động click chuột hoặc nhấn bàn phím
        if event.type() in [QtCore.QEvent.Type.MouseButtonPress, QtCore.QEvent.Type.KeyPress]:
            self.reset_callback() # Gọi hàm reset lại thời gian chờ
        return super().eventFilter(obj, event)


def auto_logout_user():
    print("-> Người dùng không thao tác trong 1 phút. Tự động Log out về màn hình chính!")
    if hasattr(widget, 'timer_logout'):
        widget.timer_logout.stop()
    # 1. Reset biểu mẫu của các màn hình để xóa dữ liệu cũ
    global login_f, begin_f, select_tu_f, register_f
    login_f.reset_form()
    begin_f.reset_form()
    select_tu_f.reset_form()
    if hasattr(register_f, 'reset_form'): 
        register_f.reset_form()

    # 2. Xóa thông tin phiên đăng nhập hiện tại
    widget.current_user = ""
    widget.current_mode = ""
    widget.selected_locker = None

    # 3. Chuyển giao diện về màn hình start.ui (Index 0)
    widget.setCurrentIndex(0)

# câu lệnh xử lí

if __name__ == "__main__": #   Điểm bắt đầu chương trình


    init_db()

    app = QApplication(sys.argv)
    widget = QtWidgets.QStackedWidget()



    # tạo một biến trống
    widget.current_user = ""
    widget.current_mode = ""   # Lưu "GUI" hoặc "LAY"
    widget.selected_locker = None # Lưu số tủ đang chọn (ví dụ: 9)

    # 1. Tạo timer đếm ngược 1 phút (60000 mili-giây)
    timer_logout = QTimer()
    timer_logout.setInterval(60000) # 1 phút
    timer_logout.timeout.connect(auto_logout_user) # Hết 1 phút thì gọi hàm logout
    
    # 2. Hàm dùng để khởi động lại (reset) bộ đếm từ đầu khi có tương tác
    def reset_logout_timer():
        # Chỉ đếm ngược nếu đang có người đăng nhập (tránh việc ở màn hình start.ui cũng tự reset)
        if widget.currentIndex() > 0: 
            timer_logout.start() 
        else:
            timer_logout.stop()

    # 3. Cài đặt bộ lọc sự kiện cho toàn bộ ứng dụng
    interaction_filter = InteractionFilter(reset_logout_timer)
    app.installEventFilter(interaction_filter)
    
    # 4. Kích hoạt kích hoạt bộ đếm lần đầu
    widget.timer_logout = timer_logout
    # tạo biến để gọi các class trên
    # khởi chạy chương trình giao diện
    start_f = StartWindow()
    begin_f = begin_w()
    login_f = login_w()
    select_tu_f = select_tu_w()
    register_f = register_w()

    # Dùng để sắp xếp thứ tự cho các widget ( dùng cho chuyển đổi trang)

    widget.addWidget(start_f)       ### Index 0: Màn hình start.ui ban đầu
    widget.addWidget(login_f)       ### Index 1: Màn hình login
    widget.addWidget(begin_f)       ### Index 2: Màn hình chức năng chính (Gửi/Lấy/Trả)
    widget.addWidget(select_tu_f)   ### Index 3: Màn hình chọn tủ
    widget.addWidget(register_f)    ### Index 4: Màn hình đăng ký tài khoản


    # câu lệnh khởi chạy widget
    widget.setCurrentIndex(0) # mặc định theo thứ tự show index 0 ra trước
    # dùng để cố định kích thước khung hình
    widget.setFixedSize(1024, 600)

    # run
    widget.show()


    # ===== TIMER CLEANUP =====
    cleanup_users()

    timer_cleanup = QTimer()
    timer_cleanup.timeout.connect(cleanup_users)
    timer_cleanup.start(60000)  # 60s (ms)
    # giữ reference để không bị mất
    widget.cleanup_timer = timer_cleanup


    sys.exit(app.exec())


