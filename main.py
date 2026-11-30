import re
from datetime import datetime, timedelta, timezone, date
from fastapi import FastAPI, Depends, HTTPException, Header, Query, Request, BackgroundTasks, UploadFile, File as FastAPIFile, Form
from fastapi.responses import PlainTextResponse
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from sqlalchemy.orm import Session
from jose import jwt, JWTError
from pydantic import BaseModel
import stripe
import httpx
import asyncio
from config import settings
from db import Base, engine, get_db
from models import AppSettings, ChatMessage, BookingRequest, Customer, IcalReservation, Task, Expense, GuestReview, AutoMessage, PropertyInfo, DailyPrice, MarketingLog, ManualBlock, CaretakerAccount, PriceOverride, PasswordResetToken, AdminCredential, MarketingCampaign, MarketingSpot, GiftCard
from schemas import AdminLogin, ChatIn, BookingIn, SettingsSchema, CustomerRegister, CustomerLogin, PriceOverrideIn, GiftCardPurchaseIn
from passlib.context import CryptContext
_pwd=CryptContext(schemes=['bcrypt'],deprecated='auto')
from integrations import airbnb_available, pricelabs_nightly_rate, sync_platform_ical, _extract_guest_info, _is_cross_calendar_block, _BLOCK_SUMMARIES
from email_reader import fetch_ota_guest_info
import analytics as _analytics
from email_service import (send_booking_confirmation, send_owner_notification,
    preview_booking_confirmation, preview_pre_arrival, preview_checkout_reminder, preview_review_request,
    send_marketing_campaign, send_caretaker_notification, send_password_reset, send_username_reminder,
    build_campaign_email_html, send_campaign_to_guest, send_approval_email, HOLIDAY_TEMPLATES,
    send_contact_notification, send_gift_card_to_recipient, send_gift_card_confirmation)
import secrets
import hashlib
app=FastAPI(title='Coastal Haven API',version='1.0.0')

_MARKETING_CAMPAIGNS = [
    {'id':'summer_peak','emoji':'🌊','name':'Summer Peak Season','timing':'Best sent: Feb–Apr','subject':'Your Summer Beach Escape Awaits 🌊','headline':'Summer at the Gulf Is Almost Here','body_html':'<p>The emerald waters are calling. June, July, and August at Coastal Haven fill up fast — and past guests get first pick.</p><p>Picture yourself on our 14th-floor balcony watching the sunrise over the Gulf, spending lazy days on the sand, and ending evenings with the best seafood Orange Beach has to offer.</p><p>Our 3-bedroom beachfront condo sleeps 8 and has everything your family needs for the perfect summer escape.</p>'},
    {'id':'july4','emoji':'🎆','name':'4th of July Special','timing':'Best sent: May–Jun','subject':'Celebrate 4th of July on the Gulf 🎆','headline':'Fireworks Over the Gulf of Mexico','body_html':'<p>There is no better place to watch fireworks than from a 14th-floor beachfront balcony. Join us for the ultimate Fourth of July celebration in Orange Beach.</p><p>The Gulf sparkles, the sky lights up, and the beach is electric with summer energy. Coastal Haven is your front-row seat.</p><p>July 4th dates go fast — secure yours now.</p>'},
    {'id':'memorial_day','emoji':'🏖️','name':'Memorial Day Weekend','timing':'Best sent: Mar–Apr','subject':'Memorial Day on the Beach — Book Your Long Weekend 🏖️','headline':'Kick Off Summer the Right Way','body_html':'<p>Memorial Day weekend marks the start of beach season in Orange Beach — warm water, sunny skies, and the Gulf at its best.</p><p>Spend the long weekend at Coastal Haven: morning coffee on the balcony, afternoons in the water, evenings exploring the best restaurants on the Wharf.</p><p>This is one of our most popular weekends. Availability is limited.</p>'},
    {'id':'labor_day','emoji':'🌅','name':'Labor Day Weekend','timing':'Best sent: Jun–Jul','subject':'Last Chance for Summer Sun — Labor Day Weekend 🌅','headline':'One Last Summer Hurrah','body_html':'<p>Labor Day weekend at the Gulf is magic — the water is its warmest, the crowds have thinned, and Orange Beach is at its most relaxed.</p><p>Coastal Haven is the perfect spot to soak it all in before fall arrives. 14th-floor views, private balcony, three full bedrooms for the whole crew.</p><p>Don\'t let summer slip away without one more trip to the beach.</p>'},
    {'id':'spring_break','emoji':'🌸','name':'Spring Break','timing':'Best sent: Jan–Feb','subject':'Spring Break at the Beach — Limited Dates Available 🌸','headline':'Spring Break Done Right','body_html':'<p>Trade the classroom for the coastline. Spring break at Coastal Haven means warm Gulf breezes, crystal-clear water, and memories your family will talk about for years.</p><p>Our 3-bedroom beachfront condo is perfect for families — plenty of space, a full kitchen, and the beach right outside your door.</p><p>March and April dates book quickly. Lock in yours before they\'re gone.</p>'},
    {'id':'fall_escape','emoji':'🍂','name':'Fall Beach Escape','timing':'Best sent: Aug–Sep','subject':'Fall at the Gulf — Warm Days, Quiet Beaches 🍂','headline':'The Best-Kept Secret: Fall in Orange Beach','body_html':'<p>September and October are our favorite months on the Gulf. The water is still warm, the beaches are peaceful, and rates are better than peak summer.</p><p>If you\'ve only visited in summer, fall at Coastal Haven is a revelation — long walks on uncrowded sand, spectacular sunsets, and the full Orange Beach experience without the crowds.</p><p>This is the Gulf Coast\'s best-kept secret. Come see why.</p>'},
    {'id':'thanksgiving','emoji':'🦃','name':'Thanksgiving Getaway','timing':'Best sent: Sep–Oct','subject':'Thanksgiving at the Beach 🦃 Skip the Cold This Year','headline':'Give Thanks With Sand Between Your Toes','body_html':'<p>Why spend Thanksgiving in a cold city when you could be on a warm Gulf Coast beach? Coastal Haven has everything you need for a beach Thanksgiving your family will never forget.</p><p>Full kitchen for holiday cooking, three bedrooms for the whole family, and a 14th-floor balcony with the kind of view that puts everyone in a grateful mood.</p><p>Orange Beach in November is stunning — and availability is usually good. Book early to be sure.</p>'},
    {'id':'christmas_nye','emoji':'🎄','name':'Christmas & New Year','timing':'Best sent: Oct–Nov','subject':'Ring in the New Year at the Gulf 🎄✨','headline':'Holiday Magic on the Gulf Coast','body_html':'<p>Christmas and New Year\'s at Coastal Haven is something special. The Gulf at night, the twinkling lights of Orange Beach, a cozy 14th-floor condo with ocean views — it\'s a holiday your family will want to repeat every year.</p><p>Our full kitchen handles the holiday feast. Our balcony handles the New Year\'s fireworks. All you bring is the family.</p><p>Holiday dates go quickly. Don\'t wait.</p>'},
    {'id':'valentines','emoji':'❤️','name':"Valentine's Weekend",'timing':'Best sent: Dec–Jan','subject':"Valentine's Weekend on the Gulf ❤️ A Romantic Escape",'headline':'The Most Romantic View in Alabama','body_html':'<p>Imagine watching the Gulf sunrise with someone you love — coffee in hand, balcony to yourselves, nothing but water and sky as far as you can see.</p><p>Coastal Haven is Orange Beach\'s most romantic retreat. 14th floor, beachfront, private balcony, and a king suite designed for couples.</p><p>Valentine\'s weekend is one of our most popular times for couples. Book early for the best dates.</p>'},
    {'id':'last_minute','emoji':'⚡','name':'Last Minute Deal','timing':'Send anytime you have open dates','subject':'⚡ Special Offer — Last Minute Availability at Coastal Haven','headline':'A Special Offer Just for You','body_html':'<p>We have some last-minute availability at Coastal Haven and wanted to offer it to our past guests first before it opens up publicly.</p><p>As always, direct bookings save you the platform fees — and you\'ll be dealing directly with us, not a third-party app.</p><p>If the timing works, we\'d love to have you back. Reach out directly or book online and mention this email for a special rate.</p>'},
]

async def _pricelabs_sync_loop():
    await asyncio.sleep(5)  # wait for DB to be ready
    while True:
        try:
            if settings.pricelabs_api_key and settings.pricelabs_listing_id:
                today=date.today()
                import calendar as _cal2
                ey=today.year+1; em=today.month; _,ed=_cal2.monthrange(ey,em)
                hdrs={'X-API-Key':settings.pricelabs_api_key,'Content-Type':'application/json'}
                pl={'listings':[{'id':settings.pricelabs_listing_id,'pms':settings.pricelabs_pms,'start_date':today.isoformat(),'end_date':f'{ey}-{em:02d}-{ed:02d}'}]}
                async with httpx.AsyncClient(timeout=60) as c:
                    r=await c.post('https://api.pricelabs.co/v1/listing_prices',headers=hdrs,json=pl)
                if r.status_code<400:
                    results=r.json()
                    daily=(results[0].get('data') or []) if isinstance(results,list) and results else []
                    now=datetime.utcnow()
                    db=next(get_db())
                    try:
                        for d in daily:
                            ds=d.get('date'); price=d.get('price',0)
                            if not ds or not price: continue
                            existing=db.query(DailyPrice).filter(DailyPrice.date==ds).first()
                            if existing:
                                existing.price=float(price); existing.min_stay=d.get('min_stay',1) or 1
                                existing.demand_color=d.get('demand_color','') or ''; existing.occupancy=d.get('occupancy',0) or 0
                                existing.synced_at=now
                            else:
                                db.add(DailyPrice(date=ds,price=float(price),min_stay=d.get('min_stay',1) or 1,demand_color=d.get('demand_color','') or '',occupancy=d.get('occupancy',0) or 0,synced_at=now))
                        db.commit()
                        print(f'PriceLabs auto-sync: {len(daily)} days cached')
                    finally: db.close()
        except Exception as e: print(f'PriceLabs sync error: {e}')
        await asyncio.sleep(30)

def _migrate_db():
    """Add any missing columns to existing tables without dropping data."""
    try:
        from sqlalchemy import inspect, text
        with engine.connect() as conn:
            inspector = inspect(engine)
            existing = {c['name'] for c in inspector.get_columns('app_settings')} if 'app_settings' in inspector.get_table_names() else set()
            new_cols = [
                ('airbnb_markup_percent', 'FLOAT DEFAULT 17'),
                ('vrbo_markup_percent',   'FLOAT DEFAULT 20'),
                ('booking_markup_percent','FLOAT DEFAULT 25'),
            ]
            for col, typedef in new_cols:
                if col not in existing:
                    conn.execute(text(f'ALTER TABLE app_settings ADD COLUMN {col} {typedef}'))
            # ical_reservations guest contact fields
            ical_existing = {c['name'] for c in inspector.get_columns('ical_reservations')} if 'ical_reservations' in inspector.get_table_names() else set()
            ical_cols = [
                ('guest_phone',    "VARCHAR(60) DEFAULT ''"),
                ('guest_email',    "VARCHAR(200) DEFAULT ''"),
                ('email_sent',     'BOOLEAN DEFAULT FALSE'),
                ('payout_amount',  'FLOAT DEFAULT 0'),
            ]
            for col, typedef in ical_cols:
                if col not in ical_existing:
                    conn.execute(text(f'ALTER TABLE ical_reservations ADD COLUMN {col} {typedef}'))
            # gift_cards template field
            gc_existing = {c['name'] for c in inspector.get_columns('gift_cards')} if 'gift_cards' in inspector.get_table_names() else set()
            if 'template' not in gc_existing:
                conn.execute(text("ALTER TABLE gift_cards ADD COLUMN template VARCHAR(60) DEFAULT 'beach'"))
            conn.commit()
    except Exception as e:
        print(f'DB migration warning: {e}')

def _backfill_guest_info():
    """Re-parse raw_description for any rows where contact info is still empty."""
    try:
        with SessionLocal() as db:
            rows = db.query(IcalReservation).all()
            updated = 0
            for row in rows:
                info = _extract_guest_info(row.summary or '', row.raw_description or '')
                changed = False
                if info['name'] and not row.guest_name:
                    row.guest_name = info['name']; changed = True
                if info['phone'] and not row.guest_phone:
                    row.guest_phone = info['phone']; changed = True
                if info['email'] and not row.guest_email:
                    row.guest_email = info['email']; changed = True
                if changed:
                    updated += 1
            if updated:
                db.commit()
                print(f'Backfilled guest info for {updated} iCal reservations')
    except Exception as e:
        print(f'Guest info backfill warning: {e}')

def _apply_email_guest_info(db: Session) -> int:
    """Fetch booking emails via IMAP and update matching IcalReservation records.

    Matches by platform + checkin date. Airbnb iCal UIDs (1418fb94e984-xxx)
    have no relationship to confirmation codes (HMXXXXXX) from email, so
    UID-based matching never works.
    """
    try:
        parsed = fetch_ota_guest_info()
    except Exception as e:
        print(f'Email reader error: {e}'); return 0

    # Build lookup: (platform, checkin_iso) -> row
    all_rows = db.query(IcalReservation).all()
    by_date: dict[tuple[str, str], IcalReservation] = {
        (r.platform, r.checkin): r for r in all_rows
    }

    updated = 0
    for item in parsed:
        checkin  = (item.get('checkin')  or '').strip()
        platform = (item.get('platform') or '').strip()
        if not checkin or not platform:
            continue
        row = by_date.get((platform, checkin))
        if not row:
            # Email received in year Y for a stay in year Y+1 or Y+2 — try shifted years
            try:
                ci_d = date.fromisoformat(checkin)
                for delta in (1, 2):
                    alt = ci_d.replace(year=ci_d.year + delta).isoformat()
                    row = by_date.get((platform, alt))
                    if row:
                        break
            except Exception:
                pass
        if not row:
            print(f'  Email sync NO MATCH: {platform} ci={checkin} name={item.get("name")} code={item.get("confirmation_code")}')
            continue
        changed = False
        name     = (item.get('name')     or '').strip()
        phone    = (item.get('phone')    or '').strip()
        email    = (item.get('email')    or '').strip()
        checkout = (item.get('checkout') or '').strip()
        payout = float(item.get('payout_amount') or 0)
        if name     and not row.guest_name:  row.guest_name  = name;     changed = True
        if phone    and not row.guest_phone: row.guest_phone = phone;    changed = True
        if email    and not row.guest_email: row.guest_email = email;    changed = True
        if checkout and not row.checkout:    row.checkout    = checkout; changed = True
        if payout   and not row.payout_amount: row.payout_amount = payout; changed = True
        if changed:
            updated += 1
            print(f'  Email sync matched: {platform} {checkin} -> {name or phone or email} payout=${payout}')
    if updated:
        db.commit()
    print(f'Email sync: updated {updated} reservations from inbox')
    return updated

async def _email_sync_loop():
    await asyncio.sleep(60)  # let server settle first
    while True:
        try:
            with SessionLocal() as db:
                await asyncio.to_thread(_apply_email_guest_info, db)
        except Exception as e:
            print(f'Email sync loop error: {e}')
        await asyncio.sleep(3600)  # every hour

@app.on_event('startup')
async def _startup():
    try: Base.metadata.create_all(bind=engine)
    except Exception as e: print(f'DB init warning: {e}')
    _migrate_db()
    _backfill_guest_info()
    asyncio.create_task(_pricelabs_sync_loop())
    asyncio.create_task(_pms_sync_loop())
    asyncio.create_task(_email_sync_loop())
app.add_middleware(CORSMiddleware,allow_origins=[settings.frontend_url,'https://www.orangebeachstay.com','https://coastal-haven.onrender.com','http://localhost:5173'],allow_credentials=True,allow_methods=['*'],allow_headers=['*','X-Session-ID'])

_SKIP_ANALYTICS={'/docs','/openapi.json','/favicon.ico'}

class _AnalyticsMiddleware(BaseHTTPMiddleware):
    async def dispatch(self,request:Request,call_next):
        response=await call_next(request)
        path=request.url.path
        if path in _SKIP_ANALYTICS or path.startswith('/api/analytics') or request.method!='GET':
            return response
        ip=(request.headers.get('x-forwarded-for') or (request.client.host if request.client else '127.0.0.1')).split(',')[0].strip()
        ua=request.headers.get('user-agent','')
        ref=request.headers.get('referer','')
        sid=request.headers.get('x-session-id','')
        asyncio.create_task(_analytics.log_event('server_request',ip,ua,ref,path,sid))
        return response

app.add_middleware(_AnalyticsMiddleware)

def get_settings(db:Session):
    s=db.get(AppSettings,1)
    if not s:
        s=AppSettings(id=1); db.add(s); db.commit(); db.refresh(s)
    changed=False
    if s.security_mode=='authorization': s.security_mode='none'; changed=True
    if s.cleaning_fee in (185.0,220.0): s.cleaning_fee=210.0; changed=True
    if changed: db.commit(); db.refresh(s)
    return s

def make_token(): return jwt.encode({'sub':'admin','exp':datetime.now(timezone.utc)+timedelta(hours=12)},settings.jwt_secret,algorithm='HS256')
def require_admin(authorization:str|None=Header(default=None)):
    if not authorization or not authorization.startswith('Bearer '): raise HTTPException(401,'Admin login required')
    try:
        p=jwt.decode(authorization.split(' ',1)[1],settings.jwt_secret,algorithms=['HS256'])
        if p.get('sub')!='admin': raise HTTPException(401,'Admin access required')
    except JWTError: raise HTTPException(401,'Invalid or expired token')

