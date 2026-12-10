from fastapi import HTTPException, Depends
from fastapi.security import OAuth2PasswordBearer
from datetime import datetime, timedelta, timezone
import jwt
import os
from database.bd import get_connection
SECRET_KEY = os.environ["JWT_SECRET_KEY"]
ALGORITHM = "HS256"
oauth2 = OAuth2PasswordBearer(tokenUrl="/token")
def CreateAccessToken(user_id, role):
    expire = datetime.now(timezone.utc) + timedelta(minutes=30)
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
        conn.commit()
        return{"message":"Вы вышли"}
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Недействительный токен")
    except Exception:
        conn.rollback()
        raise
    except jwt.ExpiredSignatureError:
        conn.rollback()
        raise HTTPException(status_code=401, detail="токен просрочен")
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