from fastapi import HTTPException
from datetime import datetime, timezone
from database.bd import get_connection


def RatingsMovie(user_id,movie_id,rating):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM movies WHERE id = %s",(movie_id,))
        ishave = cursor.fetchone()
        cursor.execute("SELECT role FROM users WHERE id = %s",(user_id,))
        user_data = cursor.fetchone()[0]
        if user_data is None:
            raise HTTPException(status_code=404, detail="Такого юзера нет")
        if ishave is None:
            raise HTTPException(status_code=401, detail="Такого фильма нет")
        if user_data == "critic":
            datanow = datetime.now(timezone.utc).strftime("%m-%d %H:%M")
            cursor.execute("INSERT INTO ratings(user_id, movie_id, rating, created_at) VALUES (%s,%s,%s,%s) ON CONFLICT (user_id,movie_id) DO UPDATE SET rating = EXCLUDED.rating RETURNING id",
                        (user_id,movie_id,rating,datanow))
            id = cursor.fetchone()[0]
            now = datetime.now(timezone.utc).strftime("%m-%d %H:%M")
            cursor.execute("INSERT INTO user_logs(user_id,action,target_type,created_at) VALUES(%s,%s,%s,%s)",
                        (user_id,"Rating","critic",now))
            conn.commit()
            return {
                "id": id,
                "user_id": user_id,
                "movie_id": movie_id,
                "created_at": datanow,
                "rating": rating
            }
        datanow = datetime.now(timezone.utc).strftime("%m-%d %H:%M")
        cursor.execute("INSERT INTO ratings(user_id, movie_id, rating, created_at) VALUES (%s,%s,%s,%s) ON CONFLICT (user_id,movie_id) DO UPDATE SET rating = EXCLUDED.rating RETURNING id",
                        (user_id,movie_id,rating,datanow))
        id = cursor.fetchone()[0]
        now = datetime.now(timezone.utc).strftime("%m-%d %H:%M")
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