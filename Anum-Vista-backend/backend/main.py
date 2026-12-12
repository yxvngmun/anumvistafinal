import os
import io
from fastapi import FastAPI, Depends, HTTPException, status, Query
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func, text, inspect, case
from typing import List, Optional
from datetime import datetime, date, timedelta
from decimal import Decimal

try:
    from backend import models, schemas
    from backend.database import engine, get_db
    from backend.approval_endpoints import router as approval_router, _seed_users, _audit
    from backend.extra_curriculars import ec_router, seed_extra_curriculars
    from backend.auth import (
        require_admin,
        require_senior_or_super,
        require_super_admin,
        require_permission,
        get_all_role_permissions,
        set_role_permissions,
    )
except ImportError:
    import models
    import schemas
    from database import engine, get_db
    from approval_endpoints import router as approval_router, _seed_users, _audit
    from extra_curriculars import ec_router, seed_extra_curriculars
    from auth import (
        require_admin,
        require_senior_or_super,
        require_super_admin,
        require_permission,
        get_all_role_permissions,
        set_role_permissions,
    )

# Create DB tables
models.Base.metadata.create_all(bind=engine)


def _ensure_occupant_car_columns() -> None:
    with engine.connect() as conn:
        # PostgreSQL doesn't use PRAGMA. We use SQLAlchemy's inspector to find columns.
        inspector = inspect(engine)
        
        
        existing_columns = [col['name'] for col in inspector.get_columns('occupants')]
        
       
        if "car_count" not in existing_columns:
            conn.execute(
                text(
                    "ALTER TABLE occupants ADD COLUMN car_count INTEGER NOT NULL DEFAULT 1"
                )
            )
            print("Added column: car_count")

        # Check and add 'extra_car_maintenance_fee'
        if "extra_car_maintenance_fee" not in existing_columns:
            conn.execute(
                text(
                    "ALTER TABLE occupants ADD COLUMN extra_car_maintenance_fee NUMERIC(10, 2) NOT NULL DEFAULT 0.00"
                )
            )
            print("Added column: extra_car_maintenance_fee")

        if "is_rental" not in existing_columns:
            conn.execute(text("ALTER TABLE occupants ADD COLUMN is_rental BOOLEAN NOT NULL DEFAULT 0"))
            print("Added column: is_rental")

        if "tenant_name" not in existing_columns:
            conn.execute(text("ALTER TABLE occupants ADD COLUMN tenant_name VARCHAR"))
            print("Added column: tenant_name")

        if "tenant_contact" not in existing_columns:
            conn.execute(text("ALTER TABLE occupants ADD COLUMN tenant_contact VARCHAR"))
            print("Added column: tenant_contact")

        if "tenant_cnic" not in existing_columns:
            conn.execute(text("ALTER TABLE occupants ADD COLUMN tenant_cnic VARCHAR"))
            print("Added column: tenant_cnic")
            
        conn.commit()


_ensure_occupant_car_columns()


def _ensure_transaction_metadata_columns() -> None:
    with engine.connect() as conn:
        inspector = inspect(engine)
        table_names = set(inspector.get_table_names())
        if "transactions" not in table_names:
            return

        existing_columns = [col["name"] for col in inspector.get_columns("transactions")]

        if "generated_by" not in existing_columns:
            conn.execute(text("ALTER TABLE transactions ADD COLUMN generated_by VARCHAR(64)"))
            print("Added column: generated_by")

        if "created_at" not in existing_columns:
            conn.execute(text("ALTER TABLE transactions ADD COLUMN created_at TIMESTAMP"))
            print("Added column: created_at")

        conn.execute(text("UPDATE transactions SET generated_by = 'System' WHERE generated_by IS NULL"))
        conn.execute(text("UPDATE transactions SET created_at = CURRENT_TIMESTAMP WHERE created_at IS NULL"))
        conn.commit()


_ensure_transaction_metadata_columns()


def _ensure_approval_columns() -> None:
    """Add approval workflow columns if they don't exist yet."""
    with engine.connect() as conn:
        inspector = inspect(engine)
        table_names = set(inspector.get_table_names())
        if "transactions" not in table_names:
            return
        existing = [col["name"] for col in inspector.get_columns("transactions")]
        migrations = [
            ("status", "ALTER TABLE transactions ADD COLUMN status VARCHAR(20) DEFAULT 'approved'"),
            ("submitted_by_user_id", "ALTER TABLE transactions ADD COLUMN submitted_by_user_id INTEGER"),
            ("approved_by_user_id", "ALTER TABLE transactions ADD COLUMN approved_by_user_id INTEGER"),
            ("approved_at", "ALTER TABLE transactions ADD COLUMN approved_at TIMESTAMP"),
            ("rejection_reason", "ALTER TABLE transactions ADD COLUMN rejection_reason VARCHAR"),
            ("cancelled_at", "ALTER TABLE transactions ADD COLUMN cancelled_at TIMESTAMP"),
            ("cancel_reason", "ALTER TABLE transactions ADD COLUMN cancel_reason VARCHAR"),
            ("credited_to", "ALTER TABLE transactions ADD COLUMN credited_to VARCHAR"),
            ("transfer_from", "ALTER TABLE transactions ADD COLUMN transfer_from VARCHAR"),
        ]
        for col_name, sql in migrations:
            if col_name not in existing:
                conn.execute(text(sql))
                print(f"Added column: {col_name}")
        conn.commit()


_ensure_approval_columns()


def _ensure_payment_mode_column() -> None:
    with engine.connect() as conn:
        inspector = inspect(engine)
        table_names = set(inspector.get_table_names())
        if "transactions" not in table_names:
            return
        existing = [col["name"] for col in inspector.get_columns("transactions")]
        if "payment_mode" not in existing:
            conn.execute(text("ALTER TABLE transactions ADD COLUMN payment_mode VARCHAR"))
            print("Added column: payment_mode")
            conn.commit()


_ensure_payment_mode_column()


def _ensure_all_model_columns() -> None:
    with engine.connect() as conn:
        inspector = inspect(engine)
        table_names = set(inspector.get_table_names())
        if "units" in table_names:
            unit_cols = [c["name"] for c in inspector.get_columns("units")]
            if "owner_name" not in unit_cols:
                conn.execute(text("ALTER TABLE units ADD COLUMN owner_name VARCHAR"))
            if "owner_contact" not in unit_cols:
                conn.execute(text("ALTER TABLE units ADD COLUMN owner_contact VARCHAR"))
            if "is_rental" not in unit_cols:
                conn.execute(text("ALTER TABLE units ADD COLUMN is_rental BOOLEAN NOT NULL DEFAULT 0"))

        if "occupants" in table_names:
            occ_cols = [c["name"] for c in inspector.get_columns("occupants")]
            if "cnic" not in occ_cols:
                conn.execute(text("ALTER TABLE occupants ADD COLUMN cnic VARCHAR"))
            if "contact" not in occ_cols:
                conn.execute(text("ALTER TABLE occupants ADD COLUMN contact VARCHAR"))
            if "whatsapp_consent" not in occ_cols:
                conn.execute(text("ALTER TABLE occupants ADD COLUMN whatsapp_consent VARCHAR NOT NULL DEFAULT 'unknown'"))
            if "whatsapp_consent_at" not in occ_cols:
                conn.execute(text("ALTER TABLE occupants ADD COLUMN whatsapp_consent_at DATETIME"))
            if "partial_paid_amount" not in occ_cols:
                conn.execute(text("ALTER TABLE occupants ADD COLUMN partial_paid_amount NUMERIC(10, 2) NOT NULL DEFAULT 0"))

        if "transactions" in table_names:
            txn_cols = [c["name"] for c in inspector.get_columns("transactions")]
            if "expense_description" not in txn_cols:
                conn.execute(text("ALTER TABLE transactions ADD COLUMN expense_description VARCHAR"))
            if "expense_details" not in txn_cols:
                conn.execute(text("ALTER TABLE transactions ADD COLUMN expense_details VARCHAR"))
            if "extra_source_id" not in txn_cols:
                conn.execute(text("ALTER TABLE transactions ADD COLUMN extra_source_id INTEGER"))
            if "extra_source_name" not in txn_cols:
                conn.execute(text("ALTER TABLE transactions ADD COLUMN extra_source_name VARCHAR"))
            if "billing_cycle" not in txn_cols:
                conn.execute(text("ALTER TABLE transactions ADD COLUMN billing_cycle VARCHAR"))
            if "period_label" not in txn_cols:
                conn.execute(text("ALTER TABLE transactions ADD COLUMN period_label VARCHAR"))
            if "restored_at" not in txn_cols:
                conn.execute(text("ALTER TABLE transactions ADD COLUMN restored_at DATETIME"))
            if "restored_by_user_id" not in txn_cols:
                conn.execute(text("ALTER TABLE transactions ADD COLUMN restored_by_user_id INTEGER"))
            if "restore_reason" not in txn_cols:
                conn.execute(text("ALTER TABLE transactions ADD COLUMN restore_reason VARCHAR"))
            if "prev_last_paid_month" not in txn_cols:
                conn.execute(text("ALTER TABLE transactions ADD COLUMN prev_last_paid_month DATETIME"))
            if "prev_partial_paid_amount" not in txn_cols:
                conn.execute(text("ALTER TABLE transactions ADD COLUMN prev_partial_paid_amount NUMERIC(10, 2)"))

        conn.commit()


_ensure_all_model_columns()

# Seed default users & Excel extra curricular records
try:
    try:
        from backend.database import SessionLocal
        from backend.baseline_2026 import seed_2026_baseline
    except ImportError:
        from database import SessionLocal
        from baseline_2026 import seed_2026_baseline
    _db = SessionLocal()
    _seed_users(_db)
    seed_extra_curriculars(_db)
    seed_2026_baseline(_db)
    _db.close()
except Exception as exc:
    print(f"Failed to seed default users/extra curriculars: {exc}")

app = FastAPI(
    title="Property Management API",
    description="Backend API for Anum Vista property management.",
    version="1.0.0"
)

# CORS setup for frontend
_cors_origins = os.getenv(
    "CORS_ORIGINS",
    "https://www.anumvista.com,https://anumvista.com,http://localhost:3000,http://127.0.0.1:3000",
).split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in _cors_origins if o.strip()],
    allow_origin_regex=r"https://(www\.)?anumvista\.com|https://.*\.vercel\.app|http://localhost:.*|http://127\.0\.0\.1:.*",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=500)

# Register approval/auth/notification/extra-curricular endpoints
app.include_router(approval_router)
app.include_router(ec_router)

def _month_index(year: int, month: int) -> int:
    return year * 12 + month

