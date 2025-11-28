from flask_pymongo import PyMongo
import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

MONGO_URI = "mongodb://localhost:27017/library_management"
SECRET_KEY = "library_secret_key"

UPLOAD_FOLDER = os.path.join(BASE_DIR, "static/images/books")
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
