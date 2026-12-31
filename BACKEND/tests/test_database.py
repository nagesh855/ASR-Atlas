from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError

from app.db.init_db import enable_postgis, verify_postgis


def test_connectivity(engine):
    with engine.connect() as connection:
        assert connection.execute(text("SELECT 1")).scalar_one() == 1


def test_postgis_enabled(engine):
    enable_postgis(engine)
    assert "POSTGIS" in verify_postgis(engine).upper()


def test_spatial_columns(engine, metadata):
    enable_postgis(engine)
    inspector = inspect(engine)
    spatial_tables = {
        "jurisdictions",
        "mandals",
        "gram_panchayats",
        "habitations",
        "roads",
        "buildings",
        "structures",
        "works",
        "inspections",
        "inspection_images",
    }
    assert spatial_tables.issubset(set(inspector.get_table_names()))
    for table_name in spatial_tables:
        columns = {column["name"] for column in inspector.get_columns(table_name)}
        if table_name in {"jurisdictions", "mandals", "gram_panchayats", "habitations",
                          "roads", "buildings", "structures", "works", "inspections",
                          "inspection_images"}:
            assert "geom" in columns


def test_foreign_key_relationships(metadata):
    assert "roles" in {
        fk.column.table.name for fk in metadata.tables["users"].foreign_keys
    }
    assert "works" in {
        fk.column.table.name for fk in metadata.tables["agreements"].foreign_keys
    }
    assert "contractors" in {
        fk.column.table.name for fk in metadata.tables["agreements"].foreign_keys
    }


def test_unique_constraints(metadata):
    work_constraints = {
        constraint.name
        for constraint in metadata.tables["works"].constraints
        if hasattr(constraint, "name")
    }
    assert "uq_works_work_code" in work_constraints
    assert "uq_work_progress_date" in {
        constraint.name
        for constraint in metadata.tables["work_progress"].constraints
        if hasattr(constraint, "name")
    }


def test_database_unique_constraint(engine, session_factory):
    from app.db.models import Role

    session = session_factory()
    session.add(Role(code="test_role", name="Test Role"))
    session.commit()
    session.add(Role(code="test_role", name="Duplicate Role"))
    try:
        session.commit()
        assert False, "duplicate role code should violate a unique constraint"
    except IntegrityError:
        session.rollback()
    finally:
        session.close()


def test_ai_result_constraint(metadata):
    constraint = next(
        constraint
        for constraint in metadata.tables["ai_comparisons"].constraints
        if constraint.name and constraint.name.endswith("ai_result_category")
    )
    assert "visible_progress" in str(constraint.sqltext)
    assert "cannot_compare" in str(constraint.sqltext)
