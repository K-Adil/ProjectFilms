from fastapi import FastAPI, HTTPException, Depends, Request, Query
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.security import OAuth2PasswordBearer
from fastapi.security import OAuth2PasswordRequestForm
from modules.schemas import LoginRequest, RegisterRequest, CommentPostRequest, AdminCreaterRequest, InsertNewMovieRequest, WatchProgressRequest, UpdateGenresMovieRequest, GenresInsertRequest, ReactionRequest
from repository.classim import SearchFilm, FilterFilms, SortFilms, Pagination, CatalogFilms,Collection,select_progress,progress_insert,search_user
from database.bd import create_table
from core.autification import GetCurrectUser, LogOut, AdminVerify, SuperAdminVerify, Login, Register
from modules.comments.comments import DeleteCommentUser,PostComment,CommentView, CommentsListAll, delete_yourself_comment, show_reactions, add_reaction, delete_reaction, ShowReports,ReportComment
from modules.user.user import BanUser, ChangeRole, UnBanUser
from modules.movies.movie import DeleteMovie, InsertNewMovies, ShowMovie, update_movies
from modules.genre.genre import select_genres,select_all_genres,edit_to_movie_genre,insert_genre,delete_genres,update_genres
from modules.ratings.rating import RatingsMovie
from modules.admin.admin import WatchLogsAdmin, WatchLogsUsers, CreateUserAdmin, UserListAll, get_admin_stast,SearchWatchLogsUsers,SearchWatchLogsAdmin
from modules.favorite_notfavorite.favorite import FavMovie
from modules.favorite_notfavorite.notfavorite import NotFavMovie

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
        raise HTTPException(status_code=400,detail=str(e))

@app.post("/logout")
def LoginOutUser(token: str = Depends(oauth2),user=Depends(GetCurrectUser)):
    try:
        return LogOut(token,user)
    except Exception as e:
        raise HTTPException(status_code=401,detail=str(e))
    
@app.post("/register")
def RegisterRoute(data: RegisterRequest):
    try:
        return Register(data.email,data.username,data.password)
    except ValueError as e:
        raise HTTPException(status_code=400,detail=str(e))

@app.get("/movies/search")
def GetSearchFilms(title: str):
    try:
        return SearchFilm(title)
    except ValueError as e:
        raise HTTPException(status_code=400,detail=str(e))

@app.get("/movies/filter")
def GetFilterFilms(year:int):
    try:
        return FilterFilms(year)
    except ValueError as e:
        raise HTTPException(status_code=400,detail=str(e))
    except HTTPException:
        raise
    
@app.get("/movies/sort")
def GetSortFilms(sort:str):
    try:
        return SortFilms(sort)
    except ValueError as e:
        raise HTTPException(status_code=400,detail=str(e))
    except HTTPException:
        raise

@app.get("/movies")
def GetPagination(page:int, limit:int = 10):   
    try:
        return Pagination(page, limit)
    except ValueError as e:
        raise HTTPException(status_code=400,detail=str(e))
    except HTTPException:
        raise

@app.get("/movies/catalog")
def GetCatalogFilms(title: str = None,year: int = None,sort: str = "asc",page: int = 1,limit: int = 10, genre_id: list[int] | None = Query(default=None)):
    try:
        return CatalogFilms(title,year,sort,page,limit, genre_id)
    except ValueError as e:
        raise HTTPException(status_code=400,detail=str(e))
    except HTTPException:
        raise


@app.post("/movies/{movie_id}/comment")
def GetPostComment(movie_id:int,text:CommentPostRequest, current_user: dict = Depends(GetCurrectUser)):
    try:
        return PostComment(movie_id,text,current_user)
    except ValueError as e:
        raise HTTPException(status_code=400,detail=str(e))
    except HTTPException:
        raise

@app.patch("/admin/users/{user_id}/ban")
def BanUsers(user_id:int, admin=Depends(AdminVerify)):
    if admin is None:
        raise HTTPException(status_code=403)
    try:
        return BanUser(admin["id"],user_id)
    except Exception as s:
        raise s