DEMO_FLIGHTS_OUT=[
    {'flight':'AA1842','airline':'American Airlines','airline_iata':'AA','dep_time':'06:00','arr_time':'08:15','status':'scheduled','aircraft':'Boeing 737','price':189,'dep_terminal':'T','dep_gate':'B2','arr_terminal':None,'arr_gate':'A4','arr_baggage':'2','dep_delay':None,'arr_delay':None},
    {'flight':'DL4023','airline':'Delta Air Lines','airline_iata':'DL','dep_time':'09:30','arr_time':'11:45','status':'scheduled','aircraft':'Airbus A320','price':224,'dep_terminal':'S','dep_gate':'S12','arr_terminal':None,'arr_gate':'B1','arr_baggage':'1','dep_delay':None,'arr_delay':None},
    {'flight':'UA2291','airline':'United Airlines','airline_iata':'UA','dep_time':'13:15','arr_time':'15:30','status':'delayed','aircraft':'Boeing 737','price':197,'dep_terminal':'C','dep_gate':'C24','arr_terminal':None,'arr_gate':'A6','arr_baggage':'3','dep_delay':18,'arr_delay':18},
    {'flight':'WN3847','airline':'Southwest Airlines','airline_iata':'WN','dep_time':'16:45','arr_time':'18:55','status':'scheduled','aircraft':'Boeing 737 MAX','price':159,'dep_terminal':None,'dep_gate':'A10','arr_terminal':None,'arr_gate':'B3','arr_baggage':'4','dep_delay':None,'arr_delay':None},
    {'flight':'AA2956','airline':'American Airlines','airline_iata':'AA','dep_time':'19:20','arr_time':'21:35','status':'scheduled','aircraft':'Airbus A321','price':211,'dep_terminal':'T','dep_gate':'B7','arr_terminal':None,'arr_gate':'A2','arr_baggage':'5','dep_delay':None,'arr_delay':None},
]
DEMO_FLIGHTS_RET=[
    {'flight':'AA1843','airline':'American Airlines','airline_iata':'AA','dep_time':'07:30','arr_time':'09:45','status':'scheduled','aircraft':'Boeing 737','price':194,'dep_terminal':None,'dep_gate':'A3','arr_terminal':'T','arr_gate':'B4','arr_baggage':None,'dep_delay':None,'arr_delay':None},
    {'flight':'DL4024','airline':'Delta Air Lines','airline_iata':'DL','dep_time':'11:00','arr_time':'13:20','status':'scheduled','aircraft':'Airbus A320','price':229,'dep_terminal':None,'dep_gate':'B2','arr_terminal':'S','arr_gate':'S8','arr_baggage':None,'dep_delay':None,'arr_delay':None},
    {'flight':'UA2292','airline':'United Airlines','airline_iata':'UA','dep_time':'14:45','arr_time':'17:05','status':'scheduled','aircraft':'Boeing 737','price':202,'dep_terminal':None,'dep_gate':'A7','arr_terminal':'C','arr_gate':'C11','arr_baggage':None,'dep_delay':None,'arr_delay':None},
    {'flight':'WN3848','airline':'Southwest Airlines','airline_iata':'WN','dep_time':'18:10','arr_time':'20:25','status':'scheduled','aircraft':'Boeing 737 MAX','price':164,'dep_terminal':None,'dep_gate':'B5','arr_terminal':None,'arr_gate':'A9','arr_baggage':None,'dep_delay':None,'arr_delay':None},
]
DEMO_CARS=[
    {'category':'Economy','example':'Toyota Yaris or similar','seats':4,'bags':2,'price_per_day':44,'company':'Enterprise'},
    {'category':'Compact','example':'Toyota Corolla or similar','seats':5,'bags':3,'price_per_day':56,'company':'Hertz'},
    {'category':'Midsize','example':'Toyota Camry or similar','seats':5,'bags':3,'price_per_day':69,'company':'Avis'},
    {'category':'Full-size','example':'Chevrolet Impala or similar','seats':5,'bags':4,'price_per_day':79,'company':'National'},
    {'category':'SUV','example':'Ford Explorer or similar','seats':7,'bags':5,'price_per_day':98,'company':'Enterprise'},
    {'category':'Minivan','example':'Chrysler Pacifica or similar','seats':7,'bags':6,'price_per_day':91,'company':'Budget'},
]

def _build_demo_flights(base,dep,arr,d):
    return [{**f,'from':dep,'to':arr,'date':d} for f in base]

def _t(iso): return iso[11:16] if iso else '—'
def _parse_live_flights(data,dep,arr,d):
    out=[]
    for f in data:
        if not f.get('flight',{}).get('iata'): continue
        dep_info=f.get('departure',{}); arr_info=f.get('arrival',{})
        out.append({
            'flight':f['flight']['iata'],
            'airline':f['airline']['name'],
            'airline_iata':f['airline'].get('iata',''),
            'dep_time':_t(dep_info.get('scheduled')),
            'arr_time':_t(arr_info.get('scheduled')),
            'dep_actual':_t(dep_info.get('actual')),
            'arr_actual':_t(arr_info.get('actual')),
            'status':f['flight_status'],
            'aircraft':f.get('aircraft',{}).get('iata','') if f.get('aircraft') else '',
            'price':None,
            'dep_terminal':dep_info.get('terminal'),
            'dep_gate':dep_info.get('gate'),
            'dep_delay':dep_info.get('delay'),
            'arr_terminal':arr_info.get('terminal'),
            'arr_gate':arr_info.get('gate'),
            'arr_baggage':arr_info.get('baggage'),
            'arr_delay':arr_info.get('delay'),
            'from':dep,'to':arr,'date':d,
        })
    return out

@app.get('/api/config')
def public_config():
    return {'stripe_publishable_key': settings.active_stripe_publishable_key, 'stripe_mode': settings.stripe_mode}

@app.get('/api/flights')
async def flights(dep:str,arr:str,date:str,return_date:str|None=None):
    dep=dep.upper().strip(); arr=arr.upper().strip()
    if not dep or not arr or not date: raise HTTPException(400,'dep, arr and date are required')
    try: datetime.strptime(date,'%Y-%m-%d')
    except: raise HTTPException(400,'date must be YYYY-MM-DD')
    if return_date:
        try: datetime.strptime(return_date,'%Y-%m-%d')
        except: raise HTTPException(400,'return_date must be YYYY-MM-DD')
    today_dt=datetime.utcnow().date()
    req_date=datetime.strptime(date,'%Y-%m-%d').date()
    is_today=(req_date==today_dt)
    if not settings.aviationstack_api_key or not is_today:
        out=_build_demo_flights(DEMO_FLIGHTS_OUT,dep,arr,date)
        ret=_build_demo_flights(DEMO_FLIGHTS_RET,arr,dep,return_date) if return_date else []
        src='demo' if not settings.aviationstack_api_key else 'demo-date'
        return {'outbound':out,'return':ret,'source':src}
    BASE='http://api.aviationstack.com/v1'
    KEY=settings.aviationstack_api_key
    async with httpx.AsyncClient() as client:
        try:
            r=await client.get(f'{BASE}/flights',params={'access_key':KEY,'dep_iata':dep,'arr_iata':arr,'limit':20},timeout=15)
        except Exception: raise HTTPException(502,'Flight data unavailable')
        if r.status_code!=200:
            out=_build_demo_flights(DEMO_FLIGHTS_OUT,dep,arr,date)
            ret=_build_demo_flights(DEMO_FLIGHTS_RET,arr,dep,return_date) if return_date else []
            return {'outbound':out,'return':ret,'source':'demo'}
        out=_parse_live_flights(r.json().get('data',[]),dep,arr,date)
        ret=[]
        if return_date:
            try:
                r2=await client.get(f'{BASE}/flights',params={'access_key':KEY,'dep_iata':arr,'arr_iata':dep,'limit':20},timeout=15)
                if r2.status_code==200: ret=_parse_live_flights(r2.json().get('data',[]),arr,dep,return_date)
            except Exception: pass
    return {'outbound':out,'return':ret,'source':'live'}

@app.get('/api/cars')
async def cars(airport:str,pickup:str,dropoff:str):
    airport=airport.upper().strip()
    try:
        p=datetime.strptime(pickup,'%Y-%m-%d'); d=datetime.strptime(dropoff,'%Y-%m-%d')
    except: raise HTTPException(400,'pickup and dropoff must be YYYY-MM-DD')
    if d<=p: raise HTTPException(400,'dropoff must be after pickup')
    days=(d-p).days
    result=[{**c,'days':days,'total':c['price_per_day']*days,'airport':airport,'pickup':pickup,'dropoff':dropoff} for c in DEMO_CARS]
    return {'cars':result,'source':'demo'}

DEMO_LISTING={
    '_id':'demo-listing-1',
    'type':'SINGLE',
    'propertyType':'Condominium',
    'roomType':'Entire home/apt',
    'title':'Coastal Haven at Phoenix V — Gulf-Front 3BR Condo',
    'accommodates':10,
    'bedrooms':3,
    'bathrooms':2,
    'beds':4,
    'address':{'city':'Orange Beach','state':'Alabama','country':'United States','street':'Phoenix V','neighborhood':'Gulf Shores'},
    'amenities':['Air conditioning','Wireless Internet','Kitchen','Washer','Dryer','TV','Patio or balcony','Beach essentials','Outdoor pool','Hot tub','Gym','BBQ grill','Free parking on premises'],
    'prices':{'basePrice':300,'currency':'USD','cleaningFee':250,'extraPersonFee':25},
    'publicDescription':{'summary':'Gulf-front 3-bedroom condo on the 14th floor of Phoenix V in Orange Beach, Alabama. Oceanfront balcony, full kitchen, direct beach access.'},
    'reviews':{'avg':4.9,'total':47},
    'picture':{'original':'/images/balcony.jpg','thumbnail':'/images/balcony.jpg'},
}

@app.get('/api/listings')
async def get_listings(
    checkIn:str|None=None, checkOut:str|None=None,
    minOccupancy:int|None=None, numberOfBedrooms:int|None=None,
    numberOfBathrooms:int|None=None, limit:int=20,
    cursor:str|None=None
):
    if not settings.guesty_api_token:
        return {'results':[DEMO_LISTING],'pagination':{'total':1,'cursor':{'next':None}},'source':'demo'}
    headers={'authorization':settings.guesty_api_token,'accept':'application/json'}
    params:dict={k:v for k,v in {'checkIn':checkIn,'checkOut':checkOut,'minOccupancy':minOccupancy,
        'numberOfBedrooms':numberOfBedrooms,'numberOfBathrooms':numberOfBathrooms,
        'limit':min(limit,100),'cursor':cursor}.items() if v is not None}
    async with httpx.AsyncClient(timeout=15) as c:
        try:
            r=await c.get('https://booking.guesty.com/api/listings',headers=headers,params=params)
        except Exception: raise HTTPException(502,'Guesty listings unavailable')
        if r.status_code==401: raise HTTPException(401,'Invalid Guesty token')
        if r.status_code>=400: raise HTTPException(502,'Guesty listings unavailable')
        return {**r.json(),'source':'live'}

@app.get('/api/availability/blocked')
async def blocked_dates(db:Session=Depends(get_db)):
    from integrations import _parse_ical_date, _blocked_ranges
    today_dt=datetime.utcnow().date()
    result=[]
    url=settings.airbnb_ical_url
    if url:
        try:
            async with httpx.AsyncClient(timeout=15) as c:
                r=await c.get(url,follow_redirects=True)
            if r.status_code==200:
                result=[{'start':str(s),'end':str(e)} for s,e in _blocked_ranges(r.text) if e>today_dt]
        except Exception:
            pass
    for blk in db.query(ManualBlock).all():
        try:
            ci=date.fromisoformat(blk.checkin); co=date.fromisoformat(blk.checkout)
        except Exception: continue
        if co>today_dt: result.append({'start':str(ci),'end':str(co)})
    for b in db.query(BookingRequest).filter(BookingRequest.status.in_(['confirmed','pending_approval'])).all():
        try:
            ci=date.fromisoformat(b.checkin); co=date.fromisoformat(b.checkout)
        except Exception: continue
        if co>today_dt: result.append({'start':str(ci),'end':str(co)})
    for r in db.query(IcalReservation).all():
        try:
            ci=date.fromisoformat(r.checkin); co=date.fromisoformat(r.checkout)
        except Exception: continue
        if co>today_dt: result.append({'start':str(ci),'end':str(co)})
    return {'blocked':result,'source':'combined'}

def _build_calendar_ics(db: Session) -> str:
    bookings = db.query(BookingRequest).filter(BookingRequest.status!='cancelled').all()
    lines = [
        'BEGIN:VCALENDAR',
        'VERSION:2.0',
        'PRODID:-//Coastal Haven//Direct Booking//EN',
        'CALSCALE:GREGORIAN',
        'METHOD:PUBLISH',
        'X-WR-CALNAME:Coastal Haven Direct Bookings',
        'X-WR-TIMEZONE:America/New_York',
    ]
    # Placeholder event — keeps the feed non-empty so OTA validators accept it on first import
    lines += [
        'BEGIN:VEVENT',
        'UID:setup@coastalhaven',
        'DTSTART;VALUE=DATE:20260101',
        'DTEND;VALUE=DATE:20260102',
        'SUMMARY:Coastal Haven - Calendar Active',
        'STATUS:CONFIRMED',
        'END:VEVENT',
    ]
    for b in bookings:
        try:
            ci = date.fromisoformat(b.checkin)
            co = date.fromisoformat(b.checkout)
        except Exception:
            continue
        uid = f'booking-{b.id}@coastalhaven'
        created = b.created_at.strftime('%Y%m%dT%H%M%SZ') if b.created_at else datetime.utcnow().strftime('%Y%m%dT%H%M%SZ')
        lines += [
            'BEGIN:VEVENT',
            f'UID:{uid}',
            f'DTSTART;VALUE=DATE:{ci.strftime("%Y%m%d")}',
            f'DTEND;VALUE=DATE:{co.strftime("%Y%m%d")}',
            'SUMMARY:Coastal Haven - Reserved',
            f'DESCRIPTION:Direct booking ({b.guests} guests)',
            'STATUS:CONFIRMED',
            f'CREATED:{created}',
            'END:VEVENT',
        ]
    for blk in db.query(ManualBlock).all():
        try:
            ci = date.fromisoformat(blk.checkin)
            co = date.fromisoformat(blk.checkout)
        except Exception:
            continue
        lines += [
            'BEGIN:VEVENT',
            f'UID:block-{blk.id}@coastalhaven',
            f'DTSTART;VALUE=DATE:{ci.strftime("%Y%m%d")}',
            f'DTEND;VALUE=DATE:{co.strftime("%Y%m%d")}',
            f'SUMMARY:{blk.reason or "Owner block"}',
            'STATUS:CONFIRMED',
            'END:VEVENT',
        ]
    # OTA reservations (Airbnb/VRBO/Booking) — so a booking on one channel blocks
    # the dates on the others that import this feed. Our UID carries 'coastalhaven'
    # so _is_cross_calendar_block filters it back out when a channel echoes it.
    today_s = date.today().isoformat()
    for r in db.query(IcalReservation).filter(IcalReservation.checkout>=today_s).all():
        try:
            ci = date.fromisoformat(r.checkin)
            co = date.fromisoformat(r.checkout)
        except Exception:
            continue
        lines += [
            'BEGIN:VEVENT',
            f'UID:ota-{r.id}@coastalhaven',
            f'DTSTART;VALUE=DATE:{ci.strftime("%Y%m%d")}',
            f'DTEND;VALUE=DATE:{co.strftime("%Y%m%d")}',
            f'SUMMARY:Coastal Haven - {(r.platform or "OTA").title()} Reserved',
            'STATUS:CONFIRMED',
            'END:VEVENT',
        ]
    lines.append('END:VCALENDAR')
    return '\r\n'.join(lines)

@app.get('/api/calendar.ics', response_class=PlainTextResponse)
def export_calendar(token:str=Query(''), db:Session=Depends(get_db)):
    if token != settings.calendar_token:
        raise HTTPException(403, 'Invalid calendar token')
    return PlainTextResponse(_build_calendar_ics(db), media_type='text/calendar; charset=utf-8')

# Clean path-based alias — no query params — compatible with VRBO, Booking.com, Airbnb
@app.get('/api/calendar/{token}.ics', response_class=PlainTextResponse)
def export_calendar_path(token:str, db:Session=Depends(get_db)):
    if token != settings.calendar_token:
        raise HTTPException(403, 'Invalid calendar token')
    return PlainTextResponse(_build_calendar_ics(db), media_type='text/calendar; charset=utf-8')

@app.get('/health')
def health(): return {'ok':True,'service':'coastal-haven-api'}

class BlockIn(BaseModel): checkin:str; checkout:str; reason:str='Owner block'
@app.get('/api/admin/blocks')
def list_blocks(_:None=Depends(require_admin),db:Session=Depends(get_db)):
    return [{'id':b.id,'checkin':b.checkin,'checkout':b.checkout,'reason':b.reason,'created_at':b.created_at.isoformat()} for b in db.query(ManualBlock).order_by(ManualBlock.checkin).all()]
@app.post('/api/admin/blocks',status_code=201)
def create_block(body:BlockIn,_:None=Depends(require_admin),db:Session=Depends(get_db)):
    try: date.fromisoformat(body.checkin); date.fromisoformat(body.checkout)
    except ValueError: raise HTTPException(400,'Invalid date format')
    if body.checkout<=body.checkin: raise HTTPException(400,'checkout must be after checkin')
    b=ManualBlock(checkin=body.checkin,checkout=body.checkout,reason=body.reason or 'Owner block')
    db.add(b);db.commit();db.refresh(b)
    return {'id':b.id,'checkin':b.checkin,'checkout':b.checkout,'reason':b.reason}
@app.delete('/api/admin/blocks/{block_id}')
def delete_block(block_id:int,_:None=Depends(require_admin),db:Session=Depends(get_db)):
    b=db.get(ManualBlock,block_id)
    if not b: raise HTTPException(404,'Block not found')
    db.delete(b);db.commit();return {'ok':True}

@app.get('/api/admin/price-overrides')
def list_price_overrides(_:None=Depends(require_admin),db:Session=Depends(get_db)):
    return [{'id':o.id,'checkin':o.checkin,'checkout':o.checkout,'total_override':o.total_override,'label':o.label,'created_at':o.created_at.isoformat()} for o in db.query(PriceOverride).order_by(PriceOverride.checkin).all()]
@app.post('/api/admin/price-overrides',status_code=201)
def create_price_override(body:PriceOverrideIn,_:None=Depends(require_admin),db:Session=Depends(get_db)):
    o=PriceOverride(checkin=body.checkin,checkout=body.checkout,total_override=body.total_override,label=body.label)
    db.add(o);db.commit();db.refresh(o)
    return {'id':o.id,'checkin':o.checkin,'checkout':o.checkout,'total_override':o.total_override,'label':o.label}
@app.delete('/api/admin/price-overrides/{oid}')
def delete_price_override(oid:int,_:None=Depends(require_admin),db:Session=Depends(get_db)):
    o=db.get(PriceOverride,oid)
    if not o: raise HTTPException(404,'Override not found')
    db.delete(o);db.commit();return {'ok':True}