def _compute_expected_dues(occupant: "models.Occupant", as_of: datetime | None = None) -> Decimal:
    """Estimate outstanding dues using last_paid_month & partial_paid_amount against the current month."""
    reference = as_of or datetime.now()
    base_fee = occupant.monthly_maintenance_fee or Decimal("0.00")
    extra_cars = max(0, int(occupant.car_count or 1) - 1)
    extra_fee = occupant.extra_car_maintenance_fee or Decimal("0.00")
    monthly_fee = base_fee + (extra_fee * extra_cars)
    partial = Decimal(str(occupant.partial_paid_amount or 0))

    if monthly_fee <= 0:
        return Decimal("0.00")

    if occupant.last_paid_month is None:
        return max(Decimal("0.00"), monthly_fee - partial)

    paid = occupant.last_paid_month
    current_idx = _month_index(reference.year, reference.month)
    paid_idx = _month_index(paid.year, paid.month)
    overdue_months = max(0, current_idx - paid_idx)
    gross_dues = monthly_fee * overdue_months
    return max(Decimal("0.00"), gross_dues - partial)


def _compute_payment_status(occupant: "models.Occupant", as_of: datetime | None = None) -> str:
    """Return one of: 'Overdue', 'Settled', or 'Advance'."""
    reference = as_of or datetime.now()
    if occupant.last_paid_month is None:
        return "Overdue"
    current_idx = _month_index(reference.year, reference.month)
    paid_idx = _month_index(occupant.last_paid_month.year, occupant.last_paid_month.month)
    if paid_idx < current_idx:
        return "Overdue"
    if paid_idx > current_idx:
        return "Advance"
    return "Settled"

@app.get("/")
def read_root():
    return {"message": "Welcome to Anum Vista Property Management API"}


@app.get("/api/roles/permissions")
def get_role_permissions_endpoint(
    db: Session = Depends(get_db),
    user: models.User = Depends(require_super_admin),
):
    return get_all_role_permissions(db)


@app.put("/api/roles/permissions/{role_name}")
def update_role_permissions_endpoint(
    role_name: str,
    payload: schemas.RolePermissionsUpdate,
    db: Session = Depends(get_db),
    user: models.User = Depends(require_super_admin),
):
    updated = set_role_permissions(db, role_name, payload.permissions)
    try:
        _audit(
            db,
            models.AuditAction.verified,
            "role_permissions",
            0,
            user,
            {"role": role_name, "permissions": updated},
        )
        db.commit()
    except Exception:
        pass
    return {"role": role_name, "permissions": updated}


@app.get("/api/health")
def health_check():
    return {"status": "ok"}

@app.get("/api/tenants", response_model=List[schemas.OccupantOut])
def get_tenants(
    db: Session = Depends(get_db),
    user: models.User = Depends(require_admin),
):
    occ_fee, vac_fee = _get_global_base_fees(db)
    now = datetime.now()
    current_month_date = datetime(now.year, now.month, 1)
    occupants = db.query(models.Occupant).options(joinedload(models.Occupant.unit)).all()
    for occupant in occupants:
        st = (occupant.status or "occupied").lower()
        occupant.status = st
        occupant.monthly_maintenance_fee = vac_fee if st == "vacant" else occ_fee
        extra_cars = max(0, int(occupant.car_count or 1) - 1)
        extra_fee = occupant.extra_car_maintenance_fee or Decimal("2000.00")
        base_fee = occupant.monthly_maintenance_fee
        occupant.extra_cars = extra_cars
        occupant.extra_car_charges = extra_fee * extra_cars
        occupant.total_monthly_maintenance = base_fee + occupant.extra_car_charges
        occupant.expected_dues = _compute_expected_dues(occupant)
        occupant.payment_status = _compute_payment_status(occupant)
    return occupants


_base_fee_cache: tuple[Decimal, Decimal] | None = None


def _ensure_app_settings_table() -> None:
    try:
        with engine.connect() as conn:
            conn.execute(text("CREATE TABLE IF NOT EXISTS app_settings (key VARCHAR PRIMARY KEY, value VARCHAR)"))
            conn.commit()
    except Exception:
        pass


_ensure_app_settings_table()


def _get_global_base_fees(db: Session) -> tuple[Decimal, Decimal]:
    global _base_fee_cache
    if _base_fee_cache is not None:
        return _base_fee_cache
    rows = db.execute(
        text("SELECT key, value FROM app_settings WHERE key IN ('occupied_base_fee', 'vacant_base_fee')")
    ).fetchall()
    kv = {r[0]: r[1] for r in rows}
    occ_fee = Decimal(str(kv["occupied_base_fee"])) if kv.get("occupied_base_fee") else Decimal("5500.00")
    vac_fee = Decimal(str(kv["vacant_base_fee"])) if kv.get("vacant_base_fee") else Decimal("4000.00")
    _base_fee_cache = (occ_fee, vac_fee)
    return _base_fee_cache


@app.get("/api/settings/base-fee")
def get_global_base_fee(
    db: Session = Depends(get_db),
    user: models.User = Depends(require_admin),
):
    occ_fee, vac_fee = _get_global_base_fees(db)
    return {"occupied_fee": str(occ_fee), "vacant_fee": str(vac_fee)}


@app.patch("/api/settings/base-fee")
def update_global_base_fee(
    payload: schemas.BaseFeeUpdate,
    db: Session = Depends(get_db),
    user: models.User = Depends(require_super_admin),
):
    if payload.occupied_fee < 0 or payload.vacant_fee < 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Base fee cannot be negative")
    db.execute(text("CREATE TABLE IF NOT EXISTS app_settings (key VARCHAR PRIMARY KEY, value VARCHAR)"))
    for k, v in (("occupied_base_fee", str(payload.occupied_fee)), ("vacant_base_fee", str(payload.vacant_fee))):
        existing = db.execute(text("SELECT 1 FROM app_settings WHERE key = :k"), {"k": k}).first()
        if existing:
            db.execute(text("UPDATE app_settings SET value = :v WHERE key = :k"), {"k": k, "v": v})
        else:
            db.execute(text("INSERT INTO app_settings (key, value) VALUES (:k, :v)"), {"k": k, "v": v})

    occupants = db.query(models.Occupant).all()
    for occ in occupants:
        st = (occ.status or "occupied").lower()
        occ.monthly_maintenance_fee = payload.vacant_fee if st == "vacant" else payload.occupied_fee
        db.add(occ)

    _audit(
        db,
        models.AuditAction.verified,
        "base_fee_settings",
        0,
        user,
        {"occupied_fee": str(payload.occupied_fee), "vacant_fee": str(payload.vacant_fee), "updated_units": len(occupants)},
    )
    db.commit()
    global _base_fee_cache
    _base_fee_cache = (payload.occupied_fee, payload.vacant_fee)
    return {"occupied_fee": str(payload.occupied_fee), "vacant_fee": str(payload.vacant_fee), "updated_units": len(occupants)}


@app.patch("/api/tenants/{occupant_id}/status", response_model=schemas.OccupantOut)
def update_tenant_status(
    occupant_id: int,
    payload: schemas.OccupantStatusUpdate,
    db: Session = Depends(get_db),
    user: models.User = Depends(require_super_admin),
):
    occupant = db.query(models.Occupant).options(joinedload(models.Occupant.unit)).filter(models.Occupant.id == occupant_id).first()
    if not occupant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")

    st = payload.status.strip().lower()
    if st not in ("occupied", "vacant"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Status must be 'occupied' or 'vacant'")

    occ_fee, vac_fee = _get_global_base_fees(db)
    occupant.status = st
    occupant.monthly_maintenance_fee = vac_fee if st == "vacant" else occ_fee

    db.add(occupant)
    db.commit()
    db.refresh(occupant)

    extra_cars = max(0, int(occupant.car_count or 1) - 1)
    extra_fee = occupant.extra_car_maintenance_fee or Decimal("2000.00")
    base_fee = occupant.monthly_maintenance_fee
    occupant.extra_cars = extra_cars
    occupant.extra_car_charges = extra_fee * extra_cars
    occupant.total_monthly_maintenance = base_fee + occupant.extra_car_charges
    occupant.expected_dues = _compute_expected_dues(occupant)
    return occupant


@app.patch("/api/tenants/{occupant_id}/cars", response_model=schemas.OccupantOut)
def update_tenant_car_maintenance(
    occupant_id: int,
    payload: schemas.OccupantCarUpdate,
    db: Session = Depends(get_db),
    user: models.User = Depends(require_super_admin),
):
    if payload.car_count < 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="car_count cannot be negative")
    if payload.extra_car_maintenance_fee < 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="extra_car_maintenance_fee cannot be negative",
        )

    occupant = db.query(models.Occupant).options(joinedload(models.Occupant.unit)).filter(models.Occupant.id == occupant_id).first()
    if not occupant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")

    occ_fee, vac_fee = _get_global_base_fees(db)
    occupant.car_count = payload.car_count
    occupant.extra_car_maintenance_fee = payload.extra_car_maintenance_fee
    if payload.status:
        st = payload.status.strip().lower()
        if st in ("vacant", "occupied"):
            occupant.status = st
            occupant.monthly_maintenance_fee = vac_fee if st == "vacant" else occ_fee

    db.add(occupant)
    db.commit()
    db.refresh(occupant)

    st = (occupant.status or "occupied").lower()
    occupant.monthly_maintenance_fee = vac_fee if st == "vacant" else occ_fee

    extra_cars = max(0, int(occupant.car_count or 1) - 1)
    extra_fee = occupant.extra_car_maintenance_fee or Decimal("2000.00")
    base_fee = occupant.monthly_maintenance_fee
    occupant.extra_cars = extra_cars
    occupant.extra_car_charges = extra_fee * extra_cars
    occupant.total_monthly_maintenance = base_fee + occupant.extra_car_charges
    occupant.expected_dues = _compute_expected_dues(occupant)
    return occupant


