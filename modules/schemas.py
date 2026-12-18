from pydantic import BaseModel, Field, EmailStr
from typing import Literal
class LoginRequest(BaseModel):
    username: str = Field(min_length=3,max_length=40)
    password: str = Field(min_length=8)

class RegisterRequest(BaseModel):
    email: EmailStr
    username: str = Field(min_length=3,max_length=40)
    password: str = Field(min_length=8)

class CommentPostRequest(BaseModel):
    text: str = Field(min_length=1, max_length=3000)

class AdminCreaterRequest(BaseModel):
    email: EmailStr
    username: str = Field(min_length=3,max_length=40)
    password: str = Field(min_length=8)

class InsertNewMovieRequest(BaseModel):
    title: str = Field(min_length=1,max_length=40)
    description: str = Field(min_length=3)
    release_year: int
    country: str
    duration: int
    poster_url: str
    video_url: str
    genre_ids: list[int] = Field(default_factory=list)

class WatchProgressRequest(BaseModel):
    progress: int = Field(ge=0, le=100)

class UpdateGenresMovieRequest(BaseModel):
    genres: list[int] = Field(default_factory=list)

class GenresInsertRequest(BaseModel):
    name: str = Field(min_length=1)

class ReactionRequest(BaseModel):
    reaction: Literal[-1,1]