@app.get('/api/booking/quote')
async def quote(checkin:str,checkout:str,guests:int=4,db:Session=Depends(get_db)):
    try: ci=date.fromisoformat(checkin); co=date.fromisoformat(checkout)
    except: raise HTTPException(400,'Invalid dates')
    nights=(co-ci).days
    if nights<1: raise HTTPException(400,'Checkout must be after check-in')
    if guests<1 or guests>10: raise HTTPException(400,'Guest count must be 1–10')
    available,availability_source=await airbnb_available(checkin,checkout)
    cached=[p for p in db.query(DailyPrice).filter(DailyPrice.date>=checkin,DailyPrice.date<checkout).all()]
    if len(cached)==nights:
        nightly=sum(p.price for p in cached)/nights; pricing_source='PriceLabs (cached)'
    else:
        nightly,pricing_source=await pricelabs_nightly_rate(checkin,checkout)
    s=get_settings(db)
    disc_pct=s.direct_discount_percent/100
    ab_markup=s.airbnb_markup_percent/100
    airbnb_nightly=nightly*(1+ab_markup)          # what Airbnb actually charges
    airbnb_gross=airbnb_nightly*nights
    gross=nightly*nights                          # PriceLabs base subtotal
    discount=gross*disc_pct                       # direct-booking saving off base
    subtotal=gross-discount                       # direct nightly subtotal
    taxable=subtotal+s.cleaning_fee
    taxes=taxable*(s.tax_percent/100)
    total=taxable+taxes
    security=0
    # Check for admin price override (exact date match)
    override=db.query(PriceOverride).filter(PriceOverride.checkin==checkin,PriceOverride.checkout==checkout).first()
    if override:
        ot=override.total_override
        airbnb_taxable=airbnb_gross+s.cleaning_fee
        airbnb_total_est=airbnb_taxable*(1+s.tax_percent/100)
        return {
            'available':available,'nights':nights,
            'airbnb_nightly':round(airbnb_nightly,2),
            'airbnb_subtotal':round(airbnb_gross,2),
            'airbnb_total_est':round(airbnb_total_est,2),
            'direct_nightly':round(ot/nights,2),
            'nightly_rate':round(ot/nights,2),
            'subtotal':round(ot,2),
            'cleaning_fee':0,
            'taxes':0,
            'security_deposit':0,
            'direct_discount':0,
            'discount_percent':0,
            'total':round(ot,2),
            'currency':'USD',
            'booking_mode':'instant' if s.instant_booking else 'approval',
            'source':f'{pricing_source}; {availability_source}',
            'price_override':True,
            'price_override_label':override.label or 'Special rate — all fees and taxes included'
        }
    # Airbnb comparison (markup applied to base, same cleaning fee + taxes)
    airbnb_taxable=airbnb_gross+s.cleaning_fee
    airbnb_total_est=airbnb_taxable*(1+s.tax_percent/100)
    direct_nightly=nightly*(1-disc_pct)
    true_savings_pct=round((airbnb_nightly-direct_nightly)/airbnb_nightly*100) if airbnb_nightly else s.direct_discount_percent
    return {
        'available':available,'nights':nights,
        'airbnb_nightly':round(airbnb_nightly,2),
        'airbnb_subtotal':round(airbnb_gross,2),
        'airbnb_total_est':round(airbnb_total_est,2),
        'direct_nightly':round(direct_nightly,2),
        'nightly_rate':round(direct_nightly,2),
        'subtotal':round(subtotal,2),
        'cleaning_fee':s.cleaning_fee,
        'taxes':round(taxes,2),
        'security_deposit':security,
        'direct_discount':round(discount,2),
        'discount_percent':true_savings_pct,
        'total':round(total,2),
        'currency':'USD',
        'booking_mode':'instant' if s.instant_booking else 'approval',
        'source':f'{pricing_source}; {availability_source}'
    }

def _make_customer_token(customer_id:int):
    return jwt.encode({'sub':f'customer:{customer_id}','exp':datetime.now(timezone.utc)+timedelta(days=30)},settings.jwt_secret,algorithm='HS256')

def _customer_id_from_token(authorization:str|None=Header(default=None)) -> int|None:
    if not authorization or not authorization.startswith('Bearer '): return None
    try:
        payload=jwt.decode(authorization.split(' ',1)[1],settings.jwt_secret,algorithms=['HS256'])
        sub=payload.get('sub','')
        if sub.startswith('customer:'): return int(sub.split(':')[1])
    except Exception: pass
    return None

def _require_customer(authorization:str|None=Header(default=None)) -> int:
    cid=_customer_id_from_token(authorization)
    if not cid: raise HTTPException(401,'Customer login required')
    return cid

@app.post('/api/customer/register')
def customer_register(payload:CustomerRegister,db:Session=Depends(get_db)):
    if db.query(Customer).filter(Customer.email==payload.email).first():
        raise HTTPException(409,'An account with this email already exists')
    c=Customer(name=payload.name,email=payload.email,phone=payload.phone,address=payload.address,password_hash=_pwd.hash(payload.password))
    db.add(c);db.commit();db.refresh(c)
    return {'token':_make_customer_token(c.id),'customer':{'id':c.id,'name':c.name,'email':c.email,'phone':c.phone,'address':c.address}}

@app.post('/api/customer/login')
def customer_login(payload:CustomerLogin,db:Session=Depends(get_db)):
    c=db.query(Customer).filter(Customer.email==payload.email).first()
    if not c or not _pwd.verify(payload.password,c.password_hash): raise HTTPException(401,'Invalid email or password')
    return {'token':_make_customer_token(c.id),'customer':{'id':c.id,'name':c.name,'email':c.email,'phone':c.phone,'address':c.address}}

@app.get('/api/customer/me')
def customer_me(cid:int=Depends(_require_customer),db:Session=Depends(get_db)):
    c=db.get(Customer,cid)
    if not c: raise HTTPException(404,'Customer not found')
    return {'id':c.id,'name':c.name,'email':c.email,'phone':c.phone,'address':c.address,'created_at':c.created_at.isoformat()}

@app.get('/api/customer/bookings')
def customer_bookings(cid:int=Depends(_require_customer),db:Session=Depends(get_db)):
    rows=db.query(BookingRequest).filter(BookingRequest.customer_id==cid).order_by(BookingRequest.created_at.desc()).all()
    return [{'id':b.id,'checkin':b.checkin,'checkout':b.checkout,'guests':b.guests,'total':b.total,'status':b.status,'created_at':b.created_at.isoformat()} for b in rows]

@app.post('/api/booking/checkout')
async def checkout(payload:BookingIn,db:Session=Depends(get_db),authorization:str|None=Header(default=None)):
    if not payload.guest_name.strip(): raise HTTPException(400,'Full name is required')
    if not payload.email.strip(): raise HTTPException(400,'Email is required')
    if not payload.phone.strip(): raise HTTPException(400,'Phone number is required')
    if not payload.address.strip(): raise HTTPException(400,'Address is required')
    q=await quote(payload.checkin,payload.checkout,payload.guests,db)
    if not q['available']: raise HTTPException(409,'Dates are not available')
    s=get_settings(db)
    # Link to existing customer or create one if requested
    cid=_customer_id_from_token(authorization)
    if not cid and payload.create_account and payload.password:
        existing=db.query(Customer).filter(Customer.email==payload.email).first()
        if not existing:
            c=Customer(name=payload.guest_name,email=payload.email,phone=payload.phone,address=payload.address,password_hash=_pwd.hash(payload.password))
            db.add(c);db.commit();db.refresh(c);cid=c.id
        else:
            cid=existing.id
    # Validate gift card if provided
    gc=None; gc_applied=0.0
    if payload.gift_card_code:
        gc=db.query(GiftCard).filter(GiftCard.code==payload.gift_card_code.upper().strip()).first()
        if not gc or gc.status not in ('active',) or gc.expires_at<datetime.now():
            raise HTTPException(400,'Invalid or expired gift card code')
        gc_applied=min(gc.balance,q['total'])
    stripe_charge=round(q['total']-gc_applied,2)
    booking=BookingRequest(checkin=payload.checkin,checkout=payload.checkout,guests=payload.guests,guest_name=payload.guest_name,email=payload.email,phone=payload.phone,address=payload.address,customer_id=cid,total=q['total'],status='payment_pending' if s.instant_booking else 'pending_approval')
    db.add(booking);db.commit();db.refresh(booking)
    if not s.instant_booking: return {'status':'pending_approval','booking_id':booking.id}
    # Gift card fully covers the booking — no Stripe needed
    if stripe_charge<=0 and gc:
        gc.balance=max(0,gc.balance-gc_applied)
        if gc.balance==0: gc.status='fully_redeemed'
        booking.status='confirmed'; db.commit(); db.refresh(booking)
        data={'id':booking.id,'checkin':booking.checkin,'checkout':booking.checkout,'guests':booking.guests,'guest_name':booking.guest_name,'email':booking.email,'phone':booking.phone,'address':booking.address,'total':booking.total}
        if booking.email: send_owner_notification(data)
        _notify_caretakers(db,{**data,'platform':'direct'})
        return {'status':'confirmed','booking_id':booking.id}
    if not settings.active_stripe_secret_key: raise HTTPException(503,'Stripe is not configured. Please contact us to complete your booking.')
    stripe.api_key=settings.active_stripe_secret_key
    success_url=settings.stripe_success_url+f'&booking_id={booking.id}'
    desc=f"{payload.checkin} to {payload.checkout}, {payload.guests} guests"
    if gc_applied>0: desc+=f' (${gc_applied:.0f} gift card applied)'
    meta={'booking_id':str(booking.id)}
    if gc: meta['gift_card_code']=gc.code; meta['gift_card_applied']=str(gc_applied)
    try:
        session=stripe.checkout.Session.create(
            mode='payment',
            line_items=[{'price_data':{'currency':'usd','product_data':{'name':'Coastal Haven — Orange Beach stay','description':desc},'unit_amount':max(50,round(stripe_charge*100))},'quantity':1}],
            customer_email=payload.email or None,
            success_url=success_url,
            cancel_url=settings.stripe_cancel_url,
            metadata=meta
        )
    except stripe.error.AuthenticationError:
        raise HTTPException(503,'Payment system configuration error. Please contact us to complete your booking.')
    except stripe.error.InvalidRequestError as e:
        print(f'Stripe InvalidRequestError booking {booking.id}: {e}')
        raise HTTPException(400,'Payment session could not be created. Please check your details and try again.')
    except stripe.error.StripeError as e:
        print(f'Stripe error booking {booking.id}: {e}')
        raise HTTPException(502,'Payment provider unavailable. Please try again in a moment.')
    return {'url':session.url,'booking_id':booking.id}

@app.get('/api/booking/{booking_id}')
def get_booking(booking_id:int,db:Session=Depends(get_db)):
    b=db.get(BookingRequest,booking_id)
    if not b: raise HTTPException(404,'Booking not found')
    return {'id':b.id,'checkin':b.checkin,'checkout':b.checkout,'guests':b.guests,'guest_name':b.guest_name,'email':b.email,'phone':b.phone,'address':b.address,'total':b.total,'status':b.status,'created_at':b.created_at.isoformat()}

@app.post('/api/stripe/webhook')
async def stripe_webhook(request:Request,db:Session=Depends(get_db)):
    payload=await request.body()
    sig=request.headers.get('stripe-signature','')
    webhook_secret=settings.stripe_webhook_secret
    try:
        if webhook_secret:
            event=stripe.Webhook.construct_event(payload,sig,webhook_secret)
        else:
            import json; event=json.loads(payload)
    except Exception as e:
        raise HTTPException(400,str(e))
    if event['type']=='checkout.session.completed':
        session=event['data']['object']
        meta=session.get('metadata',{})
        # Gift card purchase
        if meta.get('type')=='gift_card':
            gc_id=int(meta.get('gc_id',0))
            if gc_id:
                gc=db.get(GiftCard,gc_id)
                if gc and gc.status=='pending':
                    gc.status='active'; db.commit(); db.refresh(gc)
                    card_dict=_gc_to_dict(gc)
                    send_gift_card_to_recipient(card_dict)
                    if gc.buyer_email and gc.buyer_email!=gc.recipient_email:
                        send_gift_card_confirmation(card_dict)
        # Regular booking
        else:
            bid=int(meta.get('booking_id',0))
            if bid:
                b=db.get(BookingRequest,bid)
                if b:
                    b.status='confirmed'; db.commit(); db.refresh(b)
                    # Deduct gift card if used for partial payment
                    gc_code=meta.get('gift_card_code','')
                    gc_applied=float(meta.get('gift_card_applied','0'))
                    if gc_code and gc_applied>0:
                        gc=db.query(GiftCard).filter(GiftCard.code==gc_code).first()
                        if gc:
                            gc.balance=max(0,gc.balance-gc_applied)
                            if gc.balance==0: gc.status='fully_redeemed'
                            db.commit()
                    data={'id':b.id,'checkin':b.checkin,'checkout':b.checkout,'guests':b.guests,'guest_name':b.guest_name,'email':b.email,'phone':b.phone,'address':b.address,'total':b.total}
                    if b.email:
                        send_owner_notification(data)
                    _notify_caretakers(db, {**data, 'platform':'direct'})
    return {'ok':True}

@app.get('/api/host-contact')
def host_contact():
    return {'phone': settings.host_phone}

# ── Gift Cards ───────────────────────────────────────────────────────────────
import string as _string
def _gen_gc_code() -> str:
    chars = [c for c in (_string.ascii_uppercase + _string.digits) if c not in 'O0I1']
    return 'BEACH-' + ''.join(secrets.choice(chars) for _ in range(4)) + '-' + ''.join(secrets.choice(chars) for _ in range(4))

def _gc_to_dict(gc: GiftCard) -> dict:
    return {'id':gc.id,'code':gc.code,'face_value':gc.face_value,'balance':gc.balance,'buyer_name':gc.buyer_name,'buyer_email':gc.buyer_email,'recipient_name':gc.recipient_name,'recipient_email':gc.recipient_email,'message':gc.message,'status':gc.status,'template':getattr(gc,'template','beach') or 'beach','created_at':gc.created_at.isoformat(),'expires_at':gc.expires_at.isoformat()}

@app.get('/api/gift-card/validate')
def gift_card_validate(code:str='',db:Session=Depends(get_db)):
    if not code: raise HTTPException(400,'Code required')
    gc=db.query(GiftCard).filter(GiftCard.code==code.upper().strip()).first()
    if not gc: raise HTTPException(404,'Gift card not found')
    if gc.status=='void': raise HTTPException(400,'This gift card has been voided')
    if gc.status=='fully_redeemed': raise HTTPException(400,'This gift card has already been fully redeemed')
    if gc.status=='pending': raise HTTPException(400,'This gift card payment is not yet complete')
    from datetime import timezone
    if gc.expires_at < datetime.now(): raise HTTPException(400,'This gift card has expired')
    return {'code':gc.code,'balance':gc.balance,'face_value':gc.face_value,'expires_at':gc.expires_at.isoformat()[:10]}

@app.post('/api/gift-cards/purchase')
async def gift_card_purchase(payload:GiftCardPurchaseIn,db:Session=Depends(get_db)):
    if payload.face_value < 25: raise HTTPException(400,'Minimum gift card value is $25')
    if payload.face_value > 5000: raise HTTPException(400,'Maximum gift card value is $5000')
    if not settings.active_stripe_secret_key: raise HTTPException(503,'Payment not configured')
    code = _gen_gc_code()
    while db.query(GiftCard).filter(GiftCard.code==code).first():
        code = _gen_gc_code()
    gc = GiftCard(code=code,face_value=payload.face_value,balance=payload.face_value,buyer_name=payload.buyer_name,buyer_email=payload.buyer_email,recipient_name=payload.recipient_name,recipient_email=payload.recipient_email,message=payload.message,status='pending',template=payload.template or 'beach')
    db.add(gc); db.commit(); db.refresh(gc)
    stripe.api_key = settings.active_stripe_secret_key
    success_url = f'{settings.stripe_success_url.rsplit("/book",1)[0]}/gift-cards?success=1&gc_id={gc.id}'
    cancel_url  = f'{settings.stripe_cancel_url.rsplit("/book",1)[0]}/gift-cards'
    session = stripe.checkout.Session.create(
        mode='payment',
        line_items=[{'price_data':{'currency':'usd','product_data':{'name':f'Coastal Haven Gift Card — ${payload.face_value:.0f}','description':f'For {payload.recipient_name} · Valid 1 year'},'unit_amount':int(payload.face_value*100)},'quantity':1}],
        customer_email=payload.buyer_email or None,
        success_url=success_url,
        cancel_url=cancel_url,
        metadata={'type':'gift_card','gc_id':str(gc.id)}
    )
    gc.stripe_session_id = session.id; db.commit()
    return {'url':session.url,'gc_id':gc.id}

@app.get('/api/gift-cards/admin',dependencies=[Depends(require_admin)])
def gc_admin_list(db:Session=Depends(get_db)):
    cards=db.query(GiftCard).order_by(GiftCard.created_at.desc()).all()
    return [_gc_to_dict(c) for c in cards]

@app.post('/api/gift-cards/admin',dependencies=[Depends(require_admin)])
def gc_admin_create(payload:GiftCardPurchaseIn,db:Session=Depends(get_db),background_tasks:BackgroundTasks=BackgroundTasks()):
    code = _gen_gc_code()
    while db.query(GiftCard).filter(GiftCard.code==code).first():
        code = _gen_gc_code()
    gc = GiftCard(code=code,face_value=payload.face_value,balance=payload.face_value,buyer_name=payload.buyer_name,buyer_email=payload.buyer_email,recipient_name=payload.recipient_name,recipient_email=payload.recipient_email,message=payload.message,status='active',template=payload.template or 'beach')
    db.add(gc); db.commit(); db.refresh(gc)
    card_dict = _gc_to_dict(gc)
    if gc.recipient_email:
        background_tasks.add_task(send_gift_card_to_recipient, card_dict)
    if gc.buyer_email and gc.buyer_email != gc.recipient_email:
        background_tasks.add_task(send_gift_card_confirmation, card_dict)
    return _gc_to_dict(gc)

@app.put('/api/gift-cards/admin/{gc_id}/void',dependencies=[Depends(require_admin)])
def gc_admin_void(gc_id:int,db:Session=Depends(get_db)):
    gc=db.get(GiftCard,gc_id)
    if not gc: raise HTTPException(404,'Gift card not found')
    gc.status='void'; db.commit()
    return {'ok':True}

@app.post('/api/chat/messages')
def chat(payload:ChatIn,background_tasks:BackgroundTasks,db:Session=Depends(get_db)):
    m=ChatMessage(name=payload.name,email=payload.email,message=payload.message);db.add(m);db.commit()
    admin_email=settings.admin_email or settings.from_email or settings.smtp_user
    phone='';msg=payload.message
    for line in msg.splitlines():
        if line.lower().startswith('phone:'):
            phone=line.split(':',1)[1].strip();break
    background_tasks.add_task(send_contact_notification,payload.name,payload.email,phone,msg,admin_email)
    return {'ok':True}

