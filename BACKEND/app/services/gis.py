from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import bindparam, select, text
from sqlalchemy.orm import Session

from app.db.models import (
    Building,
    GramPanchayat,
    Habitation,
    Mandal,
    OfficialSourceFeature,
    Road,
    Structure,
    Work,
)
from app.schemas.gis import LayerRequest, NearestRoadRequest, SpatialQueryRequest
from app.security.gis_scope import scope_filter


LAYER_MODELS = {
    "mandals": Mandal,
    "gram_panchayats": GramPanchayat,
    "habitations": Habitation,
    "roads": Road,
    "buildings": Building,
    "structures": Structure,
    "works": Work,
    "source_records": OfficialSourceFeature,
}


def _model_to_feature(item, layer: str) -> dict:
    geom = item.geom
    properties = {
        key: value
        for key, value in vars(item).items()
        if key != "_sa_instance_state" and key != "geom" and not key.startswith("_")
    }
    properties = {
        key: str(value) if isinstance(value, UUID) else value
        for key, value in properties.items()
    }
    if geom is None:
        return {
            "type": "Feature",
            "id": str(item.id),
            "properties": properties,
            "geometry": None,
        }
    from geoalchemy2.shape import to_shape
    geometry = to_shape(geom).__geo_interface__
    return {
        "type": "Feature",
        "id": str(item.id),
        "properties": properties,
        "geometry": geometry,
    }


def layer_features(
    db: Session,
    user,
    request: LayerRequest,
) -> dict:
    model = LAYER_MODELS[request.layer]
    statement = select(model).where(model.deleted_at.is_(None))
    if request.mandal_id is not None and hasattr(model, "mandal_id"):
        statement = statement.where(model.mandal_id == request.mandal_id)
    if request.gram_panchayat_id is not None and hasattr(model, "gram_panchayat_id"):
        statement = statement.where(model.gram_panchayat_id == request.gram_panchayat_id)
    if request.habitation_id is not None and hasattr(model, "habitation_id"):
        statement = statement.where(model.habitation_id == request.habitation_id)
    if request.layer == "gram_panchayats" and request.mandal_id:
        statement = statement.where(GramPanchayat.mandal_id == request.mandal_id)
    if request.layer == "habitations" and request.gram_panchayat_id:
        statement = statement.where(Habitation.gram_panchayat_id == request.gram_panchayat_id)
    if request.layer == "works":
        if request.department_id:
            statement = statement.where(Work.department_id == request.department_id)
        if request.grant_id:
            statement = statement.where(Work.grant_id == request.grant_id)
        if request.officer_id:
            statement = statement.where(Work.assigned_officer_id == request.officer_id)
        if request.work_type:
            statement = statement.where(Work.work_type == request.work_type)
        if request.work_status:
            statement = statement.where(Work.status == request.work_status)
        if request.year:
            statement = statement.where(
                Work.start_date >= f"{request.year}-01-01",
                Work.start_date <= f"{request.year}-12-31",
            )
        if request.layer == "works" and request.contractor_id:
            from app.db.models import Agreement

            statement = statement.where(
                Work.id.in_(
                    select(Agreement.work_id).where(
                        Agreement.contractor_id == request.contractor_id
                    )
                )
            )
    if request.layer == "source_records":
        if request.source_group:
            statement = statement.where(
                OfficialSourceFeature.source_group == request.source_group
            )
        if request.source_layer:
            statement = statement.where(
                OfficialSourceFeature.source_layer == request.source_layer
            )
    mandal_column = (
        model.mandal_id
        if hasattr(model, "mandal_id")
        else Mandal.id
    )
    gram_panchayat_column = (
        model.gram_panchayat_id if hasattr(model, "gram_panchayat_id") else None
    )
    habitation_column = model.habitation_id if hasattr(model, "habitation_id") else None
    mandal_subquery_column = None
    mandal_lookup_column = None
    if request.layer == "habitations":
        mandal_column = Habitation.gram_panchayat_id
        gram_panchayat_column = Habitation.gram_panchayat_id
        habitation_column = Habitation.id
        mandal_subquery_column = GramPanchayat.id
        mandal_lookup_column = GramPanchayat.mandal_id
    allowed, condition = scope_filter(
        db,
        user,
        mandal_column=mandal_column,
        gram_panchayat_column=gram_panchayat_column,
        habitation_column=habitation_column,
        mandal_subquery_column=mandal_subquery_column,
        mandal_lookup_column=mandal_lookup_column,
    )
    if not allowed:
        return {"type": "FeatureCollection", "features": [], "count": 0, "generated_at": datetime.now(UTC)}
    if condition is not None:
        statement = statement.where(condition)
    if request.layer == "source_records":
        statement = statement.order_by(
            OfficialSourceFeature.source_group,
            OfficialSourceFeature.source_layer,
            OfficialSourceFeature.source_key,
        )
    statement = statement.limit(request.limit)
    items = list(db.scalars(statement))
    features = [_model_to_feature(item, request.layer) for item in items]
    return {
        "type": "FeatureCollection",
        "features": features,
        "count": len(features),
        "generated_at": datetime.now(UTC),
    }


