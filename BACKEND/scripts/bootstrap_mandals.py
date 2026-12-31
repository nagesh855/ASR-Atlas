from sqlalchemy import select

from app.db.models import Jurisdiction, Mandal
from app.db.session import get_sessionmaker


MANDALS = [
    "Ananthagiri",
    "Araku Valley",
    "Chintapalli",
    "Dumbriguda",
    "G. Madugula",
    "G.K. Veedhi",
    "Hukumpeta",
    "Koyyuru",
    "Munchingiputtu",
    "Paderu",
    "Pedabayalu",
]


def main() -> None:
    db = get_sessionmaker()()
    try:
        district = db.scalars(
            select(Jurisdiction).where(Jurisdiction.code == "itda_paderu")
        ).first()
        if district is None:
            district = Jurisdiction(
                code="itda_paderu",
                name="ITDA Paderu",
                level="district",
            )
            db.add(district)
            db.flush()
        for name in MANDALS:
            code = name.lower().replace(".", "").replace(" ", "_").replace("-", "_")
            existing = db.scalars(select(Mandal).where(Mandal.code == code)).first()
            if existing is None:
                db.add(Mandal(code=code, name=name, jurisdiction_id=district.id))
        db.commit()
        print("ITDA Paderu mandal reference records bootstrapped")
    finally:
        db.close()


if __name__ == "__main__":
    main()
