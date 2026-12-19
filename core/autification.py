from fastapi import HTTPException, Depends
from fastapi.security import OAuth2PasswordBearer
from datetime import datetime, timedelta, timezone
import jwt
from database.bd import get_connection
from core.config import SECRET_KEY,ALGORITHM,password_hash

oauth2 = OAuth2PasswordBearer(tokenUrl="/token")
def CreateAccessToken(user_id, role):
    expire = datetime.now(timezone.utc) + timedelta(minutes=180)
    payload ={"sub": str(user_id),"role": role,"exp":expire}
    token = jwt.encode(payload, SECRET_KEY,algorithm=ALGORITHM)
    return token

def GetCurrectUser(token: str = Depends(oauth2)):
    try:
        payload = jwt.decode(token,SECRET_KEY,algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401)
        user_id = int(user_id)
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Токен просрочен")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Недействительный токен")
    except (ValueError, TypeError):
        raise HTTPException(status_code=401)
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM token_black WHERE token = %s",(token,))
        isblack = cursor.fetchone()
        if isblack is not None:
            raise HTTPException(status_code=401)
        cursor.execute("SELECT id, username, email, role, ban FROM users WHERE id = %s",(user_id,))
        ishave = cursor.fetchone()
        if ishave is None:
            raise HTTPException(status_code=400)
        if ishave[4]:
            raise HTTPException(status_code=403)
        
        return {"id":ishave[0],
                "username":ishave[1],
                "email":ishave[2],
                "role":ishave[3],
                "ban":ishave[4]}
    except ValueError:
        raise HTTPException(status_code=400)
    finally:
        conn.close()

def LogOut(token,user):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        payload = jwt.decode(token,SECRET_KEY,algorithms=[ALGORITHM])
        expire = datetime.fromtimestamp(payload["exp"],timezone.utc)
        cursor.execute("INSERT INTO token_black(token,time_exp) VALUES (%s,%s)",(token,expire))
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        if user["role"] in ("super_admin","admin"):
            cursor.execute("INSERT INTO admin_logs(admin_id,action,target_type,target_id,created_at) VALUES(%s,%s,%s,%s,%s)",
                        (user["id"],"LogOut","account",user["id"],now))
        else:
            cursor.execute("INSERT INTO user_logs(user_id,action,target_type,created_at) VALUES(%s,%s,%s,%s)",
                        (user["id"],"LogOut","account",now))
        conn.commit()
        return{"message":"Вы вышли"}
    except jwt.ExpiredSignatureError:
        conn.rollback()
        raise HTTPException(status_code=401, detail="токен просрочен")
    except jwt.InvalidTokenError:
        conn.rollback()
        raise HTTPException(status_code=401, detail="Недействительный токен")
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def AdminVerify(user=Depends(GetCurrectUser)):
    if user["role"] in ("admin","super_admin"):
        return user
    else:
        raise HTTPException(status_code=403)
    
def SuperAdminVerify(user=Depends(GetCurrectUser)):
    if user["role"] == "super_admin":
        return user
    else:
        raise HTTPException(status_code=403)

def Login(username,password):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id, email, role,ban,password FROM users WHERE username = %s",(username,))
        ishave = cursor.fetchone()
        if ishave is None:
            raise HTTPException(status_code=401, detail="Такого юзера не существует")
        if password_hash.verify(password, ishave[4]):
            if ishave[3]:
                raise HTTPException(status_code=401, detail="Ваш аккаунт заблокирован")
            token = CreateAccessToken(ishave[0],ishave[2])
            now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
            if ishave[2] in ("super_admin","admin"):
                cursor.execute("INSERT INTO admin_logs(admin_id,action,target_type,target_id,created_at) VALUES(%s,%s,%s,%s,%s)",
                        (ishave[0],"Login","account",ishave[0],now))
            else:
                cursor.execute("INSERT INTO user_logs(user_id,action,target_type,created_at) VALUES(%s,%s,%s,%s)",
                        (ishave[0],"Login","account",now))
            conn.commit()
            return {
                "id": ishave[0],
                "email": ishave[1],
                "username": username,
                "role": ishave[2],
                "access_token": token,
                "token_type": "bearer"}
        else:
            raise HTTPException(status_code=401, detail="Неправильный пароль или юзер")
    except:
        conn.rollback()
        raise
    finally:
        conn.close()

def Register(email,username,password):
    conn = get_connection()
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id, email, role FROM users WHERE email = %s or username = %s",(email,username))
        ishave = cursor.fetchone()
        if ishave is not None:
            raise ValueError("Такая почта или имя уже существует")
        hashed_password = password_hash.hash(password)
        
        cursor.execute("INSERT INTO users(email,password,username,role,ban,created_at) VALUES (%s,%s,%s,%s,%s,%s) RETURNING id",(email,hashed_password,username,"user",False,now))
        user_id = cursor.fetchone()[0]

        token = CreateAccessToken(user_id,"user")
        
        cursor.execute("INSERT INTO user_logs(user_id,action,target_type,created_at) VALUES(%s,%s,%s,%s)",
                       (user_id,"Register","user",now))
        conn.commit()
        return {
            "id": user_id,
            "email": email,
            "username": username,
            "role": "user",
            "created_at": now,
            "access_token": token,
            "token_type": "bearer"}
    
    except Exception:
        conn.rollback()
        raise 
    finally:
        conn.close()