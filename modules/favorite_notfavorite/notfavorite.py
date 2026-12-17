from fastapi import HTTPException
from datetime import datetime, timezone
from database.bd import get_connection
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
        datanow = datetime.now(timezone.utc).strftime("%m-%d %H:%M")
        cursor.execute("INSERT INTO notfavorites(user_id, movie_id, created_at) VALUES (%s,%s,%s) ON CONFLICT (user_id, movie_id) DO UPDATE SET created_at = EXCLUDED.created_at RETURNING id",
                       (user_id,movie_id,datanow))
        id = cursor.fetchone()[0]
        now = datetime.now(timezone.utc).strftime("%m-%d %H:%M")
        cursor.execute("INSERT INTO user_logs(user_id,action,target_type,created_at) VALUES(%s,%s,%s,%s)",
                       (user_id,"notfavorite","user",now))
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