def _admin_identifier_ok(ident:str) -> bool:
    ident=(ident or '').strip()
    if ident==settings.admin_username: return True
    if settings.admin_email and ident.lower()==settings.admin_email.strip().lower(): return True
    return False

@app.post('/api/admin/login')
def login(payload:AdminLogin,db:Session=Depends(get_db)):
    if _admin_identifier_ok(payload.username):
        # .env master password always works (owner recovery)
        if payload.password==settings.admin_password:
            return {'token':make_token()}
        # DB password set via email reset
        cred=db.query(AdminCredential).filter(AdminCredential.id==1).first()
        if cred and cred.password_hash and _pwd.verify(payload.password,cred.password_hash):
            return {'token':make_token()}
    raise HTTPException(401,'Invalid credentials')

@app.post('/api/admin/forgot-username')
def admin_forgot_username(db:Session=Depends(get_db)):
    dest = settings.admin_email or settings.from_email or settings.smtp_user
    if dest:
        try: send_username_reminder(dest, settings.admin_username, name='Admin', account_label='Admin Dashboard', signin_path='/admin')
        except Exception as e: print(f'Admin username reminder error to {dest}: {e}')
    return {'ok':True,'message':'If an admin email is configured, your login ID has been sent to the site owner.'}

@app.get('/api/admin/settings',response_model=SettingsSchema)
def admin_settings(_:None=Depends(require_admin),db:Session=Depends(get_db)):
    s=get_settings(db);return SettingsSchema.model_validate(s,from_attributes=True)

@app.put('/api/admin/settings',response_model=SettingsSchema)
def update_settings(payload:SettingsSchema,_:None=Depends(require_admin),db:Session=Depends(get_db)):
    s=get_settings(db)
    for k,v in payload.model_dump().items(): setattr(s,k,v)
    db.commit();db.refresh(s);return SettingsSchema.model_validate(s,from_attributes=True)

@app.post('/api/admin/test-email')
def admin_test_email(_:None=Depends(require_admin)):
    import smtplib, ssl as _ssl
    from email.mime.multipart import MIMEMultipart
    from email.mime.text import MIMEText as _MIMEText
    cfg = {'smtp_host':settings.smtp_host,'smtp_port':settings.smtp_port,'smtp_user':settings.smtp_user,'smtp_password_set':bool(settings.smtp_password),'from_email':settings.from_email}
    if not settings.smtp_user or not settings.smtp_password:
        raise HTTPException(400, f'SMTP not configured. Current config: {cfg}')
    try:
        html = preview_booking_confirmation()
        msg = MIMEMultipart('alternative')
        msg['Subject'] = '✓ Test Email — Coastal Haven Templates Working!'
        msg['From'] = f'Coastal Haven <{settings.from_email or settings.smtp_user}>'
        msg['To'] = settings.smtp_user
        msg.attach(_MIMEText('Test email from Coastal Haven. Your beautiful templates are working!', 'plain'))
        msg.attach(_MIMEText(html, 'html'))
        if settings.smtp_port == 465:
            with smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, context=_ssl.create_default_context()) as s:
                s.login(settings.smtp_user, settings.smtp_password)
                s.sendmail(settings.smtp_user, settings.smtp_user, msg.as_string())
        else:
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as s:
                s.ehlo(); s.starttls(); s.login(settings.smtp_user, settings.smtp_password)
                s.sendmail(settings.smtp_user, settings.smtp_user, msg.as_string())
        return {'ok': True, 'message': f'Sent beautiful template to {settings.smtp_user}', 'config': cfg}
    except Exception as e:
        raise HTTPException(500, f'SMTP error: {type(e).__name__}: {e} | Config: {cfg}')

@app.post('/api/admin/test-stripe')
def admin_test_stripe(_:None=Depends(require_admin)):
    if not settings.active_stripe_secret_key:
        raise HTTPException(503,'Stripe keys not configured — set STRIPE_SECRET_KEY in env vars')
    stripe.api_key=settings.active_stripe_secret_key
    try:
        pi=stripe.PaymentIntent.create(amount=100,currency='usd',payment_method_types=['card'])
        stripe.PaymentIntent.cancel(pi.id)
        return {'ok':True,'mode':settings.stripe_mode,'message':f'Stripe connected ({settings.stripe_mode} mode) — payments ready'}
    except stripe.error.AuthenticationError:
        raise HTTPException(401,'Stripe authentication failed — check your API key in env vars')
    except stripe.error.StripeError as e:
        raise HTTPException(502,f'Stripe error: {str(e)}')

@app.post('/api/admin/test-caretaker-email')
def admin_test_caretaker_email(_:None=Depends(require_admin),db:Session=Depends(get_db)):
    sample = {
        'platform':'airbnb','guest_name':'Sarah & Michael','checkin':'2025-09-12',
        'checkout':'2025-09-19','guests':4,
    }
    emails = [a.email for a in db.query(CaretakerAccount).all() if a.email]
    if settings.caretaker_email and settings.caretaker_email not in emails:
        emails.append(settings.caretaker_email)
    if not emails:
        raise HTTPException(400,'No caretaker emails registered. Add CARETAKER_EMAIL env var or register a caretaker account.')
    sent, failed = [], []
    for email in emails:
        ok = send_caretaker_notification(sample, email)
        (sent if ok else failed).append(email)
    return {'ok':True,'sent':sent,'failed':failed,'message':f'Sent to {len(sent)} caretaker(s)'}

from fastapi.responses import HTMLResponse

def _require_admin_flex(authorization:str|None=Header(default=None), token:str|None=Query(default=None)):
    raw = None
    if authorization and authorization.startswith('Bearer '): raw = authorization.split(' ',1)[1]
    elif token: raw = token
    if not raw: raise HTTPException(401,'Admin login required')
    try:
        p = jwt.decode(raw, settings.jwt_secret, algorithms=['HS256'])
        if p.get('sub') != 'admin': raise HTTPException(401,'Admin access required')
    except JWTError: raise HTTPException(401,'Invalid or expired token')

@app.get('/api/admin/preview-email/{template}', response_class=HTMLResponse)
def preview_email(template:str, _:None=Depends(_require_admin_flex)):
    templates = {
        'booking': preview_booking_confirmation,
        'pre-arrival': preview_pre_arrival,
        'checkout': preview_checkout_reminder,
        'review': preview_review_request,
    }
    fn = templates.get(template)
    if not fn: raise HTTPException(404, f'Unknown template: {template}. Options: {list(templates.keys())}')
    return HTMLResponse(content=fn())

class _StatusIn(BaseModel): status:str

class _ManualBookingIn(BaseModel):
    checkin:str; checkout:str; guests:int=1; guest_name:str=''; email:str=''; phone:str=''; address:str=''; total:float=0; status:str='confirmed'; notes:str=''

@app.post('/api/admin/bookings/manual', status_code=201)
def create_manual_booking(payload:_ManualBookingIn,_:None=Depends(require_admin),db:Session=Depends(get_db)):
    b=BookingRequest(checkin=payload.checkin,checkout=payload.checkout,guests=payload.guests,
        guest_name=payload.guest_name,email=payload.email,phone=payload.phone,
        address=payload.address,total=payload.total,status=payload.status,email_sent=bool(payload.email))
    db.add(b);db.commit();db.refresh(b)
    return {'ok':True,'id':b.id,'checkin':b.checkin,'checkout':b.checkout,'status':b.status}

@app.patch('/api/admin/bookings/{booking_id}/status')
def update_booking_status(booking_id:int,payload:_StatusIn,_:None=Depends(require_admin),db:Session=Depends(get_db)):
    b=db.get(BookingRequest,booking_id)
    if not b: raise HTTPException(404,'Booking not found')
    b.status=payload.status
    db.commit()
    if payload.status == 'confirmed':
        data={'id':b.id,'checkin':b.checkin,'checkout':b.checkout,'guests':b.guests,
              'guest_name':b.guest_name,'email':b.email,'phone':b.phone,'address':b.address,'total':b.total}
        if b.email:
            send_owner_notification(data)
        _notify_caretakers(db, {**data, 'platform':'direct'})
    return {'ok':True,'id':b.id,'status':b.status}

@app.get('/api/admin/chat')
def admin_chat(_:None=Depends(require_admin),db:Session=Depends(get_db)):
    rows=db.query(ChatMessage).order_by(ChatMessage.created_at.desc()).limit(100).all();return [{'id':r.id,'name':r.name,'email':r.email,'message':r.message,'created_at':r.created_at.isoformat()} for r in rows]

@app.get('/api/admin/bookings')
def admin_bookings(_:None=Depends(require_admin),db:Session=Depends(get_db)):
    direct=[{'id':f'd{b.id}','db_id':b.id,'source':'direct','checkin':b.checkin,'checkout':b.checkout,'guest_name':b.guest_name or '','email':b.email or '','phone':b.phone or '','address':b.address or '','guests':b.guests,'total':b.total,'status':b.status,'email_sent':b.email_sent,'created_at':b.created_at.isoformat()} for b in db.query(BookingRequest).all()]
    ota=[{'id':f'o{r.id}','db_id':r.id,'source':r.platform,'checkin':r.checkin,'checkout':r.checkout,'guest_name':r.guest_name or '','email':r.guest_email or '','phone':r.guest_phone or '','address':'','guests':None,'total':r.payout_amount or 0.0,'status':'confirmed','email_sent':r.email_sent,'created_at':r.synced_at.isoformat() if r.synced_at else r.checkin+'T00:00:00','uid':r.uid or '','summary':r.summary or ''} for r in db.query(IcalReservation).all()]
    return sorted(direct+ota,key=lambda x:x['checkin'],reverse=True)

@app.get('/api/admin/customers')
def admin_customers(_:None=Depends(require_admin),db:Session=Depends(get_db)):
    rows=db.query(Customer).order_by(Customer.created_at.desc()).all()
    return [{'id':c.id,'name':c.name,'email':c.email,'phone':c.phone,'address':c.address,'created_at':c.created_at.isoformat()} for c in rows]

@app.get('/api/admin/analytics')
def admin_analytics(_:None=Depends(require_admin),days:int=30):
    return _analytics.aggregate(days)

class AnalyticsEventIn(BaseModel):
    event:str; path:str=''; referrer:str=''; props:dict={}

@app.post('/api/analytics/event')
async def track_event(payload:AnalyticsEventIn,request:Request):
    ip=(request.headers.get('x-forwarded-for') or (request.client.host if request.client else '127.0.0.1')).split(',')[0].strip()
    ua=request.headers.get('user-agent','')
    sid=request.headers.get('x-session-id','')
    asyncio.create_task(_analytics.log_event(payload.event,ip,ua,payload.referrer,payload.path,sid,payload.props))
    return {'ok':True}

_PROPERTY_CONTEXT="""You are Cove, the friendly AI concierge for Coastal Haven — Unit 1408 at Phoenix V, a luxury Gulf-front condo on the 14th floor in Orange Beach, Alabama.

Property facts:
- Unit: 1408, 14th floor, Phoenix V
- Address: 24400 Perdido Beach Blvd, Orange Beach, AL 36561
- 3 bedrooms, 2 bathrooms, sleeps up to 10 guests
- Primary suite: king bed, Gulf-front balcony access | 2nd bedroom: 2 queens | 3rd bedroom: twin bunks
- Direct Gulf of Mexico views, private balcony with unobstructed water view
- Full kitchen, in-unit washer/dryer, high-speed WiFi
- Resort amenities: heated pool, hot tub, fitness center, sauna, tennis, beach access, covered parking
- Check-in: 4:00 PM | Check-out: 10:00 AM
- Parking: $55/vehicle, max 2 vehicles
- Cleaning fee: $220 | Taxes: 15%
- No smoking, no pets, no parties — primary renter must be 25+
- Book direct and save ~10% vs Airbnb

Local area:
- Nearest airport: Pensacola International (PNS) ~45 min drive
- Also: Destin/Ft Walton (VPS) ~1 hr, Mobile (MOB) ~1 hr
- Gulf State Park: 2 miles east (bike trails, nature center, pier)
- Popular restaurants: LuLu's (family-friendly), The Gulf (seafood), Cobalt (upscale), Ginny Lane
- Activities: dolphin cruises, deep-sea fishing, parasailing, kayaking, paddleboarding
- Shopping: The Wharf (entertainment/dining complex), Tanger Outlets
- Flora-Bama Lounge: 5 miles west, legendary Gulf Coast landmark

Rules:
- Be warm, concise, and helpful — like a knowledgeable friend who knows the property
- Always refer to the unit as "Unit 1408" or "Coastal Haven" — never a generic name
- For exact pricing/availability, direct guests to use the booking tool on the site
- Don't make up specific prices or availability — say to check the booking page
- Keep replies under 150 words unless a detailed answer is genuinely needed"""

_PAGE_CONTEXTS={
    '/':' The guest is on the home page viewing the property overview.',
    '/book':' The guest is on the booking page — help with dates, pricing, and availability for Unit 1408.',
    '/availability':' The guest is checking availability for Unit 1408.',
    '/flights':' The guest is on the flights page. Nearest airports: PNS (Pensacola, 45 min), VPS (Destin, 1 hr), MOB (Mobile, 1 hr).',
    '/gallery':' The guest is viewing the photo gallery — describe the Gulf-front balcony, primary suite, open living room, and full kitchen of Unit 1408.',
    '/amenities':' The guest is on the amenities page — cover pool, hot tub, gym, beach access, parking, full kitchen, washer/dryer, sauna, tennis.',
    '/faq':' The guest is reading the FAQ — answer questions about check-in (4 PM), checkout (10 AM), pets (not allowed), parking ($55/vehicle), min age (25).',
    '/reviews':' The guest is reading reviews — highlight the 4.9-star rating and common guest praise about views and cleanliness.',
    '/about':' The guest is on the about page learning about Coastal Haven and why to book direct vs Airbnb.',
    '/contact':' The guest is on the contact page — encourage them to reach out via the form.',
    '/cancellation-policy':' Full refund more than 30 days out, 50% refund up to 14 days, non-refundable within 14 days.',
    '/house-rules':' No smoking, no pets, no parties, quiet hours 10 PM–8 AM, primary renter must be 25+.',
}

class AIChatIn(BaseModel):
    messages:list[dict]
    page:str=''

class TTSIn(BaseModel):
    text:str

# ── Local Guide ─────────────────────────────────────────────────────────
import json as _json
from datetime import date as _date

_GUIDE_CACHE: dict = {'date': None, 'data': None}

_GUIDE_FALLBACK = {
    'date_note': 'Gulf Coast fun year-round',
    'event': {
        'title': 'Flora-Bama Live Music Weekend',
        'description': 'The legendary Flora-Bama roadhouse on the Alabama-Florida line runs live music every Friday and Saturday night. One of the most iconic Gulf Coast experiences — catch a set before or after dinner.',
        'type': 'weekly'
    },
    'restaurants': [
        {'name': "GT's On The Bay", 'type': 'Seafood', 'vibe': 'Waterfront dockside', 'must_try': 'Gulf shrimp basket', 'note': 'Right on the water — great for lunch or a casual sunset dinner.'},
        {'name': "Luna's Eat & Drink", 'type': 'Gulf Coast fusion', 'vibe': 'Upscale casual', 'must_try': 'Gulf fish tacos or the craft cocktail menu', 'note': 'One of Orange Beach\'s most celebrated dining spots. Reservations recommended.'},
        {'name': 'Cobalt', 'type': 'Fine dining', 'vibe': 'Elegant, Gulf views', 'must_try': 'Fresh grouper or the Gulf Coast sampler', 'note': 'Special-occasion dining with stunning waterfront views. Book ahead.'},
        {'name': "Tacky Jack's", 'type': 'Bar & Grill', 'vibe': 'Laid-back waterfront', 'must_try': 'Fish tacos and frozen drinks', 'note': 'Perfect for a low-key lunch or watching boats from the deck.'},
        {'name': "Voyagers at Perdido Beach Resort", 'type': 'Resort dining', 'vibe': 'Beachfront, upscale', 'must_try': 'Catch of the day — sourced fresh daily', 'note': 'Stunning Gulf views from every table. Best at sunset.'},
        {'name': "Doc's Seafood Shack & Oyster Bar", 'type': 'Seafood', 'vibe': 'Old-school local', 'must_try': 'Fresh oysters and fried shrimp platter', 'note': 'A Gulf Shores institution since 1956. Casual, cheap, and delicious.'},
        {'name': "Fisher's at Orange Beach Marina", 'type': 'Upscale seafood', 'vibe': 'Marina-side, refined', 'must_try': 'Seared grouper or crab-stuffed flounder', 'note': 'Consistently ranked among the best fine dining on the Gulf Coast.'},
        {'name': "The Ugly Grouper", 'type': 'Seafood bar', 'vibe': 'Casual, fun', 'must_try': 'Ugly Burger or Gulf fish sandwich', 'note': 'Beachside spot with great food, cold beer, and no pretension.'},
        {'name': "LuLu's Gulf Shores", 'type': 'Family waterfront', 'vibe': 'Festive, all-ages', 'must_try': 'Cheeseburger in Paradise or seafood platter', 'note': "Jimmy Buffett's sister's restaurant — lively, fun, and perfect for families."},
        {'name': "Zekes Landing", 'type': 'Marina grill', 'vibe': 'Local hangout', 'must_try': 'Grilled snapper or shrimp po-boy', 'note': 'Where local fishermen eat — fresh, honest, and affordable.'},
    ],
    'activities': [
        {'title': 'Dolphin Cruise', 'duration': '2 hrs', 'tip': 'Book morning departures (9–11 AM) for calmer water and higher sighting rates.', 'note': 'Cetacean Cruises and Lost Bay Dolphin Tours both depart near the Orange Beach Marina.'},
        {'title': 'Gulf State Park', 'duration': 'Half or full day', 'tip': 'Rent bikes at the park entrance — the 28-mile paved trail runs right to the beach.', 'note': 'Also has a nature center with live sea turtles, kayak rentals, and back-bay launches.'},
        {'title': 'The Wharf', 'duration': '2–4 hrs', 'tip': 'Visit evenings when the SkyWheel lights up and the amphitheater has live music.', 'note': '112-foot Ferris wheel, waterfront dining, shops, and a marina — walkable entertainment hub.'},
        {'title': 'Deep-Sea Fishing Charter', 'duration': '4–8 hrs', 'tip': 'Half-day charters are great for families; full-day for serious anglers targeting snapper and grouper.', 'note': 'Orange Beach Marina has dozens of licensed charter boats. Book 24–48 hours ahead.'},
        {'title': 'Kayak & Paddleboard the Back Bays', 'duration': '2–3 hrs', 'tip': 'Early morning is glassy-calm. Wolf Bay and Terry Cove are excellent for beginners.', 'note': 'Rentals available at Adventure Island and several waterfront shops.'},
        {'title': 'Snorkeling at Perdido Pass', 'duration': '2–3 hrs', 'tip': 'Take a boat tour out to nearshore reefs — visibility is best June through September.', 'note': 'Several local outfitters offer guided snorkel trips with gear included.'},
        {'title': 'Jet Ski & Pontoon Rentals', 'duration': 'Hourly', 'tip': 'Pontoon boats are perfect for a family sunset cruise on the Intracoastal Waterway.', 'note': 'Coastal Watersports and Liquid Life Watersports are close to Phoenix V.'},
        {'title': 'Flora-Bama Live Music', 'duration': 'Evening', 'tip': 'Arrive early for a waterfront table. The Mullet Toss every April is a bucket-list event.', 'note': 'A legendary roadhouse right on the Alabama-Florida state line. Multiple stages, cold beer, real characters.'},
        {'title': 'Sunset Sailboat Cruise', 'duration': '2 hrs', 'tip': 'Several operators depart from the Orange Beach Marina around 5–6 PM. Cash bar on board.', 'note': 'A Gulf Coast rite of passage. The light on the water at golden hour is genuinely special.'},
        {'title': 'Orange Beach Indian & Sea Museum', 'duration': '1–2 hrs', 'tip': 'Great rainy-day option and surprisingly fascinating for both kids and adults.', 'note': 'Covers local Native American history and the Gulf Coast fishing and maritime heritage.'},
    ],
    'highlights': [
        {'title': 'Check-in at 4 PM sharp', 'note': 'Plan your grocery run for right after check-in. Publix on Canal Road (~10 min drive) is the go-to. Walmart is nearby for bulk and supplies.'},
        {'title': 'Parking is $55 per vehicle', 'note': 'Phoenix V limits guests to 2 vehicles. The parking pass is managed through the HOA — details in your booking confirmation.'},
        {'title': 'Best sunrise spot', 'note': 'Your 14th-floor balcony faces the Gulf. Sunrises are spectacular — set an alarm once at least.'},
        {'title': 'Beach chair rentals', 'note': 'Chairs and umbrellas can be rented at the base of Phoenix V. Rates vary by season. First-come basis early in the day.'},
        {'title': 'Book tours 24–48 hours ahead', 'note': 'Dolphin cruises, fishing charters, and snorkel tours fill fast in summer. Walk-up availability is rare June–August.'},
        {'title': 'Gulf State Park trail', 'note': '28 miles of paved, flat trails — excellent for cycling with kids. Bike rentals available at the park. No car needed once you\'re on a bike.'},
        {'title': 'Flora-Bama is 10 minutes east', 'note': 'One of the most unique bars in America, sitting literally on the state line. Worth a visit any time of year for the vibe alone.'},
        {'title': 'No fishing license for shore/pier fishing', 'note': 'Alabama does not require a license for saltwater fishing from the shore, a pier, or a private vessel. Charter boats handle licensing for passengers.'},
        {'title': 'Grocery delivery available', 'note': 'Instacart and Shipt both deliver to Phoenix V. Pre-order groceries to arrive an hour after check-in so the fridge is stocked.'},
        {'title': 'Gulf Shores vs Orange Beach', 'note': 'Gulf Shores is 15 minutes west and has Waterville water park, more family attractions, and Gulf Place shopping. Orange Beach is quieter and more marina-focused.'},
    ]
}

