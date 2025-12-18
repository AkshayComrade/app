import os
import constants
import datetime
from datetime import datetime, timedelta
from typing import Optional
import jwt
import hashlib
from math import ceil
import base64

from fastapi import FastAPI, Form, Depends, HTTPException, Query
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.orm import sessionmaker, Session

from sparkmodels import Base, Freight, User, Mill, Agent

# /r:/SparkTruck/app/main.py
from sqlalchemy import create_engine, text
from urllib.parse import quote_plus

db_username = constants.db_username
db_password = constants.db_password
db_host= constants.db_host
db_port = constants.db_port
db_name = constants.db_name

html_content = constants.html_content
way_bill_sequence_query = constants.way_bill_sequence_query
API_SECRET_KEY = constants.API_SECRET_KEY

default_dt = datetime.now().strftime("%Y-%m-%dT%H:%M")

decoded_password = quote_plus(base64.b64decode(db_password).decode('utf-8'))

DATABASE_URL = f"postgresql://{db_username}:{decoded_password}@{db_host}:{db_port}/{db_name}"

# SQLAlchemy setup (synchronous)
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

def get_db():
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def jwt_encode(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + datetime.timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, API_SECRET_KEY, algorithm="HS256")
    return encoded_jwt

def jwt_decode(token: str) -> dict:
    try:
        decoded = jwt.decode(token, API_SECRET_KEY, algorithms=["HS256"])
        return decoded
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

def validate_user_credential_from_db(db: Session, username: str, password: str) -> Optional[dict]:
    user = db.query(User).filter(User.username == username).first()
    print(user.username, user.user_password_sha256)
    if user:
        hashed_input_password = hashlib.sha256(password.encode('utf-8')).hexdigest()

        if str(hashed_input_password).strip() == str(user.user_password_sha256).strip():
            return {"username": user.username, "full_name": user.user_fullname}
        else:
            print("Unmacthed password\n", hashed_input_password, user.user_password_sha256)
            return None
    else:
        print("user is None")
        return None

async def get_current_user(token: str = Depends(oauth2_scheme)) -> dict:
    try:
        payload = jwt_decode(token)
        user: str = payload.get("sub")
        if user is None:
            raise credentials_exception
        return {"username": user}
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Could not validate credentials")
    
# pull sequence freight_way_bill_number_seq.nextval to get next way_bill_number
def get_next_way_bill_number(db: Session):
    result = db.execute(text(way_bill_sequence_query))
    next_val = result.scalar()
    return "SSST" + str(next_val)

app = FastAPI(title="StarTruck API", version="1.0")

@app.on_event("startup")
def on_startup():
    # create tables if they do not exist
    Base.metadata.create_all(bind=engine)