@app.patch("/admin/users/{user_id}/unban")
def UnBanUsers(user_id:int, admin=Depends(AdminVerify)):
    if admin is None:
        raise HTTPException(status_code=403)
    try:
        return UnBanUser(admin["id"],user_id)
    except Exception as s:
        raise s
    
@app.patch("/admin/users/{user_id}/chande_role")
def ChangeUsersRole(user_id:int,role:str, admin=Depends(SuperAdminVerify)):
    if admin is None:
        raise HTTPException(status_code=403)
    try:
        return ChangeRole(admin["id"],user_id,role)
    except Exception as s:
        raise s
    
@app.delete("/admin/movies/comment/delete")
def DeleteComments(comment_id:int, admin=Depends(AdminVerify)):
    if admin is None:
        raise HTTPException(status_code=403)
    try:
        return DeleteCommentUser(admin["id"],comment_id)
    except Exception as s:
        raise s
    
@app.patch("/admin/movies/{movie_id}/delete")
def DeleteMovies(movie_id:int, admin=Depends(AdminVerify)):
    if admin is None:
        raise HTTPException(status_code=403)
    try:
        return DeleteMovie(admin["id"],movie_id)
    except Exception as s:
        raise s

@app.delete("/movies/{movie_id}/comment/{comment_id}")
def DeleteYourselfComments(movie_id:int,comment_id:int, user=Depends(GetCurrectUser)):
    if user is None:
        raise HTTPException(status_code=403)
    try:
        return delete_yourself_comment(comment_id,user["id"],movie_id,user["role"])
    except Exception as s:
        raise s

@app.post("/admin/movies/insert")
def PostNewMovie(data:InsertNewMovieRequest, admin=Depends(AdminVerify)):
    if admin is None:
        raise HTTPException(status_code=403)
    try:
        movie = InsertNewMovies(admin["id"],data.title,data.description,data.release_year,data.country,data.duration,data.poster_url,data.video_url,data.genre_ids) 
        return movie
    except Exception as s:
        raise s

@app.get("/movies/{movie_id}")
def GetMovie(movie_id:int):
    try:
        return ShowMovie(movie_id)
    except ValueError as e:
        raise HTTPException(status_code=400,detail=str(e))
    except HTTPException:
        raise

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

@app.get("/admin/users/watchlogs/search")
def SearchUsersLogs(user_id:int,admin=Depends(AdminVerify)):
    if admin is None:
        raise HTTPException(status_code=403)
    try:
        return SearchWatchLogsUsers(admin["id"],user_id)
    except Exception as s:
        raise s
    
@app.get("/admin/users/adminwatchlogs/search")
def SearchAdminLogs(user_id:int,admin=Depends(AdminVerify)):
    if admin is None:
        raise HTTPException(status_code=403)
    try:
        return SearchWatchLogsAdmin(admin["id"],user_id)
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
def NewAdmin(admin_data:AdminCreaterRequest, admin=Depends(SuperAdminVerify)):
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
def GetCommentView(id:int):
    try:
        return CommentView(id)
    except ValueError as e:
        raise HTTPException(status_code=400,detail=str(e))
    except HTTPException:
        raise

@app.get("/me/{collection}")
def GetCollection(collection:str,user: dict = Depends(GetCurrectUser)):
    if user is None:
        raise HTTPException(status_code=401)
    try:
        return Collection(collection,user)
    except Exception as s:
        raise s

@app.get("/admin/users/list")
def GetUserListAll(data = Depends(AdminVerify)):
    if data is None:
        raise HTTPException(status_code=403)
    try:
        return UserListAll()
    except Exception as s:
        raise s

@app.get("/admin/comments/list")
def GetCommentsListAll(data = Depends(AdminVerify)):
    if data is None:
        raise HTTPException(status_code=403)
    try:
        return CommentsListAll()
    except Exception as s:
        raise s

@app.get("/me/history/{movie_id}")
def GetProgress(movie_id: int,user=Depends(GetCurrectUser)):
    if user is None:
        raise HTTPException(status_code=401)
    try:
        return select_progress(movie_id,user)
    except Exception as s:
        raise s