@app.patch("/api/tenants/{occupant_id}", response_model=schemas.OccupantOut)
def update_tenant(
    occupant_id: int,
    payload: schemas.OccupantUpdate,
    db: Session = Depends(get_db),
    user: models.User = Depends(require_super_admin),
):
    name = payload.name.strip()
    if not name:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Resident name cannot be empty")

    occupant = db.query(models.Occupant).options(joinedload(models.Occupant.unit)).filter(models.Occupant.id == occupant_id).first()
    if not occupant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")

    old_name = occupant.name
    occupant.name = name
    old_contact = occupant.contact
    old_consent = occupant.whatsapp_consent or "unknown"
    if payload.contact is not None:
        occupant.contact = payload.contact.strip() or None
    contact_changed = payload.contact is not None and (occupant.contact or "") != (old_contact or "")
    if payload.whatsapp_consent is not None:
        consent = payload.whatsapp_consent.strip().lower()
        if consent not in ("unknown", "agreed", "opted_out"):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="whatsapp_consent must be unknown, agreed, or opted_out")
        occupant.whatsapp_consent = consent
        occupant.whatsapp_consent_at = datetime.utcnow()
    elif contact_changed:
        occupant.whatsapp_consent = "unknown"
        occupant.whatsapp_consent_at = None
    if payload.cnic is not None:
        occupant.cnic = payload.cnic.strip() or None
    if payload.status is not None:
        st = payload.status.strip().lower()
        if st in ("occupied", "vacant"):
            occ_fee, vac_fee = _get_global_base_fees(db)
            occupant.status = st
            occupant.monthly_maintenance_fee = vac_fee if st == "vacant" else occ_fee

    if payload.is_rental is not None:
        occupant.is_rental = payload.is_rental
        if occupant.unit:
            occupant.unit.is_rental = payload.is_rental
            db.add(occupant.unit)

    if payload.tenant_name is not None:
        occupant.tenant_name = payload.tenant_name.strip() or None
    if payload.tenant_contact is not None:
        occupant.tenant_contact = payload.tenant_contact.strip() or None
    if payload.tenant_cnic is not None:
        occupant.tenant_cnic = payload.tenant_cnic.strip() or None

    db.add(occupant)

    try:
        _audit(db, models.AuditAction.verified, "occupant", occupant.id, user, {
            "action": "update_name",
            "old_name": old_name,
            "new_name": name,
            "unit_no": occupant.unit.unit_no if occupant.unit else "",
            "old_whatsapp_consent": old_consent,
            "new_whatsapp_consent": occupant.whatsapp_consent or "unknown",
        })
    except Exception as audit_err:
        print(f"Warning: Failed to create audit log for resident update: {audit_err}")

    db.commit()
    db.refresh(occupant)

    extra_cars = max(0, int(occupant.car_count or 1) - 1)
    extra_fee = occupant.extra_car_maintenance_fee or Decimal("0.00")
    base_fee = occupant.monthly_maintenance_fee or Decimal("0.00")
    occupant.extra_cars = extra_cars
    occupant.extra_car_charges = extra_fee * extra_cars
    occupant.total_monthly_maintenance = base_fee + occupant.extra_car_charges
    occupant.expected_dues = _compute_expected_dues(occupant)
    return occupant

