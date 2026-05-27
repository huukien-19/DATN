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
import serial
from datetime import datetime



#############################################################
################        BEGIN_W     #########################
# KHỞI TẠO KẾT NỐI ESP32 TOÀN CỤC (GLOBAL)
# Lưu ý: Nhớ thay 'COM8' bằng cổng COM chính xác đang cắm ESP32 của bạn
try:
    esp32 = serial.Serial('COM8', 115200, timeout=20)
    print("-> Đã kết nối thành công với ESP32 trên COM7")
except Exception as e:
    print("-> Không thể kết nối với ESP32. Vui lòng kiểm tra cáp hoặc tắt Serial Monitor của VSCode:", e)
    esp32 = None # Nếu lỗi thì gán bằng None để phần mềm không bị crash
#############################################################
class begin_w(QMainWindow):
    def __init__(self):
        super(begin_w,self).__init__()
        uic.loadUi('begin_1.ui',self)

        self.gui_do.clicked.connect(self.GUI_DO)
        self.lay_do.clicked.connect(self.LAY_DO)
    
    def GUI_DO(self):
        user_hien_tai = widget.current_user # MSSV người vừa đăng nhập
        path = "D:/DATN/code/SQLITE/GUI.db"
        db = sqlite3.connect(path)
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
            QTimer.singleShot(1000, self.go_to_select_tu)
        
    
    def LAY_DO(self):
        user_hien_tai = widget.current_user # MSSV người vừa đăng nhập
        path = "D:/DATN/code/SQLITE/GUI.db"
        db = sqlite3.connect(path)
        cursor = db.cursor()
        # Tìm xem có dòng nào mà CURRENT_USER_ID là MSSV này không
        cursor.execute("SELECT LOCKER_ID FROM SMART_LOCKER WHERE CURRENT_USER_ID = ?", (user_hien_tai,))
        already_has = cursor.fetchone()
        db.close()
        if already_has:
            tu_dang_giu = already_has[0]
            self.thong_bao_tu.setText(f"* Bạn đang sử dụng tủ {tu_dang_giu}. Đang tiến hành mở tủ {tu_dang_giu}!")
            self.thong_bao_tu.setStyleSheet("color: green;")
            QTimer.singleShot(1000,lambda: self.confirm_action()) 


            # widget.current_mode = "LAY"
            # widget.setCurrentIndex(2)

    def confirm_action(self):
        #locker_id = int(widget.selected_locker)
        user = widget.current_user

        path = "D:/DATN/code/SQLITE/GUI.db"
        with sqlite3.connect(path) as db:
            cursor = db.cursor()
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            cursor.execute("SELECT LOCKER_ID FROM SMART_LOCKER WHERE CURRENT_USER_ID = ?", (user,))
            result = cursor.fetchone()
            locker_id = result[0]

            # Chế độ lấy đồ: Trả tủ về trống (Available)
            cursor.execute("UPDATE SMART_LOCKER SET STATUS='Available', CURRENT_USER_ID=NULL, LAST_USED_TIME=? WHERE LOCKER_ID=?", (now,locker_id,))
            cursor.execute("UPDATE LOCKER_USAGE SET END_TIME=?, STATUS='Completed' WHERE LOCKER_ID=? AND MSSV=? AND END_TIME IS NULL", 
                        (now, locker_id, user))
            cursor.execute("UPDATE USER SET LAST_ACTIVE_TIME = ? WHERE MSSV =? ",(now, user,))


            db.commit()
        db.close()
        # ===============================================
        # ĐOẠN ĐIỀU KHIỂN ESP32 (Gửi số tủ linh hoạt)
        # Tìm đoạn này trong class begin_w:
        if esp32 is not None:
            # THAY ĐỔI TẠI ĐÂY: Thêm \n vào cuối chuỗi trước khi encode
            command = f"{locker_id}\n" 
            esp32.write(command.encode()) 
            print(f"Ra lệnh mở khóa vật lý tủ số {locker_id} (Gửi: {command.strip()})...")
        else:
            print(f"CẢNH BÁO: Tủ {locker_id} trên giao diện đã mở, nhưng không kết nối được ESP32!")
        # ===============================================
        # Hiện thông báo thành công
        QMessageBox.information(self, "Thông báo", f"Trả tủ {locker_id} thành công!")
        QTimer.singleShot(1000, self.go_to_select_tu_LAYDO)
        # Reset biến và về trang chủ
        
    def go_to_select_tu_LAYDO(self):
        global login_f
        login_f.reset_form()
        self.reset_form()
        widget.setCurrentIndex(0)
    def go_to_select_tu(self):
        global login_f
        login_f.reset_form()
        self.reset_form()
        widget.setCurrentIndex(2)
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

    def reg_form(self):
        nm = self.fullname.text()
        sv = self.mssv_reg.text()
        ml = self.email_reg.text()

        path = "D:/DATN/code/SQLITE/GUI.db"
        db = sqlite3.connect(path)
        connection = db.cursor()

        ################        TABLE_USER     ######################

        query = "SELECT * from USER where MSSV =? OR FULLNAME =? OR EMAIL =? "
        query_reg = "INSERT INTO USER (MSSV, FULLNAME, EMAIL) VALUES (?,?,?)"


        connection.execute(query,(sv,nm,ml,))
        result = connection.fetchall()

        if result:
            self.thong_bao_reg.setStyleSheet("color: red;")
            self.thong_bao_reg.setText('* Đã tồn tại name hoặc mssv hoặc email')
            

        else:
            connection.execute(query_reg,(sv, nm, ml,))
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
        uic.loadUi('login_1.ui',self)

        self.login_reg_b.clicked.connect(self.login_reg_form)
        self.next_1.clicked.connect(self.next_form)


    def login_reg_form(self):
        widget.setCurrentIndex(3)
    

    def next_form(self):
        sv = self.mssv.text()
        path = "D:/DATN/code/SQLITE/GUI.db"
        db = sqlite3.connect(path)
        connection = db.cursor()
        query = "SELECT * from USER where MSSV = ? "
        connection.execute(query,(sv,))
        result = connection.fetchall()

        if result:
            
            # hiện màu xanh trên thông báo nếu login đúng
            self.thong_bao.setStyleSheet("color: green;")
            self.thong_bao.setText("* đăng nhập thành công")
            # Gán mã số sinh viên của người dùng đang thao tác trên tủ
            widget.current_user = sv
            QTimer.singleShot(1000, self.go_to_begin)

        
        else:
            
            self.thong_bao.setStyleSheet("color: red;")
            self.thong_bao.setText("* Chưa đăng kí tài khoảng LOCKER")   

        db.close()     

    def go_to_begin(self):
        global select_tu_f
        select_tu_f.reset_form()
        self.reset_form()
        widget.setCurrentIndex(1)

    def reset_form(self):
            self.mssv.clear()        # Xóa nội dung ô nhập MSSV
            self.thong_bao.setText("") # Xóa dòng thông báo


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

        path = "D:/DATN/code/SQLITE/GUI.db"
        user = widget.current_user

        with sqlite3.connect(path) as db:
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

    def highlight_locker(self, locker_num, button_obj):
            
            path = "D:/DATN/code/SQLITE/GUI.db"
            # Bước 1: Kiểm tra trạng thái tủ trong Database trước khi cho phép chọn
            db = sqlite3.connect(path)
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

        path = "D:/DATN/code/SQLITE/GUI.db"
        with sqlite3.connect(path) as db:
            cursor = db.cursor()
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            if mode == "GUI":
                # Cập nhật tủ thành Busy và ghi log Start_time
                cursor.execute("UPDATE SMART_LOCKER SET STATUS='Busy', CURRENT_USER_ID=? WHERE LOCKER_ID=?", (user, locker_id))
                cursor.execute("INSERT INTO LOCKER_USAGE (MSSV, LOCKER_ID, START_TIME, STATUS) VALUES (?,?,?,?)", 
                                (user, locker_id, now, 'Using'))
            else:
                # Chế độ lấy đồ: Trả tủ về trống (Available)
                cursor.execute("UPDATE SMART_LOCKER SET STATUS='Available', CURRENT_USER_ID=NULL WHERE LOCKER_ID=?", (locker_id,))
                cursor.execute("UPDATE LOCKER_USAGE SET END_TIME=?, STATUS='Completed' WHERE LOCKER_ID=? AND MSSV=? AND END_TIME IS NULL", 
                                (now, locker_id, user))


            db.commit()
        db.close()
        # ===============================================
        # ĐOẠN ĐIỀU KHIỂN ESP32 (Gửi số tủ linh hoạt)
        # Tìm đoạn này trong class begin_w:
        if esp32 is not None:
            # THAY ĐỔI TẠI ĐÂY: Thêm \n vào cuối chuỗi trước khi encode
            command = f"{locker_id}\n" 
            esp32.write(command.encode()) 
            print(f"Ra lệnh mở khóa vật lý tủ số {locker_id} (Gửi: {command.strip()})...")
        else:
            print(f"CẢNH BÁO: Tủ {locker_id} trên giao diện đã mở, nhưng không kết nối được ESP32!")
        # ===============================================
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

    def go_to_register(self):
        # Chuyển sang trang Register (Index 4 sau khi xếp lại)
        widget.setCurrentIndex(4)


# câu lệnh xử lí
app = QApplication(sys.argv)
widget = QtWidgets.QStackedWidget()

# tạo một biến trống
widget.current_user = ""
widget.current_mode = ""   # Lưu "GUI" hoặc "LAY"
widget.selected_locker = None # Lưu số tủ đang chọn (ví dụ: 9)

# tạo biến để gọi 3 class trên
# khởi chạy chương trình giao diện
begin_f = begin_w()
login_f = login_w()
select_tu_f = select_tu_w()
register_f = register_w()

# Dùng để sắp xếp thứ tự cho các widget ( dùng cho chuyển đổi trang)

widget.addWidget(login_f)
widget.addWidget(begin_f)
widget.addWidget(select_tu_f)
widget.addWidget(register_f)



# câu lệnh khởi chạy widget
widget.setCurrentIndex(0) # mặc định theo thứ tự show begin ra trước
# dùng để cố định kích thước khung hình
widget.setFixedHeight(600)
widget.setFixedWidth(500)

# run
widget.show()
sys.exit(app.exec())


