"""Safe truncate script for development: deletes rows from key tables.

This script performs ordered DELETEs (dependents first) and VACUUMs the
SQLite file. It is guarded by the same development-only safety checks as
`reset_db.py`.
"""
import os
import sqlite3
from .database import DB_PATH

def truncate_database(allow_env_var="ALLOW_DB_RESET"):
    env = os.getenv("FASTAPI_ENV", os.getenv("ENV", "development"))
    allow = os.getenv(allow_env_var, "0").lower() in ("1", "true")
    if env != "development" and not allow:
        raise RuntimeError("Refusing to truncate DB in non-development environment.")

    db_file = DB_PATH
    if not os.path.exists(db_file):
        raise FileNotFoundError(f"DB file not found: {db_file}")

    print(f"Truncating DB {db_file} (env={env})")
    conn = sqlite3.connect(db_file)
    try:
        cur = conn.cursor()
        # Disable foreign key checks while truncating to avoid order issues
        cur.execute('PRAGMA foreign_keys = OFF')
        conn.commit()

        tables = [
            'donation_history',
            'sms_logs',
            'notification_logs',
            'notifications',
            'hospital_requests',
            'blood_requests',
            'blood_stock',
            'users'
        ]
        for t in tables:
            try:
                cur.execute(f'DELETE FROM {t}')
                print(f'Deleted rows from {t}')
            except Exception as e:
                print(f'Could not clear {t}:', e)

        conn.commit()
        cur.execute('VACUUM')
        conn.commit()
        print('Truncate complete.')
    finally:
        conn.close()


if __name__ == '__main__':
    truncate_database()
