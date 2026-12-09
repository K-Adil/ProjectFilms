from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.security import OAuth2PasswordBearer
from fastapi.security import OAuth2PasswordRequestForm
from pwdlib import PasswordHash
from datetime import datetime, timezone
from schemas import LoginRequest, RegisterRequest, CommentPost, AdminCreater, InsertNewMovie, WatchProgress
from classim import Login, Register, CreateUserAdmin, BanUser, WatchLogsAdmin, WatchLogsUsers, ChangeRole, AdminVerify, SuperAdminVerify, DeleteMovie, DeleteCommentUser, InsertNewMovies, RatingsMovie, FavMovie, NotFavMovie, Statistic, InsertGenresToMovie
import os
from bd import get_connection, create_table
from autification import GetCurrectUser, LogOut


SECRET_KEY = os.environ["JWT_SECRET_KEY"]
ALGORITHM = "HS256"
password_hash = PasswordHash.recommended()

app = FastAPI()
app.mount("/static",StaticFiles(directory="static"),name="static")
templates = Jinja2Templates(directory="templates")
oauth2 = OAuth2PasswordBearer(tokenUrl="/token")

create_table()

@app.post("/token")
def LoginSwagger(form_data: OAuth2PasswordRequestForm = Depends()):
    return Login(form_data.username, form_data.password)

@app.get("/")
def Home(request: Request):
    return templates.TemplateResponse(request=request,name="index.html",context={})

@app.get("/profile")
def Profile(current_user: dict = Depends(GetCurrectUser)):
    return{"user_id": current_user["id"],"username":current_user["username"],"role": current_user["role"],"message": "Вы успешно авторизованы"}

@app.post("/login")
def LoginRoute(data: LoginRequest):
    try:
        return Login(data.username, data.password)
    except ValueError as e:
        raise HTTPException(status_code=401,detail=str(e))

@app.post("/logout")
def LoginOutt(token: str = Depends(oauth2),user=Depends(GetCurrectUser)):
    try:
        return LogOut(token,user)
    except Exception as e:
        raise HTTPException(status_code=401,detail=str(e))
    
@app.post("/register")
def RegisterRoute(data: RegisterRequest):
    try:
        return Register(data.email,data.username,data.password)
    except ValueError as e:
        raise HTTPException(status_code=401,detail=str(e))

@app.get("/movies/search")
def SearchFilms(title: str):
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

@app.get("/movies/filter")
def FilterFilms(year:int):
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

@app.get("/movies/sort")
def SortFilms(sort:str):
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

@app.get("/movies")
def Pagination(page:int, limit:int = 10):
    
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

@app.get("/movies/catalog")
def CatalogFilms(title: str = None,year: int = None,sort: str = "asc",page: int = 1,limit: int = 10, genre_id: int = None):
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
            conditions.append("EXISTS (SELECT 1 FROM movies_genres mg WHERE mg.movie_id = movies.id AND mg.genre_id = %s)")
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


@app.post("/movies/{movie_id}/comment")
def PostComment(movie_id:int,text:CommentPost, current_user: dict = Depends(GetCurrectUser)):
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


@app.patch("/admin/users/{user_id}/ban")
def BanUserss(user_id:int, admin=Depends(AdminVerify)):
    if admin is None:
        raise HTTPException(status_code=403)
    try:
        return BanUser(admin["id"],user_id)
    except Exception as s:
        raise s

@app.patch("/admin/users/{user_id}/chande_role")
def ChangeUserss(user_id:int,role:str, admin=Depends(SuperAdminVerify)):
    if admin is None:
        raise HTTPException(status_code=403)
    try:
        return ChangeRole(admin["id"],user_id,role)
    except Exception as s:
        raise s

@app.patch("/admin/movies/{movie_id}/delete")
def DeleteMoviee(movie_id:int, admin=Depends(AdminVerify)):
    if admin is None:
        raise HTTPException(status_code=403)
    try:
        return DeleteMovie(admin["id"],movie_id)
    except Exception as s:
        raise s

@app.patch("/admin/movies/comment/delete")
def DeleteComments(comment_id:int, admin=Depends(AdminVerify)):
    if admin is None:
        raise HTTPException(status_code=403)
    try:
        return DeleteCommentUser(admin["id"],comment_id)
    except Exception as s:
        raise s

