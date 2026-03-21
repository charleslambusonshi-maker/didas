import pymysql
import os
from dotenv import load_dotenv

load_dotenv()  


DB_HOST = os.getenv("DB_HOST", "localhost")
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "charles12323")
DB_NAME = os.getenv("DB_NAME", "didas")
DB_PORT = int(os.getenv("DB_PORT", 3306))


def get_db_connection():
    """
    Returns a new connection to the MySQL database.
    Make sure your .env file has the correct credentials:
        DB_HOST=localhost
        DB_USER=root
        DB_PASSWORD=yourpassword
        DB_NAME=didas
        DB_PORT=3306
    """
    connection = pymysql.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
        port=DB_PORT,
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=False  
    )
    return connection