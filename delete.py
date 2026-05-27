import sqlite3
import os

# Lấy đường dẫn của thư mục chứa file script hiện tại
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Tạo đường dẫn đến file database (nằm trong thư mục con SQLITE)
DB_PATH = os.path.join(BASE_DIR, "GUI.db")

def init_db():

    

    with sqlite3.connect(DB_PATH) as db:
        cursor = db.cursor()

        # Tạo trigger log delete
        cursor.execute("""
        CREATE TRIGGER IF NOT EXISTS log_user_delete
        BEFORE DELETE ON USER
        FOR EACH ROW
        BEGIN
            INSERT INTO LOCKER_DELETE_LOG (MSSV, DELETE_TIME, REASON)
            VALUES (OLD.MSSV, datetime('now','localtime'), 'AUTO_CLEANUP');
        END;
        """)

        ## Khi admin thực hiện việc xóa tủ user => ghi lại log


def cleanup_users():
    

    with sqlite3.connect(DB_PATH) as db:
        cursor = db.cursor()

        cursor.execute("""
            UPDATE USER 
            SET STATUS = 'INACTIVE'
            WHERE LAST_ACTIVE_TIME IS NOT NULL
            AND datetime(LAST_ACTIVE_TIME) < datetime('now', 'localtime', '-7 days')
        """)

        cursor.execute("""
            DELETE FROM USER 
            WHERE STATUS = 'INACTIVE'
            AND datetime(LAST_ACTIVE_TIME) < datetime('now','localtime', '-14 days')
            AND MSSV NOT IN (
                SELECT CURRENT_USER_ID FROM SMART_LOCKER WHERE CURRENT_USER_ID IS NOT NULL
            )
        """)
