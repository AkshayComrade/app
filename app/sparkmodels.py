from sqlalchemy import Column, Integer, String, Text, DateTime, func, text, Computed
from sqlalchemy.orm import declarative_base
from sqlalchemy.ext.hybrid import hybrid_property


Base = declarative_base()

class Freight(Base):
    __tablename__ = "freights"
    freight_date = Column(DateTime(timezone=False), index=True)
    # way_bill_number = Column(String(20), unique=True, index=True, server_default= text("currval('waybill_number_seq') +1"))
    way_bill_number = Column(String(20), unique=True, index=True, primary_key=True)
    truck_number = Column(String(10), index=True)
    mill_id = Column(String(7), nullable=True)
    farmer_name = Column(String(50), nullable=True)
    farmer_place = Column(String(50), nullable=True)
    truck_number = Column(String(10), nullable=True)
    grain_variety = Column(String(20), nullable=True)
    bags_quantity = Column(Integer, nullable=True)
    weighment = Column(Integer, nullable=True)
    standard_deduction = Column(Integer, nullable=True)
    bags_weight_deduction = Column(Integer, nullable=True)
    apparent_weight = Column(Integer, nullable=True)
    apparent_quantity = Column(Integer, nullable=True)
    rate = Column(Integer, nullable=True)
    expected_sum = Column(Integer, nullable=True)

    approved_bags = Column(Integer, nullable=True)
    approved_rate = Column(Integer, nullable=True)
    approved_sum = Column(Integer, nullable=True)
    cess = Column(Integer, nullable=True)
    truck_freight_charge = Column(Integer, nullable=True)
    truck_freight_advance = Column(Integer, nullable=True)
    truck_freight_balance = Column(Integer, nullable=True)
    driver_name = Column(String(30), nullable=True)
    driver_contact = Column(String(15), nullable=True)
    settlement_mill = Column(String(30), nullable=True, server_default=text("'N'"))
    mill_settlement_date = Column(DateTime(timezone=False), nullable=True)

class Mill(Base):
    __tablename__ = "mills"
    mill_id = Column(String(5), primary_key=True, nullable=False)
    mill_name = Column(String(50),  index=True)
    mill_place = Column(String(30), nullable=True)
    mill_phone_number = Column(String(15), nullable=True)


class User(Base):
    __tablename__ = "app_users"
    username = Column(String(10), primary_key=True, index=True)
    user_fullname = Column(String(25), unique=True, index=True, nullable=False)
    user_password_sha256 = Column(String(150), nullable=False)

class Agent(Base):
    __tablename__ = "party_agent"
    party_id = Column(String(10), primary_key=True, nullable=False)
    party_name = Column(String(50),  index=True)
    party_place = Column(String(50), nullable=True)
    party_phone_number = Column(String(10), nullable=True)