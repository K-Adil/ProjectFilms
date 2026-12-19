from fastapi import HTTPException
from datetime import datetime, timezone
from database.bd import get_connection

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
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("INSERT INTO admin_logs(admin_id,action,target_type,target_id,created_at) VALUES(%s,%s,%s,%s,%s)",
                    (admin,"Delete movie","movie",movie_id,now))
        conn.commit()
        return{"message":"Фильм удален","id":movie_id}
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def InsertNewMovies(admin,title,description,release_year,country,duration,poster_url,video_url,genre_id:list[int]):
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
        datanow = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("INSERT INTO movies(title, description, release_year, country,duration, created_at,poster_url,video_url) VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id",
                       (title,description,release_year,country,duration,datanow,poster_url,video_url))
        movie_id = cursor.fetchone()[0]
        for genre in set(genre_id):
            cursor.execute("SELECT id FROM genres WHERE id = %s",(genre,))
            if cursor.fetchone() is None:
                raise HTTPException(status_code=404)
            cursor.execute("INSERT INTO movies_genres(movie_id,genre_id) VALUES(%s,%s)",(movie_id,genre))
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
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

def Statistic(movie_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT r.rating, u.role FROM ratings r JOIN users u ON u.id = r.user_id WHERE r.movie_id = %s",(movie_id,))
        ratings = cursor.fetchall()
        if not ratings:
            return {"avg_rating":0,"users":0}
        i=0
        count = 0
        total_count = 0
        for rating,role in ratings:
            if role == "critic":
                count=10
            else:
                count=1
            i+=rating*count
            total_count+=count
        avgrating = i/total_count
        return {"avg_rating":round(avgrating,1),"users":len(ratings)}
    except Exception:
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
        conn.commit()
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
        if "genre_ids" in data.model_fields_set:
            for genre_id in set(data.genre_ids):
                cursor.execute("SELECT id FROM genres WHERE id = %s",(genre_id,))
                if cursor.fetchone() is None:
                    raise HTTPException(status_code=404,detail="Жанр не найден")
            cursor.execute("DELETE FROM movies_genres WHERE movie_id = %s",(movie_id,))
            for genre_id in set(data.genre_ids):
                cursor.execute("INSERT INTO movies_genres(movie_id, genre_id) VALUES (%s, %s)", (movie_id, genre_id))
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("INSERT INTO admin_logs(admin_id,action,target_type,target_id,created_at) VALUES(%s,%s,%s,%s,%s)",
                       (admin["id"],"update","movies",movie_id,now))
        conn.commit()
        return {"message":"Фильма обновлен","id":movie_id}
    except Exception:
        conn.rollback()
        raise 
    finally:
        conn.close()