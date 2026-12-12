from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime, Date, Enum, Numeric, Boolean, Text, UniqueConstraint
from sqlalchemy.orm import relationship
import enum
try:
    from backend.database import Base
except ImportError:
    from database import Base
from datetime import datetime
from decimal import Decimal

class UserRole(str, enum.Enum):
    admin = "admin"
    senior_admin = "senior_admin"
    super_admin = "super_admin"

class UnitType(str, enum.Enum):
    residential = "residential"
    shop = "shop"

class TransactionType(str, enum.Enum):
    INFLOW = "INFLOW"
    OUTFLOW = "OUTFLOW"
    TRANSFER = "TRANSFER"

class TransactionCategory(str, enum.Enum):
    maintenance = "maintenance"
    expense = "expense"
    ad_revenue = "ad_revenue"
    other = "other"

class TransactionStatus(str, enum.Enum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"
    cancelled = "cancelled"
    restored = "restored"

class PaymentMode(str, enum.Enum):
    cash = "cash"
    bank_transfer = "bank_transfer"
    cheque = "cheque"
    online = "online"
    other = "other"

class AuditAction(str, enum.Enum):
    created = "created"
    approved = "approved"
    rejected = "rejected"
    cancelled = "cancelled"
    restored = "restored"
    verified = "verified"
    login = "login"

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    email = Column(String, unique=True, index=True, nullable=True)
    hashed_password = Column(String, nullable=False)
    role = Column(Enum(UserRole), nullable=False, default=UserRole.admin)
    is_active = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)

class Unit(Base):
    __tablename__ = "units"

    id = Column(Integer, primary_key=True, index=True)
    unit_no = Column(String, unique=True, index=True) # e.g., '101', 'Shop-2'
    type = Column(Enum(UnitType), default=UnitType.residential)
    owner_name = Column(String, nullable=True)
    owner_contact = Column(String, nullable=True)
    is_rental = Column(Boolean, nullable=False, default=False)

    occupants = relationship("Occupant", back_populates="unit")


class Occupant(Base):
    __tablename__ = "occupants"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    unit_id = Column(Integer, ForeignKey("units.id"))
    monthly_maintenance_fee = Column(Numeric(10, 2), default=5500.0)
    cnic = Column(String, nullable=True)
    contact = Column(String, nullable=True)
    car_count = Column(Integer, nullable=False, default=1)
    extra_car_maintenance_fee = Column(Numeric(10, 2), nullable=False, default=2000.0)
    status = Column(String, nullable=False, default="occupied") # "occupied" or "vacant"
    last_paid_month = Column(DateTime, nullable=True) # Tracks the latest month they have fully paid till
    partial_paid_amount = Column(Numeric(10, 2), nullable=False, default=Decimal("0.00"))

    # Tenant details for rented units
    is_rental = Column(Boolean, nullable=False, default=False)
    tenant_name = Column(String, nullable=True)
    tenant_contact = Column(String, nullable=True)
    tenant_cnic = Column(String, nullable=True)

    # unknown | agreed | opted_out — applies to the occupant's contact number
    whatsapp_consent = Column(String, nullable=False, default="unknown", server_default="unknown")
    whatsapp_consent_at = Column(DateTime, nullable=True)

    unit = relationship("Unit", back_populates="occupants")
    transactions = relationship("Transaction", back_populates="occupant")


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    occupant_id = Column(Integer, ForeignKey("occupants.id"), nullable=True)
    receipt_no = Column(String, index=True, nullable=True)
    date = Column(DateTime, default=datetime.utcnow)
    amount = Column(Numeric(10, 2), nullable=False)
    type = Column(Enum(TransactionType), nullable=False)
    category = Column(Enum(TransactionCategory), nullable=False)
    notes = Column(String, nullable=True)
    expense_description = Column(String, nullable=True)
    expense_details = Column(String, nullable=True)
    generated_by = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=True)

    # Approval workflow fields
    status = Column(Enum(TransactionStatus), nullable=False, default=TransactionStatus.approved)
    submitted_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    approved_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    approved_at = Column(DateTime, nullable=True)
    rejection_reason = Column(String, nullable=True)
    cancelled_at = Column(DateTime, nullable=True)
    cancel_reason = Column(String, nullable=True)
    credited_to = Column(String, nullable=True)  # treasurer destination (or single holder for inflow/outflow)
    transfer_from = Column(String, nullable=True)  # source treasurer when type=TRANSFER
    payment_mode = Column(String, nullable=True)  # cash, bank_transfer, cheque, online, other
    extra_source_id = Column(Integer, ForeignKey("extra_curricular_sources.id"), nullable=True)
    extra_source_name = Column(String, nullable=True)
    billing_cycle = Column(String, nullable=True)  # quarterly, half_yearly, yearly, one_time
    period_label = Column(String, nullable=True)  # e.g. Q1 2026, H1 2026, 2026
    restored_at = Column(DateTime, nullable=True)
    restored_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    restore_reason = Column(String, nullable=True)
    prev_last_paid_month = Column(DateTime, nullable=True)
    prev_partial_paid_amount = Column(Numeric(10, 2), nullable=True)

    occupant = relationship("Occupant", back_populates="transactions")
    submitted_by = relationship("User", foreign_keys=[submitted_by_user_id])
    approved_by = relationship("User", foreign_keys=[approved_by_user_id])
    restored_by = relationship("User", foreign_keys=[restored_by_user_id])
    extra_source = relationship("ExtraCurricularSource", back_populates="transactions")
    notifications = relationship("Notification", back_populates="transaction")


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    type = Column(String, nullable=False)  # e.g. "approval_request", "approved", "rejected"
    title = Column(String, nullable=False)
    message = Column(Text, nullable=False)
    transaction_id = Column(Integer, ForeignKey("transactions.id"), nullable=True)
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User")
    transaction = relationship("Transaction", back_populates="notifications")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    action = Column(Enum(AuditAction), nullable=False)
    entity_type = Column(String, nullable=False)  # "transaction"
    entity_id = Column(Integer, nullable=True)
    performed_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    performed_by_username = Column(String, nullable=True)
    details = Column(Text, nullable=True)  # JSON string
    created_at = Column(DateTime, default=datetime.utcnow)

    performed_by = relationship("User")


