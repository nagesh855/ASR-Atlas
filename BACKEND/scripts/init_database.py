from sqlalchemy import create_engine

from app.config import get_settings
from app.db.init_db import enable_postgis, verify_postgis


def main() -> None:
    engine = create_engine(get_settings().database_url)
    enable_postgis(engine)
    print(verify_postgis(engine))


if __name__ == "__main__":
    main()