_GUIDE_PROMPT = """You are a local expert for Orange Beach, Alabama and the Alabama Gulf Coast.

Today is {weekday}, {month_day}, {year} (season: {season}).

Generate a comprehensive daily local guide for guests at Coastal Haven — a Gulf-front condo at Phoenix V, 14th floor, Orange Beach, AL.

Use REAL Orange Beach and Gulf Shores venues only. Be specific, brief, and genuinely helpful. Content should feel appropriate for the current season.

Return ONLY valid JSON — no markdown, no extra text. The JSON must match this structure exactly:
{{
  "date_note": "Short phrase for current season vibe (e.g. 'Peak summer — book everything ahead')",
  "event": {{
    "title": "One seasonal event or local happening right now",
    "description": "2 sentences on what it is and why guests should go",
    "type": "festival|market|concert|sport|seasonal|weekly"
  }},
  "restaurants": [
    {{"name": "...", "type": "cuisine type", "vibe": "atmosphere in 3 words", "must_try": "specific dish", "note": "1 sentence"}}
  ],
  "activities": [
    {{"title": "...", "duration": "time estimate", "tip": "1 practical tip", "note": "1 sentence context"}}
  ],
  "highlights": [
    {{"title": "short title", "note": "1–2 sentences of actionable info"}}
  ]
}}

Rules:
- restaurants: exactly 10 items. Mix seafood, casual, upscale, family-friendly. Include GT's On The Bay, Luna's, Cobalt, Tacky Jack's, Fisher's, Doc's, LuLu's, The Ugly Grouper, Voyagers, and one seasonal pick.
- activities: exactly 10 items. Include dolphin cruises, Gulf State Park, The Wharf, fishing, watersports, Flora-Bama, and others relevant to {season}.
- highlights: exactly 10 items. Practical guest tips: parking, check-in, booking ahead, grocery, beach access, local knowledge."""

def _get_season(m: int) -> str:
    if m in (12, 1, 2): return 'winter'
    if m in (3, 4, 5):  return 'spring'
    if m in (6, 7, 8):  return 'summer (peak season)'
    return 'fall'

@app.get('/api/local-guide')
async def local_guide():
    today = _date.today()
    if _GUIDE_CACHE['date'] == today and _GUIDE_CACHE['data']:
        return _GUIDE_CACHE['data']

    if not settings.openai_api_key:
        return _GUIDE_FALLBACK

    try:
        from openai import AsyncOpenAI
        client = AsyncOpenAI(api_key=settings.openai_api_key)
        prompt = _GUIDE_PROMPT.format(
            weekday=today.strftime('%A'),
            month_day=f"{today.strftime('%B')} {today.day}",
            year=today.year,
            season=_get_season(today.month),
        )
        resp = await client.chat.completions.create(
            model='gpt-4o-mini',
            messages=[{'role': 'user', 'content': prompt}],
            max_tokens=2000,
            temperature=0.7,
            response_format={'type': 'json_object'},
        )
        data = _json.loads(resp.choices[0].message.content)
        _GUIDE_CACHE['date'] = today
        _GUIDE_CACHE['data'] = data
        return data
    except Exception:
        return _GUIDE_FALLBACK

# ────────────────────────────────────────────────────────────────────────

@app.post('/api/tts')
async def text_to_speech(payload:TTSIn):
    if not settings.openai_api_key:
        raise HTTPException(status_code=503,detail='TTS not configured')
    clean=payload.text[:600]
    try:
        from openai import AsyncOpenAI
        from fastapi.responses import Response as _Resp
        client=AsyncOpenAI(api_key=settings.openai_api_key)
        resp=await client.audio.speech.create(
            model='tts-1-hd',  # highest quality — noticeably more natural
            voice='nova',      # female, warm, conversational
            input=clean,
            speed=0.92,
        )
        return _Resp(content=resp.content,media_type='audio/mpeg')
    except Exception as e:
        raise HTTPException(status_code=500,detail='TTS failed')

@app.post('/api/chat/ai')
async def ai_chat(payload:AIChatIn):
    if not settings.openai_api_key:
        return {'reply':"Hi! I'm Cove, your concierge for Unit 1408 at Phoenix V. Our AI chat is finishing setup — use the contact form and we'll reply quickly!"}
    page_note=_PAGE_CONTEXTS.get(payload.page,'')
    system=_PROPERTY_CONTEXT+(('\n\nCurrent context:'+page_note) if page_note else '')
    try:
        from openai import AsyncOpenAI
        client=AsyncOpenAI(api_key=settings.openai_api_key)
        resp=await client.chat.completions.create(
            model='gpt-4o-mini',
            messages=[{'role':'system','content':system}]+payload.messages[-12:],
            max_tokens=350,temperature=0.7
        )
        return {'reply':resp.choices[0].message.content}
    except Exception as e:
        return {'reply':"Sorry, I'm having a wave of trouble right now. Please use the contact form and we'll reply shortly!"}

# ── PMS ─────────────────────────────────────────────────────────────────────
async def _pms_sync_loop():
    await asyncio.sleep(10)  # let DB settle on startup
    # First run: bulk-load existing reservations, no caretaker notifications
    try:
        db = next(get_db())
        try: await _do_pms_sync(db, notify=False)
        finally: db.close()
    except Exception as e: print(f'PMS startup sync error: {e}')
    while True:
        await asyncio.sleep(6 * 3600)  # every 6 hours
        try:
            db = next(get_db())
            try: await _do_pms_sync(db, notify=True)
            finally: db.close()
        except Exception as e: print(f'PMS auto-sync error: {e}')

def _consolidate_daily_blocks(events: list[dict]) -> list[dict]:
    """Merge consecutive 1-day blocks (common VRBO iCal format) into multi-night stays."""
    if not events: return events
    # Sort by checkin
    evs = sorted([e for e in events if e.get('checkin') and e.get('checkout')], key=lambda e: e['checkin'])
    merged: list[dict] = []
    for ev in evs:
        try:
            ci = date.fromisoformat(ev['checkin']); co = date.fromisoformat(ev['checkout'])
        except: merged.append(ev); continue
        if (co - ci).days != 1:  # not a daily block — keep as-is
            merged.append(ev); continue
        if merged:
            last = merged[-1]
            try: last_co = date.fromisoformat(last['checkout'])
            except: merged.append(ev); continue
            # If this block starts where the last ended, extend it
            if last_co == ci:
                last['checkout'] = ev['checkout']
                last['uid'] = last['uid']  # keep original uid of the merged block
                if not last.get('raw_description') and ev.get('raw_description'):
                    last['raw_description'] = ev['raw_description']
                continue
        merged.append(dict(ev))
    return merged

async def _do_pms_sync(db: Session, notify: bool = True) -> int:
    platforms = [
        ('airbnb', settings.airbnb_ical_url),
        ('vrbo',   settings.vrbo_ical_url),
        ('booking',settings.booking_ical_url),
    ]
    total_new = 0
    today = date.today()
    for platform, url in platforms:
        if not url: continue
        raw_events = await sync_platform_ical(platform, url)
        fetch_ok = raw_events is not None  # None => fetch failed; never reap on a failed fetch
        events = _consolidate_daily_blocks(raw_events or [])
        seen_uids: set[str] = set()  # scoped uids kept from this feed (for reaping)
        for ev in events:
            uid = ev.get('uid')
            if not uid: continue
            scoped = f'{platform}:{uid}'
            # Cancelled reservations: remove from DB so they don't block dates
            if ev.get('status') == 'CANCELLED':
                existing = db.query(IcalReservation).filter(IcalReservation.uid==scoped).first()
                if existing: db.delete(existing)
                continue
            ci, co = ev.get('checkin',''), ev.get('checkout','')
            if not ci or not co: continue
            try:
                if date.fromisoformat(co) < today: continue
            except: continue
            if _is_cross_calendar_block(platform, uid, ev.get('summary','')):
                # Delete any stale DB row for this cross-platform block
                stale = db.query(IcalReservation).filter(IcalReservation.uid==scoped).first()
                if stale: db.delete(stale)
                continue
            info = _extract_guest_info(ev.get('summary',''), ev.get('raw_description',''))
            name, phone, email = info['name'], info['phone'], info['email']
            existing = db.query(IcalReservation).filter(IcalReservation.uid==scoped).first()
            if existing:
                existing.checkin=ci; existing.checkout=co
                # Never overwrite non-empty guest contact data — iCal feeds are usually blank
                if name  and not existing.guest_name:  existing.guest_name  = name
                if phone and not existing.guest_phone: existing.guest_phone = phone
                if email and not existing.guest_email: existing.guest_email = email
                existing.summary=ev.get('summary',''); existing.raw_description=ev.get('raw_description','')
                existing.synced_at=datetime.utcnow()
            else:
                row = IcalReservation(uid=scoped,platform=platform,checkin=ci,checkout=co,
                    guest_name=name,guest_phone=phone,guest_email=email,
                    summary=ev.get('summary',''),raw_description=ev.get('raw_description',''),
                    email_sent=False)
                db.add(row)
                total_new+=1
            seen_uids.add(scoped)
        # Reap silently-cancelled reservations: future-dated rows for this platform
        # that vanished from the feed (OTAs like Airbnb drop the event instead of
        # sending STATUS:CANCELLED). Only when the fetch clearly succeeded AND the
        # feed had events — so an outage or 200 error page can't wipe the calendar.
        if fetch_ok and events:
            for row in db.query(IcalReservation).filter(
                    IcalReservation.platform==platform,
                    IcalReservation.checkout>=today.isoformat()).all():
                if row.uid not in seen_uids:
                    db.delete(row)
        db.commit()
        # Notify caretakers for any reservation not yet emailed. The startup bulk
        # load (notify=False) only seeds email_sent=True so we never blast the
        # backlog; a booking first ingested during a restart window therefore
        # still gets exactly one email on the next periodic sync.
        pending = db.query(IcalReservation).filter(
            IcalReservation.platform==platform,
            IcalReservation.email_sent==False,
            IcalReservation.checkout>=today.isoformat()).all()
        for row in pending:
            if notify:
                _notify_caretakers(db, {'platform':row.platform,'guest_name':row.guest_name,
                    'checkin':row.checkin,'checkout':row.checkout,'guests':None})
            row.email_sent = True
        db.commit()
    _dedup_ical_reservations(db)
    return total_new

def _dedup_ical_reservations(db: Session) -> None:
    """
    Remove cross-platform duplicates that slipped past the per-event filter.
    Rule: if the same (checkin, checkout) window appears on multiple platforms
    and one entry has no guest name (it's a block, not a real booking), delete it.
    Also purge any remaining rows whose summary matches a known block word.
    """
    today_s = date.today().isoformat()
    rows = db.query(IcalReservation).filter(IcalReservation.checkout >= today_s).all()

    # 1. Delete any remaining rows with block-only summaries (stale from before the filter was added)
    for r in rows:
        if (r.summary or '').lower().strip() in _BLOCK_SUMMARIES and not r.guest_name:
            db.delete(r)

    db.commit()

    # 2. Find exact (checkin, checkout) duplicates across platforms
    from collections import defaultdict
    rows = db.query(IcalReservation).filter(IcalReservation.checkout >= today_s).all()
    by_window: dict = defaultdict(list)
    for r in rows:
        by_window[(r.checkin, r.checkout)].append(r)

    for (_ci, _co), group in by_window.items():
        if len(group) <= 1:
            continue
        # Sort: entries with a guest name first (they're real bookings)
        group.sort(key=lambda r: (bool(r.guest_name), bool(r.guest_phone or r.guest_email)), reverse=True)
        # Delete every entry after the first that has no guest name
        for r in group[1:]:
            if not r.guest_name:
                db.delete(r)

    db.commit()

@app.post('/api/pms/sync')
async def pms_sync(_:None=Depends(require_admin),db:Session=Depends(get_db)):
    n=await _do_pms_sync(db)
    latest=db.query(IcalReservation).order_by(IcalReservation.synced_at.desc()).first()
    return {'ok':True,'new_reservations':n,'synced_at':latest.synced_at.isoformat() if latest else None}

@app.get('/api/pms/reservations')
def pms_reservations(_:None=Depends(require_admin),db:Session=Depends(get_db),all:bool=False):
    today_s=date.today().isoformat()
    ota_q=db.query(IcalReservation)
    direct_q=db.query(BookingRequest).filter(BookingRequest.status!='cancelled')
    if not all:
        ota_q=ota_q.filter(IcalReservation.checkout>=today_s)
        direct_q=direct_q.filter(BookingRequest.checkout>=today_s)
    ota=ota_q.order_by(IcalReservation.checkin).all()
    direct=direct_q.order_by(BookingRequest.checkin).all()
    latest=db.query(IcalReservation).order_by(IcalReservation.synced_at.desc()).first()
    base=settings.frontend_url.rstrip('/')
    return {
        'ota':[{'id':r.id,'uid':r.uid,'platform':r.platform,'checkin':r.checkin,'checkout':r.checkout,
                'guest_name':r.guest_name,'guest_phone':r.guest_phone,'guest_email':r.guest_email,
                'summary':r.summary,'raw_description':r.raw_description,
                'notes':r.notes,'is_new':r.is_new,'synced_at':r.synced_at.isoformat() if r.synced_at else None} for r in ota],
        'direct':[{'id':b.id,'checkin':b.checkin,'checkout':b.checkout,'guests':b.guests,'guest_name':b.guest_name,
                   'email':b.email,'phone':b.phone,'total':b.total,'status':b.status,'created_at':b.created_at.isoformat()} for b in direct],
        'last_synced':latest.synced_at.isoformat() if latest else None,
        'calendar_url':f'{base}/api/calendar.ics?token={settings.calendar_token}',
    }

@app.get('/api/admin/email-stats')
def admin_email_stats(_:None=Depends(require_admin),db:Session=Depends(get_db)):
    direct_sent   = db.query(BookingRequest).filter(BookingRequest.email_sent==True).count()
    direct_unsent = db.query(BookingRequest).filter(BookingRequest.email_sent==False, BookingRequest.email!='').count()
    ota_sent      = db.query(IcalReservation).filter(IcalReservation.email_sent==True).count()
    ota_pending   = db.query(IcalReservation).filter(IcalReservation.email_sent==False).count()
    return {
        'direct_confirmations_sent': direct_sent,
        'direct_unsent': direct_unsent,
        'ota_notifications_sent': ota_sent,
        'ota_pending': ota_pending,
        'total_sent': direct_sent + ota_sent,
    }

