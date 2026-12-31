from sqlalchemy import text
from sqlalchemy.engine import Engine


def enable_postgis(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS postgis"))


def verify_postgis(engine: Engine) -> str:
    with engine.connect() as connection:
        return str(connection.execute(text("SELECT PostGIS_Full_Version()")).scalar_one())