@app.get("/api/transactions", response_model=List[schemas.TransactionOut])
def get_transactions(
    db: Session = Depends(get_db),
    year: int | None = Query(default=None, ge=1900, le=2100),
    limit: int | None = Query(default=None, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    status: Optional[str] = Query(default=None),
    user: models.User = Depends(require_admin),
):
    """
    Supports optional year/pagination and status filtering.
    """
    q = db.query(models.Transaction).order_by(models.Transaction.date.desc())
    if year is not None:
        q = q.filter(func.extract("year", models.Transaction.date) == year)
    if status is not None:
        q = q.filter(models.Transaction.status == status)
    if offset:
        q = q.offset(offset)
    if limit is not None:
        q = q.limit(limit)
    transactions = q.all()
    return transactions


@app.get("/api/expense-descriptions", response_model=List[schemas.ExpenseDescriptionOut])
def get_expense_descriptions(
    db: Session = Depends(get_db),
    user: models.User = Depends(require_admin),
):
    return db.query(models.ExpenseDescription).order_by(models.ExpenseDescription.description.asc()).all()

@app.post("/api/transactions", response_model=schemas.TransactionOut, status_code=status.HTTP_201_CREATED)
def create_transaction(
    transaction: schemas.TransactionCreate,
    db: Session = Depends(get_db),
    user: models.User = Depends(require_admin),
):
    payload = transaction.model_dump()
    uname = (user.username or "").lower()
    if payload.get("type") == models.TransactionType.OUTFLOW:
        if user.role not in (models.UserRole.senior_admin, models.UserRole.super_admin) and uname not in ("dilshad", "naveed", "superadmin", "anumvista"):
            raise HTTPException(status_code=403, detail="Only Dilshad or Naveed can add expenses.")
        if not payload.get("credited_to"):
            payload["credited_to"] = "Naveed" if uname == "naveed" else "Dilshad"
    elif payload.get("type") == models.TransactionType.TRANSFER:
        if user.role not in (models.UserRole.super_admin, models.UserRole.senior_admin):
            raise HTTPException(status_code=403, detail="Only Super Admin or Senior Admin can record internal transfers.")
        if payload.get("credited_to") == "Danish":
            raise HTTPException(
                status_code=400,
                detail="Money cannot be transferred/stored to Danish. You can only receive money from Danish.",
            )
    if payload.get("type") != models.TransactionType.TRANSFER:
        if payload.get("credited_to") in ("Ali", "Asif"):
            raise HTTPException(
                status_code=400,
                detail="Ali and Asif are storage custodians only and cannot receive inflows or pay outflows. Use a Transfer instead.",
            )
        if payload.get("type") == models.TransactionType.INFLOW and payload.get("category") == models.TransactionCategory.maintenance:
            if payload.get("credited_to") and payload.get("credited_to") != "Naveed":
                raise HTTPException(status_code=400, detail="Maintenance receiving is handled only by Naveed.")
            payload["credited_to"] = "Naveed"
        if payload.get("type") == models.TransactionType.INFLOW and payload.get("category") == models.TransactionCategory.ad_revenue:
            if payload.get("credited_to") and payload.get("credited_to") != "Dilshad":
                raise HTTPException(status_code=400, detail="Advert receiving is handled only by Dilshad.")
            payload["credited_to"] = "Dilshad"
    if not payload.get("generated_by"):
        payload["generated_by"] = user.username
    is_super = user.role in (models.UserRole.super_admin, models.UserRole.senior_admin)
    payload["status"] = (
        models.TransactionStatus.approved if is_super else models.TransactionStatus.pending
    )
    payload["submitted_by_user_id"] = user.id
    if is_super:
        payload["approved_by_user_id"] = user.id
        payload["approved_at"] = datetime.utcnow()
    db_txn = models.Transaction(**payload)
    if db_txn.created_at is None:
        db_txn.created_at = datetime.utcnow()
    db.add(db_txn)

    db.flush()

    occupant_obj = None
    if db_txn.occupant_id:
        occupant_obj = db.query(models.Occupant).options(joinedload(models.Occupant.unit)).filter(models.Occupant.id == db_txn.occupant_id).first()

    rich_txn_details = {
        "source": "transactions",
        "txn_type": db_txn.type.value if hasattr(db_txn.type, "value") else str(db_txn.type),
        "category": db_txn.category.value if hasattr(db_txn.category, "value") else str(db_txn.category),
        "resident_name": occupant_obj.name if occupant_obj else db_txn.expense_description,
        "unit_no": occupant_obj.unit.unit_no if (occupant_obj and occupant_obj.unit) else None,
        "received_by": db_txn.generated_by or user.username,
        "credited_to": db_txn.credited_to,
        "transfer_from": db_txn.transfer_from,
        "payment_mode": db_txn.payment_mode,
        "date": db_txn.date.strftime("%Y-%m-%d") if db_txn.date else None,
        "amount": str(db_txn.amount),
        "auto_approved": is_super,
    }
    _audit(db, models.AuditAction.created, "transaction", db_txn.id, user, rich_txn_details)

    if is_super:
        try:
            from backend.approval_endpoints import _apply_treasury_effect
        except ImportError:
            from approval_endpoints import _apply_treasury_effect
        _apply_treasury_effect(db, db_txn)
        if db_txn.occupant_id and db_txn.category == models.TransactionCategory.maintenance:
            occupant = occupant_obj or db.query(models.Occupant).filter(models.Occupant.id == db_txn.occupant_id).first()
            if occupant and (occupant.last_paid_month is None or db_txn.date > occupant.last_paid_month):
                occupant.last_paid_month = db_txn.date
                db.add(occupant)
        _audit(db, models.AuditAction.approved, "transaction", db_txn.id, user, {**rich_txn_details, "source": "super_admin_direct"})
    else:
        super_admins = db.query(models.User).filter(models.User.role == models.UserRole.super_admin).all()
        for sa in super_admins:
            msg = f"{user.username} submitted a transaction of ₨{db_txn.amount}."
            if sa.username == db_txn.credited_to:
                db.add(models.Notification(user_id=sa.id, type="approval_request", title="Action Required: Pending Approval", message=msg, transaction_id=db_txn.id))
            else:
                db.add(models.Notification(user_id=sa.id, type="info", title=f"Pending Approval for {db_txn.credited_to}", message=msg, transaction_id=db_txn.id))

    db.commit()
    db.refresh(db_txn)
    return db_txn


@app.get("/api/dashboard/metrics", response_model=schemas.DashboardMetrics)
def get_dashboard_metrics(
    db: Session = Depends(get_db),
    user: models.User = Depends(require_permission("overview")),
):
    now = datetime.now()
    current_month = now.month
    current_year = now.year

    # Single aggregate query over transactions (eliminates 4-5 separate roundtrips)
    txn_agg = db.query(
        func.coalesce(
            func.sum(
                case(
                    (
                        (models.Transaction.type == models.TransactionType.INFLOW)
                        & (models.Transaction.status == models.TransactionStatus.approved)
                        & (func.extract('month', models.Transaction.date) == current_month)
                        & (func.extract('year', models.Transaction.date) == current_year),
                        models.Transaction.amount,
                    ),
                    else_=0,
                )
            ),
            0,
        ).label("total_rev"),
        func.coalesce(
            func.sum(
                case(
                    (
                        (models.Transaction.category == models.TransactionCategory.ad_revenue)
                        & (models.Transaction.status == models.TransactionStatus.approved),
                        models.Transaction.amount,
                    ),
                    else_=0,
                )
            ),
            0,
        ).label("ad_rev"),
        func.coalesce(
            func.sum(
                case(
                    (
                        (models.Transaction.type == models.TransactionType.INFLOW)
                        & (models.Transaction.status == models.TransactionStatus.approved),
                        models.Transaction.amount,
                    ),
                    else_=0,
                )
            ),
            0,
        ).label("all_inflows"),
        func.coalesce(
            func.sum(
                case(
                    (
                        (models.Transaction.type == models.TransactionType.OUTFLOW)
                        & (models.Transaction.status == models.TransactionStatus.approved),
                        models.Transaction.amount,
                    ),
                    else_=0,
                )
            ),
            0,
        ).label("all_outflows"),
        func.coalesce(
            func.sum(
                case(
                    (models.Transaction.status == models.TransactionStatus.pending, 1),
                    else_=0,
                )
            ),
            0,
        ).label("pending_count"),
    ).one()

    total_rev = Decimal(str(txn_agg.total_rev or 0))
    ad_rev = Decimal(str(txn_agg.ad_rev or 0))
    pending_count = int(txn_agg.pending_count or 0)

    # Treasury Balance: latest FundsInHandEntry snapshot + any approved transactions after that snapshot's month
    holders = ["Naveed", "Asif", "Dilshad", "Ali", "Danish"]
    latest_period = db.query(func.max(models.FundsInHandEntry.period)).scalar()
    if latest_period is not None:
        snapshot_balance = (
            db.query(func.sum(models.FundsInHandEntry.amount))
            .filter(
                models.FundsInHandEntry.period == latest_period,
                models.FundsInHandEntry.person.in_(holders),
            )
            .scalar()
            or Decimal("0.00")
        )
        cutoff_dt = (
            datetime(latest_period.year + 1, 1, 1)
            if latest_period.month == 12
            else datetime(latest_period.year, latest_period.month + 1, 1)
        )
        post_agg = db.query(
            func.coalesce(
                func.sum(case((models.Transaction.type == models.TransactionType.INFLOW, models.Transaction.amount), else_=0)),
                0,
            ).label("inflows"),
            func.coalesce(
                func.sum(case((models.Transaction.type == models.TransactionType.OUTFLOW, models.Transaction.amount), else_=0)),
                0,
            ).label("outflows"),
        ).filter(
            models.Transaction.status == models.TransactionStatus.approved,
            models.Transaction.date >= cutoff_dt,
        ).one()
        treasury_balance = Decimal(str(snapshot_balance)) + Decimal(str(post_agg.inflows or 0)) - Decimal(str(post_agg.outflows or 0))
    else:
        treasury_balance = Decimal(str(txn_agg.all_inflows or 0)) - Decimal(str(txn_agg.all_outflows or 0))

    # Total overdues derived from tenant expected dues.
    occupants = db.query(models.Occupant).all()
    total_overdues = sum((_compute_expected_dues(occupant, as_of=now) for occupant in occupants), Decimal("0.00"))

    # Total apartments
    total_apartments = db.query(func.count(models.Unit.id)).scalar() or 0

    # Advance payments: residents whose last_paid_month >= current month (full months ahead + partial advance)
    curr_idx = _month_index(now.year, now.month)
    advance_count_amount = Decimal("0.00")
    for occ in occupants:
        if not occ.last_paid_month:
            continue
        paid_idx = _month_index(occ.last_paid_month.year, occ.last_paid_month.month)
        if paid_idx < curr_idx:
            continue
        months_ahead = max(0, paid_idx - curr_idx)
        partial_adv = Decimal(str(occ.partial_paid_amount or 0))
        if months_ahead > 0 or partial_adv > 0:
            base = occ.monthly_maintenance_fee or Decimal("0.00")
            extra_cars = max(0, int(occ.car_count or 1) - 1)
            extra = occ.extra_car_maintenance_fee or Decimal("0.00")
            monthly_fee = base + extra * extra_cars
            advance_count_amount += (monthly_fee * months_ahead) + partial_adv

    return schemas.DashboardMetrics(
        total_revenue=total_rev,
        treasury_balance=treasury_balance,
        total_overdues=total_overdues,
        ad_revenue=ad_rev,
        total_apartments=total_apartments,
        advance_payments=advance_count_amount,
        pending_approvals=pending_count,
    )


@app.get("/api/reports/monthly", response_model=schemas.MonthlyReportOut)
def get_monthly_report(
    year: int = Query(..., ge=1900, le=2100),
    month: int = Query(..., ge=1, le=12),
    db: Session = Depends(get_db),
    user: models.User = Depends(require_permission("analytics")),
):
    # Transaction-based totals (approved only for financial accuracy)
    base = db.query(models.Transaction).filter(
        func.extract("year", models.Transaction.date) == year,
        func.extract("month", models.Transaction.date) == month,
    )
    approved_base = base.filter(models.Transaction.status == models.TransactionStatus.approved)

    maintenance_received = approved_base.filter(
        models.Transaction.type == models.TransactionType.INFLOW,
        models.Transaction.category == models.TransactionCategory.maintenance,
    ).with_entities(func.coalesce(func.sum(models.Transaction.amount), 0)).scalar() or Decimal("0.00")

    inflow_total = approved_base.filter(models.Transaction.type == models.TransactionType.INFLOW).with_entities(
        func.coalesce(func.sum(models.Transaction.amount), 0)
    ).scalar() or Decimal("0.00")
    outflow_total = approved_base.filter(models.Transaction.type == models.TransactionType.OUTFLOW).with_entities(
        func.coalesce(func.sum(models.Transaction.amount), 0)
    ).scalar() or Decimal("0.00")
    transfer_total = approved_base.filter(models.Transaction.type == models.TransactionType.TRANSFER).with_entities(
        func.coalesce(func.sum(models.Transaction.amount), 0)
    ).scalar() or Decimal("0.00")

    inflow_by_category = {}
    for cat, total in (
        approved_base.filter(models.Transaction.type == models.TransactionType.INFLOW)
        .with_entities(models.Transaction.category, func.sum(models.Transaction.amount))
        .group_by(models.Transaction.category)
        .all()
    ):
        inflow_by_category[str(cat.value if hasattr(cat, "value") else cat)] = total or Decimal("0.00")

    outflow_by_category = {}
    for cat, total in (
        approved_base.filter(models.Transaction.type == models.TransactionType.OUTFLOW)
        .with_entities(models.Transaction.category, func.sum(models.Transaction.amount))
        .group_by(models.Transaction.category)
        .all()
    ):
        outflow_by_category[str(cat.value if hasattr(cat, "value") else cat)] = total or Decimal("0.00")

    # History-based treasury opening/closing if available, otherwise compute from cumulative approved transactions
    period = date(year, month, 1)
    period_start_dt = datetime(year, month, 1)
    next_month_dt = datetime(year + 1, 1, 1) if month == 12 else datetime(year, month + 1, 1)

    treasury_opening = (
        db.query(models.FundsPositionEntry.amount)
        .filter(
            models.FundsPositionEntry.period == period,
            models.FundsPositionEntry.section == "opening_balance",
            models.FundsPositionEntry.label == "Cash in Hand - Opening Balance",
        )
        .scalar()
    )
    treasury_closing = (
        db.query(models.FundsPositionEntry.amount)
        .filter(
            models.FundsPositionEntry.period == period,
            models.FundsPositionEntry.section == "closing_balance",
            models.FundsPositionEntry.label == "Cash in Hand - Closing Balance",
        )
        .scalar()
    )

    if treasury_opening is None:
        prior_snap = (
            db.query(models.FundsPositionEntry.period, models.FundsPositionEntry.amount)
            .filter(
                models.FundsPositionEntry.period < period,
                models.FundsPositionEntry.section == "closing_balance",
                models.FundsPositionEntry.label == "Cash in Hand - Closing Balance",
            )
            .order_by(models.FundsPositionEntry.period.desc())
            .first()
        )
        if prior_snap is not None:
            snap_period, snap_amt = prior_snap
            snap_cutoff_dt = (
                datetime(snap_period.year + 1, 1, 1)
                if snap_period.month == 12
                else datetime(snap_period.year, snap_period.month + 1, 1)
            )
            delta_agg = db.query(
                func.coalesce(
                    func.sum(case((models.Transaction.type == models.TransactionType.INFLOW, models.Transaction.amount), else_=0)),
                    0,
                ).label("inflows"),
                func.coalesce(
                    func.sum(case((models.Transaction.type == models.TransactionType.OUTFLOW, models.Transaction.amount), else_=0)),
                    0,
                ).label("outflows"),
            ).filter(
                models.Transaction.status == models.TransactionStatus.approved,
                models.Transaction.date >= snap_cutoff_dt,
                models.Transaction.date < period_start_dt,
            ).one()
            treasury_opening = Decimal(str(snap_amt or 0)) + Decimal(str(delta_agg.inflows or 0)) - Decimal(str(delta_agg.outflows or 0))
        else:
            prior_agg = db.query(
                func.coalesce(
                    func.sum(case((models.Transaction.type == models.TransactionType.INFLOW, models.Transaction.amount), else_=0)),
                    0,
                ).label("inflows"),
                func.coalesce(
                    func.sum(case((models.Transaction.type == models.TransactionType.OUTFLOW, models.Transaction.amount), else_=0)),
                    0,
                ).label("outflows"),
            ).filter(
                models.Transaction.status == models.TransactionStatus.approved,
                models.Transaction.date < period_start_dt,
            ).one()
            treasury_opening = Decimal(str(prior_agg.inflows or 0)) - Decimal(str(prior_agg.outflows or 0))

    if treasury_closing is None:
        treasury_closing = Decimal(str(treasury_opening)) + Decimal(str(inflow_total)) - Decimal(str(outflow_total))

    # Per-treasurer rollups for the month (approved only)
    inflow_by_treasurer: dict[str, Decimal] = {}
    outflow_by_treasurer: dict[str, Decimal] = {}
    treasurer_rows = (
        base.filter(models.Transaction.status == models.TransactionStatus.approved)
        .with_entities(
            models.Transaction.type,
            models.Transaction.credited_to,
            func.sum(models.Transaction.amount),
        )
        .group_by(models.Transaction.type, models.Transaction.credited_to)
        .all()
    )
    for ttype, holder, total in treasurer_rows:
        if not holder:
            continue
        bucket = inflow_by_treasurer if ttype == models.TransactionType.INFLOW else (
            outflow_by_treasurer if ttype == models.TransactionType.OUTFLOW else None
        )
        if bucket is None:
            continue
        bucket[holder] = bucket.get(holder, Decimal("0.00")) + (total or Decimal("0.00"))

    # Detailed line items for the month
    rows = (
        base.order_by(models.Transaction.date.asc(), models.Transaction.id.asc()).all()
    )
    occupant_ids = {row.occupant_id for row in rows if row.occupant_id}
    occupants_map: dict[int, models.Occupant] = {}
    if occupant_ids:
        for occ in db.query(models.Occupant).filter(models.Occupant.id.in_(occupant_ids)).all():
            occupants_map[occ.id] = occ

    transactions = []
    for row in rows:
        occ = occupants_map.get(row.occupant_id) if row.occupant_id else None
        transactions.append(
            schemas.MonthlyTransactionLine(
                id=row.id,
                date=row.date,
                type=row.type.value if hasattr(row.type, "value") else str(row.type),
                category=row.category.value if hasattr(row.category, "value") else str(row.category),
                amount=row.amount,
                receipt_no=row.receipt_no,
                occupant_name=occ.name if occ else None,
                unit_no=occ.unit.unit_no if occ and occ.unit else None,
                notes=row.notes,
                expense_description=row.expense_description,
                expense_details=row.expense_details,
                generated_by=row.generated_by,
                credited_to=row.credited_to,
                transfer_from=row.transfer_from,
                payment_mode=row.payment_mode,
                status=row.status.value if hasattr(row.status, "value") else str(row.status),
            )
        )

    # Treasurer balance snapshot — pick the latest FundsInHandEntry period <= report month
    period_date = date(year, month, 1)
    split_period = (
        db.query(func.max(models.FundsInHandEntry.period))
        .filter(models.FundsInHandEntry.period <= period_date)
        .scalar()
    )
    treasurer_split: list[schemas.TreasurerSplit] = []
    holders_order = ["Danish", "Ali", "Dilshad", "Asif", "Naveed"]
    balances = {h: Decimal("0.00") for h in holders_order}
    if split_period:
        for person, amount in (
            db.query(models.FundsInHandEntry.person, models.FundsInHandEntry.amount)
            .filter(models.FundsInHandEntry.period == split_period)
            .all()
        ):
            if person in balances:
                balances[person] = Decimal(str(amount or 0))
        txns_start_dt = (
            datetime(split_period.year + 1, 1, 1)
            if split_period.month == 12
            else datetime(split_period.year, split_period.month + 1, 1)
        )
    else:
        txns_start_dt = datetime(1900, 1, 1)

    if not split_period or split_period < period_date:
        cum_txns = (
            db.query(
                models.Transaction.type,
                models.Transaction.credited_to,
                models.Transaction.transfer_from,
                models.Transaction.amount,
            )
            .filter(
                models.Transaction.status == models.TransactionStatus.approved,
                models.Transaction.date >= txns_start_dt,
                models.Transaction.date < next_month_dt,
            )
            .all()
        )
        for ttype, cred, tfrom, amt in cum_txns:
            a = Decimal(str(amt or 0))
            if ttype == models.TransactionType.INFLOW and cred in balances:
                balances[cred] += a
            elif ttype == models.TransactionType.OUTFLOW and cred in balances:
                balances[cred] -= a
            elif ttype == models.TransactionType.TRANSFER:
                if cred in balances:
                    balances[cred] += a
                if tfrom in balances:
                    balances[tfrom] -= a
    for h in holders_order:
        treasurer_split.append(schemas.TreasurerSplit(person=h, amount=balances[h]))

    net_flow = inflow_total - outflow_total

    return schemas.MonthlyReportOut(
        year=year,
        month=month,
        maintenance_received=maintenance_received,
        inflow_total=inflow_total,
        outflow_total=outflow_total,
        transfer_total=transfer_total,
        net_flow=net_flow,
        treasury_opening=treasury_opening,
        treasury_closing=treasury_closing,
        inflow_by_category=inflow_by_category,
        outflow_by_category=outflow_by_category,
        inflow_by_treasurer=inflow_by_treasurer,
        outflow_by_treasurer=outflow_by_treasurer,
        transactions=transactions,
        treasurer_split=treasurer_split,
    )


@app.get("/api/reports/monthly/export")
def export_monthly_report_excel(
    year: int = Query(..., ge=2026, le=2100),
    month: int = Query(..., ge=1, le=12),
    db: Session = Depends(get_db),
    user: models.User = Depends(require_permission("analytics")),
):
    """Export Monthly Summary Sheet / Funds Position in the exact uploaded Excel format."""
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, PatternFill, Border, Side

    report = get_monthly_report(year=year, month=month, db=db, user=user)

    approved_txns = (
        db.query(models.Transaction)
        .filter(
            func.extract("year", models.Transaction.date) == year,
            func.extract("month", models.Transaction.date) == month,
            models.Transaction.status == models.TransactionStatus.approved,
        )
        .all()
    )

    inflow_lines = {
        "Maintenance": Decimal("0.00"),
        "Maintenance Shop A": Decimal("0.00"),
        "Rent Community Hall": Decimal("0.00"),
        "Advertisment": Decimal("0.00"),
        "Advertisement Utility Bill Collection": Decimal("0.00"),
        "Scrap Sale": Decimal("0.00"),
    }

    outflow_lines_order = [
        "Water Tanker",
        "Salaries + Security Gurads",
        "Lift Work + Monthly Maintenance",
        "Petty Cash Expenses",
        "Utilities - Kelectric",
        "Electrical Work Expenses",
        "Generator & Diesel Exp",
        "Building Colour",
        "Building Maintenance - Others",
        "Play Area Expense",
        "Entertainment Expense",
        "Water - Machine and Plumbering Work",
        "Qurbani Expenses",
        "Mosque/Ramzan Expenses",
        "Gym Expense",
        "Building Assets",
        "Camera, Intercom and Internet Expenses",
    ]
    outflow_lines = {label: Decimal("0.00") for label in outflow_lines_order}
    outflow_alias = {
        "water tanker": "Water Tanker",
        "salaries + security guards": "Salaries + Security Gurads",
        "salaries + security gurads": "Salaries + Security Gurads",
        "salaries": "Salaries + Security Gurads",
        "lift work + monthly maintenance": "Lift Work + Monthly Maintenance",
        "petty cash expenses": "Petty Cash Expenses",
        "utilities - kelectric": "Utilities - Kelectric",
        "electrical work expenses": "Electrical Work Expenses",
        "generator & diesel exp": "Generator & Diesel Exp",
        "building colour": "Building Colour",
        "building maintenance - others": "Building Maintenance - Others",
        "play area expense": "Play Area Expense",
        "entertainment expense": "Entertainment Expense",
        "water - machine and plumbering work": "Water - Machine and Plumbering Work",
        "qurbani expenses": "Qurbani Expenses",
        "mosque/ramzan expenses": "Mosque/Ramzan Expenses",
        "gym expense": "Gym Expense",
        "building assets": "Building Assets",
        "camera, intercom and internet expenses": "Camera, Intercom and Internet Expenses",
    }

    for txn in approved_txns:
        amt = Decimal(str(txn.amount or 0))
        cat_val = txn.category.value if hasattr(txn.category, "value") else str(txn.category)
        src_name = (txn.extra_source_name or "").lower()
        notes = (txn.notes or "").lower()
        exp_desc = (txn.expense_description or "").strip().lower()

        if txn.type == models.TransactionType.INFLOW:
            if "shop a" in notes or "shop a" in src_name:
                inflow_lines["Maintenance Shop A"] += amt
            elif "community hall" in src_name or "community hall" in notes:
                inflow_lines["Rent Community Hall"] += amt
            elif "utility bill" in src_name or "utility bill" in notes:
                inflow_lines["Advertisement Utility Bill Collection"] += amt
            elif "scrap" in src_name or "scrap" in notes:
                inflow_lines["Scrap Sale"] += amt
            elif cat_val == "ad_revenue" or "advert" in src_name or "advert" in notes:
                inflow_lines["Advertisment"] += amt
            elif cat_val == "maintenance":
                inflow_lines["Maintenance"] += amt
            else:
                inflow_lines["Scrap Sale"] += amt
        elif txn.type == models.TransactionType.OUTFLOW:
            matched = outflow_alias.get(exp_desc)
            if not matched:
                for k, target in outflow_alias.items():
                    if k in exp_desc or k in notes:
                        matched = target
                        break
            outflow_lines[matched or "Building Maintenance - Others"] += amt

    wb = Workbook()
    ws = wb.active
    month_name = date(year, month, 1).strftime("%B %Y")
    ws.title = date(year, month, 1).strftime("%b %Y")

    bold_title = Font(name="Calibri", size=14, bold=True)
    bold_sub = Font(name="Calibri", size=12, bold=True)
    bold_sec = Font(name="Calibri", size=11, bold=True)
    bold_total = Font(name="Calibri", size=11, bold=True)
    regular = Font(name="Calibri", size=11)
    header_fill = PatternFill(start_color="F1F5F9", end_color="F1F5F9", fill_type="solid")
    thin_side = Side(style="thin", color="CBD5E1")
    top_bottom_border = Border(top=thin_side, bottom=thin_side)
    num_fmt = "#,##0"

    ws["A1"] = "Anum Vista"
    ws["A1"].font = bold_title
    ws["A2"] = f"Summary Sheet / Funds Position - {year}"
    ws["A2"].font = bold_sub
    ws["C2"] = month_name
    ws["C2"].font = bold_sub
    ws["C2"].alignment = Alignment(horizontal="right")

    # Row 5: Opening Balance
    ws["A5"] = "Cash in Hand - Opening Balance"
    ws["A5"].font = bold_sec
    ws["C5"] = float(report.treasury_opening or Decimal("0.00"))
    ws["C5"].font = bold_sec
    ws["C5"].number_format = num_fmt

    # Row 6: Inflow
    ws["A6"] = "Inflow"
    ws["A6"].font = bold_sec
    ws["A6"].fill = header_fill
    ws["B6"].fill = header_fill
    ws["C6"].fill = header_fill

    row_idx = 7
    inflow_start = row_idx
    for label, val in inflow_lines.items():
        ws[f"B{row_idx}"] = label
        ws[f"B{row_idx}"].font = regular
        ws[f"C{row_idx}"] = float(val)
        ws[f"C{row_idx}"].font = regular
        ws[f"C{row_idx}"].number_format = num_fmt
        row_idx += 1
    inflow_end = row_idx - 1

    ws[f"B{row_idx}"] = "Total Inflow"
    ws[f"B{row_idx}"].font = bold_total
    ws[f"C{row_idx}"] = f"=SUM(C{inflow_start}:C{inflow_end})"
    ws[f"C{row_idx}"].font = bold_total
    ws[f"C{row_idx}"].number_format = num_fmt
    ws[f"C{row_idx}"].border = top_bottom_border
    total_inflow_row = row_idx
    row_idx += 2

    # Outflow
    ws[f"A{row_idx}"] = "Outflow"
    ws[f"A{row_idx}"].font = bold_sec
    ws[f"A{row_idx}"].fill = header_fill
    ws[f"B{row_idx}"].fill = header_fill
    ws[f"C{row_idx}"].fill = header_fill
    row_idx += 1

    outflow_start = row_idx
    for label in outflow_lines_order:
        ws[f"B{row_idx}"] = label
        ws[f"B{row_idx}"].font = regular
        ws[f"C{row_idx}"] = float(outflow_lines[label])
        ws[f"C{row_idx}"].font = regular
        ws[f"C{row_idx}"].number_format = num_fmt
        row_idx += 1
    outflow_end = row_idx - 1

    ws[f"B{row_idx}"] = "Total Outflow"
    ws[f"B{row_idx}"].font = bold_total
    ws[f"C{row_idx}"] = f"=SUM(C{outflow_start}:C{outflow_end})"
    ws[f"C{row_idx}"].font = bold_total
    ws[f"C{row_idx}"].number_format = num_fmt
    ws[f"C{row_idx}"].border = top_bottom_border
    total_outflow_row = row_idx
    row_idx += 2

    # Closing Balance
    ws[f"A{row_idx}"] = "Cash in Hand - Closing Balance"
    ws[f"A{row_idx}"].font = bold_sec
    ws[f"C{row_idx}"] = f"=C5+C{total_inflow_row}-C{total_outflow_row}"
    ws[f"C{row_idx}"].font = bold_sec
    ws[f"C{row_idx}"].number_format = num_fmt
    ws[f"C{row_idx}"].border = top_bottom_border
    row_idx += 2

    # Funds in Hand
    ws[f"A{row_idx}"] = "Funds in Hand"
    ws[f"A{row_idx}"].font = bold_sec
    ws[f"A{row_idx}"].fill = header_fill
    ws[f"B{row_idx}"].fill = header_fill
    ws[f"C{row_idx}"].fill = header_fill
    row_idx += 1

    split_map = {s.person: Decimal(str(s.amount or 0)) for s in report.treasurer_split}
    funds_start = row_idx
    for holder in ["Danish", "Ali", "Dilshad", "Asif", "Naveed"]:
        ws[f"B{row_idx}"] = holder
        ws[f"B{row_idx}"].font = regular
        ws[f"C{row_idx}"] = float(split_map.get(holder, Decimal("0.00")))
        ws[f"C{row_idx}"].font = regular
        ws[f"C{row_idx}"].number_format = num_fmt
        row_idx += 1
    funds_end = row_idx - 1

    ws[f"B{row_idx}"] = "Total Funds in Hand"
    ws[f"B{row_idx}"].font = bold_total
    ws[f"C{row_idx}"] = f"=SUM(C{funds_start}:C{funds_end})"
    ws[f"C{row_idx}"].font = bold_total
    ws[f"C{row_idx}"].number_format = num_fmt
    ws[f"C{row_idx}"].border = top_bottom_border

    ws.column_dimensions["A"].width = 30
    ws.column_dimensions["B"].width = 40
    ws.column_dimensions["C"].width = 18

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    filename = f"Anum_Vista_Summary_Funds_Position_{year}_{month:02d}.xlsx"
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/api/treasury/current")
def get_current_treasury_split(
    db: Session = Depends(get_db),
    user: models.User = Depends(require_permission("treasury")),
):
    """
    Returns latest known split across the named holders from funds_in_hand_entries.
    """
    holders = ["Naveed", "Asif", "Dilshad", "Ali", "Danish"]
    latest_period = db.query(func.max(models.FundsInHandEntry.period)).scalar()
    by_holder = {h: Decimal("0.00") for h in holders}
    if latest_period is not None:
        rows = (
            db.query(models.FundsInHandEntry.person, models.FundsInHandEntry.amount)
            .filter(models.FundsInHandEntry.period == latest_period)
            .filter(models.FundsInHandEntry.person.in_(holders))
            .all()
        )
        for person, amount in rows:
            by_holder[person] = Decimal(str(amount or 0))
        cutoff_dt = (
            datetime(latest_period.year + 1, 1, 1)
            if latest_period.month == 12
            else datetime(latest_period.year, latest_period.month + 1, 1)
        )
        txns = (
            db.query(
                models.Transaction.type,
                models.Transaction.credited_to,
                models.Transaction.transfer_from,
                models.Transaction.amount,
            )
            .filter(
                models.Transaction.status == models.TransactionStatus.approved,
                models.Transaction.date >= cutoff_dt,
            )
            .all()
        )
    else:
        txns = (
            db.query(
                models.Transaction.type,
                models.Transaction.credited_to,
                models.Transaction.transfer_from,
                models.Transaction.amount,
            )
            .filter(models.Transaction.status == models.TransactionStatus.approved)
            .all()
        )
    for ttype, cred, tfrom, amt in txns:
        a = Decimal(str(amt or 0))
        if ttype == models.TransactionType.INFLOW and cred in by_holder:
            by_holder[cred] += a
        elif ttype == models.TransactionType.OUTFLOW and cred in by_holder:
            by_holder[cred] -= a
        elif ttype == models.TransactionType.TRANSFER:
            if cred in by_holder:
                by_holder[cred] += a
            if tfrom in by_holder:
                by_holder[tfrom] -= a
    return {
        "period": latest_period,
        "holders": {person: str(amount) for person, amount in by_holder.items()},
    }


@app.get("/api/history/funds-position", response_model=List[schemas.FundsPositionEntryOut])
def get_funds_position_history(
    db: Session = Depends(get_db),
    year: int | None = Query(default=None, ge=1900, le=2100),
    user: models.User = Depends(require_senior_or_super),
):
    q = db.query(models.FundsPositionEntry).order_by(models.FundsPositionEntry.period.asc())
    if year is not None:
        q = q.filter(func.extract("year", models.FundsPositionEntry.period) == year)
    return q.all()


@app.get("/api/history/funds-in-hand", response_model=List[schemas.FundsInHandEntryOut])
def get_funds_in_hand_history(
    db: Session = Depends(get_db),
    year: int | None = Query(default=None, ge=1900, le=2100),
    user: models.User = Depends(require_senior_or_super),
):
    q = db.query(models.FundsInHandEntry).order_by(models.FundsInHandEntry.period.asc(), models.FundsInHandEntry.person.asc())
    if year is not None:
        q = q.filter(func.extract("year", models.FundsInHandEntry.period) == year)
    return q.all()


@app.get("/api/history/outstanding-maintenance", response_model=List[schemas.OutstandingMaintenanceSnapshotOut])
def get_outstanding_maintenance_history(
    db: Session = Depends(get_db),
    as_of: date | None = None,
    user: models.User = Depends(require_senior_or_super),
):
    q = db.query(models.OutstandingMaintenanceSnapshot).order_by(models.OutstandingMaintenanceSnapshot.unit_no.asc())
    if as_of is not None:
        q = q.filter(models.OutstandingMaintenanceSnapshot.as_of == as_of)
    return q.all()


# ─── RESIDENT LEDGER ─────────────────────────────────────────────────────────
@app.get("/api/tenants/{occupant_id}/ledger", response_model=schemas.LedgerOut)
def get_resident_ledger(
    occupant_id: int,
    year: int = Query(default=None, ge=1900, le=2100),
    db: Session = Depends(get_db),
    user: models.User = Depends(require_permission("reports_ledger")),
):
    occupant = db.query(models.Occupant).filter(models.Occupant.id == occupant_id).first()
    if not occupant:
        raise HTTPException(status_code=404, detail="Tenant not found")

    target_year = year or datetime.now().year
    extra_cars = max(0, int(occupant.car_count or 1) - 1)
    extra_fee = occupant.extra_car_maintenance_fee or Decimal("0.00")
    base_fee = occupant.monthly_maintenance_fee or Decimal("0.00")
    monthly_fee = base_fee + (extra_fee * extra_cars)

    # Get all approved maintenance transactions for this occupant
    txns = (
        db.query(models.Transaction)
        .filter(
            models.Transaction.occupant_id == occupant_id,
            models.Transaction.category == models.TransactionCategory.maintenance,
            models.Transaction.status == models.TransactionStatus.approved,
        )
        .order_by(models.Transaction.date.asc())
        .all()
    )

    # Build a map: month_key -> list of transaction ids and amounts
    month_txns: dict[str, list[tuple[int, Decimal]]] = {}
    for tx in txns:
        if tx.date:
            key = f"{tx.date.year}-{tx.date.month:02d}"
            month_txns.setdefault(key, []).append((tx.id, tx.amount))

    month_names = ["", "January", "February", "March", "April", "May", "June",
                   "July", "August", "September", "October", "November", "December"]
    now = datetime.now()
    current_key = f"{now.year}-{now.month:02d}"

    entries = []
    for m in range(1, 13):
        key = f"{target_year}-{m:02d}"
        paid_list = month_txns.get(key, [])
        total_paid = sum(amt for _, amt in paid_list)
        tx_ids = [tid for tid, _ in paid_list]

        # Determine status
        if total_paid >= monthly_fee:
            if key > current_key:
                status = "advance"
            else:
                status = "paid"
        elif total_paid > 0:
            status = "partial"
        elif key <= current_key:
            # Check if this month was covered by last_paid_month
            if occupant.last_paid_month:
                paid_key = f"{occupant.last_paid_month.year}-{occupant.last_paid_month.month:02d}"
                if key <= paid_key:
                    status = "paid"
                    total_paid = monthly_fee  # covered
                else:
                    status = "pending"
            else:
                status = "pending"
        else:
            status = "upcoming"

        entries.append(schemas.LedgerEntry(
            month_key=key,
            label=f"{month_names[m]} {target_year}",
            status=status,
            amount_due=monthly_fee,
            amount_paid=total_paid,
            transaction_ids=tx_ids,
        ))

    return schemas.LedgerOut(
        occupant_id=occupant.id,
        occupant_name=occupant.name,
        unit_no=occupant.unit.unit_no if occupant.unit else "",
        monthly_fee=monthly_fee,
        entries=entries,
    )


# ─── REPORTS ─────────────────────────────────────────────────────────────────
@app.get("/api/reports/pending-dues", response_model=schemas.PendingDuesReport)
def get_pending_dues_report(
    db: Session = Depends(get_db),
    user: models.User = Depends(require_permission("reports_ledger")),
):
    now = datetime.now()
    occupants = db.query(models.Occupant).all()
    entries = []
    total = Decimal("0.00")

    for occ in occupants:
        dues = _compute_expected_dues(occ)
        if dues <= 0:
            continue
        extra_cars = max(0, int(occ.car_count or 1) - 1)
        extra_fee = occ.extra_car_maintenance_fee or Decimal("0.00")
        base_fee = occ.monthly_maintenance_fee or Decimal("0.00")
        monthly_fee = base_fee + (extra_fee * extra_cars)
        months_overdue = int(dues / monthly_fee) if monthly_fee > 0 else 0
        lp = None
        if occ.last_paid_month:
            lp = f"{occ.last_paid_month.year}-{occ.last_paid_month.month:02d}"
        entries.append(schemas.PendingDuesReportEntry(
            occupant_id=occ.id,
            name=occ.name,
            unit_no=occ.unit.unit_no if occ.unit else "",
            monthly_fee=monthly_fee,
            months_overdue=months_overdue,
            total_due=dues,
            last_paid_month=lp,
        ))
        total += dues

    entries.sort(key=lambda e: e.total_due, reverse=True)
    return schemas.PendingDuesReport(
        as_of=now.strftime("%Y-%m-%d"),
        total_due=total,
        entries=entries,
    )


@app.get("/api/reports/advance-payments", response_model=schemas.AdvancePaymentReport)
def get_advance_payments_report(
    db: Session = Depends(get_db),
    user: models.User = Depends(require_permission("reports_ledger")),
):
    now = datetime.now()
    curr_idx = _month_index(now.year, now.month)
    occupants = db.query(models.Occupant).options(joinedload(models.Occupant.unit)).all()
    entries = []

    for occ in occupants:
        if not occ.last_paid_month:
            continue
        paid_idx = _month_index(occ.last_paid_month.year, occ.last_paid_month.month)
        if paid_idx < curr_idx:
            continue
        months_ahead = max(0, paid_idx - curr_idx)
        partial_adv = Decimal(str(occ.partial_paid_amount or 0))
        if months_ahead > 0 or partial_adv > 0:
            base = occ.monthly_maintenance_fee or Decimal("0.00")
            extra_cars = max(0, int(occ.car_count or 1) - 1)
            extra = occ.extra_car_maintenance_fee or Decimal("0.00")
            monthly_fee = base + extra * extra_cars
            total_adv = (monthly_fee * months_ahead) + partial_adv
            next_rem = max(Decimal("0.00"), monthly_fee - partial_adv) if partial_adv > 0 else Decimal("0.00")
            entries.append(schemas.AdvancePaymentEntry(
                occupant_id=occ.id,
                name=occ.name,
                unit_no=occ.unit.unit_no if occ.unit else "",
                paid_through=f"{occ.last_paid_month.year}-{occ.last_paid_month.month:02d}",
                months_ahead=months_ahead,
                partial_advance_amount=partial_adv,
                total_advance_amount=total_adv,
                next_month_remaining=next_rem,
            ))

    entries.sort(key=lambda e: (e.total_advance_amount, e.months_ahead), reverse=True)
    return schemas.AdvancePaymentReport(
        as_of=now.strftime("%Y-%m-%d"),
        entries=entries,
    )


@app.get("/api/reports/expenses", response_model=schemas.ExpenseReport)
def get_expense_report(
    year: int = Query(..., ge=1900, le=2100),
    month: int = Query(..., ge=1, le=12),
    db: Session = Depends(get_db),
    user: models.User = Depends(require_permission("reports_ledger")),
):
    base = db.query(models.Transaction).filter(
        models.Transaction.type == models.TransactionType.OUTFLOW,
        models.Transaction.status == models.TransactionStatus.approved,
        func.extract("year", models.Transaction.date) == year,
        func.extract("month", models.Transaction.date) == month,
    )

    rows = (
        base.with_entities(
            models.Transaction.category,
            models.Transaction.expense_description,
            func.sum(models.Transaction.amount),
            func.count(models.Transaction.id),
        )
        .group_by(models.Transaction.category, models.Transaction.expense_description)
        .all()
    )

    entries = []
    total = Decimal("0.00")
    for cat, desc, total_amt, cnt in rows:
        cat_val = cat.value if hasattr(cat, "value") else str(cat)
        amt = total_amt or Decimal("0.00")
        entries.append(schemas.ExpenseReportEntry(
            category=cat_val,
            description=desc,
            total=amt,
            count=cnt,
        ))
        total += amt

    entries.sort(key=lambda e: e.total, reverse=True)
    return schemas.ExpenseReport(
        year=year,
        month=month,
        total_expenses=total,
        entries=entries,
    )


@app.get("/api/reports/cash-reconciliation", response_model=schemas.CashReconciliationReport)
def get_cash_reconciliation_report(
    year: int = Query(..., ge=1900, le=2100),
    month: int = Query(..., ge=1, le=12),
    db: Session = Depends(get_db),
    user: models.User = Depends(require_senior_or_super),
):
    base = db.query(models.Transaction).filter(
        models.Transaction.status == models.TransactionStatus.approved,
        func.extract("year", models.Transaction.date) == year,
        func.extract("month", models.Transaction.date) == month,
    )

    inflow = base.filter(models.Transaction.type == models.TransactionType.INFLOW).with_entities(
        func.coalesce(func.sum(models.Transaction.amount), 0)
    ).scalar() or Decimal("0.00")

    outflow = base.filter(models.Transaction.type == models.TransactionType.OUTFLOW).with_entities(
        func.coalesce(func.sum(models.Transaction.amount), 0)
    ).scalar() or Decimal("0.00")

    transfer = base.filter(models.Transaction.type == models.TransactionType.TRANSFER).with_entities(
        func.coalesce(func.sum(models.Transaction.amount), 0)
    ).scalar() or Decimal("0.00")

    # Opening/closing from funds_position_entries if available
    period = date(year, month, 1)
    opening = (
        db.query(func.sum(models.FundsPositionEntry.amount))
        .filter(models.FundsPositionEntry.period == period,
                models.FundsPositionEntry.section == "opening_balance")
        .scalar()
    )
    closing = (
        db.query(func.sum(models.FundsPositionEntry.amount))
        .filter(models.FundsPositionEntry.period == period,
                models.FundsPositionEntry.section == "closing_balance")
        .scalar()
    )

    # Per-treasurer balances for this month
    treasurer_rows = (
        db.query(models.FundsInHandEntry.person, models.FundsInHandEntry.amount)
        .filter(models.FundsInHandEntry.period == period)
        .all()
    )
    by_treasurer = {person: amount for person, amount in treasurer_rows}

    return schemas.CashReconciliationReport(
        year=year,
        month=month,
        opening_balance=opening,
        total_inflow=inflow,
        total_outflow=outflow,
        total_transfer=transfer,
        net_flow=inflow - outflow,
        closing_balance=closing,
        by_treasurer=by_treasurer,
    )


# ─── DUE REMINDERS ──────────────────────────────────────────────────────────
@app.get("/api/reminders/due", response_model=schemas.DueRemindersOut)
def get_due_reminders(
    db: Session = Depends(get_db),
    user: models.User = Depends(require_admin),
):
    """Generate a list of all residents with pending dues, suitable for sending reminders."""
    now = datetime.now()
    occupants = db.query(models.Occupant).all()
    entries = []
    month_names = ["", "January", "February", "March", "April", "May", "June",
                   "July", "August", "September", "October", "November", "December"]

    for occ in occupants:
        dues = _compute_expected_dues(occ)
        if dues <= 0:
            continue

        extra_cars = max(0, int(occ.car_count or 1) - 1)
        extra_fee = occ.extra_car_maintenance_fee or Decimal("0.00")
        base_fee = occ.monthly_maintenance_fee or Decimal("0.00")
        monthly_fee = base_fee + (extra_fee * extra_cars)
        months_overdue = int(dues / monthly_fee) if monthly_fee > 0 else 0

        # Build unpaid month labels
        unpaid_labels = []
        if occ.last_paid_month:
            cursor = date(occ.last_paid_month.year, occ.last_paid_month.month, 1)
            if cursor.month == 12:
                cursor = date(cursor.year + 1, 1, 1)
            else:
                cursor = date(cursor.year, cursor.month + 1, 1)
            current = date(now.year, now.month, 1)
            while cursor <= current:
                unpaid_labels.append(f"{month_names[cursor.month]} {cursor.year}")
                if cursor.month == 12:
                    cursor = date(cursor.year + 1, 1, 1)
                else:
                    cursor = date(cursor.year, cursor.month + 1, 1)
        else:
            unpaid_labels.append(f"{month_names[now.month]} {now.year}")

        entries.append(schemas.DueReminderEntry(
            occupant_id=occ.id,
            name=occ.name,
            unit_no=occ.unit.unit_no if occ.unit else "",
            contact=occ.contact,
            whatsapp_consent=occ.whatsapp_consent or "unknown",
            whatsapp_consent_at=occ.whatsapp_consent_at,
            monthly_fee=monthly_fee,
            months_overdue=months_overdue,
            total_due=dues,
            unpaid_months=unpaid_labels,
        ))

    entries.sort(key=lambda e: e.total_due, reverse=True)
    return schemas.DueRemindersOut(
        generated_at=now.strftime("%Y-%m-%d %H:%M:%S"),
        total_residents_due=len(entries),
        entries=entries,
    )


@app.post("/api/reminders/due/generate")
def generate_due_reminder_notifications(
    db: Session = Depends(get_db),
    user: models.User = Depends(require_senior_or_super),
):
    """Create in-app notification reminders for all super admins about overdue residents."""
    now = datetime.now()
    occupants = db.query(models.Occupant).all()
    overdue_count = 0

    for occ in occupants:
        dues = _compute_expected_dues(occ)
        if dues <= 0:
            continue
        overdue_count += 1

    if overdue_count == 0:
        return {"ok": True, "message": "No overdue residents.", "reminders_sent": 0}

    super_admins = db.query(models.User).filter(models.User.role == models.UserRole.super_admin).all()
    for sa in super_admins:
        db.add(models.Notification(
            user_id=sa.id,
            type="reminder",
            title="Monthly Due Reminder",
            message=f"{overdue_count} resident(s) have pending maintenance dues as of {now.strftime('%B %Y')}. Please review the pending dues report.",
        ))
    db.commit()
    return {"ok": True, "message": f"Reminders sent to {len(super_admins)} super admins.", "reminders_sent": len(super_admins)}


# ─── WHATSAPP INTEGRATION ────────────────────────────────────────────────────
try:
    from backend.whatsapp_service import (
        get_adapter, is_configured, get_provider_name, WhatsAppMessage,
        normalize_whatsapp_phone, PhoneNumberError, receipt_months, build_receipt_pdf,
    )
    from backend import whatsapp_service as whatsapp_service
except ImportError:
    from whatsapp_service import (
        get_adapter, is_configured, get_provider_name, WhatsAppMessage,
        normalize_whatsapp_phone, PhoneNumberError, receipt_months, build_receipt_pdf,
    )
    import whatsapp_service

WHATSAPP_USER_LIMIT = 30
WHATSAPP_USER_WINDOW = timedelta(minutes=10)
WHATSAPP_OCCUPANT_LIMIT = 3
WHATSAPP_OCCUPANT_WINDOW = timedelta(hours=1)
WHATSAPP_BULK_MAX = 10
_WHATSAPP_VOID = {
    models.TransactionStatus.restored,
    models.TransactionStatus.cancelled,
    models.TransactionStatus.rejected,
}


@app.get("/api/whatsapp/config")
def get_whatsapp_config(user: models.User = Depends(require_admin)):
    return {
        "configured": is_configured(),
        "provider": get_provider_name(),
        "receipt_template": whatsapp_service.RECEIPT_TEMPLATE,
        "token_set": bool(os.getenv("WHATSAPP_API_KEY", "").strip() and os.getenv("WHATSAPP_PHONE_NUMBER_ID", "").strip()),
    }


def _whatsapp_phone(raw: str) -> str:
    try:
        return normalize_whatsapp_phone(raw)
    except PhoneNumberError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


def _whatsapp_quota_exceeded(db: Session, user: models.User, occupant_id, count: int) -> Optional[str]:
    now = datetime.utcnow()
    user_recent = db.query(models.WhatsAppSendAttempt).filter(
        models.WhatsAppSendAttempt.user_id == user.id,
        models.WhatsAppSendAttempt.created_at >= now - WHATSAPP_USER_WINDOW,
    ).count()
    if user_recent + count > WHATSAPP_USER_LIMIT:
        return "Too many WhatsApp sends. Wait a few minutes and try again."
    if occupant_id is not None:
        occupant_recent = db.query(models.WhatsAppSendAttempt).filter(
            models.WhatsAppSendAttempt.occupant_id == int(occupant_id),
            models.WhatsAppSendAttempt.created_at >= now - WHATSAPP_OCCUPANT_WINDOW,
        ).count()
        if occupant_recent + count > WHATSAPP_OCCUPANT_LIMIT:
            return "Too many WhatsApp sends to this resident. Try again later."
    return None


def _record_whatsapp_attempt(db: Session, user: models.User, occupant_id, kind: str, count: int = 1):
    """Refuse a burst of sends, then record this attempt."""
    reason = _whatsapp_quota_exceeded(db, user, occupant_id, count)
    if reason:
        raise HTTPException(status_code=429, detail=reason)
    now = datetime.utcnow()
    for _ in range(count):
        db.add(models.WhatsAppSendAttempt(
            user_id=user.id,
            occupant_id=int(occupant_id) if occupant_id is not None else None,
            kind=kind,
            created_at=now,
        ))
    db.commit()


def _agreed_whatsapp_phone(db: Session, occupant_id):
    """Return the stored contact only when this resident has agreed to WhatsApp."""
    if occupant_id is None:
        raise HTTPException(status_code=400, detail="occupant_id is required")
    try:
        occupant_id = int(occupant_id)
    except (TypeError, ValueError):
        raise HTTPException(status_code=400, detail="occupant_id is required")
    occupant = db.query(models.Occupant).filter(models.Occupant.id == occupant_id).first()
    if not occupant:
        raise HTTPException(status_code=404, detail="Resident not found")
    if (occupant.whatsapp_consent or "unknown") != "agreed":
        raise HTTPException(
            status_code=403,
            detail="WhatsApp messages are blocked until this resident has agreed",
        )
    phone = (occupant.contact or "").strip()
    if not phone:
        raise HTTPException(status_code=400, detail="This resident has no phone number")
    return occupant, _whatsapp_phone(phone)


def _receipt_amount(amount) -> str:
    number = Decimal(str(amount))
    if number == number.to_integral():
        return str(int(number))
    return f"{number:.2f}"


def _receipt_filename(receipt_no: str) -> str:
    safe = "".join(ch if ch.isalnum() or ch in "-_" else "-" for ch in receipt_no)[:80]
    return f"Anum-Vista-Receipt-{safe or 'receipt'}.pdf"


def _active_receipt_sends(db: Session, occupant_id: int, months: list[str]):
    rows = db.query(models.WhatsAppReceiptSend).filter(
        models.WhatsAppReceiptSend.occupant_id == occupant_id,
        models.WhatsAppReceiptSend.month.in_(months),
    ).all()
    active = []
    now = datetime.utcnow()
    for row in rows:
        txn = db.query(models.Transaction).filter(models.Transaction.id == row.transaction_id).first()
        stale_send = row.status == "sending" and row.created_at and row.created_at < now - timedelta(minutes=2)
        if txn is None or txn.status in _WHATSAPP_VOID or stale_send:
            db.delete(row)
            continue
        active.append(row)
    return active


@app.get("/api/whatsapp/receipt-sends")
def list_whatsapp_receipt_sends(
    occupant_id: int,
    db: Session = Depends(get_db),
    user: models.User = Depends(require_admin),
):
    rows = db.query(models.WhatsAppReceiptSend).filter(
        models.WhatsAppReceiptSend.occupant_id == occupant_id,
        models.WhatsAppReceiptSend.status == "sent",
    ).all()
    sends = []
    for row in rows:
        txn = db.query(models.Transaction).filter(models.Transaction.id == row.transaction_id).first()
        if txn is None or txn.status in _WHATSAPP_VOID:
            continue
        sends.append({
            "transaction_id": row.transaction_id,
            "month": row.month,
            "sent_at": row.sent_at.isoformat() if row.sent_at else None,
        })
    return {"sends": sends}


@app.post("/api/whatsapp/send-receipt")
def send_whatsapp_receipt(
    payload: dict,
    db: Session = Depends(get_db),
    user: models.User = Depends(require_admin),
):
    from sqlalchemy.exc import IntegrityError

    try:
        transaction_id = int(payload.get("transaction_id"))
    except (TypeError, ValueError):
        raise HTTPException(status_code=400, detail="transaction_id is required")
    txn = db.query(models.Transaction).filter(models.Transaction.id == transaction_id).first()
    if not txn or not txn.occupant_id:
        raise HTTPException(status_code=404, detail="Receipt not found")
    if txn.category != models.TransactionCategory.maintenance:
        raise HTTPException(status_code=400, detail="Only a maintenance receipt can be sent")
    if txn.status != models.TransactionStatus.approved:
        raise HTTPException(status_code=400, detail="Approve the receipt before sending it")

    _record_whatsapp_attempt(db, user, txn.occupant_id, "receipt")
    occupant, phone = _agreed_whatsapp_phone(db, txn.occupant_id)
    months = receipt_months(txn.notes, txn.date or txn.created_at)
    if not months:
        raise HTTPException(status_code=400, detail="This receipt has no month")

    active = _active_receipt_sends(db, occupant.id, months)
    if active:
        db.commit()
        taken = ", ".join(sorted({row.month for row in active}))
        raise HTTPException(
            status_code=409,
            detail=f"A receipt for {taken} was already sent to this resident",
        )
    db.flush()

    for month in months:
        db.add(models.WhatsAppReceiptSend(
            occupant_id=occupant.id,
            transaction_id=txn.id,
            month=month,
            phone=phone,
            status="sending",
            created_at=datetime.utcnow(),
        ))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="A receipt for this month was already sent to this resident")

    when = txn.created_at or txn.date or datetime.utcnow()
    if when.tzinfo is None:
        when = when + timedelta(hours=5)
    amount = _receipt_amount(txn.amount)
    params = {
        "resident_name": occupant.name or "Resident",
        "flat": occupant.unit.unit_no if occupant.unit else "",
        "receipt": txn.receipt_no or f"TXN-{txn.id}",
        "amount": amount,
        "payment_date": when.strftime("%d %b %Y"),
    }
    filename = _receipt_filename(params["receipt"])
    pdf_bytes = build_receipt_pdf({
        **params,
        "months": ", ".join(months),
        "payment_mode": (txn.payment_mode or "cash").replace("_", " "),
    })
    result = whatsapp_service.deliver_receipt_pdf(phone, pdf_bytes, filename, params)
    rows = db.query(models.WhatsAppReceiptSend).filter(
        models.WhatsAppReceiptSend.transaction_id == txn.id,
        models.WhatsAppReceiptSend.status == "sending",
    ).all()
    if not result.success:
        for row in rows:
            db.delete(row)
        db.commit()
        raise HTTPException(status_code=502, detail=result.error or "Failed to send")

    sent_at = datetime.utcnow()
    for row in rows:
        row.status = "sent"
        row.message_id = result.message_id
        row.sent_at = sent_at
    db.commit()
    return {"ok": True, "message": f"Sent to {phone}", "months": months, "message_id": result.message_id}


