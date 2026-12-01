import sys
import io

# Ensure UTF-8 output encoding for Windows PowerShell / CMD compatibility
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8', errors='backslashreplace')

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, scoped_session
from config import Config

# Initialize SQLAlchemy Engine
engine = create_engine(
    Config.get_sqlalchemy_connection_string(),
    pool_size=10,
    max_overflow=20,
    pool_recycle=3600
)

SessionLocal = scoped_session(sessionmaker(autocommit=False, autoflush=False, bind=engine))

def get_db():
    db = SessionLocal()
    try:
        return db
    finally:
        db.close()

if __name__ == "__main__":
    print("==========================================================")
    print("  CHECK DATABASE CONNECTION (SQL SERVER -> PYTHON)")
    print("==========================================================")
    print(f"Server  : {Config.DB_SERVER}")
    print(f"Database: {Config.DB_NAME}")
    print(f"Driver  : {Config.DB_DRIVER}")
    print("----------------------------------------------------------")

    try:
        with engine.connect() as connection:
            result = connection.execute(text("SELECT DB_NAME() AS CurrentDb, @@VERSION AS SqlVersion"))
            row = result.fetchone()
            print(" [OK] DATABASE CONNECTION SUCCESSFUL!")
            print(f"   - Connected Database: {row.CurrentDb}")
            print(f"   - SQL Server Version: {row.SqlVersion.splitlines()[0]}")

            # Test table count
            count_users = connection.execute(text("SELECT COUNT(*) FROM sys.tables WHERE name = 'Users'")).scalar()
            if count_users > 0:
                user_count = connection.execute(text("SELECT COUNT(*) FROM Users")).scalar()
                interaction_count = connection.execute(text("SELECT COUNT(*) FROM UserInteractions")).scalar()
                print(f"   - Users Count in DB         : {user_count}")
                print(f"   - AI UserInteractions Count : {interaction_count}")
            else:
                print(" [!] Warning: Database tables not created yet. Please execute 01_CreateDatabase.sql and 02_SeedData.sql in SQL Server.")

    except Exception as e:
        print(" [ERROR] COULD NOT CONNECT TO SQL SERVER DATABASE!")
        print(f"   Error Details: {str(e)}")
        print("----------------------------------------------------------")
        print(" TROUBLESHOOTING STEPS:")
        print(" 1. Ensure SQL Server service (MSSQLSERVER or SQLEXPRESS) is running.")
        print(" 2. Ensure database 'SmartEcommerceDb' has been created.")
        print(" 3. Check .env file if DB_SERVER should be 'localhost' or '.\\SQLEXPRESS'.")
