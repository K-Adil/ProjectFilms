import os
from pwdlib import PasswordHash
host = os.environ["HOST"]
port = os.environ["PORT"]
database = os.environ["DATABASEFILMS"]
user = os.environ["USER"]
password = os.environ["DBPASSWORD"]
SECRET_KEY = os.environ["JWT_SECRET_KEY"]
ALGORITHM = "HS256"
password_hash = PasswordHash.recommended()