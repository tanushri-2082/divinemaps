# app/db.py
import os
from mysql.connector import connect, Error

def get_connection():
    return connect(
        host     = 'localhost',
        user     = 'root',
        password = 'root',
        database = 'trialdivinemaps',
        charset  = 'utf8mb4',
        autocommit = False,
    )

def execute_query(query, params=None):
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(query, params)
        conn.commit()
        return {"success": True}
    except Exception as e:
        return {"success": False, "error": str(e)}
    finally:
        cursor.close()
        conn.close()

def fetch_all(query, params=None):
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(query, params)
        return cursor.fetchall()
    except Exception as e:
        return []
    finally:
        cursor.close()
        conn.close()