@app.post("/admin/movies/insert")
def PostNewMovie(data:InsertNewMovie, admin=Depends(AdminVerify)):
    if admin is None:
        raise HTTPException(status_code=403)
    try:
        movie = InsertNewMovies(admin["id"],data.title,data.description,data.release_year,data.country,data.duration,data.poster_url,data.video_url) 
        InsertGenresToMovie(movie["id"],data.genres)
        return movie
    except Exception as s:
        raise s

@app.get("/movies/{movie_id}")
def GetMovie(movie_id:int):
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

@app.get("/movie")
def MoviePage(request: Request):
    return templates.TemplateResponse(request=request,name="movie.html",context={})

@app.get("/admin/users/watchlogs")
def WatchAdminLogs(admin=Depends(AdminVerify)):
    if admin is None:
        raise HTTPException(status_code=403)
    try:
        return WatchLogsUsers(admin["id"])
    except Exception as s:
        raise s

@app.get("/admin/users/adminwatchlogs")
def WatchSuperAdminLogs(admin=Depends(SuperAdminVerify)):
    if admin is None:
        raise HTTPException(status_code=403)
    try:
        return WatchLogsAdmin(admin["id"])
    except Exception as s:
        raise s

@app.patch("/admin/users/create")
def NewAdmin(admin_data:AdminCreater, admin=Depends(SuperAdminVerify)):
    if admin is None:
        raise HTTPException(status_code=403)
    try:
        return CreateUserAdmin(admin["id"],admin_data.username,admin_data.password,admin_data.email)
    except Exception as s:
        raise s

@app.patch("/movies/{movie_id}/fav")
def FavorMovie(movie_id:int, current_user: dict = Depends(GetCurrectUser)):
    if current_user is None:
        raise HTTPException(status_code=401)
    try:
        return FavMovie(current_user["id"],movie_id)
    except Exception as s:
        raise s

@app.patch("/movies/{movie_id}/notfav")
def NotFavorMovie(movie_id:int, current_user: dict = Depends(GetCurrectUser)):
    if current_user is None:
        raise HTTPException(status_code=401)
    try:
        return NotFavMovie(current_user["id"],movie_id)
    except Exception as s:
        raise s

@app.patch("/movies/{movie_id}/rating")
def RatingMoviess(movie_id:int,rating:int, current_user: dict = Depends(GetCurrectUser)):
    if current_user is None:
        raise HTTPException(status_code=401)
    try:
        return RatingsMovie(current_user["id"],movie_id,rating)
    except Exception as s:
        raise s

@app.get("/account")
def AccountPage(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="account.html",
        context={}
    )


@app.get("/admin")
def AdminPage(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="admin.html",
        context={}
    )


@app.get("/movies/{id}/comments")
def CommentView(id:int):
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

@app.get("/me/{collection}")
def Collection(collection:str,user: dict = Depends(GetCurrectUser)):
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

@app.get("/admin/users/list")
def UserListAll(data = Depends(AdminVerify)):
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

@app.get("/admin/comments/list")
def CommentsListAll(data = Depends(AdminVerify)):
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

@app.get("/me/history/{movie_id}")
def GetProgress(movie_id: int,user=Depends(GetCurrectUser)):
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

@app.put("/me/history/{movie_id}")
def PutProgress(movie_id: int , data: WatchProgress, user = Depends(GetCurrectUser)):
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

@app.get("/movies/{movie_id}/genres")
def GetGenres(movie_id:int):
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
@app.get("/genres")
def GetAllGenres():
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

@app.patch("/admin/movies/{movie_id}/edit")
def EditMoviePatch(movie_id:int, data: InsertNewMovie ,admin = Depends(AdminVerify)):
    if data.duration <=0 or data.release_year<=1700 or data.release_year>2050:
        raise HTTPException(status_code=422)
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("UPDATE movies SET title = %s, description = %s, release_year=%s,country=%s,duration=%s,video_url=%s,poster_url=%s WHERE id = %s RETURNING id",
                       (data.title,data.description,data.release_year,data.country,data.duration,data.video_url,data.poster_url, movie_id))
        cursor.execute("UPDATE movies_genres SET genre_id = %s")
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



