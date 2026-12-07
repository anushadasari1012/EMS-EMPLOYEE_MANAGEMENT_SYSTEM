import os
from urllib.parse import quote_plus
from dotenv import load_dotenv

load_dotenv()

def build_database_uri():
    server = os.getenv("SQL_SERVER", r"localhost\SQLEXPRESS")
    database = os.getenv("SQL_DATABASE", "EMS")
    driver = os.getenv("SQL_DRIVER", "ODBC Driver 18 for SQL Server")
    trusted = os.getenv("DB_TRUSTED_CONNECTION", "yes").lower() == "yes"

    parts = [
        f"DRIVER={{{driver}}}",
        f"SERVER={server}",
        f"DATABASE={database}",
        "TrustServerCertificate=yes",
        "Encrypt=no",
    ]
    if trusted:
        parts.append("Trusted_Connection=yes")
    else:
        parts.extend([
            f"UID={os.getenv('DB_USERNAME', '')}",
            f"PWD={os.getenv('DB_PASSWORD', '')}",
        ])
    return "mssql+pyodbc:///?odbc_connect=" + quote_plus(";".join(parts))

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "development-only-change-me")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "development-jwt-change-me")
    JWT_ACCESS_TOKEN_EXPIRES_MINUTES = int(
        os.getenv("JWT_ACCESS_TOKEN_EXPIRES_MINUTES", "60")
    )
    SQLALCHEMY_DATABASE_URI = build_database_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JSON_SORT_KEYS = False
