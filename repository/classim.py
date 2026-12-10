from fastapi import HTTPException, Depends
from datetime import datetime, timezone
from database.bd import get_connection
from core.autification import GetCurrectUser, CreateAccessToken
from pwdlib import PasswordHash

password_hash = PasswordHash.recommended()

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
            now = datetime.now(timezone.utc).isoformat()
            cursor.execute("INSERT INTO user_logs(user_id,action,target_type,created_at) VALUES(%s,%s,%s,%s)",
                       (ishave[0],"Login",ishave[2],now))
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
    now = datetime.now(timezone.utc).isoformat()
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
        datanow = datetime.now(timezone.utc).isoformat()
        cursor.execute("INSERT INTO users(username, email, password, role,ban, created_at) VALUES (%s,%s,%s,%s,%s,%s) RETURNING id",(fullname,email,hashed_password,"admin",False,datanow))
        user_id = cursor.fetchone()[0]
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
        now = datetime.now(timezone.utc).isoformat()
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

def WatchLogsAdmin(admin_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT role FROM users WHERE id = %s",(admin_id,))
        ishave = cursor.fetchone()
        if ishave is None:
            raise HTTPException(status_code=401, detail="Такого id не существует")
        if ishave[0] not in ("super_admin","admin"):
            raise HTTPException(status_code=401, detail="У вас нет прав")
        cursor.execute("SELECT * FROM admin_logs")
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
        cursor.execute("SELECT * FROM user_logs")
        log = cursor.fetchall()
        return[{"user_id": x[1], "action": x[2], "target_type" : x[3], "created_at": x[4]} for x in log]
    except:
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
            if role not in ("user","admin"):
                raise HTTPException(status_code=401, detail="Нельзя делать еще одного супер админа")
        else:
            raise HTTPException(status_code=401, detail="У вас нет прав")
        if ishave[1] == role:
            raise HTTPException(status_code=401, detail="У пользователя уже такая роль")
        cursor.execute("UPDATE users SET role = %s WHERE id = %s",(role,user_id))
        now = datetime.now(timezone.utc).isoformat()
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

    
def DeleteMovie(admin,movie_id):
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

        cursor.execute("SELECT id from movies where id = %s",(movie_id,))
        ishave = cursor.fetchone()
        if ishave is None:
            raise HTTPException(status_code=404)
        cursor.execute("DELETE FROM movies WHERE id = %s",(movie_id,))
        now = datetime.now(timezone.utc).isoformat()
        cursor.execute("INSERT INTO admin_logs(admin_id,action,target_type,target_id,created_at) VALUES(%s,%s,%s,%s,%s)",
                    (admin,"Delete movie","movie",movie_id,now))
        conn.commit()
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def DeleteCommentUser(admin,comment_id):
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
        
        cursor.execute("SELECT id from comments where id = %s",(comment_id,))
        ishave = cursor.fetchone()
        if ishave is None:
            raise HTTPException(status_code=404)
                
        now = datetime.now(timezone.utc).isoformat()
        cursor.execute("DELETE from comments WHERE id = %s",(comment_id))

        cursor.execute("INSERT INTO admin_logs(admin_id,action,target_type,target_id,created_at) VALUES(%s,%s,%s,%s,%s)",
                       (admin,"delete","comment",comment_id,now))
        conn.commit()
        return {"message": "Комментарий удален"}

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def InsertNewMovies(admin,title,description,release_year,country,duration,poster_url,video_url):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM movies WHERE title = %s",(title,))
        ishave = cursor.fetchone()
        cursor.execute("SELECT role FROM users WHERE id = %s",(admin,))
        admin_data = cursor.fetchone()
        if admin_data is None or admin_data[0] not in ("admin","super_admin"):
            raise HTTPException(status_code=401, detail="Недостаточно прав")
        if ishave is not None:
            raise HTTPException(status_code=401, detail="Такой фильм уже существует")
        datanow = datetime.now(timezone.utc).isoformat()
        cursor.execute("INSERT INTO movies(title, description, release_year, country,duration, created_at,poster_url,video_url) VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id",
                       (title,description,release_year,country,duration,datanow,poster_url,video_url))
        movie_id = cursor.fetchone()[0]
        now = datetime.now(timezone.utc).isoformat()
        cursor.execute("INSERT INTO admin_logs(admin_id,action,target_type,target_id,created_at) VALUES(%s,%s,%s,%s,%s)",
                       (admin,"insert","movie",movie_id,now))
        conn.commit()
        return {
            "id": movie_id,
            "title": title,
            "description": description,
            "created_at": datanow,
            "country": country,
            "message": "success"
        }
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def RatingsMovie(user_id,movie_id,rating):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM movies WHERE id = %s",(movie_id,))
        ishave = cursor.fetchone()
        cursor.execute("SELECT role FROM users WHERE id = %s",(user_id,))
        user_data = cursor.fetchone()
        if user_data is None:
            raise HTTPException(status_code=404, detail="Такого юзера нет")
        if ishave is None:
            raise HTTPException(status_code=401, detail="Такого фильма нет")
        datanow = datetime.now(timezone.utc).isoformat()
        cursor.execute("INSERT INTO ratings(user_id, movie_id, rating, created_at) VALUES (%s,%s,%s,%s) ON CONFLICT (user_id,movie_id) DO UPDATE SET rating = EXCLUDED.rating RETURNING id",
                       (user_id,movie_id,rating,datanow))
        id = cursor.fetchone()[0]
        now = datetime.now(timezone.utc).isoformat()
        cursor.execute("INSERT INTO user_logs(user_id,action,target_type,created_at) VALUES(%s,%s,%s,%s)",
                       (user_id,"Rating","user",now))
        conn.commit()
        return {
            "id": id,
            "user_id": user_id,
            "movie_id": movie_id,
            "created_at": datanow,
            "rating": rating
        }
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def FavMovie(user_id,movie_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM movies WHERE id = %s",(movie_id,))
        ishave = cursor.fetchone()
        cursor.execute("SELECT role FROM users WHERE id = %s",(user_id,))
        user_data = cursor.fetchone()
        if user_data is None:
            raise HTTPException(status_code=404, detail="Такого юзера нет")
        if ishave is None:
            raise HTTPException(status_code=401, detail="Такого фильма нет")
        cursor.execute("SELECT id FROM notfavorites WHERE user_id = %s AND movie_id = %s",(user_id,movie_id))
        isfav = cursor.fetchone()
        if isfav is not None:
            cursor.execute("DELETE FROM notfavorites WHERE user_id = %s AND movie_id = %s",(user_id,movie_id))
        datanow = datetime.now(timezone.utc).isoformat()
        cursor.execute("INSERT INTO favorites(user_id, movie_id, created_at) VALUES (%s,%s,%s) ON CONFLICT (user_id, movie_id) DO UPDATE SET created_at = EXCLUDED.created_at RETURNING id ",
                       (user_id,movie_id,datanow))
        id = cursor.fetchone()[0]
        now = datetime.now(timezone.utc).isoformat()
        cursor.execute("INSERT INTO user_logs(user_id,action,target_type,created_at) VALUES(%s,%s,%s,%s)",
                       (user_id,"fav","user",now))
        conn.commit()
        return {
            "id": id,
            "user_id": user_id,
            "movie_id": movie_id,
            "created_at": datanow,
        }
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def NotFavMovie(user_id,movie_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM movies WHERE id = %s",(movie_id,))
        ishave = cursor.fetchone()
        cursor.execute("SELECT role FROM users WHERE id = %s",(user_id,))
        user_data = cursor.fetchone()
        if user_data is None:
            raise HTTPException(status_code=404, detail="Такого юзера нет")
        if ishave is None:
            raise HTTPException(status_code=401, detail="Такого фильма нет")
        cursor.execute("SELECT id FROM favorites WHERE user_id = %s AND movie_id = %s",(user_id,movie_id))
        isfav = cursor.fetchone()
        if isfav is not None:
            cursor.execute("DELETE FROM favorites WHERE user_id = %s AND movie_id = %s",(user_id,movie_id))
        datanow = datetime.now(timezone.utc).isoformat()
        cursor.execute("INSERT INTO notfavorites(user_id, movie_id, created_at) VALUES (%s,%s,%s) ON CONFLICT (user_id, movie_id) DO UPDATE SET created_at = EXCLUDED.created_at RETURNING id",
                       (user_id,movie_id,datanow))
        id = cursor.fetchone()[0]
        now = datetime.now(timezone.utc).isoformat()
        cursor.execute("INSERT INTO user_logs(user_id,action,target_type,created_at) VALUES(%s,%s,%s,%s)",
                       (user_id,"notfav","user",now))
        conn.commit()
        return {
            "id": id,
            "user_id": user_id,
            "movie_id": movie_id,
            "created_at": datanow,
        }
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def Statistic(movie_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT rating FROM ratings WHERE movie_id = %s",(movie_id,))
        ratings = cursor.fetchall()
        if not ratings:
            return {"avg_rating":0,"users":0}
        i=0
        count = 0
        for rating in ratings:
            i+=rating[0]
            count+=1
        avgrating = i/count
        return {"avg_rating":round(avgrating,1),"users":count}
    except Exception:
        raise HTTPException(status_code=400)
    finally:
        conn.close()


def InsertGenresToMovie(movie_id,genres:list):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM movies WHERE id = %s",(movie_id,))
        ishave = cursor.fetchone()
        if ishave is None:
            raise HTTPException(status_code=404)
        for genre in genres:
            cursor.execute("INSERT INTO movies_genres(movie_id,genre_id) VALUES(%s,%s)",(movie_id,genre))
        conn.commit()
    except HTTPException:
        conn.rollback()
        raise HTTPException(status_code=400)
    except Exception:
        conn.rollback()
        raise HTTPException(status_code=401)
    finally:
        conn.close()

def SearchFilm(title):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        patt = f"%{title}%"
        cursor.execute("SELECT id,title FROM movies WHERE title ILIKE %s",(patt,))
        movies = cursor.fetchall()
        return[{"id":x[0],"title":x[1]}for x in movies]
    except:
        raise
    finally:
        conn.close()

def FilterFilms(year):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id, title, release_year FROM movies WHERE release_year = %s",(year,))
        filtres = cursor.fetchall()
        return[{"id":x[0],"title":x[1],"release_year":x[2]}for x in filtres]
    except:
        raise
    finally:
        conn.close()

def SortFilms(sort):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        sort = sort.lower()
        if sort == "desc":
            cursor.execute("SELECT id, title, release_year FROM movies ORDER BY release_year DESC")
            sorted = cursor.fetchall()
            return [{"id":x[0],"title":x[1],"release_year":x[2]}for x in sorted]
        elif sort == "asc":
            cursor.execute("SELECT id, title, release_year FROM movies ORDER BY release_year ASC")
            sorted = cursor.fetchall()
            return [{"id":x[0],"title":x[1],"release_year":x[2]}for x in sorted]
        else:
            raise HTTPException(status_code=400)
    except:
        raise
    finally:
        conn.close()

def Pagination(page, limit):   
    if page < 1 or limit < 1:
        raise HTTPException(status_code=400)
    conn = get_connection()
    try:
        cursor = conn.cursor()
        limiter = (page-1)*limit
        cursor.execute("SELECT id, title, release_year FROM movies ORDER BY id LIMIT %s OFFSET %s",(limit,limiter))
        pagin = cursor.fetchall()
        return [{"id":x[0],"title":x[1],"release_year":x[2]}for x in pagin]
    except:
        raise
    finally:
        conn.close()

def CatalogFilms(title,year,sort,page,limit, genre_id):
    if page < 1 or limit < 1:
        raise HTTPException(status_code=400)
    conn = get_connection()
    try:
        cursor = conn.cursor()
        conditions = []
        params = []
        if title is not None:
            conditions.append("title ILIKE %s")
            params.append(f"%{title}%")

        if year is not None:
            conditions.append("release_year = %s")
            params.append(year)

        if genre_id is not None:
            conditions.append("EXISTS (SELECT id FROM movies_genres mg WHERE mg.movie_id = movies.id AND mg.genre_id = %s)")
            params.append(genre_id)
        where = ""
        if conditions:
            where = " WHERE " + " AND ".join(conditions)

        if sort.lower() == "asc":
            order = "ASC "

        elif sort.lower() == "desc":
            order = "DESC "

        else:
            raise HTTPException(status_code=400, detail="Invalid sort")
        limiter = (page - 1) * limit
        sql = f"SELECT id, title, release_year,country,poster_url FROM movies {where} ORDER BY release_year {order} LIMIT %s OFFSET %s"
        params.extend([limit, limiter])
        cursor.execute(sql, tuple(params))
        movies = cursor.fetchall()
        return[{"id": x[0],"title": x[1],"release_year": x[2],"country":x[3],"poster_url":x[4]}for x in movies]
    
    finally:
        conn.close()

def PostComment(movie_id,text,current_user):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("INSERT INTO comments(user_id,movie_id,text,created_at) VALUES (%s,%s,%s,%s) RETURNING id",(current_user["id"],movie_id,text.text,datetime.now(timezone.utc)))
        comment_id = cursor.fetchone()[0]
        now = datetime.now(timezone.utc).isoformat()
        cursor.execute("INSERT INTO user_logs(user_id,action,target_type,created_at) VALUES(%s,%s,%s,%s)",
                       (current_user["id"],"сomment","user",now))
        conn.commit()
        return{"id":comment_id,"movie_id":movie_id,"text":text.text}

    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def ShowMovie(movie_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id, title, description, release_year,country, duration, poster_url, video_url FROM movies WHERE id = %s", (movie_id,))
        movie = cursor.fetchone()
        cursor.execute("SELECT g.name FROM genres g JOIN movies_genres m ON m.genre_id = g.id WHERE m.movie_id = %s",(movie_id,))
        genre = cursor.fetchall()
        if movie is None:
            raise HTTPException(status_code=404,detail="Фильм не найден")
        rating = Statistic(movie_id)
        return {"id": movie[0],
                "title": movie[1],
                "description": movie[2],
                "release_year": movie[3],
                "country": movie[4],
                "duration": movie[5],
                "poster_url": movie[6],
                "video_url": movie[7],
                "avg":rating["avg_rating"],
                "users_ratings":rating["users"],
                "genres":[g[0] for g in genre]}

    finally:
        conn.close()

def CommentView(id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT c.id,c.text,c.created_at,u.username FROM comments c JOIN users u ON u.id = c.user_id WHERE movie_id = %s ORDER BY c.id DESC",(id,))
        comments = cursor.fetchall()
        return [{"id":i[0],"text":i[1],"created_at":i[2],"username":i[3]} for i in comments]
    except Exception:
        raise HTTPException(status_code=403)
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

def CommentsListAll():
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT c.id,m.title,u.username,c.text,c.created_at FROM comments c JOIN users u ON u.id = c.user_id JOIN movies m ON m.id = c.movie_id")
        users = cursor.fetchall()
        return [{"id":i[0],"movie_title":i[1],"username":i[2],"text":i[3],"created_at":i[4]} for i in users]
    except Exception:
        raise HTTPException(status_code=400)
    finally:
        conn.close()

def select_progress(movie_id,user):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT progress FROM watch_history WHERE user_id = %s AND movie_id = %s", (user["id"], movie_id))
        progress = cursor.fetchone()
        return { "progress": progress[0] if progress else 0 }
    except Exception:
        raise HTTPException(status_code=400)
    finally:
        conn.close()

def progress_insert(movie_id, data, user):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM movies WHERE id = %s",(movie_id,))
        ishave = cursor.fetchone()
        if ishave is None:
            raise HTTPException(status_code=404, detail="фильм не найден")
        now = datetime.now(timezone.utc).isoformat()
        cursor.execute("INSERT INTO watch_history(user_id,movie_id,watched_at,progress) VALUES (%s,%s,%s,%s) ON CONFLICT (user_id,movie_id) DO UPDATE SET progress=GREATEST(watch_history.progress,EXCLUDED.progress),watched_at=EXCLUDED.watched_at RETURNING progress", (user["id"], movie_id, now, data.progress))
        progress = cursor.fetchone()[0]
        conn.commit()
        return {"progress": progress}
    except Exception:
        conn.rollback()
        raise HTTPException(status_code=400)
    except HTTPException:
        conn.rollback()
        raise HTTPException(status_code=400)
    finally:
        conn.close()

def select_genres(movie_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM movies WHERE id = %s",(movie_id,))
        ishave = cursor.fetchone()
        if ishave is None:
            raise HTTPException(status_code=404)
        cursor.execute("SELECT g.id, g.name FROM movies_genres mg JOIN genres g ON g.id = mg.genre_id WHERE mg.movie_id = %s",(movie_id,))
        genres = cursor.fetchall()
        return[{"id":i[0],"name":i[1]} for i in genres]
    except Exception:
        raise HTTPException(status_code=401)
    finally:
        conn.close()

def select_all_genres():
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id, name FROM genres")
        genres = cursor.fetchall()
        return [{"id":i[0],"name":i[1]}for i in genres]
    except Exception:
        raise HTTPException(status_code=400)
    finally:
        conn.close()

def update_movies(movie_id, data ,admin):
    if data.duration <=0 or data.release_year<=1700 or data.release_year>2050:
        raise HTTPException(status_code=422)
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("UPDATE movies SET title = %s, description = %s, release_year=%s,country=%s,duration=%s,video_url=%s,poster_url=%s WHERE id = %s RETURNING id",
                       (data.title,data.description,data.release_year,data.country,data.duration,data.video_url,data.poster_url, movie_id))
        
        ishave = cursor.fetchone()
        if ishave is None:
            raise HTTPException(status_code=404, detail="Фильм не найден")
        now = datetime.now(timezone.utc).isoformat()
        cursor.execute("INSERT INTO admin_logs(admin_id,action,target_type,target_id,created_at) VALUES(%s,%s,%s,%s,%s)",
                       (admin["id"],"edit","movie",movie_id,now))
        conn.commit()
        return {"message":"Фильма обновлен","id":movie_id}
    except Exception:
        conn.rollback()
        raise HTTPException(status_code=404)
    except HTTPException:
        conn.rollback()
        raise HTTPException(status_code=400)
    finally:
        conn.close()