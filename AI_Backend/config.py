import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    DB_SERVER = os.getenv("DB_SERVER", "localhost")
    DB_NAME = os.getenv("DB_NAME", "SmartEcommerceDb")
    DB_USER = os.getenv("DB_USER", "")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    DB_DRIVER = os.getenv("DB_DRIVER", "ODBC Driver 17 for SQL Server")
    
    PORT = int(os.getenv("PORT", 5000))
    DEBUG = os.getenv("DEBUG", "True").lower() == "true"

    @classmethod
    def get_sqlalchemy_connection_string(cls):
        # Trusted connection (Windows Auth) if DB_USER is empty
        if not cls.DB_USER:
            driver_str = cls.DB_DRIVER.replace(' ', '+')
            return f"mssql+pyodbc://@{cls.DB_SERVER}/{cls.DB_NAME}?driver={driver_str}&trusted_connection=yes"
        else:
            driver_str = cls.DB_DRIVER.replace(' ', '+')
            return f"mssql+pyodbc://{cls.DB_USER}:{cls.DB_PASSWORD}@{cls.DB_SERVER}/{cls.DB_NAME}?driver={driver_str}"