def spatial_query(db: Session, user, request: SpatialQueryRequest) -> dict:
    from shapely.geometry import shape
    geom = shape(request.geometry)
    if not geom.is_valid:
        raise ValueError("Invalid geometry")
    operation = {
        "intersects": "ST_Intersects",
        "within": "ST_Within",
        "dwithin": "ST_DWithin",
    }[request.operation]
    distance = request.distance_meters or 0
    from app.security.gis_scope import allowed_scope_ids
    scope = allowed_scope_ids(db, user)
    scope_sql = ""
    if user.role.code != "super_admin":
        conditions = []
        if scope["mandal"]:
            if request.layer == "habitations":
                conditions.append(
                    "gram_panchayat_id IN (SELECT id FROM gram_panchayats "
                    "WHERE mandal_id IN :mandals)"
                )
            else:
                conditions.append("mandal_id IN :mandals")
        if scope["gram_panchayat"] and request.layer != "habitations":
            if request.layer == "roads":
                conditions.append(
                    "mandal_id IN (SELECT mandal_id FROM gram_panchayats "
                    "WHERE id IN :gps)"
                )
            else:
                conditions.append("gram_panchayat_id IN :gps")
        if scope["gram_panchayat"] and request.layer == "habitations":
            conditions.append("gram_panchayat_id IN :gps")
        if scope["habitation"] and request.layer == "habitations":
            conditions.append("id IN :habitations")
        if scope["habitation"] and request.layer != "habitations":
            if request.layer == "roads":
                conditions.append(
                    "mandal_id IN (SELECT mandal_id FROM gram_panchayats "
                    "WHERE id IN (SELECT gram_panchayat_id FROM habitations "
                    "WHERE id IN :habitations))"
                )
            else:
                conditions.append("habitation_id IN :habitations")
        if not conditions:
            return {"type": "FeatureCollection", "features": [], "count": 0, "generated_at": datetime.now(UTC)}
        scope_sql = " AND (" + " OR ".join(conditions) + ")"
    statement = text(
        f"""
        SELECT id, ST_AsGeoJSON(geom)::json AS geometry
        FROM {request.layer}
        WHERE deleted_at IS NULL
          AND (:mandal_id IS NULL OR mandal_id = :mandal_id)
          AND (:scope_mandals_empty OR mandal_id IN :scope_mandals)
          AND {operation}(geom, ST_GeomFromText(:wkt, 4326))
        """
        + scope_sql
        + " LIMIT :limit"
    )
    if request.operation == "dwithin":
        statement = text(
            f"""
            SELECT id, ST_AsGeoJSON(geom)::json AS geometry
            FROM {request.layer}
            WHERE deleted_at IS NULL
              AND ST_DWithin(
                  geom::geography,
                  ST_GeomFromText(:wkt, 4326)::geography,
                  :distance
              )
            {scope_sql}
            LIMIT :limit
            """
        )
    statement = statement.bindparams(
        bindparam("mandals", expanding=True),
        bindparam("gps", expanding=True),
        bindparam("habitations", expanding=True),
    )
    rows = db.execute(
        statement,
        {
            "wkt": geom.wkt,
            "distance": distance,
            "limit": request.limit,
            "mandals": list(scope["mandal"]),
            "gps": list(scope["gram_panchayat"]),
            "habitations": list(scope["habitation"]),
        },
    )
    features = [
        {"type": "Feature", "id": str(row.id), "properties": {}, "geometry": row.geometry}
        for row in rows
    ]
    return {
        "type": "FeatureCollection",
        "features": features,
        "count": len(features),
        "generated_at": datetime.now(UTC),
    }


def nearest_road(db: Session, request: NearestRoadRequest, user=None) -> dict:
    scope_mandals = set()
    if user is not None and user.role.code != "super_admin":
        from app.security.gis_scope import allowed_scope_ids
        scope = allowed_scope_ids(db, user)
        scope_mandals.update(scope["mandal"])
        if scope["gram_panchayat"]:
            scope_mandals.update(
                db.scalars(
                    select(GramPanchayat.mandal_id).where(
                        GramPanchayat.id.in_(scope["gram_panchayat"])
                    )
                )
            )
        if scope["habitation"]:
            gp_ids = db.scalars(
                select(Habitation.gram_panchayat_id).where(
                    Habitation.id.in_(scope["habitation"])
                )
            )
            scope_mandals.update(
                db.scalars(
                    select(GramPanchayat.mandal_id).where(
                        GramPanchayat.id.in_(set(gp_ids))
                    )
                )
            )
        if request.mandal_id is not None and request.mandal_id not in scope_mandals:
            raise PermissionError("Mandal outside your jurisdiction")
        if not scope_mandals:
            return {"connected": False, "distance_meters": None, "road_id": None}
    statement = text(
            """
            SELECT id, ST_DistanceSphere(
                geom,
                ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)
            ) AS distance_meters,
            ST_AsGeoJSON(geom)::json AS geometry
            FROM roads
            WHERE deleted_at IS NULL
              AND ST_DWithin(
                  geom::geography,
                  ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography,
                  :max_distance
              )
              AND (:mandal_id IS NULL OR mandal_id = :mandal_id)
              AND (:scope_mandals_empty OR mandal_id IN :scope_mandals)
            ORDER BY geom <-> ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)
            LIMIT 1
            """
        ).bindparams(bindparam("scope_mandals", expanding=True))
    row = db.execute(
        statement,
        {
            "lon": request.longitude,
            "lat": request.latitude,
            "max_distance": request.max_distance_meters,
            "mandal_id": request.mandal_id,
            "scope_mandals_empty": not scope_mandals,
            "scope_mandals": list(scope_mandals),
        },
    ).first()
    if row is None:
        return {"connected": False, "distance_meters": None, "road_id": None}
    return {
        "connected": True,
        "distance_meters": float(row.distance_meters),
        "road_id": str(row.id),
        "geometry": row.geometry,
    }
