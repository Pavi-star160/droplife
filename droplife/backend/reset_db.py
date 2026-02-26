import os
import sys
from .database import engine, Base

def reset_database(allow_env_var="ALLOW_DB_RESET"):
    """Drop all tables and recreate them.

    Safety: Only runs when FASTAPI_ENV == 'development' OR environment
    variable named by allow_env_var is set to '1' or 'true'.
    """
    env = os.getenv("FASTAPI_ENV", os.getenv("ENV", "development"))
    allow = os.getenv(allow_env_var, "0").lower() in ("1", "true")
    if env != "development" and not allow:
        raise RuntimeError(f"Refusing to reset DB in non-development environment (FASTAPI_ENV={env}). Set {allow_env_var}=1 to override")

    print(f"Resetting database (env={env}, {allow_env_var}={os.getenv(allow_env_var)})")
    # drop and recreate all tables
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    print("Database reset complete.")


if __name__ == "__main__":
    try:
        reset_database()
    except Exception as e:
        print("Error:", e)
        sys.exit(2)
