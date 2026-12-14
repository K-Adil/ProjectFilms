from fastapi import HTTPException
from datetime import datetime, timezone
from database.bd import get_connection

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


def edit_to_movie_genre(movie_id, data,admin):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM movies WHERE id = %s",(movie_id,))
        ishave = cursor.fetchone()
        if ishave is None:
            raise HTTPException(status_code=404)
        cursor.execute("DELETE FROM movies_genres WHERE movie_id = %s",(movie_id,))
        for genre in set(data.genres):
            cursor.execute("INSERT INTO movies_genres(genre_id,movie_id) VALUES(%s,%s)",(genre,movie_id))
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("INSERT INTO admin_logs(admin_id,action,target_type,target_id,created_at) VALUES(%s,%s,%s,%s,%s)",
                       (admin["id"],"insert","genres",movie_id,now))
        conn.commit()
        return {"movie_id":movie_id, "genres_id":data.genres, "message": "success"}
    except Exception:
        conn.rollback()
        raise HTTPException(status_code=404)
    except HTTPException:
        conn.rollback()
        raise HTTPException(status_code=400)
    finally:
        conn.close()

def insert_genre(data,admin):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("INSERT INTO genres(name) VALUES(%s) RETURNING id",(data.name,))
        id = cursor.fetchone()[0]
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("INSERT INTO admin_logs(admin_id,action,target_type,target_id,created_at) VALUES(%s,%s,%s,%s,%s)",
                       (admin["id"],"insert","genre",id,now))
        conn.commit()

        return {"message":"success"}
    except Exception:
        conn.rollback()
        raise HTTPException(status_code=404)
    except HTTPException:
        conn.rollback()
        raise HTTPException(status_code=400)
    finally:
        conn.close()

def delete_genres(id,admin):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM genres WHERE id = %s",(id,))
        ishave = cursor.fetchone()
        if ishave is None:
            raise HTTPException(status_code=404)
        cursor.execute("DELETE FROM genres WHERE id = %s",(id,))
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("INSERT INTO admin_logs(admin_id,action,target_type,target_id,created_at) VALUES(%s,%s,%s,%s,%s)",
                       (admin["id"],"delete","genre",id,now))
        conn.commit()
        return {"message":"success"}
    except Exception:
        conn.rollback()
        raise HTTPException(status_code=404)
    except HTTPException:
        conn.rollback()
        raise HTTPException(status_code=400)
    finally:
        conn.close()

def update_genres(id,data,admin):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM movies WHERE id = %s",(id,))
        ishave = cursor.fetchone()
        if ishave is None:
            raise HTTPException(status_code=404)
        cursor.execute("UPDATE genres SET name = %s WHERE id = %s",(data.name,id))
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("INSERT INTO admin_logs(admin_id,action,target_type,target_id,created_at) VALUES(%s,%s,%s,%s,%s)",
                       (admin["id"],"update","genre",id,now))
        conn.commit()
        return {"message":"success"}
    except Exception:
        conn.rollback()
        raise HTTPException(status_code=404)
    except HTTPException:
        conn.rollback()
        raise HTTPException(status_code=400)
    finally:
        conn.close()

def InsertGenresToMovie(movie_id,genres:list,admin):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM movies WHERE id = %s",(movie_id,))
        ishave = cursor.fetchone()
        if ishave is None:
            raise HTTPException(status_code=404)
        for genre in genres:
            cursor.execute("INSERT INTO movies_genres(movie_id,genre_id) VALUES(%s,%s)",(movie_id,genre))
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("INSERT INTO admin_logs(admin_id,action,target_type,target_id,created_at) VALUES(%s,%s,%s,%s,%s)",
                       (admin["id"],"insert","genre to movie",movie_id,now))
        conn.commit()
    except HTTPException:
        conn.rollback()
        raise HTTPException(status_code=400)
    except Exception:
        conn.rollback()
        raise HTTPException(status_code=401)
    finally:
        conn.close()