@app.get('/api/admin/guests')
def admin_guests(_:None=Depends(require_admin),db:Session=Depends(get_db)):
    """All guests from every source, newest first. Secured behind admin JWT."""
    ota=db.query(IcalReservation).order_by(IcalReservation.checkin.desc()).all()
    direct=db.query(BookingRequest).order_by(BookingRequest.checkin.desc()).all()
    guests=[]
    for r in ota:
        guests.append({
            'source':r.platform,'checkin':r.checkin,'checkout':r.checkout,
            'name':r.guest_name,'phone':r.guest_phone,'email':r.guest_email,
            'notes':r.notes,'synced_at':r.synced_at.isoformat() if r.synced_at else None,
        })
    for b in direct:
        guests.append({
            'source':'direct','checkin':b.checkin,'checkout':b.checkout,
            'name':b.guest_name,'phone':b.phone,'email':b.email,
            'guests':b.guests,'total':b.total,'status':b.status,
            'created_at':b.created_at.isoformat(),
        })
    guests.sort(key=lambda g: g['checkin'], reverse=True)
    return guests

class _NotesIn(BaseModel): notes:str

@app.put('/api/pms/reservations/{res_id}/notes')
def pms_notes(res_id:int,payload:_NotesIn,_:None=Depends(require_admin),db:Session=Depends(get_db)):
    r=db.get(IcalReservation,res_id)
    if not r: raise HTTPException(404,'Not found')
    r.notes=payload.notes; db.commit()
    return {'ok':True}

class _DatesIn(BaseModel): checkin:str; checkout:str

@app.patch('/api/pms/reservations/{res_id}/dates')
def pms_move_dates(res_id:int,payload:_DatesIn,_:None=Depends(require_admin),db:Session=Depends(get_db)):
    r=db.get(IcalReservation,res_id)
    if not r: raise HTTPException(404,'Not found')
    r.checkin=payload.checkin; r.checkout=payload.checkout; db.commit()
    return {'ok':True}

@app.patch('/api/admin/bookings/{booking_id}/dates')
def booking_move_dates(booking_id:int,payload:_DatesIn,_:None=Depends(require_admin),db:Session=Depends(get_db)):
    b=db.get(BookingRequest,booking_id)
    if not b: raise HTTPException(404,'Booking not found')
    b.checkin=payload.checkin; b.checkout=payload.checkout; db.commit()
    return {'ok':True}

class _BookingGuestIn(BaseModel):
    guest_name:str=''; email:str=''; phone:str=''; address:str=''; guests:int=0; total:float=0

@app.patch('/api/admin/bookings/{booking_id}/guest')
def update_booking_guest(booking_id:int,payload:_BookingGuestIn,_:None=Depends(require_admin),db:Session=Depends(get_db)):
    b=db.get(BookingRequest,booking_id)
    if not b: raise HTTPException(404,'Booking not found')
    if payload.guest_name: b.guest_name=payload.guest_name
    if payload.email: b.email=payload.email
    if payload.phone: b.phone=payload.phone
    if payload.address: b.address=payload.address
    if payload.guests: b.guests=payload.guests
    if payload.total: b.total=payload.total
    db.commit()
    return {'ok':True}

class _GuestInfoIn(BaseModel):
    guest_name:str=''; guest_phone:str=''; guest_email:str=''; platform:str=''

@app.patch('/api/admin/ical/{res_id}/guest')
def update_ical_guest(res_id:int,payload:_GuestInfoIn,_:None=Depends(require_admin),db:Session=Depends(get_db)):
    r=db.get(IcalReservation,res_id)
    if not r: raise HTTPException(404,'Reservation not found')
    r.guest_name=payload.guest_name; r.guest_phone=payload.guest_phone; r.guest_email=payload.guest_email
    if payload.platform: r.platform=payload.platform
    db.commit()
    return {'ok':True}

@app.post('/api/admin/bookings/{booking_id}/send-confirmation')
def admin_send_confirmation(booking_id:int,_:None=Depends(require_admin),db:Session=Depends(get_db)):
    b=db.get(BookingRequest,booking_id)
    if not b: raise HTTPException(404,'Booking not found')
    if not b.email: raise HTTPException(400,'No guest email on this booking')
    data={'id':b.id,'checkin':b.checkin,'checkout':b.checkout,'guests':b.guests,'guest_name':b.guest_name,'email':b.email,'phone':b.phone,'address':b.address,'total':b.total}
    sent=send_booking_confirmation(data)
    if sent: b.email_sent=True; db.commit()
    return {'ok':sent}

@app.post('/api/admin/fetch-emails')
async def admin_fetch_emails(_:None=Depends(require_admin),db:Session=Depends(get_db)):
    n = await asyncio.to_thread(_apply_email_guest_info, db)
    return {'updated': n}

@app.get('/api/admin/debug-emails')
async def admin_debug_emails(_:None=Depends(require_admin)):
    """Return raw parsed email data without saving — for diagnosing IMAP issues."""
    items = await asyncio.to_thread(fetch_ota_guest_info, True)
    return {'count': len(items), 'items': items[:20]}

@app.get('/api/admin/export-email-guests')
async def export_email_guests(_:None=Depends(require_admin)):
    """Return all guest records extracted from booking emails as JSON."""
    from email_reader import fetch_all_guest_records
    items = await asyncio.to_thread(fetch_all_guest_records)
    return items

# ── Data import (screenshot / CSV / XLSX / raw text) ─────────────────────────
_IMPORT_PROMPT = (
    'Extract ALL booking and payout records from the data below. '
    'Return ONLY a JSON array (one object per booking/reservation), even if there is just one. '
    'Each object: {"platform":"airbnb|vrbo|booking.com|direct","guest_name":"string or null",'
    '"checkin":"YYYY-MM-DD or null","checkout":"YYYY-MM-DD or null",'
    '"payout_amount":number or null,"confirmation_code":"string or null"}. '
    'Return [] if nothing found. No explanation, just the JSON array.'
)

def _openai_client():
    from openai import OpenAI
    return OpenAI(api_key=settings.openai_api_key)

def _call_claude_text(text_content: str, extra_prompt: str = '') -> list[dict]:
    import json as _json
    prompt = _IMPORT_PROMPT + extra_prompt + '\n\n' + text_content[:12000]
    resp = _openai_client().chat.completions.create(
        model='gpt-4o-mini', max_tokens=2048,
        messages=[{'role':'user','content': prompt}],
    )
    raw = (resp.choices[0].message.content or '').strip()
    raw = re.sub(r'^```[a-z]*\n?', '', raw, flags=re.I)
    raw = re.sub(r'\n?```$', '', raw, flags=re.I)
    result = _json.loads(raw)
    return result if isinstance(result, list) else [result]

def _call_claude_vision(data: bytes, mime: str, extra_prompt: str = '') -> list[dict]:
    import base64, json as _json
    b64 = base64.standard_b64encode(data).decode()
    resp = _openai_client().chat.completions.create(
        model='gpt-4o-mini', max_tokens=2048,
        messages=[{'role':'user','content':[
            {'type':'image_url','image_url':{'url':f'data:{mime};base64,{b64}'}},
            {'type':'text','text': _IMPORT_PROMPT + extra_prompt},
        ]}],
    )
    raw = (resp.choices[0].message.content or '').strip()
    raw = re.sub(r'^```[a-z]*\n?', '', raw, flags=re.I)
    raw = re.sub(r'\n?```$', '', raw, flags=re.I)
    result = _json.loads(raw)
    return result if isinstance(result, list) else [result]

def _xlsx_to_text(data: bytes) -> str:
    import io
    from openpyxl import load_workbook
    wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    lines = []
    for ws in wb.worksheets:
        for row in ws.iter_rows(values_only=True):
            line = '\t'.join('' if v is None else str(v) for v in row)
            if line.strip():
                lines.append(line)
    return '\n'.join(lines)

def _save_extracted_records(records: list[dict], db: Session, source_label: str) -> list[dict]:
    all_rows = db.query(IcalReservation).all()
    by_date = {(r.platform, r.checkin): r for r in all_rows}
    results = []
    committed = False
    for rec in records:
        platform = (rec.get('platform') or '').strip().lower()
        checkin  = (rec.get('checkin')  or '').strip()
        checkout = (rec.get('checkout') or '').strip()
        name     = (rec.get('guest_name') or '').strip()
        payout   = float(rec.get('payout_amount') or 0)
        code     = (rec.get('confirmation_code') or '').strip()
        if not platform or not checkin:
            results.append({**rec, 'status':'skipped','reservation_id':None})
            continue
        row = by_date.get((platform, checkin))
        if not row:
            try:
                ci_d = date.fromisoformat(checkin)
                for delta in (1, 2):
                    alt = ci_d.replace(year=ci_d.year+delta).isoformat()
                    row = by_date.get((platform, alt))
                    if row: break
            except Exception: pass
        if row:
            changed = False
            if name    and not row.guest_name:    row.guest_name    = name;    changed = True
            if checkout and not row.checkout:     row.checkout      = checkout; changed = True
            if payout  and not row.payout_amount: row.payout_amount = payout;  changed = True
            if changed: committed = True
            results.append({**rec,'status':'updated','reservation_id':row.id})
        else:
            uid = code or f'{source_label.upper()}-{platform}-{checkin}'
            existing = db.query(IcalReservation).filter(IcalReservation.uid==uid).first()
            if existing:
                results.append({**rec,'status':'duplicate','reservation_id':existing.id})
            else:
                new_res = IcalReservation(uid=uid,platform=platform,checkin=checkin,
                    checkout=checkout,guest_name=name,payout_amount=payout,summary=f'{source_label} import')
                db.add(new_res); db.flush()
                by_date[(platform, checkin)] = new_res
                results.append({**rec,'status':'created','reservation_id':new_res.id})
                committed = True
    if committed: db.commit()
    return results

@app.post('/api/admin/import-data')
async def admin_import_data(
    file: UploadFile | None = FastAPIFile(default=None),
    raw_text: str = Form(default=''),
    platform_hint: str = Form(default=''),
    _: None = Depends(require_admin),
    db: Session = Depends(get_db)
):
    if not settings.openai_api_key:
        raise HTTPException(400, 'OPENAI_API_KEY not configured on Render')
    if not file and not raw_text.strip():
        raise HTTPException(400, 'Provide a file or paste text')
    hint = platform_hint.strip().lower() or ''
    # Build a prompt that includes the platform hint so Claude doesn't guess wrong
    prompt_extra = f' The data is from {hint}. Use "{hint}" as the platform for all records unless another platform is explicitly stated.' if hint else ''
    def _prompt(): return _IMPORT_PROMPT.replace('Return [] if nothing found.', prompt_extra + ' Return [] if nothing found.')
    try:
        if file:
            data = await file.read()
            fname = (file.filename or '').lower()
            mime  = file.content_type or ''
            if mime.startswith('image/') or fname.endswith(('.png','.jpg','.jpeg','.webp','.gif')):
                records = _call_claude_vision(data, mime or 'image/png', extra_prompt=prompt_extra)
                source = 'screenshot'
            elif fname.endswith('.xlsx') or 'spreadsheet' in mime:
                text_content = _xlsx_to_text(data)
                records = _call_claude_text(text_content, extra_prompt=prompt_extra)
                source = 'xlsx'
            else:
                text_content = data.decode('utf-8', errors='replace')
                records = _call_claude_text(text_content, extra_prompt=prompt_extra)
                source = 'csv' if fname.endswith('.csv') else 'text'
        else:
            records = _call_claude_text(raw_text, extra_prompt=prompt_extra)
            source = 'text'
        # Apply platform_hint as fallback for any record where Claude left platform blank/wrong
        if hint:
            for rec in records:
                if not rec.get('platform') or rec.get('platform') == 'direct':
                    rec['platform'] = hint
    except Exception as e:
        raise HTTPException(500, f'Extraction failed: {e}')

    results = await asyncio.to_thread(_save_extracted_records, records, db, source)
    saved   = sum(1 for r in results if r['status'] in ('created','updated'))
    return {'records': results, 'total': len(results), 'saved': saved}

# keep old path as alias so any cached frontend call still works
@app.post('/api/admin/screenshot-upload')
async def admin_screenshot_upload_alias(file:UploadFile=FastAPIFile(...),_:None=Depends(require_admin),db:Session=Depends(get_db)):
    return await admin_import_data(file=file, raw_text='', _=_, db=db)

def _notify_caretakers(db: Session, res_data: dict):
    """Send reservation notification to all registered caretakers + config email."""
    emails = [a.email for a in db.query(CaretakerAccount).all() if a.email]
    if settings.caretaker_email and settings.caretaker_email not in emails:
        emails.append(settings.caretaker_email)
    for email in emails:
        try:
            send_caretaker_notification(res_data, email)
        except Exception as e:
            print(f'Caretaker notification error to {email}: {e}')

# ── Caretaker auth ───────────────────────────────────────────────────────────
class _CaretakerLogin(BaseModel): username:str; password:str

def _make_caretaker_token():
    return jwt.encode({'sub':'caretaker','exp':datetime.now(timezone.utc)+timedelta(days=7)},settings.jwt_secret,algorithm='HS256')

def _require_caretaker(authorization:str|None=Header(default=None)):
    if not authorization or not authorization.startswith('Bearer '): raise HTTPException(401,'Caretaker login required')
    try:
        p=jwt.decode(authorization.split(' ',1)[1],settings.jwt_secret,algorithms=['HS256'])
        if p.get('sub')!='caretaker': raise HTTPException(401,'Not a caretaker token')
    except JWTError: raise HTTPException(401,'Invalid or expired token')

class _CaretakerRegister(BaseModel): username:str; password:str; email:str; name:str=''; pin:str

@app.post('/api/caretaker/register')
def caretaker_register(payload:_CaretakerRegister,db:Session=Depends(get_db)):
    if payload.pin!='1984': raise HTTPException(403,'Invalid registration PIN')
    if db.query(CaretakerAccount).filter(CaretakerAccount.username==payload.username).first():
        raise HTTPException(409,'Username already taken')
    db.add(CaretakerAccount(username=payload.username,password_hash=_pwd.hash(payload.password),email=payload.email,name=payload.name))
    db.commit()
    return {'ok':True}

@app.post('/api/caretaker/login')
def caretaker_login(payload:_CaretakerLogin,db:Session=Depends(get_db)):
    ident=(payload.username or '').strip()
    account=db.query(CaretakerAccount).filter(
        (CaretakerAccount.username==ident)|(CaretakerAccount.email.ilike(ident))
    ).first()
    if account and _pwd.verify(payload.password,account.password_hash):
        return {'token':_make_caretaker_token()}
    if ident==settings.caretaker_username and payload.password==settings.caretaker_password:
        return {'token':_make_caretaker_token()}
    raise HTTPException(401,'Invalid credentials')

# ── Password reset (caretaker + customer) ────────────────────────────────────
_RESET_TTL_MINUTES = 60

class _ForgotPassword(BaseModel): email:str
class _ResetPassword(BaseModel): token:str; password:str

def _create_reset_token(db:Session, account_type:str, account_id:int) -> str:
    tok = secrets.token_urlsafe(32)
    db.add(PasswordResetToken(token=tok, account_type=account_type, account_id=account_id,
        expires_at=datetime.utcnow()+timedelta(minutes=_RESET_TTL_MINUTES)))
    db.commit()
    return tok

def _reset_link(token:str) -> str:
    return f"{settings.frontend_url.rstrip('/')}/reset-password?token={token}"

_GENERIC_FORGOT_MSG = {'ok':True,'message':'If an account exists for that email, a password reset link is on its way.'}

@app.post('/api/caretaker/forgot-username')
def caretaker_forgot_username(payload:_ForgotPassword,db:Session=Depends(get_db)):
    email=payload.email.strip().lower()
    acct=db.query(CaretakerAccount).filter(CaretakerAccount.email.ilike(email)).first()
    if acct and acct.email:
        try: send_username_reminder(acct.email, acct.username, name=acct.name or acct.username, account_label='Caretaker Portal', signin_path='/caretaker')
        except Exception as e: print(f'Caretaker username reminder error to {acct.email}: {e}')
    return {'ok':True,'message':'If an account exists for that email, your login ID is on its way.'}

@app.post('/api/caretaker/forgot-password')
def caretaker_forgot_password(payload:_ForgotPassword, db:Session=Depends(get_db)):
    email = payload.email.strip().lower()
    acct = db.query(CaretakerAccount).filter(CaretakerAccount.email.ilike(email)).first()
    if acct and acct.email:
        tok = _create_reset_token(db,'caretaker',acct.id)
        try: send_password_reset(acct.email, _reset_link(tok), name=acct.name or acct.username, account_label='Caretaker Portal', expires_minutes=_RESET_TTL_MINUTES)
        except Exception as e: print(f'Caretaker reset email error to {acct.email}: {e}')
    return _GENERIC_FORGOT_MSG

@app.post('/api/customer/forgot-password')
def customer_forgot_password(payload:_ForgotPassword, db:Session=Depends(get_db)):
    email = payload.email.strip().lower()
    acct = db.query(Customer).filter(Customer.email.ilike(email)).first()
    if acct and acct.email:
        tok = _create_reset_token(db,'customer',acct.id)
        try: send_password_reset(acct.email, _reset_link(tok), name=acct.name, account_label='Guest Account', expires_minutes=_RESET_TTL_MINUTES)
        except Exception as e: print(f'Customer reset email error to {acct.email}: {e}')
    return _GENERIC_FORGOT_MSG

@app.post('/api/admin/forgot-password')
def admin_forgot_password(db:Session=Depends(get_db)):
    dest = settings.admin_email or settings.from_email or settings.smtp_user
    if dest:
        tok = _create_reset_token(db,'admin',1)
        try: send_password_reset(dest, _reset_link(tok), name='Admin', account_label='Admin Dashboard', expires_minutes=_RESET_TTL_MINUTES)
        except Exception as e: print(f'Admin reset email error to {dest}: {e}')
    return {'ok':True,'message':'If an admin email is configured, a password reset link has been sent to the site owner.'}

@app.post('/api/reset-password')
def reset_password(payload:_ResetPassword, db:Session=Depends(get_db)):
    if len(payload.password) < 8:
        raise HTTPException(400,'Password must be at least 8 characters.')
    rt = db.query(PasswordResetToken).filter(PasswordResetToken.token==payload.token).first()
    if not rt or rt.used or rt.expires_at < datetime.utcnow():
        raise HTTPException(400,'This reset link is invalid or has expired. Please request a new one.')
    if rt.account_type=='admin':
        cred = db.query(AdminCredential).filter(AdminCredential.id==1).first()
        if not cred:
            cred = AdminCredential(id=1); db.add(cred)
        cred.password_hash = _pwd.hash(payload.password)
        cred.updated_at = datetime.utcnow()
        rt.used = True
        db.commit()
        return {'ok':True,'account_type':'admin','message':'Your admin password has been reset. You can now sign in.'}
    if rt.account_type=='caretaker':
        acct = db.query(CaretakerAccount).filter(CaretakerAccount.id==rt.account_id).first()
    elif rt.account_type=='customer':
        acct = db.query(Customer).filter(Customer.id==rt.account_id).first()
    else:
        acct = None
    if not acct:
        raise HTTPException(400,'The account for this link no longer exists.')
    acct.password_hash = _pwd.hash(payload.password)
    rt.used = True
    db.commit()
    return {'ok':True,'account_type':rt.account_type,'message':'Your password has been reset. You can now sign in.'}

