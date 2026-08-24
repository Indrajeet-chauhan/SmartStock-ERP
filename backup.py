import os
import shutil
from datetime import datetime

def run_backup():
    base_dir = os.path.abspath(os.path.dirname(__file__))
    backup_dir = os.path.join(base_dir, 'backups')
    db_file = os.path.join(base_dir, 'smartstock.db')

    if not os.path.exists(backup_dir):
        os.makedirs(backup_dir)

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    backup_filename = f"smartstock_backup_{timestamp}.db"
    dest_path = os.path.join(backup_dir, backup_filename)

    if os.path.exists(db_file):
        shutil.copy2(db_file, dest_path)
        print(f"[SUCCESS] Database snapshot archived to: {dest_path}")
    else:
        print("[WARNING] SQLite db file not found (external DB may be active).")

if __name__ == '__main__':
    run_backup()