@app.put("/me/history/{movie_id}")
def PutProgress(movie_id: int , data: WatchProgressRequest, user = Depends(GetCurrectUser)):
    if user is None:
        raise HTTPException(status_code=401)
    try:
        return progress_insert(movie_id, data, user)
    except Exception as s:
        raise s

@app.get("/movies/{movie_id}/genres")
def GetGenres(movie_id:int):
    try:
        return select_genres(movie_id)
    except ValueError as e:
        raise HTTPException(status_code=400,detail=str(e))
    except HTTPException:
        raise

@app.get("/genres")
def GetAllGenres():
    try:
        return select_all_genres()
    except ValueError as e:
        raise HTTPException(status_code=400,detail=str(e))
    except HTTPException:
        raise

@app.patch("/admin/movies/{movie_id}/edit")
def EditMoviePatch(movie_id:int, data: InsertNewMovieRequest ,admin = Depends(AdminVerify)):
    if admin is None:
        raise HTTPException(status_code=403)
    try:
        return update_movies(movie_id, data ,admin)
    except Exception as s:
        raise s

@app.put("/admin/movies/{movie_id}/genres")
def EditMovieGenresPatch(movie_id:int, data: UpdateGenresMovieRequest ,admin = Depends(AdminVerify)):
    if admin is None:
        raise HTTPException(status_code=403)
    try:
        return edit_to_movie_genre(movie_id, data,admin)
    except Exception as s:
        raise s

@app.post("/admin/genres/insert")
def PostGenres(data: GenresInsertRequest ,admin = Depends(AdminVerify)):
    if admin is None:
        raise HTTPException(status_code=403)
    try:
        return insert_genre(data,admin)
    except Exception as s:
        raise s

@app.delete("/admin/genres/{id}/delete")
def DeleteGenres(id:int,admin = Depends(AdminVerify)):
    if admin is None:
        raise HTTPException(status_code=403)
    try:
        return delete_genres(id,admin)
    except Exception as s:
        raise s

@app.put("/admin/genres/{id}/edit")
def EditGenres(id:int,data:GenresInsertRequest,admin = Depends(AdminVerify)):
    if admin is None:
        raise HTTPException(status_code=403)
    try:
        return update_genres(id,data,admin)
    except Exception as s:
        raise s

@app.get("/admin/stats")
def GetStaticss(admin = Depends(AdminVerify)):
    if admin is None:
        raise HTTPException(status_code=403)
    try:
       return get_admin_stast()
    except Exception as s:
        raise s

@app.get("/comments/{id}/reaction")
def GetReactionComment(id:int):
    return show_reactions(id)

@app.put("/comments/{id}/reaction")
def PutReactionComment(id:int, reaction:ReactionRequest, data = Depends(GetCurrectUser)):
    if data is None:
        raise HTTPException(status_code=401)
    try:
        return add_reaction(data["id"],id,reaction.reaction,data["role"])
    except Exception as s:
        raise s

@app.delete("/comments/{id}/reaction")
def DeleteReactionComment(id:int, data = Depends(GetCurrectUser)):
    if data is None:
        raise HTTPException(status_code=401)
    try:
        return delete_reaction(data["id"],id,data["role"])
    except Exception as s:
        raise s

@app.get("/admin/users/search")
def GetSearchUsers(user_id:int|None=None,username:str|None=None,admin = Depends(AdminVerify)):
    if admin is None:
        raise HTTPException(status_code=403)
    try:
        return search_user(user_id,username)
    except Exception as s:
        raise s

@app.get("/admin/comments/report")
def GetAllReports(admin = Depends(AdminVerify)):
    if admin is None:
        raise HTTPException(status_code=401)
    try:
        return ShowReports()
    except Exception as s:
        raise s

@app.put("/comments/report")
def PutReactionComment(comment_id:int, data = Depends(GetCurrectUser)):
    if data is None:
        raise HTTPException(status_code=401)
    try:
        return ReportComment(comment_id,data)
    except Exception as s:
        raise s
    