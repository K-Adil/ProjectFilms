from fastapi import HTTPException
from datetime import datetime, timezone
from database.bd import get_connection
from core.config import password_hash
def BanUser(admin, user_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()

        cursor.execute("SELECT role FROM users WHERE id = %s",(admin,))
        admin_data = cursor.fetchone()
        if admin_data is None:
            raise HTTPException(status_code=401, detail="Администратор не найден")

        admin_role = admin_data[0]
        if admin_role not in ("super_admin", "admin"):
            raise HTTPException(status_code=401, detail="У вас нет прав")
        cursor.execute("SELECT role FROM users WHERE id = %s",(user_id,))

        user_data = cursor.fetchone()
        if user_data is None:
            raise HTTPException(status_code=401, detail="Пользователь не найден")
        user_role = user_data[0]
        if admin == user_id:
            raise HTTPException(status_code=401, detail="Нельзя банить себя")
        if user_role == "super_admin":
            raise HTTPException(status_code=401, detail="Нельзя заблокировать супер-администратора")
        if admin_role == "admin" and user_role == "admin":
            raise HTTPException(status_code=401, detail="Администратор не может банить другого администратора")
        now = datetime.now(timezone.utc).strftime("%m-%d %H:%M")
        cursor.execute("UPDATE users SET ban = TRUE WHERE id = %s",(user_id,))
        cursor.execute("INSERT INTO admin_logs(admin_id,action,target_type,target_id,created_at) VALUES(%s,%s,%s,%s,%s)",
                       (admin,"Ban",user_role,user_id,now))
        conn.commit()
        return {"message": "Пользователь заблокирован"}

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()

def UnBanUser(admin, user_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()

        cursor.execute("SELECT role FROM users WHERE id = %s",(admin,))
        admin_data = cursor.fetchone()
        if admin_data is None:
            raise HTTPException(status_code=401, detail="Администратор не найден")
        admin_role = admin_data[0]
        if admin_role not in ("super_admin", "admin"):
            raise HTTPException(status_code=401, detail="У вас нет прав")
        cursor.execute("SELECT role, ban FROM users WHERE id = %s",(user_id,))
        user_data = cursor.fetchone()
        if user_data is None:
            raise HTTPException(status_code=401, detail="Пользователь не найден")
        user_role = user_data[0]
        isbaned = user_data[1]
        if not isbaned:
            return {"message": "У пользователя не было бана"}
        if admin == user_id:
            raise HTTPException(status_code=401, detail="Нельзя разблокировать себя")
        if admin_role == "admin" and user_role == "admin":
            raise HTTPException(status_code=401, detail="Администратор не может разблокировать другого администратора")
        now = datetime.now(timezone.utc).strftime("%m-%d %H:%M")
        cursor.execute("UPDATE users SET ban = FALSE WHERE id = %s",(user_id,))
        cursor.execute("INSERT INTO admin_logs(admin_id,action,target_type,target_id,created_at) VALUES(%s,%s,%s,%s,%s)",
                       (admin,"UnBan",user_role,user_id,now))
        conn.commit()
        return {"message": "Пользователь разблокирован"}

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()

def ChangeRole(admin_id, user_id, role):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id,role FROM users WHERE id = %s",(user_id,))
        ishave = cursor.fetchone()
        cursor.execute("SELECT id,role FROM users WHERE id = %s",(admin_id,))
        ishaveadmin = cursor.fetchone()
        if ishave is None or ishaveadmin is None:
            raise HTTPException(status_code=401, detail="Такого id не существует")
        if ishaveadmin[1] == "super_admin":
            if admin_id == user_id:
                raise HTTPException(status_code=401, detail="Нельзя менять себя")
            if ishave[1] == "super_admin":
                raise HTTPException(status_code=401, detail="Нельзя менять супер админа")
            if role not in ("user","admin","critic"):
                raise HTTPException(status_code=401, detail="Нельзя делать еще одного супер админа")
        else:
            raise HTTPException(status_code=401, detail="У вас нет прав")
        if ishave[1] == role:
            raise HTTPException(status_code=401, detail="У пользователя уже такая роль")
        cursor.execute("UPDATE users SET role = %s WHERE id = %s",(role,user_id))
        now = datetime.now(timezone.utc).strftime("%m-%d %H:%M")
        cursor.execute("INSERT INTO admin_logs(admin_id,action,target_type,target_id,created_at) VALUES(%s,%s,%s,%s,%s)",
                    (admin_id,f"Change role to {role}",ishave[1],user_id,now))
        conn.commit()
        return {
            "message": "Роль пользователя успешно изменена",
            "user_id": user_id,
            "old_role": ishave[1],
            "new_role": role}
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def Collection(collection,user):
    if collection not in ("favorites", "notfavorites", "watched", "history"):
        raise HTTPException(status_code=404, detail="Коллекция не найдена")
    conn = get_connection()
    try:
        cursor = conn.cursor()
        if collection in ("favorites", "notfavorites"):
            cursor.execute(f"SELECT m.id, m.title, m.release_year, m.country, m.poster_url FROM {collection} c JOIN movies m ON m.id=c.movie_id WHERE c.user_id=%s ORDER BY c.id DESC", (user["id"],))
            collec = cursor.fetchall()
            return [{"id":i[0],"title":i[1],"release_year":i[2],"country":i[3],"poster_url":i[4]} for i in collec]
        else:
            extra = " AND h.progress=100" if collection == "watched" else ""
            cursor.execute(f"SELECT m.id, m.title , m.release_year, m.country,m.poster_url,h.progress, h.watched_at FROM watch_history h JOIN movies m ON m.id=h.movie_id WHERE h.user_id=%s{extra} ORDER BY h.watched_at DESC NULLS LAST", (user["id"],))
            collec = cursor.fetchall()
            return [{"id":i[0],"title":i[1],"release_year":i[2],"country":i[3],"poster_url":i[4],"progress":i[5],"watched_at":i[6]} for i in collec]
    except:
        raise HTTPException(status_code=400)
    finally:
        conn.close()

def change_password(user_id,password,new_password):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT password,role FROM users WHERE id = %s",(user_id,))
        data = cursor.fetchone()
        if data is None:
            raise HTTPException(status_code=401)
        if data[1] == "super_admin":
            raise HTTPException(status_code=400, detail="Нельзя менять пароль супер админу")
        if password_hash.verify(password,data[0]):
            hash_pass = password_hash.hash(new_password)
            cursor.execute("UPDATE users SET password = %s WHERE id = %s",(hash_pass,user_id))
            now = datetime.now(timezone.utc).strftime("%m-%d %H:%M")
            if data[1] == "admin":
                cursor.execute("INSERT INTO admin_logs(admin_id,action,target_type,target_id,created_at) VALUES(%s,%s,%s,%s,%s)",
                            (user_id,"Change password",data[1],user_id,now))
            else:
                cursor.execute("INSERT INTO user_logs(user_id,action,target_type,created_at) VALUES(%s,%s,%s,%s)",
                            (user_id,"Change password",data[1],now))
            conn.commit()
            return {"message": "Пароль изменен"}
        else:
            raise HTTPException(status_code=400, detail="Неправильный пароль")
    except HTTPException:
        conn.rollback()
        raise
    except Exception:
        conn.rollback()
        raise HTTPException(status_code=400)
    finally:
        conn.close()

def change_username(user_id,new_username):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT username,role FROM users WHERE id = %s",(user_id,))
        data = cursor.fetchone()
        if data is None:
            raise HTTPException(status_code=401)
        if data[1] == "super_admin":
            raise HTTPException(status_code=400, detail="Нельзя менять имя супер админу")
        cursor.execute("SELECT username FROM users WHERE username = %s",(new_username,))
        ishave = cursor.fetchone()
        if ishave is not None:
            raise HTTPException(status_code=400, detail="Имя занято")
        cursor.execute("UPDATE users SET username = %s WHERE id = %s",(new_username,user_id))
        now = datetime.now(timezone.utc).strftime("%m-%d %H:%M")
        if data[1] == "admin":
            cursor.execute("INSERT INTO admin_logs(admin_id,action,target_type,target_id,created_at) VALUES(%s,%s,%s,%s,%s)",
                            (user_id,f"Change username to {new_username}",data[1],user_id,now))
        else:
            cursor.execute("INSERT INTO user_logs(user_id,action,target_type,created_at) VALUES(%s,%s,%s,%s)",
                            (user_id,f"Change username to {new_username}",data[1],now))
        conn.commit()
        return {"message": "username изменен"}
    except HTTPException:
        conn.rollback()
        raise
    except Exception:
        conn.rollback()
        raise HTTPException(status_code=400)
    finally:
        conn.close()    