@app.post("/token")
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    username = form_data.username
    password = form_data.password    

    print("Login attempt - Authenticating from DB for user:", username)
    user = validate_user_credential_from_db(SessionLocal(), username, password)
    if not user:
        raise HTTPException(status_code=401, detail="Incorrect username or password")
    access_token_expires = timedelta(minutes=120)
    print("Authentication done for user:", username)
    access_token = jwt_encode(
        data={"sub": username}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer", "exp": datetime.utcnow() + access_token_expires}

@app.get("/test", dependencies=[Depends(oauth2_scheme)])
def test(current_user: dict = Depends(get_current_user)):
    return JSONResponse(
        content={"remaining_session": "Test endpoint"},
        status_code=200
    )

@app.get("/freights", dependencies=[Depends(oauth2_scheme)])
def freight_entry(
    page: int = Query(1, ge=1, description="Page number (starts from 1)"),
    limit: int = Query(10, ge=1, le=100, description="Number of records per page"),
    from_date: Optional[str] = Query(None, description="Filter from date (inclusive) in YYYY-MM-DD format"),
    to_date: Optional[str] = Query(None, description="Filter to date (inclusive) in YYYY-MM-DD format"),
    mill_id: Optional[str] = Query(None, description="Filter by mill name"),
    truck_number: Optional[str] = Query(None, description="Filter by truck number"),
    db: Session = Depends(get_db)
):
    query = db.query(Freight)

    if from_date:
        from_datetime = datetime.fromisoformat(from_date + "T00:00:00")
        query = query.filter(Freight.freight_date >= from_datetime)

    if to_date:
        to_datetime = datetime.fromisoformat(to_date + "T23:59:59")
        query = query.filter(Freight.freight_date <= to_datetime)

    if mill_id:
        query = query.filter(Freight.mill_id.ilike(f"%{mill_id}%"))

    if truck_number:
        query = query.filter(Freight.truck_number.ilike(f"%{truck_number}%"))

    total_records = query.count()
    total_pages = ceil(total_records / limit) if total_records > 0 else 1

    offset = (page - 1) * limit
    freights = query.order_by(Freight.freight_date.desc()).offset(offset).limit(limit).all()

    results = []
    for freight in freights:
        results.append({
            "freight_date": freight.freight_date,
            "way_bill_number": freight.way_bill_number,
            "mill_name": freight.mill_id,
            "farmer_name": freight.farmer_name,
            "farmer_place": freight.farmer_place,
            "truck_number": freight.truck_number,
            "grain_variety": freight.grain_variety,
            "bags_quantity": freight.bags_quantity,
            "weighment": freight.weighment,
            "rate": freight.rate,
            "apparent_weight": freight.apparent_weight,
            "apparent_quantity": freight.apparent_quantity,
            "standard_deduction": freight.standard_deduction,
            "bags_weight_deduction": freight.bags_weight_deduction,
            "cess": freight.cess,
            "truck_freight_charge": freight.truck_freight_charge,
            "truck_freight_advance": freight.truck_freight_advance,
            "truck_freight_balance": freight.truck_freight_balance,
            "driver_name": freight.driver_name,
            "driver_contact": freight.driver_contact,
        })

        # show keys in results dict now I want to copy to clipboard
        ['freight_date', 'way_bill_number', 'mill_name', 'farmer_name', 'farmer_place', 'truck_number', 'grain_variety', 'bags_quantity', 'weighment', 'rate', 'apparent_weight', 'apparent_quantity', 'standard_deduction', 'bags_weight_deduction', 'cess', 'truck_freight_charge', 'truck_freight_advance', 'truck_freight_balance', 'driver_name', 'driver_contact']

    return {
        "page": page,
        "limit": limit,
        "total_pages": total_pages,
        "total_records": total_records,
        "records": results
    }
    

@app.post("/freight", dependencies=[Depends(oauth2_scheme)])
def freight_entry(
    freight_date: str = Form(...),
    mill_id: str = Form(...),
    farmer_name: str = Form(...),
    farmer_place: str = Form(...),
    truck_number: str = Form(...),
    paddy_variety: str = Form(...),
    quantity: int = Form(...),
    rate: int = Form(...),
    standard_deduction: Optional[str] = Form(None),
    bags_weight_deduction: Optional[str] = Form(None),
    apparent_weight: Optional[str] = Form(None),
    apparent_quantity: Optional[str] = Form(None),
    expected_sum: Optional[str] = Form(None),
    # approved_sum: Optional[str] = Form(None),
    weight: Optional[str] = Form(None),
    cess: Optional[str] = Form(None),
    truck_freight: Optional[str] = Form(None),
    truck_freight_advance: Optional[str] = Form(None),
    truck_freight_balance: Optional[str] = Form(None),
    driver_name: Optional[str] = Form(None),
    driver_contact: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    def parse_int_field(name: str, value: Optional[str]) -> Optional[int]:
        print(f"Parsing int field {name} with value: {value} and type {type(value)}")
        if value is None:
            return None
        v = value.strip()
        if v == "":
            return None
        try:
            return int(v)
        except ValueError:
            raise HTTPException(status_code=422, detail=f"Invalid integer for {name}: {value}")

    def parse_float_field(name: str, value: Optional[str]) -> Optional[float]:
        print(f"Parsing float field {name} with value: {value} and type {type(value)}")
        if value is None:
            return None
        v = value.strip()
        if v == "":
            return None
        try:
            return float(v)
        except ValueError:
            raise HTTPException(status_code=422, detail=f"Invalid float for {name}: {value}")

    print("numeric fields:", "weight:", weight," cess:", cess, "truck_freight:", truck_freight, "truck_freight_advance:", truck_freight_advance, "truck_freight_balance:", truck_freight_balance, "standard_deduction:", standard_deduction, "bags_weight_deduction:", bags_weight_deduction, "apparent_weight:", apparent_weight, "apparent_quantity:", apparent_quantity, "expected_sum:", expected_sum)
    weight = parse_int_field("weight", weight)
    cess = parse_int_field("cess", cess)
    truck_freight = parse_int_field("truck_freight", truck_freight)
    truck_freight_advance = parse_int_field("truck_freight_advance", truck_freight_advance)
    truck_freight_balance = parse_int_field("truck_freight_balance", truck_freight_balance)
    standard_deduction = parse_int_field("standard_deduction", standard_deduction)
    bags_weight_deduction = parse_int_field("bags_weight_deduction", bags_weight_deduction)
    apparent_weight = parse_int_field("apparent_weight", apparent_weight)
    apparent_quantity = parse_float_field("apparent_quantity", apparent_quantity)
    expected_sum = parse_int_field("expected_sum", expected_sum)
    
    freight = Freight(
        freight_date=datetime.fromisoformat(freight_date),
        way_bill_number=get_next_way_bill_number(db),
        mill_id=mill_id,
        farmer_name=farmer_name,
        farmer_place=farmer_place,
        truck_number=truck_number,
        grain_variety=paddy_variety,
        bags_quantity=quantity,
        weighment=weight,
        standard_deduction=standard_deduction,
        bags_weight_deduction=bags_weight_deduction,
        apparent_weight=apparent_weight,
        apparent_quantity=apparent_quantity,
        rate=rate,
        expected_sum=expected_sum,
        cess=cess,
        truck_freight_charge=truck_freight,
        truck_freight_advance=truck_freight_advance,
        truck_freight_balance=truck_freight_balance,
        driver_name=driver_name,
        driver_contact=driver_contact,
    )
    print({"freight_date": freight_date, "mill_id": mill_id, "farmer_name": farmer_name, "truck_number": truck_number, "farmer_place": farmer_place, "paddy_variety": paddy_variety, "quantity": quantity, "rate": rate})
    print("Inserting freight record:", freight)
    db.add(freight)
    db.commit()
    db.refresh(freight)
    return JSONResponse(
        content={
            "message": "Freight record created successfully",
            "way_bill_number": freight.way_bill_number
        },
        status_code=200
    )

@app.get("/settlements", response_class=JSONResponse, dependencies=[Depends(oauth2_scheme)])
def get_settlements_by_freight_dates(
    page: int = Query(1, ge=1, description="Page number (starts from 1)"),
    limit: int = Query(50, ge=1, le=100, description="Number of records per page"),
    from_date: Optional[str] = Query(None, description="Filter from date (inclusive) in YYYY-MM-DD format"),
    to_date: Optional[str] = Query(None, description="Filter to date (inclusive) in YYYY-MM-DD format"),
    mill_id: Optional[str] = Query(None, description="Filter by mill name"),
    db: Session = Depends(get_db)
):
    query = db.query(Freight)

    if from_date:
        from_datetime = datetime.fromisoformat(from_date + "T00:00:00")
        query = query.filter(Freight.freight_date >= from_datetime)

    if to_date:
        to_datetime = datetime.fromisoformat(to_date + "T23:59:59")
        query = query.filter(Freight.freight_date <= to_datetime)

    if mill_id:
        query = query.filter(Freight.mill_id.ilike(f"%{mill_id}%"))

    query = query.filter(Freight.settlement_mill == 'N')

    total_records = query.count()
    total_pages = ceil(total_records / limit) if total_records > 0 else 1

    offset = (page - 1) * limit
    freights = query.order_by(Freight.freight_date.desc()).offset(offset).limit(limit).all()

    results = []
    for freight in freights:
        results.append({
            "freight_date": freight.freight_date,
            "way_bill_number": freight.way_bill_number,
            "mill_name": freight.mill_id,
            "farmer_name": freight.farmer_name,
            "farmer_place": freight.farmer_place,
            "truck_number": freight.truck_number,
            "grain_variety": freight.grain_variety,
            "bags_quantity": freight.bags_quantity,
            "weighment": freight.weighment,
            "rate": freight.rate,
            "expected_sum": freight.expected_sum,
            "cess": freight.cess,
            "truck_freight_charge": freight.truck_freight_charge,
            "truck_freight_advance": freight.truck_freight_advance,
            "truck_freight_balance": freight.truck_freight_balance,
            "driver_name": freight.driver_name,
            "driver_contact": freight.driver_contact,
        })

    return {
        "page": page,
        "limit": limit,
        "total_pages": total_pages,
        "total_records": total_records,
        "records": results
    }

@app.put("/settlements", response_class=JSONResponse, dependencies=[Depends(oauth2_scheme)])
# Endpoint to update approved rate and approved bags for given way_bill_numbers both rate and bags are required
def add_settlement(
    way_bill_numbers: list[str] = Form(...),
    approved_rates: list[float] = Form(...),
    approved_bags: list[int] = Form(...),
    approved_sum: list[float] = Form(...),
    db: Session = Depends(get_db)
):
    
    # Update Freight records to mark them as settled for the given way_bill_numbers
    freight_updates = db.query(Freight).filter(Freight.way_bill_number.in_(way_bill_numbers)).all()
    for freight in freight_updates:
        index = way_bill_numbers.index(freight.way_bill_number)
        freight.approved_rate = approved_rates[index]
        freight.approved_bags = approved_bags[index]
        freight.approved_sum = approved_sum[index]
        freight.settlement_mill = 'Y'  # Mark as settled
        freight.mill_settlement_date = datetime.now()
        db.add(freight)
    db.commit()

    return JSONResponse(
        content={
            "message": "Settlements posted successfully",
            "settled_way_bill_numbers": way_bill_numbers
        },
        status_code=200
    )


@app.get("/mills", response_class=JSONResponse, dependencies=[Depends(oauth2_scheme)])
def get_mills(
    db: Session = Depends(get_db)
):
    mills = db.query(Mill).all()
    results = []
    for mill in mills:
        results.append({
            "mill_id": mill.mill_id,
            "mill_name": mill.mill_name,
            "mill_place": mill.mill_place,
            "mill_phone_number": mill.mill_phone_number
        })
    return {
        "total_records": len(results),
        "records": results
    }

@app.post("/mills", response_class=JSONResponse, dependencies=[Depends(oauth2_scheme)])
def add_mill(
    mill_name: str = Form(...),
    mill_place: Optional[str] = Form(None),
    mill_phone_number: Optional[str] = Form(None),
    db: Session = Depends(get_db)
):
    def create_mill_id(mill_name: str, mill_place: Optional[str]) -> str:
        mill_words= mill_name.split(' ')[0]
        mill_id=""
        for _i, word in enumerate(mill_words):
            if len(mill_id)>=7:
                break
            mill_id += word[:7 - len(mill_id)].upper()
        if len(mill_id) < 7 and mill_place:
            place_words = mill_place.split(' ')[0]
            for i, word in enumerate(place_words):
                if len(mill_id) >= 7:
                    break
                mill_id += word[:7 - len(mill_id)].upper()
        return mill_id
    
    mill_id = create_mill_id(mill_name, mill_place)
    
    mill = Mill(
        mill_id=mill_id,
        mill_name=mill_name,
        mill_place=mill_place,
        mill_phone_number=mill_phone_number
    )
    db.add(mill)
    db.commit()
    db.refresh(mill)
    return JSONResponse(
        content={
            "message": "Mill record created successfully",
            "mill_id": mill.mill_id
        },
        status_code=200
    )

@app.get("/agent", response_class=JSONResponse, dependencies=[Depends(oauth2_scheme)])
def get_agents(
    db: Session = Depends(get_db)
):
    agents = db.query(Agent).all()
    results = []
    for agent in agents:
        results.append({
            "agent_id": agent.party_id,
            "agent_name": agent.party_name,
            "agent_place": agent.party_place,
            "agent_phone_number": agent.party_phone_number
        })
    return {
        "total_records": len(results),
        "records": results
    }

@app.post("/agent", response_class=JSONResponse, dependencies=[Depends(oauth2_scheme)])
def add_agent(
    agent_name: str = Form(...),
    agent_place: Optional[str] = Form(None),
    agent_phone_number: Optional[str] = Form(None),
    db: Session = Depends(get_db)
):
    def create_party_id(party_name: str, party_place: Optional[str]) -> str:
        party_words= party_name.split(' ')[0]
        party_id=""
        for _i, word in enumerate(party_words):
            if len(party_id)>=5:
                break
            party_id += word[:5 - len(party_id)].upper()

        party_id+='-'
        if len(party_id) < 8 and party_place:
            place_words = party_place.split(' ')[0]
            for i, word in enumerate(place_words):
                if len(party_id) >= 8:
                    break
                party_id += word[:8 - len(party_id)].upper()
        return party_id
    
    agent_id = create_party_id(agent_name, agent_place)
    
    agent = Agent(
        party_id=agent_id,
        party_name=agent_name,
        party_place=agent_place,
        party_phone_number=agent_phone_number
    )
    db.add(agent)
    db.commit()
    db.refresh(agent)
    return JSONResponse(
        content={
            "message": "Agent record created successfully",
            "party_id": agent.party_id
        },
        status_code=200
    )