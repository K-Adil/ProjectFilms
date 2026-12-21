import psycopg2
from core.config import host,port,database,user,password

def get_connection():
    conn = psycopg2.connect(host = host, port = port, database = database, user=user, password =password)
    return conn

def create_table():
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS users(
            id SERIAL PRIMARY KEY,
            email TEXT UNIQUE,
            username TEXT UNIQUE,
            password TEXT NOT NULL,
            role TEXT NOT NULL,
            created_at TEXT,
            ban BOOLEAN NOT NULL)""")
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS movies(
            id SERIAL PRIMARY KEY ,
            title TEXT NOT NULL,
            description TEXT,
            release_year INTEGER,
            country TEXT,
            duration INTEGER,
            created_at TEXT,
            poster_url TEXT,
            video_url TEXT)""")
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS genres(
            id SERIAL PRIMARY KEY,
            name TEXT UNIQUE NOT NULL)""")
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS movies_genres(
            id SERIAL PRIMARY KEY,
            movie_id INTEGER REFERENCES movies(id) ON DELETE CASCADE,
            genre_id INTEGER REFERENCES genres(id) ON DELETE CASCADE,
            UNIQUE(movie_id, genre_id))""")
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS comments(
            id SERIAL PRIMARY KEY,
            user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
            movie_id INTEGER REFERENCES movies(id) ON DELETE CASCADE,
            text TEXT,
            created_at TEXT)""")
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS ratings(
            id SERIAL PRIMARY KEY ,
            user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
            movie_id INTEGER REFERENCES movies(id) ON DELETE CASCADE,
            rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 10),
            created_at TEXT,
            UNIQUE(user_id, movie_id))""")
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS favorites(
            id SERIAL PRIMARY KEY ,
            user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
            movie_id INTEGER REFERENCES movies(id) ON DELETE CASCADE,
            created_at TEXT,
            UNIQUE(user_id, movie_id))""")
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS notfavorites(
            id SERIAL PRIMARY KEY ,
            user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
            movie_id INTEGER REFERENCES movies(id) ON DELETE CASCADE,
            created_at TEXT,
            UNIQUE(user_id, movie_id))""")
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS watch_history(
            id SERIAL PRIMARY KEY ,
            user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
            movie_id INTEGER REFERENCES movies(id) ON DELETE CASCADE,
            watched_at TEXT,
            progress INTEGER,
            UNIQUE(user_id, movie_id))""")
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS admin_logs(
            id SERIAL PRIMARY KEY ,
            admin_id INTEGER REFERENCES users(id),
            action TEXT,
            target_type TEXT,
            target_id INTEGER,
            created_at TEXT)""")
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_logs(
            id SERIAL PRIMARY KEY,
            user_id INTEGER REFERENCES users(id),
            action TEXT,
            target_type TEXT,
            created_at TEXT)""")
        cursor.execute("""CREATE TABLE IF NOT EXISTS token_black( 
            id SERIAL PRIMARY KEY,
            token TEXT UNIQUE NOT NULL,
            time_exp TEXT NOT NULL)""")
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS comments_reaction(
            id SERIAL PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            comment_id INTEGER NOT NULL REFERENCES comments(id) ON DELETE CASCADE,
            reaction INT NOT NULL CHECK (reaction IN (1 , -1)),
            UNIQUE(user_id,comment_id))""")
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS report_comment(
            id SERIAL PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            comment_id INTEGER NOT NULL REFERENCES comments(id) ON DELETE CASCADE,
            UNIQUE(user_id,comment_id))""")
        
        conn.commit()
    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


