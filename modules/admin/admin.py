from fastapi import HTTPException
from datetime import datetime, timezone
from database.bd import get_connection
from core.config import password_hash

def CreateUserAdmin(admin_id,fullname,password,email):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE email = %s OR username = %s",(email,fullname))
        ishave = cursor.fetchone()
        cursor.execute("SELECT role FROM users WHERE id = %s",(admin_id,))
        admin_data = cursor.fetchone()
        if admin_data is None or admin_data[0] != "super_admin":
            raise HTTPException(status_code=401, detail="Недостаточно прав")
        if ishave is not None:
            raise HTTPException(status_code=401, detail="Такой пользователь уже существует")
        hashed_password = password_hash.hash(password)
        datanow = datetime.now(timezone.utc).strftime("%m-%d %H:%M")
        cursor.execute("INSERT INTO users(username, email, password, role,ban, created_at) VALUES (%s,%s,%s,%s,%s,%s) RETURNING id",(fullname,email,hashed_password,"admin",False,datanow))
        user_id = cursor.fetchone()[0]
        cursor.execute("INSERT INTO admin_logs(admin_id,action,target_type,target_id,created_at) VALUES(%s,%s,%s,%s,%s)",
                        (admin_id,"create","admin",user_id,datanow))
        conn.commit()
        return {
            "id": user_id,
            "email": email,
            "username": fullname,
            "created_at": datanow,
            "role": "admin",
            "message": "success"
        }
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def WatchLogsAdmin(admin_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT role FROM users WHERE id = %s",(admin_id,))
        ishave = cursor.fetchone()
        if ishave is None:
            raise HTTPException(status_code=401, detail="Такого id не существует")
        if ishave[0] != "super_admin":
            raise HTTPException(status_code=401, detail="У вас нет прав")
        cursor.execute("SELECT * FROM admin_logs ORDER BY id DESC")
        log = cursor.fetchall()
        return[{"admin_id": x[1], "action": x[2], "target_type" : x[3], "target_id": x[4], "created_at": x[5]} for x in log]
    except:
        raise
    finally:
        conn.close()

def WatchLogsUsers(admin_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT role FROM users WHERE id = %s",(admin_id,))
        ishave = cursor.fetchone()
        if ishave is None:
            raise HTTPException(status_code=401, detail="Такого id не существует")
        if ishave[0] not in ("super_admin","admin"):
            raise HTTPException(status_code=401, detail="У вас нет прав")
        cursor.execute("SELECT * FROM user_logs ORDER BY id DESC")
        log = cursor.fetchall()
        return[{"user_id": x[1], "action": x[2], "target_type" : x[3], "created_at": x[4]} for x in log]
    except:
        raise
    finally:
        conn.close()

def SearchWatchLogsUsers(admin_id,user_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT role FROM users WHERE id = %s",(admin_id,))
        ishave = cursor.fetchone()
        if ishave is None:
            raise HTTPException(status_code=401, detail="Такого id не существует")
        if ishave[0] not in ("super_admin","admin"):
            raise HTTPException(status_code=401, detail="У вас нет прав")
        cursor.execute("SELECT * FROM user_logs WHERE user_id = %s ORDER BY id DESC",(user_id,))
        log = cursor.fetchall()
        return[{"user_id": x[1], "action": x[2], "target_type" : x[3], "created_at": x[4]} for x in log]
    except:
        raise
    finally:
        conn.close()

def SearchWatchLogsAdmin(admin_id,user_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT role FROM users WHERE id = %s",(admin_id,))
        ishave = cursor.fetchone()
        if ishave is None:
            raise HTTPException(status_code=401, detail="Такого id не существует")
        if ishave[0] != "super_admin":
            raise HTTPException(status_code=401, detail="У вас нет прав")
        cursor.execute("SELECT * FROM admin_logs WHERE admin_id = %s ORDER BY id DESC",(user_id,))
        log = cursor.fetchall()
        return[{"admin_id": x[1], "action": x[2], "target_type" : x[3], "target_id": x[4], "created_at": x[5]} for x in log]
    except:
        raise
    finally:
        conn.close()

def UserListAll():
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id,email,username,created_at, ban, role FROM users ORDER BY id")
        users = cursor.fetchall()
        return [{"id":i[0],"email":i[1],"username":i[2],"created_at":i[3],"ban":i[4], "role":i[5]} for i in users]
    except:
        raise HTTPException(status_code=400)
    finally:
        conn.close()


def get_admin_stast():
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("""SELECT (SELECT COUNT(*) FROM movies),
        (SELECT COUNT(*) FROM users),
        (SELECT COUNT(*) FROM ratings),
         (SELECT COUNT(*) FROM comments),
         (SELECT COUNT(*) FROM users WHERE ban = TRUE),
         (SELECT COUNT(*) FROM watch_history)""")
        stast = cursor.fetchone()
        return{"movies":stast[0],
               "users":stast[1],
               "ratings":stast[2],
               "comments":stast[3],
               "blocked":stast[4],
               "views":stast[5]}
    except Exception:
        raise HTTPException(status_code=400)
    finally:
        conn.close()