@app.get('/api/caretaker/reservations')
def caretaker_reservations(_:None=Depends(_require_caretaker),db:Session=Depends(get_db)):
    today_s=date.today().isoformat()
    cutoff=(datetime.utcnow()-timedelta(hours=48))
    ota=db.query(IcalReservation).filter(IcalReservation.checkout>=today_s).order_by(IcalReservation.checkin).all()
    direct=db.query(BookingRequest).filter(BookingRequest.checkout>=today_s,BookingRequest.status!='cancelled').order_by(BookingRequest.checkin).all()
    result=[]
    for r in ota:
        try: n=(date.fromisoformat(r.checkout)-date.fromisoformat(r.checkin)).days
        except: n=0
        result.append({'key':f'ota-{r.id}','platform':r.platform,'checkin':r.checkin,'checkout':r.checkout,
                       'guest_name':r.guest_name or 'Guest','nights':n,'is_new':r.is_new,'guests':None})
    for b in direct:
        try: n=(date.fromisoformat(b.checkout)-date.fromisoformat(b.checkin)).days
        except: n=0
        is_new=(b.created_at>cutoff)
        result.append({'key':f'direct-{b.id}','platform':'direct','checkin':b.checkin,'checkout':b.checkout,
                       'guest_name':b.guest_name or 'Guest','nights':n,'is_new':is_new,'guests':b.guests})
    result.sort(key=lambda x:x['checkin'])
    return result

@app.post('/api/caretaker/seen')
def caretaker_seen(_:None=Depends(_require_caretaker),db:Session=Depends(get_db)):
    db.query(IcalReservation).filter(IcalReservation.is_new==True).update({'is_new':False})
    db.commit(); return {'ok':True}

# ── Caretaker Google Calendar feed ───────────────────────────────────────────
def _caretaker_cal_token() -> str:
    """Stable per-deployment secret derived from jwt_secret — no extra env var."""
    return hashlib.sha256(f'caretaker-cal:{settings.jwt_secret}'.encode()).hexdigest()[:32]

def _build_caretaker_ics(db: Session) -> str:
    """iCal feed of all upcoming reservations (OTA + direct, excluding cancelled)."""
    today_s = date.today().isoformat()
    events = []  # (uid, platform label, checkin, checkout, guest)
    for r in db.query(IcalReservation).filter(IcalReservation.checkout>=today_s).order_by(IcalReservation.checkin).all():
        events.append((f'care-ota-{r.id}@coastalhaven', (r.platform or 'OTA').title(), r.checkin, r.checkout, r.guest_name or 'Guest'))
    for b in db.query(BookingRequest).filter(BookingRequest.checkout>=today_s, BookingRequest.status!='cancelled').order_by(BookingRequest.checkin).all():
        events.append((f'care-direct-{b.id}@coastalhaven', 'Direct', b.checkin, b.checkout, b.guest_name or 'Guest'))
    lines = ['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//Coastal Haven//Caretaker//EN',
             'CALSCALE:GREGORIAN','METHOD:PUBLISH','X-WR-CALNAME:Coastal Haven Cleaning Schedule',
             'X-WR-TIMEZONE:America/Chicago']
    for uid, plabel, ci, co, guest in events:
        try:
            ci_d = date.fromisoformat(ci); co_d = date.fromisoformat(co)
            nights = (co_d - ci_d).days
        except Exception:
            continue
        # All-day event with an exclusive checkout date (standard iCal convention):
        # the departing stay does NOT cover its checkout day, so back-to-back stays
        # never overlap on the shared turnover day. Times live in the title/notes.
        co_label = f'{co_d.strftime("%a")} {co_d.month}/{co_d.day}'
        lines += ['BEGIN:VEVENT', f'UID:{uid}',
                  f'DTSTART;VALUE=DATE:{ci_d.strftime("%Y%m%d")}',
                  f'DTEND;VALUE=DATE:{co_d.strftime("%Y%m%d")}',
                  f'SUMMARY:{plabel}: {guest} (out {co_label})',
                  f'DESCRIPTION:{nights} night{"s" if nights!=1 else ""}. Check-in 4 PM\\, check-out 10 AM. Clean & prep unit by 3 PM on {co_label}.',
                  'STATUS:CONFIRMED', 'END:VEVENT']
    lines.append('END:VCALENDAR')
    return '\r\n'.join(lines)

@app.get('/api/caretaker/calendar/{token}.ics', response_class=PlainTextResponse)
def caretaker_calendar_feed(token:str, db:Session=Depends(get_db)):
    if token != _caretaker_cal_token():
        raise HTTPException(403, 'Invalid calendar token')
    return PlainTextResponse(_build_caretaker_ics(db), media_type='text/calendar; charset=utf-8')

@app.get('/api/caretaker/calendar-url')
def caretaker_calendar_url(request:Request, _:None=Depends(_require_caretaker)):
    base = str(request.base_url).rstrip('/')
    if not (base.startswith('http://localhost') or base.startswith('http://127.')):
        base = base.replace('http://', 'https://', 1)  # Render terminates TLS at the proxy
    return {'url': f'{base}/api/caretaker/calendar/{_caretaker_cal_token()}.ics'}

# Serve React SPA in production
from pathlib import Path as _Path
# ── Tasks ──────────────────────────────────────────────────────────────────
class _TaskIn(BaseModel):
    title:str; category:str='cleaning'; priority:str='normal'; assigned_to:str=''; notes:str=''; due_date:str=''; status:str='pending'

@app.get('/api/admin/tasks')
def get_tasks(_:None=Depends(require_admin),db:Session=Depends(get_db)):
    rows=db.query(Task).order_by(Task.created_at.desc()).all()
    return [{'id':t.id,'title':t.title,'category':t.category,'status':t.status,'priority':t.priority,'assigned_to':t.assigned_to,'notes':t.notes,'due_date':t.due_date,'created_at':t.created_at.isoformat(),'completed_at':t.completed_at.isoformat() if t.completed_at else None} for t in rows]

@app.post('/api/admin/tasks')
def create_task(p:_TaskIn,_:None=Depends(require_admin),db:Session=Depends(get_db)):
    t=Task(title=p.title,category=p.category,priority=p.priority,assigned_to=p.assigned_to,notes=p.notes,due_date=p.due_date,status=p.status)
    db.add(t);db.commit();db.refresh(t)
    return {'id':t.id,'title':t.title,'category':t.category,'status':t.status,'priority':t.priority,'assigned_to':t.assigned_to,'notes':t.notes,'due_date':t.due_date,'created_at':t.created_at.isoformat(),'completed_at':None}

@app.put('/api/admin/tasks/{tid}')
def update_task(tid:int,p:_TaskIn,_:None=Depends(require_admin),db:Session=Depends(get_db)):
    t=db.get(Task,tid)
    if not t: raise HTTPException(404)
    for k,v in p.model_dump().items(): setattr(t,k,v)
    if p.status=='done' and not t.completed_at: t.completed_at=datetime.utcnow()
    elif p.status!='done': t.completed_at=None
    db.commit()
    return {'ok':True}

@app.delete('/api/admin/tasks/{tid}')
def delete_task(tid:int,_:None=Depends(require_admin),db:Session=Depends(get_db)):
    t=db.get(Task,tid);db.delete(t);db.commit();return {'ok':True}

# ── Expenses ────────────────────────────────────────────────────────────────
class _ExpenseIn(BaseModel):
    date:str; category:str; description:str; amount:float

@app.get('/api/admin/expenses')
def get_expenses(_:None=Depends(require_admin),db:Session=Depends(get_db)):
    rows=db.query(Expense).order_by(Expense.date.desc()).all()
    return [{'id':e.id,'date':e.date,'category':e.category,'description':e.description,'amount':e.amount,'created_at':e.created_at.isoformat()} for e in rows]

@app.post('/api/admin/expenses')
def create_expense(p:_ExpenseIn,_:None=Depends(require_admin),db:Session=Depends(get_db)):
    e=Expense(date=p.date,category=p.category,description=p.description,amount=p.amount)
    db.add(e);db.commit();db.refresh(e)
    return {'id':e.id,'date':e.date,'category':e.category,'description':e.description,'amount':e.amount,'created_at':e.created_at.isoformat()}

@app.delete('/api/admin/expenses/{eid}')
def delete_expense(eid:int,_:None=Depends(require_admin),db:Session=Depends(get_db)):
    e=db.get(Expense,eid);db.delete(e);db.commit();return {'ok':True}

# ── Reviews ────────────────────────────────────────────────────────────────
class _ReviewIn(BaseModel):
    platform:str; guest_name:str=''; rating:float; review_text:str=''; review_date:str; response:str=''

@app.get('/api/admin/reviews')
def get_reviews(_:None=Depends(require_admin),db:Session=Depends(get_db)):
    rows=db.query(GuestReview).order_by(GuestReview.review_date.desc()).all()
    return [{'id':r.id,'platform':r.platform,'guest_name':r.guest_name,'rating':r.rating,'review_text':r.review_text,'response':r.response,'review_date':r.review_date,'created_at':r.created_at.isoformat()} for r in rows]

@app.post('/api/admin/reviews')
def create_review(p:_ReviewIn,_:None=Depends(require_admin),db:Session=Depends(get_db)):
    r=GuestReview(platform=p.platform,guest_name=p.guest_name,rating=p.rating,review_text=p.review_text,review_date=p.review_date,response=p.response)
    db.add(r);db.commit();db.refresh(r)
    return {'id':r.id,'platform':r.platform,'guest_name':r.guest_name,'rating':r.rating,'review_text':r.review_text,'response':r.response,'review_date':r.review_date,'created_at':r.created_at.isoformat()}

@app.put('/api/admin/reviews/{rid}')
def update_review(rid:int,p:_ReviewIn,_:None=Depends(require_admin),db:Session=Depends(get_db)):
    r=db.get(GuestReview,rid)
    if not r: raise HTTPException(404)
    for k,v in p.model_dump().items(): setattr(r,k,v)
    db.commit();return {'ok':True}

@app.delete('/api/admin/reviews/{rid}')
def delete_review(rid:int,_:None=Depends(require_admin),db:Session=Depends(get_db)):
    r=db.get(GuestReview,rid);db.delete(r);db.commit();return {'ok':True}

# ── Auto-messages ───────────────────────────────────────────────────────────
class _AMsgIn(BaseModel):
    name:str; trigger:str; send_hours:int=0; subject:str=''; body:str; enabled:bool=True

@app.get('/api/admin/automessages')
def get_automessages(_:None=Depends(require_admin),db:Session=Depends(get_db)):
    rows=db.query(AutoMessage).order_by(AutoMessage.created_at).all()
    return [{'id':m.id,'name':m.name,'trigger':m.trigger,'send_hours':m.send_hours,'subject':m.subject,'body':m.body,'enabled':m.enabled,'created_at':m.created_at.isoformat()} for m in rows]

@app.post('/api/admin/automessages')
def create_automessage(p:_AMsgIn,_:None=Depends(require_admin),db:Session=Depends(get_db)):
    m=AutoMessage(name=p.name,trigger=p.trigger,send_hours=p.send_hours,subject=p.subject,body=p.body,enabled=p.enabled)
    db.add(m);db.commit();db.refresh(m)
    return {'id':m.id,'name':m.name,'trigger':m.trigger,'send_hours':m.send_hours,'subject':m.subject,'body':m.body,'enabled':m.enabled,'created_at':m.created_at.isoformat()}

@app.put('/api/admin/automessages/{mid}')
def update_automessage(mid:int,p:_AMsgIn,_:None=Depends(require_admin),db:Session=Depends(get_db)):
    m=db.get(AutoMessage,mid)
    if not m: raise HTTPException(404)
    for k,v in p.model_dump().items(): setattr(m,k,v)
    db.commit();return {'ok':True}

@app.delete('/api/admin/automessages/{mid}')
def delete_automessage(mid:int,_:None=Depends(require_admin),db:Session=Depends(get_db)):
    m=db.get(AutoMessage,mid);db.delete(m);db.commit();return {'ok':True}

# ── Property Info ───────────────────────────────────────────────────────────
class _PropIn(BaseModel):
    wifi_name:str=''; wifi_password:str=''; door_code:str=''; parking_info:str=''; checkin_instructions:str=''; checkout_instructions:str=''; house_rules:str=''; emergency_contacts:str=''; trash_info:str=''; pool_info:str=''; thermostat_info:str=''; extra_notes:str=''

def _get_prop(db:Session)->PropertyInfo:
    p=db.get(PropertyInfo,1)
    if not p: p=PropertyInfo(id=1);db.add(p);db.commit();db.refresh(p)
    return p

@app.get('/api/admin/property')
def get_property(_:None=Depends(require_admin),db:Session=Depends(get_db)):
    p=_get_prop(db)
    return {k:getattr(p,k) for k in ['wifi_name','wifi_password','door_code','parking_info','checkin_instructions','checkout_instructions','house_rules','emergency_contacts','trash_info','pool_info','thermostat_info','extra_notes']}

@app.put('/api/admin/property')
def update_property(payload:_PropIn,_:None=Depends(require_admin),db:Session=Depends(get_db)):
    p=_get_prop(db)
    for k,v in payload.model_dump().items(): setattr(p,k,v)
    db.commit();return {'ok':True}

# ── Financials ──────────────────────────────────────────────────────────────
@app.get('/api/admin/financials')
def admin_financials(_:None=Depends(require_admin),year:int=0,db:Session=Depends(get_db)):
    import calendar as _cal
    if not year: year=date.today().year
    ys=str(year)
    bookings=[b for b in db.query(BookingRequest).all() if b.checkin.startswith(ys) and b.status in ('confirmed','payment_pending')]
    ota_res=[r for r in db.query(IcalReservation).all() if r.checkin.startswith(ys)]
    expenses=db.query(Expense).filter(Expense.date.startswith(ys)).all()
    monthly=[{'month':m,'month_name':_cal.month_abbr[m],'revenue':0.0,'bookings':0,'direct_nights':0,'ota_nights':0,'expenses':0.0} for m in range(1,13)]
    def nights(ci,co):
        try: return max(0,(date.fromisoformat(co)-date.fromisoformat(ci)).days)
        except: return 0
    for b in bookings:
        m=int(b.checkin[5:7])-1; n=nights(b.checkin,b.checkout)
        monthly[m]['revenue']+=b.total; monthly[m]['bookings']+=1; monthly[m]['direct_nights']+=n
    for r in ota_res:
        m=int(r.checkin[5:7])-1; monthly[m]['ota_nights']+=nights(r.checkin,r.checkout); monthly[m]['revenue']+=r.payout_amount or 0
    for e in expenses:
        m=int(e.date[5:7])-1; monthly[m]['expenses']+=e.amount
    direct_rev=sum(b.total for b in bookings)
    ota_rev=sum(r.payout_amount or 0 for r in ota_res)
    total_rev=direct_rev+ota_rev
    direct_nights=sum(nights(b.checkin,b.checkout) for b in bookings)
    ota_nights=sum(nights(r.checkin,r.checkout) for r in ota_res)
    total_nights=direct_nights+ota_nights
    total_exp=sum(e.amount for e in expenses)
    avail=366 if _cal.isleap(year) else 365
    exp_by_cat:dict={}
    for e in expenses: exp_by_cat[e.category]=exp_by_cat.get(e.category,0)+e.amount
    return {'year':year,'revenue':total_rev,'direct_rev':direct_rev,'ota_rev':ota_rev,'expenses':total_exp,'net':total_rev-total_exp,'bookings':len(bookings),'direct_nights':direct_nights,'ota_nights':ota_nights,'total_nights':total_nights,'occupancy':round(total_nights/avail*100,1),'adr':round(total_rev/total_nights,2) if total_nights else 0,'revpan':round(total_rev/avail,2),'monthly':monthly,'expenses_by_cat':exp_by_cat}

# ── Pricing (PriceLabs) ─────────────────────────────────────────────────────
def _markup_meta(db: Session) -> dict:
    s = get_settings(db)
    return {'airbnb_markup_percent': s.airbnb_markup_percent, 'vrbo_markup_percent': s.vrbo_markup_percent, 'booking_markup_percent': s.booking_markup_percent}

def _booked_dates_set(db: Session, start: str, end: str) -> set:
    """Return set of date strings that are covered by a local reservation."""
    booked: set = set()
    ical = db.query(IcalReservation).filter(IcalReservation.checkin<=end, IcalReservation.checkout>start).all()
    direct = db.query(BookingRequest).filter(BookingRequest.checkin<=end, BookingRequest.checkout>start, BookingRequest.status!='cancelled').all()
    for r in ical + direct:
        try:
            ci = date.fromisoformat(r.checkin); co = date.fromisoformat(r.checkout)
        except: continue
        d = ci
        while d < co:
            ds = d.isoformat()
            if start <= ds <= end: booked.add(ds)
            d = date.fromordinal(d.toordinal() + 1)
    return booked

@app.get('/api/admin/pricing')
async def admin_pricing(_:None=Depends(require_admin),year:int=0,month:int=0,db:Session=Depends(get_db)):
    import calendar as _cal
    if not year: year=date.today().year
    if not month: month=date.today().month
    _,days=_cal.monthrange(year,month)
    start=f'{year}-{month:02d}-01'; end=f'{year}-{month:02d}-{days:02d}'
    markups=_markup_meta(db)
    booked=_booked_dates_set(db,start,end)
    cached=db.query(DailyPrice).filter(DailyPrice.date>=start,DailyPrice.date<=end).all()
    if cached:
        daily=[{'date':p.date,'price':p.price,'min_stay':p.min_stay,'demand_color':p.demand_color,'occupancy':1 if p.date in booked else 0} for p in cached]
        return {'daily':daily,'year':year,'month':month,**markups}
    if not settings.pricelabs_api_key or not settings.pricelabs_listing_id:
        return {'daily':[],'error':'PriceLabs not configured — add PRICELABS_API_KEY and PRICELABS_LISTING_ID on Render',**markups}
    # Don't request past dates — PriceLabs may reject them
    api_start=max(date.today(),date(year,month,1)).isoformat()
    if api_start > end:  # Entire month is in the past
        return {'daily':[],'year':year,'month':month,**markups}
    hdrs={'X-API-Key':settings.pricelabs_api_key,'Content-Type':'application/json'}
    payload={'listings':[{'id':settings.pricelabs_listing_id,'pms':settings.pricelabs_pms,'start_date':api_start,'end_date':end}]}
    async with httpx.AsyncClient(timeout=15) as c:
        r=await c.post('https://api.pricelabs.co/v1/listing_prices',headers=hdrs,json=payload)
        if r.status_code>=400: return {'daily':[],'error':f'PriceLabs API error ({r.status_code}) — click Sync Now to retry',**markups}
        results=r.json()
        daily=(results[0].get('data') or []) if isinstance(results,list) and results else []
        daily=[{**d,'occupancy':1 if d.get('date') in booked else d.get('occupancy',0)} for d in daily]
        return {'daily':daily,'year':year,'month':month,**markups}