class ExpenseDescription(Base):
    __tablename__ = "expense_descriptions"

    id = Column(Integer, primary_key=True, index=True)
    description = Column(String, unique=True, index=True)


class Advertisement(Base):
    __tablename__ = "advertisements"

    id = Column(Integer, primary_key=True, index=True)
    advertiser_name = Column(String, index=True)
    annual_fee = Column(Numeric(10, 2))


class FundsPositionEntry(Base):
    """
    Raw line items from the 'Summary Sheet / Funds Position' tabs.
    Stored as (period, section, label, amount) so we can preserve history
    and avoid losing detail when the spreadsheet structure changes slightly.
    """

    __tablename__ = "funds_position_entries"

    id = Column(Integer, primary_key=True, index=True)
    period = Column(Date, index=True)  # first day of month
    section = Column(String, index=True)  # e.g. opening_balance, inflow, outflow, closing_balance
    label = Column(String, index=True)  # e.g. Maintenance, Utilities - Kelectric
    amount = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))


class FundsInHandEntry(Base):
    __tablename__ = "funds_in_hand_entries"

    id = Column(Integer, primary_key=True, index=True)
    period = Column(Date, index=True)  # first day of month
    person = Column(String, index=True)
    amount = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))


class OutstandingMaintenanceSnapshot(Base):
    """
    Snapshot rows from the consolidated outstanding maintenance table.
    In the dataset this is 'as of Jan 31, 2026' (but stored generically).
    """

    __tablename__ = "outstanding_maintenance_snapshots"

    id = Column(Integer, primary_key=True, index=True)
    as_of = Column(Date, index=True)
    unit_no = Column(String, index=True)
    resident_name = Column(String, index=True)
    annual_maintenance = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    dues_till_dec_31 = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    maintenance_till_period = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    received_during_year = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    dues_till_period = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))


class ExtraCurricularSource(Base):
    __tablename__ = "extra_curricular_sources"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=False)
    source_type = Column(String, nullable=False, default="other")  # community_hall | advert | other
    billing_cycle = Column(String, nullable=False, default="yearly")  # quarterly | half_yearly | yearly | one_time
    annual_fixed_amount = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    transactions = relationship("Transaction", back_populates="extra_source")


class WhatsAppSendAttempt(Base):
    """One row per WhatsApp send attempt, used to rate-limit staff and residents."""

    __tablename__ = "whatsapp_send_attempts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    occupant_id = Column(Integer, ForeignKey("occupants.id"), nullable=True, index=True)
    kind = Column(String, nullable=False)  # reminder | receipt
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)


class WhatsAppReceiptSend(Base):
    """A maintenance month whose receipt was sent, or is being sent, on WhatsApp."""

    __tablename__ = "whatsapp_receipt_sends"
    __table_args__ = (UniqueConstraint("occupant_id", "month", name="uq_whatsapp_receipt_month"),)

    id = Column(Integer, primary_key=True, index=True)
    occupant_id = Column(Integer, ForeignKey("occupants.id"), nullable=False, index=True)
    transaction_id = Column(Integer, ForeignKey("transactions.id"), nullable=False, index=True)
    month = Column(String, nullable=False)  # YYYY-MM
    phone = Column(String, nullable=False)
    status = Column(String, nullable=False, default="sending")  # sending | sent
    message_id = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    sent_at = Column(DateTime, nullable=True)
