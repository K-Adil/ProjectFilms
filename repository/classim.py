from fastapi import HTTPException
from datetime import datetime, timezone
from database.bd import get_connection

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

def CatalogFilms(title,year,sort,page,limit, genre_id:list):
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
            for i in genre_id:
                conditions.append("EXISTS (SELECT id FROM movies_genres mg WHERE mg.movie_id = movies.id AND mg.genre_id = %s)")
                params.append(i)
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
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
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


def search_user(user_id=None,username=None):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        sql = "SELECT id,username,email,role,created_at,ban FROM users WHERE 1=1"
        params = []
        if user_id is not None:
            sql += " AND id = %s"
            params.append(user_id)
        if username:
            sql += " AND username ILIKE %s"
            params.append(f"%{username}%")
        cursor.execute(sql,params)
        data = cursor.fetchall()
        return [{"id":i[0],"username":i[1],"email":i[2],"role":i[3],"created_at":i[4],"ban":i[5]} for i in data]
    except Exception:
        raise
    finally:
        conn.close()