@app.get('/api/pricing/calendar')
def public_pricing_calendar(year:int,month:int,db:Session=Depends(get_db)):
    import calendar as _cal
    _,days=_cal.monthrange(year,month)
    start=f'{year}-{month:02d}-01'; end=f'{year}-{month:02d}-{days:02d}'
    cached=db.query(DailyPrice).filter(DailyPrice.date>=start,DailyPrice.date<=end).all()
    s=get_settings(db)
    disc=s.direct_discount_percent/100
    prices=[{'date':p.date,'price':round(p.price,2),'direct_price':round(p.price*(1-disc),0)} for p in cached]
    return {'prices':prices,'discount_percent':s.direct_discount_percent}

@app.get('/api/admin/pricing/sync-status')
def pricing_sync_status(_:None=Depends(require_admin),db:Session=Depends(get_db)):
    latest=db.query(DailyPrice).order_by(DailyPrice.synced_at.desc()).first()
    count=db.query(DailyPrice).count()
    return {'last_synced':latest.synced_at.isoformat() if latest else None,'cached_days':count}

@app.post('/api/admin/pricing/sync')
async def sync_pricing(_:None=Depends(require_admin),db:Session=Depends(get_db)):
    if not settings.pricelabs_api_key or not settings.pricelabs_listing_id:
        raise HTTPException(400,'PriceLabs not configured')
    today=date.today()
    import calendar as _cal
    end_year=today.year+1; end_month=today.month
    _,end_days=_cal.monthrange(end_year,end_month)
    start_str=today.isoformat(); end_str=f'{end_year}-{end_month:02d}-{end_days:02d}'
    headers={'X-API-Key':settings.pricelabs_api_key,'Content-Type':'application/json'}
    payload={'listings':[{'id':settings.pricelabs_listing_id,'pms':settings.pricelabs_pms,'start_date':start_str,'end_date':end_str}]}
    async with httpx.AsyncClient(timeout=60) as c:
        r=await c.post('https://api.pricelabs.co/v1/listing_prices',headers=headers,json=payload)
    if r.status_code>=400:
        try: detail=r.json()
        except: detail=r.text[:400]
        raise HTTPException(502,f'PriceLabs API error {r.status_code}: {detail}')
    results=r.json()
    daily=(results[0].get('data') or []) if isinstance(results,list) and results else []
    now=datetime.utcnow(); count=0
    for d in daily:
        ds=d.get('date'); price=d.get('price',0)
        if not ds or not price: continue
        existing=db.query(DailyPrice).filter(DailyPrice.date==ds).first()
        if existing:
            existing.price=float(price); existing.min_stay=d.get('min_stay',1) or 1
            existing.demand_color=d.get('demand_color','') or ''; existing.occupancy=d.get('occupancy',0) or 0
            existing.synced_at=now
        else:
            db.add(DailyPrice(date=ds,price=float(price),min_stay=d.get('min_stay',1) or 1,demand_color=d.get('demand_color','') or '',occupancy=d.get('occupancy',0) or 0,synced_at=now))
        count+=1
    db.commit()
    return {'synced':count,'synced_at':now.isoformat()}

@app.get('/api/admin/marketing/campaigns')
def marketing_campaigns(_:None=Depends(require_admin), db:Session=Depends(get_db)):
    logs = {row.campaign_id: row for row in db.query(MarketingLog).all()}
    # Count guests with emails
    direct_emails = {b.email for b in db.query(BookingRequest).all() if b.email}
    ota_emails = {r.guest_email for r in db.query(IcalReservation).all() if r.guest_email}
    total = len(direct_emails | ota_emails)
    result = []
    for c in _MARKETING_CAMPAIGNS:
        log = logs.get(c['id'])
        result.append({**c, 'sent_at': log.sent_at.isoformat() if log else None, 'recipient_count': log.recipient_count if log else 0})
    return {'campaigns': result, 'guest_email_count': total}

@app.post('/api/admin/marketing/campaigns/{campaign_id}/send')
async def send_marketing(campaign_id:str, _:None=Depends(require_admin), db:Session=Depends(get_db)):
    campaign = next((c for c in _MARKETING_CAMPAIGNS if c['id'] == campaign_id), None)
    if not campaign:
        raise HTTPException(404, 'Campaign not found')
    # Collect all unique guest emails
    direct = {(b.email, b.guest_name or 'Valued Guest') for b in db.query(BookingRequest).all() if b.email}
    ota = {(r.guest_email, r.guest_name or 'Valued Guest') for r in db.query(IcalReservation).all() if r.guest_email}
    recipients = list(direct | ota)
    if not recipients:
        raise HTTPException(400, 'No guest emails in database')
    sent = 0
    failed = 0
    for email_addr, name in recipients:
        try:
            ok = await asyncio.to_thread(send_marketing_campaign, campaign, email_addr, name)
            if ok: sent += 1
            else: failed += 1
        except Exception as e:
            print(f'Marketing send failed for {email_addr}: {e}')
            failed += 1
    # Log this send
    existing = db.query(MarketingLog).filter(MarketingLog.campaign_id == campaign_id).first()
    if existing:
        existing.sent_at = datetime.utcnow(); existing.recipient_count = sent
    else:
        db.add(MarketingLog(campaign_id=campaign_id, recipient_count=sent))
    db.commit()
    return {'sent': sent, 'failed': failed, 'total': len(recipients)}

# ── Marketing Campaigns (DB-backed) ─────────────────────────────────────────

class CampaignIn(BaseModel):
    name: str
    subject: str
    headline: str = ''
    body_html: str = ''
    template_key: str = 'custom'
    cta_text: str = 'Book Now →'
    cta_url: str = 'https://orangebeachstay.com/book'
    audience: str = 'all_guests'

def _campaign_audience(db: Session, audience: str) -> list[tuple[str, str]]:
    """Return list of (email, name) for the given audience."""
    today_s = date.today().isoformat()
    q = db.query(BookingRequest).filter(BookingRequest.email != '', BookingRequest.status == 'confirmed')
    if audience == 'past_guests':
        q = q.filter(BookingRequest.checkout < today_s)
    elif audience == 'future_guests':
        q = q.filter(BookingRequest.checkin >= today_s)
    seen = set()
    result = []
    for b in q.all():
        if b.email and b.email not in seen:
            seen.add(b.email)
            result.append((b.email, b.guest_name or 'Valued Guest'))
    # Also include OTA guests with emails
    ota_q = db.query(IcalReservation).filter(IcalReservation.guest_email != '')
    for r in ota_q.all():
        if r.guest_email and r.guest_email not in seen:
            seen.add(r.guest_email)
            result.append((r.guest_email, r.guest_name or 'Valued Guest'))
    return result

@app.get('/api/admin/marketing/db-campaigns')
def list_db_campaigns(_:None=Depends(require_admin), db:Session=Depends(get_db)):
    rows = db.query(MarketingCampaign).order_by(MarketingCampaign.created_at.desc()).all()
    return [{'id':r.id,'name':r.name,'subject':r.subject,'headline':r.headline,
             'body_html':r.body_html,'template_key':r.template_key,'cta_text':r.cta_text,
             'cta_url':r.cta_url,'audience':r.audience,'status':r.status,
             'created_at':r.created_at.isoformat(),'approved_at':r.approved_at.isoformat() if r.approved_at else None,
             'sent_at':r.sent_at.isoformat() if r.sent_at else None,'sent_count':r.sent_count} for r in rows]

@app.post('/api/admin/marketing/db-campaigns', status_code=201)
def create_db_campaign(body:CampaignIn, _:None=Depends(require_admin), db:Session=Depends(get_db)):
    row = MarketingCampaign(name=body.name,subject=body.subject,headline=body.headline,
        body_html=body.body_html,template_key=body.template_key,cta_text=body.cta_text,
        cta_url=body.cta_url,audience=body.audience,status='draft')
    db.add(row); db.commit(); db.refresh(row)
    return {'id':row.id,'status':row.status}

@app.put('/api/admin/marketing/db-campaigns/{cid}')
def update_db_campaign(cid:int, body:CampaignIn, _:None=Depends(require_admin), db:Session=Depends(get_db)):
    row = db.get(MarketingCampaign, cid)
    if not row: raise HTTPException(404,'Campaign not found')
    if row.status == 'sent': raise HTTPException(400,'Cannot edit a sent campaign')
    row.name=body.name; row.subject=body.subject; row.headline=body.headline
    row.body_html=body.body_html; row.template_key=body.template_key; row.cta_text=body.cta_text
    row.cta_url=body.cta_url; row.audience=body.audience; row.status='draft'
    row.approval_token=''
    db.commit()
    return {'ok':True}

@app.delete('/api/admin/marketing/db-campaigns/{cid}')
def delete_db_campaign(cid:int, _:None=Depends(require_admin), db:Session=Depends(get_db)):
    row = db.get(MarketingCampaign, cid)
    if not row: raise HTTPException(404,'Campaign not found')
    db.delete(row); db.commit()
    return {'ok':True}

@app.post('/api/admin/marketing/db-campaigns/{cid}/request-approval')
async def request_campaign_approval(cid:int, _:None=Depends(require_admin), db:Session=Depends(get_db)):
    row = db.get(MarketingCampaign, cid)
    if not row: raise HTTPException(404,'Campaign not found')
    if row.status == 'sent': raise HTTPException(400,'Campaign already sent')
    admin_email = settings.admin_email or settings.from_email or settings.smtp_user
    if not admin_email: raise HTTPException(400,'No admin_email configured — add ADMIN_EMAIL env var on Render')
    token = secrets.token_urlsafe(32)
    row.approval_token = token
    row.status = 'pending_approval'
    db.commit()
    audience = _campaign_audience(db, row.audience)
    approve_url = f'https://orangebeachstay.com/api/marketing/approve/{token}'
    campaign_dict = {'name':row.name,'subject':row.subject,'headline':row.headline,
                     'body_html':row.body_html,'template_key':row.template_key,
                     'cta_text':row.cta_text,'cta_url':row.cta_url,'audience':row.audience}
    ok = await asyncio.to_thread(send_approval_email, campaign_dict, len(audience), approve_url, admin_email)
    if not ok:
        raise HTTPException(502, f'Failed to send approval email to {admin_email}')
    return {'ok':True,'sent_to':admin_email,'audience_count':len(audience)}

@app.get('/api/marketing/approve/{token}')
async def approve_campaign(token:str, db:Session=Depends(get_db)):
    from fastapi.responses import HTMLResponse
    row = db.query(MarketingCampaign).filter(MarketingCampaign.approval_token==token).first()
    if not row:
        return HTMLResponse('<html><body style="font-family:sans-serif;text-align:center;padding:60px"><h2>⚠️ Invalid or expired approval link</h2><p>This link has already been used or does not exist.</p></body></html>', status_code=404)
    if row.status == 'sent':
        return HTMLResponse(f'<html><body style="font-family:sans-serif;text-align:center;padding:60px"><h2>✅ Already Sent</h2><p>This campaign was already sent to {row.sent_count} guests on {row.sent_at}.</p></body></html>')
    if row.status not in ('pending_approval', 'draft'):
        return HTMLResponse('<html><body style="font-family:sans-serif;text-align:center;padding:60px"><h2>Campaign not ready</h2></body></html>', status_code=400)
    # Send to all recipients
    audience = _campaign_audience(db, row.audience)
    campaign_dict = {'name':row.name,'subject':row.subject,'headline':row.headline,
                     'body_html':row.body_html,'template_key':row.template_key,
                     'cta_text':row.cta_text,'cta_url':row.cta_url}
    sent = failed = 0
    for email_addr, guest_name in audience:
        ok = await asyncio.to_thread(send_campaign_to_guest, campaign_dict, email_addr, guest_name)
        if ok: sent += 1
        else: failed += 1
    row.status = 'sent'
    row.sent_at = datetime.utcnow()
    row.sent_count = sent
    row.approval_token = ''  # consume the token
    db.commit()
    return HTMLResponse(f"""<!DOCTYPE html><html><head><meta charset="UTF-8"><title>Campaign Sent</title>
<style>body{{font-family:-apple-system,sans-serif;background:#f0faf9;display:flex;align-items:center;justify-content:center;min-height:100vh;margin:0}}
.card{{background:#fff;border-radius:20px;padding:48px 56px;text-align:center;box-shadow:0 8px 40px rgba(10,79,94,.12);max-width:480px}}
h1{{color:#0a4f5e;font-size:28px;margin:0 0 12px}}.count{{font-size:48px;font-weight:800;color:#0a4f5e;margin:20px 0}}
p{{color:#5a8a94;line-height:1.7;margin:0 0 20px}}.badge{{display:inline-block;background:#e6f8f0;color:#1a7a4e;border-radius:8px;padding:6px 18px;font-weight:700;font-size:13px}}</style></head>
<body><div class="card"><div style="font-size:48px">✅</div><h1>Campaign Sent!</h1>
<div class="count">{sent}</div><p>emails delivered successfully{f" ({failed} failed)" if failed else ""} for campaign <strong>{row.name}</strong>.</p>
<div class="badge">🌊 Coastal Haven Marketing</div></div></body></html>""")

@app.get('/api/admin/marketing/audience-count')
def marketing_audience_count(audience:str='all_guests', _:None=Depends(require_admin), db:Session=Depends(get_db)):
    return {'count': len(_campaign_audience(db, audience))}

@app.get('/api/admin/marketing/holiday-templates')
def list_holiday_templates(_:None=Depends(require_admin)):
    return [{'key':k,'name':v['name'],'emoji':v['emoji'],'timing':v['timing'],
             'subject':v['subject'],'headline':v['headline']} for k,v in HOLIDAY_TEMPLATES.items()]

@app.get('/api/admin/marketing/holiday-template/{key}')
def get_holiday_template(key:str, _:None=Depends(require_admin)):
    tpl = HOLIDAY_TEMPLATES.get(key)
    if not tpl: raise HTTPException(404,'Template not found')
    return {**tpl,'key':key}

# ── Marketing Spots ───────────────────────────────────────────────────────────

class SpotIn(BaseModel):
    location: str = 'home_banner'
    title: str = ''
    body: str = ''
    cta_text: str = ''
    cta_url: str = ''
    active: bool = True
    bg_color: str = '#e6f6f8'
    sort_order: int = 0

@app.get('/api/admin/marketing/spots')
def list_spots(_:None=Depends(require_admin), db:Session=Depends(get_db)):
    rows = db.query(MarketingSpot).order_by(MarketingSpot.sort_order, MarketingSpot.created_at).all()
    return [{'id':r.id,'location':r.location,'title':r.title,'body':r.body,'cta_text':r.cta_text,
             'cta_url':r.cta_url,'active':r.active,'bg_color':r.bg_color,'sort_order':r.sort_order} for r in rows]

@app.post('/api/admin/marketing/spots', status_code=201)
def create_spot(body:SpotIn, _:None=Depends(require_admin), db:Session=Depends(get_db)):
    row = MarketingSpot(location=body.location,title=body.title,body=body.body,
        cta_text=body.cta_text,cta_url=body.cta_url,active=body.active,
        bg_color=body.bg_color,sort_order=body.sort_order)
    db.add(row); db.commit(); db.refresh(row)
    return {'id':row.id}

@app.put('/api/admin/marketing/spots/{sid}')
def update_spot(sid:int, body:SpotIn, _:None=Depends(require_admin), db:Session=Depends(get_db)):
    row = db.get(MarketingSpot, sid)
    if not row: raise HTTPException(404,'Spot not found')
    row.location=body.location; row.title=body.title; row.body=body.body
    row.cta_text=body.cta_text; row.cta_url=body.cta_url; row.active=body.active
    row.bg_color=body.bg_color; row.sort_order=body.sort_order
    db.commit(); return {'ok':True}

@app.delete('/api/admin/marketing/spots/{sid}')
def delete_spot(sid:int, _:None=Depends(require_admin), db:Session=Depends(get_db)):
    row = db.get(MarketingSpot, sid)
    if not row: raise HTTPException(404,'Spot not found')
    db.delete(row); db.commit(); return {'ok':True}

@app.get('/api/marketing/spots')
def public_spots(location:str='', db:Session=Depends(get_db)):
    q = db.query(MarketingSpot).filter(MarketingSpot.active==True)
    if location: q = q.filter(MarketingSpot.location==location)
    rows = q.order_by(MarketingSpot.sort_order, MarketingSpot.created_at).all()
    return [{'id':r.id,'location':r.location,'title':r.title,'body':r.body,
             'cta_text':r.cta_text,'cta_url':r.cta_url,'bg_color':r.bg_color} for r in rows]

from fastapi.staticfiles import StaticFiles as _StaticFiles
from fastapi.responses import FileResponse as _FileResponse, RedirectResponse as _RedirectResponse

_dist = _Path(__file__).parent / 'dist'
_public = _Path(__file__).parent / 'public'

if _dist.exists():
    app.mount('/assets', _StaticFiles(directory=str(_dist / 'assets')), name='assets')

if (_public / 'images').exists():
    app.mount('/images', _StaticFiles(directory=str(_public / 'images')), name='images')

if _dist.exists():
    @app.get('/availability')
    async def _redirect_availability():
        return _RedirectResponse('/book', status_code=301)

    @app.get('/{full_path:path}')
    async def _spa(full_path: str):
        pub = _public / full_path
        if pub.exists() and pub.is_file():
            return _FileResponse(str(pub))
        # Serve prerendered static HTML if it exists (generated by prerender.mjs)
        prerendered = _dist / full_path / 'index.html'
        if prerendered.exists() and prerendered.is_file():
            return _FileResponse(str(prerendered), headers={'Cache-Control': 'no-cache, no-store, must-revalidate'})
        return _FileResponse(str(_dist / 'index.html'), headers={'Cache-Control': 'no-cache, no-store, must-revalidate'})
