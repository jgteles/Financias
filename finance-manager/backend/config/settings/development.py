from .base import *

DEBUG = True
CORS_ALLOWED_ORIGINS = list(dict.fromkeys([*CORS_ALLOWED_ORIGINS, "http://localhost:5174"]))