@app.post("/api/whatsapp/send")
def send_whatsapp_message(
    payload: dict,
    db: Session = Depends(get_db),
    user: models.User = Depends(require_admin),
):
    message = (payload.get("message") or "").strip()
    if not message:
        raise HTTPException(status_code=400, detail="message is required")
    if len(message) > 1000:
        raise HTTPException(status_code=400, detail="Message is too long")
    try:
        occupant_id = int(payload.get("occupant_id"))
    except (TypeError, ValueError):
        raise HTTPException(status_code=400, detail="occupant_id is required")
    _record_whatsapp_attempt(db, user, occupant_id, "reminder")

    occupant, phone = _agreed_whatsapp_phone(db, occupant_id)
    adapter = get_adapter()
    result = adapter.send_message(WhatsAppMessage(to=phone, body=message, occupant_id=occupant.id))

    if result.success:
        return {"ok": True, "message": f"Sent to {phone}", "message_id": result.message_id}
    raise HTTPException(status_code=502, detail=result.error or "Failed to send")


@app.post("/api/whatsapp/send-bulk")
def send_whatsapp_bulk(
    payload: dict,
    db: Session = Depends(get_db),
    user: models.User = Depends(require_senior_or_super),
):
    entries = payload.get("entries", [])
    if not entries:
        raise HTTPException(status_code=400, detail="entries list is required")
    if len(entries) > WHATSAPP_BULK_MAX:
        raise HTTPException(status_code=400, detail=f"Send at most {WHATSAPP_BULK_MAX} messages at a time")
    reason = _whatsapp_quota_exceeded(db, user, None, len(entries))
    if reason:
        raise HTTPException(status_code=429, detail=reason)

    messages = []
    skipped = 0
    for entry in entries:
        message = (entry.get("message") or "").strip()
        occupant_id = entry.get("occupant_id")
        if not message or occupant_id is None or len(message) > 1000:
            skipped += 1
            continue
        try:
            _record_whatsapp_attempt(db, user, occupant_id, "reminder")
            occupant, phone = _agreed_whatsapp_phone(db, occupant_id)
        except HTTPException:
            skipped += 1
            continue
        messages.append(WhatsAppMessage(to=phone, body=message, occupant_id=occupant.id))

    if not messages:
        return {"ok": True, "sent": 0, "failed": 0, "skipped": skipped}

    adapter = get_adapter()
    results = adapter.send_bulk(messages)
    sent = sum(1 for r in results if r.success)
    failed = len(results) - sent
    return {"ok": True, "sent": sent, "failed": failed, "skipped": skipped}
