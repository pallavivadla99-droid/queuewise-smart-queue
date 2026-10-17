from flask import Flask, render_template, request, jsonify
import sqlite3
from pathlib import Path
from datetime import datetime

app = Flask(__name__)
DB = Path(__file__).with_name("queuewise.db")

# Category prefixes are used in the location-specific token number.
SERVICES = {
    "Hospital / Clinic": "H",
    "Bank": "B",
    "Government Office": "G",
    "College": "C",
    "Customer Service": "S",
    "Other Service": "O",
}

# Starter directory records. Addresses are sourced from official district pages
# where available; other entries use published business listings. Users should
# confirm details with the institution before travelling.
SEED_LOCATIONS = [
    {
        "slug": "acsr-government-hospital", "name": "ACSR Government General Hospital",
        "category": "Hospital / Clinic", "area": "Nellore",
        "address": "ACSR Government General Hospital, Nellore, Andhra Pradesh 524003",
        "phone": "", "source_url": "https://spsnellore.ap.gov.in/public-utility-category/hospitals/",
        "notes": "Government general hospital listing"
    },
    {
        "slug": "enel-hospitals", "name": "Enel Hospitals",
        "category": "Hospital / Clinic", "area": "Magunta Layout",
        "address": "24/7/231, opposite PVR Kalyana Mandapam, Magunta Layout, Nellore, Andhra Pradesh 524004",
        "phone": "+91 99668 01108", "source_url": "https://www.google.com/maps/search/?api=1&query=Enel+Hospitals+Nellore",
        "notes": "Confirm services and contact details before visiting"
    },
    {
        "slug": "medicover-hospitals", "name": "Medicover Hospitals",
        "category": "Hospital / Clinic", "area": "Chintareddypalem",
        "address": "NH-5, Chinthareddypalem Cross Road, Alahari Nagar, Nellore, Andhra Pradesh 524003",
        "phone": "", "source_url": "https://www.google.com/maps/search/?api=1&query=Medicover+Hospitals+Nellore",
        "notes": "Confirm department availability before visiting"
    },
    {
        "slug": "federal-bank-nellore", "name": "Federal Bank — Nellore Branch",
        "category": "Bank", "area": "Pogathota / Gandhi Nagar",
        "address": "Kaizan Heights, near Sunday Market Street, Gandhi Nagar, Pogathota, Nellore, Andhra Pradesh 524001",
        "phone": "1800 425 1199", "source_url": "https://www.google.com/maps/search/?api=1&query=Federal+Bank+Nellore",
        "notes": "Branch address from published business listing"
    },
    {
        "slug": "bank-of-baroda-nellore", "name": "Bank of Baroda — Nellore",
        "category": "Bank", "area": "Indira Bhavan Road",
        "address": "N R Estate, Indira Bhavan Road, Nellore, Andhra Pradesh 524001",
        "phone": "0861-2327269", "source_url": "https://spsnellore.ap.gov.in/public-utility-category/banks/",
        "notes": "Address listed on Nellore district government directory"
    },
    {
        "slug": "apgb-regional-office", "name": "Andhra Pradesh Grameena Bank — Regional Office",
        "category": "Bank", "area": "Venkataramapuram",
        "address": "1st Floor, KRB Heights, Venkataramapuram, near Vijaya Mahal Gate, Nellore, Andhra Pradesh 524001",
        "phone": "9490158027", "source_url": "https://apgb.bank.in/rti",
        "notes": "Regional office contact listing"
    },
    {
        "slug": "district-collector-office", "name": "District Collector Office",
        "category": "Government Office", "area": "VRC Centre",
        "address": "Achari Street, VRC Centre, Nellore, Andhra Pradesh 524001",
        "phone": "91216 15828", "source_url": "https://spsnellore.ap.gov.in/",
        "notes": "District administration office; confirm the specific department"
    },
    {
        "slug": "vr-college", "name": "V.R. College",
        "category": "College", "area": "Pogathota",
        "address": "Trunk Road, Pogathota, Nellore, Andhra Pradesh 524001",
        "phone": "0861-2322226", "source_url": "https://www.google.com/maps/search/?api=1&query=VR+College+Nellore",
        "notes": "Confirm department or office hours before visiting"
    },
    {
        "slug": "narayana-medical-college", "name": "Narayana Medical College",
        "category": "College", "area": "Chintareddypalem",
        "address": "Chintareddypalem, Nellore, Andhra Pradesh 524003",
        "phone": "0861-2317963", "source_url": "https://www.google.com/maps/search/?api=1&query=Narayana+Medical+College+Nellore",
        "notes": "College campus; confirm the office you need"
    },
    {
        "slug": "oppo-oneplus-service", "name": "OPPO | OnePlus Authorized Service Center",
        "category": "Customer Service", "area": "Brindavanam",
        "address": "3rd Floor, KCV Chambers, D.No. 15/344-345, Brindavanam Road, behind Vijaya Dairy, Nellore, Andhra Pradesh 524001",
        "phone": "73309 62862", "source_url": "https://www.google.com/maps/search/?api=1&query=OPPO+OnePlus+Service+Center+Nellore",
        "notes": "Phone service centre; verify authorization and hours before visiting"
    },
    {
        "slug": "bsnl-gm-office", "name": "BSNL GM Office",
        "category": "Customer Service", "area": "Leela Mahal Road",
        "address": "Leela Mahal Road, Ramesh Reddy Nagar, Nellore, Andhra Pradesh 524003",
        "phone": "1800 345 1500", "source_url": "https://www.google.com/maps/search/?api=1&query=BSNL+GM+Office+Nellore",
        "notes": "Telecom customer service; confirm available services"
    },
    {
        "slug": "nellore-head-post-office", "name": "Nellore Head Post Office",
        "category": "Other Service", "area": "Central Nellore",
        "address": "Nellore Head Post Office, Nellore, Andhra Pradesh 524001",
        "phone": "", "source_url": "https://www.google.com/maps/search/?api=1&query=Nellore+Head+Post+Office",
        "notes": "Address is a map-search reference; confirm exact counter and location"
    },
]


# Expanded directory entries. Bank and public-hospital addresses below are
# taken from the Nellore district administration's public utility pages.
# Other entries link to a map search where a precise street address should be
# confirmed before visiting.
SEED_LOCATIONS.extend([
    {"slug":"andhra-bank-main-branch","name":"Andhra Bank / Union Bank — Main Branch","category":"Bank","area":"Brindavanam","address":"D.No. 15/295-1, Brindavanam, Nellore, Andhra Pradesh 524001","phone":"0861-2327309","source_url":"https://spsnellore.ap.gov.in/public-utility-category/banks/","notes":"Address from district government directory; confirm current branch details"},
    {"slug":"canara-bank-nellore","name":"Canara Bank — Nellore","category":"Bank","area":"Jonnalagaddavari Street","address":"Jonnalagaddavari Street, Nellore, Andhra Pradesh 524001","phone":"0861-2327513","source_url":"https://spsnellore.ap.gov.in/public-utility-category/banks/","notes":"Address from district government directory"},
    {"slug":"central-bank-nellore","name":"Central Bank of India — Nellore","category":"Bank","area":"Jonnalagaddavari Street","address":"Jonnalagaddavari Street, Nellore, Andhra Pradesh 524001","phone":"","source_url":"https://spsnellore.ap.gov.in/public-utility-category/banks/page/2/","notes":"Address from district government directory"},
    {"slug":"city-union-bank-nellore","name":"City Union Bank — Nellore","category":"Bank","area":"Kapu Street","address":"14/2-58/1, Kapu Street, Nellore, Andhra Pradesh 524001","phone":"","source_url":"https://spsnellore.ap.gov.in/public-utility-category/banks/page/2/","notes":"Address from district government directory"},
    {"slug":"hdfc-bank-nellore","name":"HDFC Bank — Nellore","category":"Bank","area":"Trunk Road","address":"Near CMR Showroom, Trunk Road, Nellore, Andhra Pradesh 524001","phone":"0861-2327070","source_url":"https://spsnellore.ap.gov.in/public-utility-category/banks/page/2/","notes":"District directory entry; verify branch and current contact details"},
    {"slug":"icici-bank-nellore","name":"ICICI Bank — Nellore","category":"Bank","area":"Madras Bus Stand area","address":"Near Madras Bus Stand, Nellore, Andhra Pradesh 524001","phone":"0861-2323390","source_url":"https://spsnellore.ap.gov.in/public-utility-category/banks/page/2/","notes":"District directory entry; verify current branch address"},
    {"slug":"idbi-bank-nellore","name":"IDBI Bank — Nellore","category":"Bank","area":"VRC / Jawaharlal Nehru Road","address":"16-1-655, Ground Floor, LR Shine, Jawaharlal Nehru Road, near VRC, Nellore, Andhra Pradesh 524003","phone":"","source_url":"https://spsnellore.ap.gov.in/public-utility-category/banks/page/2/","notes":"Address from district government directory"},
    {"slug":"south-indian-bank-nellore","name":"South Indian Bank — Nellore","category":"Bank","area":"Brindavanam","address":"15/292A, KVK Towers, Brindavanam, Nellore, Andhra Pradesh 524001","phone":"0861-2333553","source_url":"https://spsnellore.ap.gov.in/public-utility-category/banks/page/4/","notes":"Address from district government directory"},
    {"slug":"sbi-nellore","name":"State Bank of India — Nellore Regional Office","category":"Bank","area":"Ranganayakulapeta / Anicut Road","address":"Regional Business Office, Anicut Road, Ranganayakulapeta, Nellore, Andhra Pradesh 524001","phone":"9849641034","source_url":"https://spsnellore.ap.gov.in/public-utility-category/banks/page/4/","notes":"District directory entry; check whether this office provides your required service"},
    {"slug":"tamilnad-mercantile-bank","name":"Tamilnad Mercantile Bank — Nellore","category":"Bank","area":"Trunk Road","address":"17/130, Sri Rajeswari Towers, Trunk Road, Nellore, Andhra Pradesh 524001","phone":"0861-2333630","source_url":"https://spsnellore.ap.gov.in/public-utility-category/banks/page/4/","notes":"Address from district government directory"},
    {"slug":"uco-bank-nellore","name":"UCO Bank — Nellore","category":"Bank","area":"Brindavanam","address":"Near Tikkana Bhavan, Brindavanam, Nellore, Andhra Pradesh 524001","phone":"","source_url":"https://spsnellore.ap.gov.in/public-utility-category/banks/page/4/","notes":"Address from district government directory"},
    {"slug":"union-bank-nellore","name":"Union Bank of India — Regional Office","category":"Bank","area":"Magunta Layout / Dargamitta","address":"Regional Office, Magunta Layout, Dargamitta, Nellore, Andhra Pradesh 524004","phone":"","source_url":"https://spsnellore.ap.gov.in/public-utility-category/banks/page/4/","notes":"District directory entry; confirm the exact office before visiting"},
    {"slug":"area-hospital-kavali","name":"Area Hospital, Kavali","category":"Hospital / Clinic","area":"Kavali","address":"Area Hospital, Kavali, SPSR Nellore District, Andhra Pradesh 524201","phone":"","source_url":"https://spsnellore.ap.gov.in/public-utility-category/hospitals/","notes":"Government hospital listed by district administration; outside Nellore city"},
    {"slug":"chc-allur","name":"Community Health Centre, Allur","category":"Hospital / Clinic","area":"Allur","address":"Community Health Centre, Allur, SPSR Nellore District, Andhra Pradesh 524315","phone":"","source_url":"https://spsnellore.ap.gov.in/public-utility-category/hospitals/","notes":"Government health centre listed by district administration; outside Nellore city"},
    {"slug":"chc-buchi","name":"Community Health Centre, Buchireddypalem","category":"Hospital / Clinic","area":"Buchireddypalem","address":"Community Health Centre, Buchireddypalem, SPSR Nellore District, Andhra Pradesh 524305","phone":"","source_url":"https://spsnellore.ap.gov.in/public-utility-category/hospitals/","notes":"Government health centre listed by district administration; outside Nellore city"},
    {"slug":"chc-indukurpet","name":"Community Health Centre, Indukurpet","category":"Hospital / Clinic","area":"Indukurpet","address":"Community Health Centre, Indukurpet, SPSR Nellore District, Andhra Pradesh 524314","phone":"","source_url":"https://spsnellore.ap.gov.in/public-utility-category/hospitals/","notes":"Government health centre listed by district administration; outside Nellore city"},
    {"slug":"chc-kovur","name":"Community Health Centre, Kovur","category":"Hospital / Clinic","area":"Kovur","address":"Community Health Centre, Kovur, SPSR Nellore District, Andhra Pradesh 524137","phone":"","source_url":"https://spsnellore.ap.gov.in/public-utility-category/hospitals/","notes":"Government health centre listed by district administration; outside Nellore city"},
    {"slug":"chc-rapur","name":"Community Health Centre, Rapur","category":"Hospital / Clinic","area":"Rapur","address":"Community Health Centre, Rapur, SPSR Nellore District, Andhra Pradesh 524408","phone":"","source_url":"https://spsnellore.ap.gov.in/public-utility-category/hospitals/","notes":"Government health centre listed by district administration; outside Nellore city"},
    {"slug":"chc-udayagiri","name":"Community Health Centre, Udayagiri","category":"Hospital / Clinic","area":"Udayagiri","address":"Community Health Centre, Udayagiri, SPSR Nellore District, Andhra Pradesh 524226","phone":"","source_url":"https://spsnellore.ap.gov.in/public-utility-category/hospitals/","notes":"Government health centre listed by district administration; outside Nellore city"},
    {"slug":"chc-venkatachalam","name":"Community Health Centre, Venkatachalam","category":"Hospital / Clinic","area":"Venkatachalam","address":"Community Health Centre, Venkatachalam, SPSR Nellore District, Andhra Pradesh 524320","phone":"","source_url":"https://spsnellore.ap.gov.in/public-utility-category/hospitals/","notes":"Government health centre listed by district administration; outside Nellore city"},
    {"slug":"district-hospital-atmakur","name":"District Hospital, Atmakur","category":"Hospital / Clinic","area":"Atmakur","address":"District Hospital, Atmakur, SPSR Nellore District, Andhra Pradesh 524322","phone":"","source_url":"https://spsnellore.ap.gov.in/district-coordinator-of-hospital-services/","notes":"Government hospital listed by district administration; outside Nellore city"},
    {"slug":"chc-podalakur","name":"Community Health Centre, Podalakur","category":"Hospital / Clinic","area":"Podalakur","address":"Community Health Centre, Podalakur, SPSR Nellore District, Andhra Pradesh 524345","phone":"","source_url":"https://spsnellore.ap.gov.in/district-coordinator-of-hospital-services/","notes":"Government health centre listed by district administration; outside Nellore city"},
    {"slug":"acsr-government-medical-college","name":"ACSR Government Medical College","category":"College","area":"Nellore","address":"ACSR Government Medical College, Nellore, Andhra Pradesh","phone":"","source_url":"https://spsnellore.ap.gov.in/","notes":"Use map directions to confirm the current campus entrance and office"},
    {"slug":"vikrama-simhapuri-university","name":"Vikrama Simhapuri University","category":"College","area":"Kakutur","address":"Vikrama Simhapuri University, Kakutur, Nellore District, Andhra Pradesh","phone":"","source_url":"https://www.google.com/maps/search/?api=1&query=Vikrama+Simhapuri+University+Nellore","notes":"Confirm campus and office details before visiting"},
    {"slug":"government-polytechnic-nellore","name":"Government Polytechnic, Nellore","category":"College","area":"Nellore","address":"Government Polytechnic, Nellore, Andhra Pradesh","phone":"","source_url":"https://www.google.com/maps/search/?api=1&query=Government+Polytechnic+Nellore","notes":"Map search link; confirm exact address and office hours"},
    {"slug":"narayana-engineering-college-nellore","name":"Narayana Engineering College, Nellore","category":"College","area":"A.K. Nagar / Muthukur Road","address":"Narayana Avenue, Muthukur Road, A.K. Nagar, Nellore, Andhra Pradesh 524003","phone":"0861-2313843","source_url":"https://www.necn.ac.in/rti.php","notes":"Address and contact from the college website; verify current office hours before visiting"},
    {"slug":"rto-nellore","name":"Regional Transport Office (RTO) — Nellore","category":"Government Office","area":"Nellore","address":"Regional Transport Office, Nellore, Andhra Pradesh","phone":"","source_url":"https://www.google.com/maps/search/?api=1&query=Regional+Transport+Office+Nellore+Andhra+Pradesh","notes":"Map search link; confirm the relevant counter and current address"},
    {"slug":"nellore-municipal-corporation","name":"Nellore Municipal Corporation","category":"Government Office","area":"Nellore","address":"Nellore Municipal Corporation, Nellore, Andhra Pradesh","phone":"","source_url":"https://www.google.com/maps/search/?api=1&query=Nellore+Municipal+Corporation","notes":"Map search link; confirm the department and office hours"},
    {"slug":"district-court-nellore","name":"District Court Complex, Nellore","category":"Government Office","area":"Nellore","address":"District Court Complex, Nellore, Andhra Pradesh","phone":"","source_url":"https://www.google.com/maps/search/?api=1&query=District+Court+Complex+Nellore","notes":"Map search link; confirm the court/office you need"},
    {"slug":"nellore-passport-seva","name":"Passport Services — Nellore search","category":"Other Service","area":"Nellore","address":"Passport service locations in Nellore, Andhra Pradesh","phone":"","source_url":"https://www.google.com/maps/search/?api=1&query=Passport+Seva+Kendra+Nellore","notes":"Search listing only; check the official Passport Seva website for appointment and location details"},
    {"slug":"nellore-aadhaar-centres","name":"Aadhaar Enrolment / Update Centres — Nellore search","category":"Other Service","area":"Nellore","address":"Aadhaar enrolment and update centres in Nellore, Andhra Pradesh","phone":"","source_url":"https://appointments.uidai.gov.in/","notes":"Use the UIDAI site to verify an authorised centre and appointment availability"},
    {"slug":"nellore-electricity-customer-service","name":"Electricity Customer Service — Nellore search","category":"Customer Service","area":"Nellore","address":"Electricity customer service offices in Nellore, Andhra Pradesh","phone":"","source_url":"https://www.google.com/maps/search/?api=1&query=APSPDCL+customer+service+Nellore","notes":"Map search listing; verify the current office and complaint counter"},
    {"slug":"nellore-telecom-customer-service","name":"Telecom Customer Service Centres — Nellore search","category":"Customer Service","area":"Nellore","address":"Telecom customer service centres in Nellore, Andhra Pradesh","phone":"","source_url":"https://www.google.com/maps/search/?api=1&query=mobile+network+customer+service+Nellore","notes":"Map search listing; check the provider's official site for an authorised store"},
])


# Major Nellore hospitals added to the directory.
# Verify contact details and services with each hospital before visiting.
SEED_LOCATIONS.extend([
    {
        "slug": "apollo-specialty-hospitals-nellore",
        "name": "Apollo Specialty Hospitals, Nellore",
        "category": "Hospital / Clinic",
        "area": "Ramji Nagar / Pinakini Avenue",
        "address": "16/111, 1133, Muthukur Road, Pinakini Avenue, Ramji Nagar, Nellore, Andhra Pradesh 524004",
        "phone": "0861 666 7333",
        "source_url": "https://www.apollohospitals.com/hospital/nellore",
        "notes": "Hospital listing; confirm department availability and appointment details"
    },
    {
        "slug": "narayana-medical-college-hospital-nellore",
        "name": "Narayana Medical College & Hospital",
        "category": "Hospital / Clinic",
        "area": "Chinthareddypalem",
        "address": "Chinthareddypalem, Nellore, Andhra Pradesh 524003",
        "phone": "0861 235 5511",
        "source_url": "https://www.google.com/maps/search/?api=1&query=Narayana+Medical+College+Hospital+Nellore",
        "notes": "Teaching hospital; use map directions to confirm the correct campus entrance"
    },
    {
        "slug": "kims-hospitals-nellore",
        "name": "KIMS Hospitals, Nellore",
        "category": "Hospital / Clinic",
        "area": "Dargamitta / Ambedkar Nagar",
        "address": "24/1520/1, Dargamitta, Nellore, Andhra Pradesh 524003",
        "phone": "0861 231 5835",
        "source_url": "https://www.kimshospitals.com/nellore/contact-us/",
        "notes": "Confirm department availability and appointment details before visiting"
    },
])

def connect():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c

def init_db():
    with connect() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS tokens(
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          token TEXT NOT NULL UNIQUE,
          sequence INTEGER NOT NULL,
          name TEXT NOT NULL,
          service TEXT NOT NULL,
          status TEXT NOT NULL DEFAULT 'Waiting'
            CHECK(status IN ('Waiting','Serving','Completed','Cancelled')),
          created_at TEXT NOT NULL,
          updated_at TEXT NOT NULL
        )""")
        # Safe additive migrations: existing token rows and IDs are preserved.
        cols = {r["name"] for r in c.execute("PRAGMA table_info(tokens)").fetchall()}
        if "location_id" not in cols:
            c.execute("ALTER TABLE tokens ADD COLUMN location_id INTEGER")
        if "location_name" not in cols:
            c.execute("ALTER TABLE tokens ADD COLUMN location_name TEXT")
        c.execute("CREATE INDEX IF NOT EXISTS idx_service_status ON tokens(service,status)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_location_service_status ON tokens(location_id,service,status)")
        c.execute("""CREATE TABLE IF NOT EXISTS locations(
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          slug TEXT NOT NULL UNIQUE,
          name TEXT NOT NULL,
          category TEXT NOT NULL,
          area TEXT NOT NULL,
          address TEXT NOT NULL,
          phone TEXT NOT NULL DEFAULT '',
          source_url TEXT NOT NULL DEFAULT '',
          notes TEXT NOT NULL DEFAULT '',
          active INTEGER NOT NULL DEFAULT 1
        )""")
        for loc in SEED_LOCATIONS:
            c.execute("""INSERT OR IGNORE INTO locations
              (slug,name,category,area,address,phone,source_url,notes)
              VALUES(:slug,:name,:category,:area,:address,:phone,:source_url,:notes)""", loc)
        c.commit()

def serialize(row):
    return dict(row)

@app.route("/")
def home():
    return render_template("index.html", services=list(SERVICES.keys()))

@app.get("/api/locations")
def all_locations():
    category = request.args.get("category", "").strip()
    q = request.args.get("q", "").strip()
    sql = "SELECT * FROM locations WHERE active=1"
    args = []
    if category and category in SERVICES:
        sql += " AND category=?"
        args.append(category)
    if q:
        like = f"%{q}%"
        sql += " AND (name LIKE ? OR area LIKE ? OR address LIKE ? OR category LIKE ?)"
        args.extend([like, like, like, like])
    sql += " ORDER BY category, name"
    with connect() as c:
        rows = c.execute(sql, args).fetchall()
    result = []
    for r in rows:
        item = dict(r)
        item["maps_url"] = "https://www.google.com/maps/dir/?api=1&destination=" + __import__("urllib.parse", fromlist=["quote"]).quote(item["address"])
        result.append(item)
    return jsonify(result)

@app.get("/api/tokens")
def all_tokens():
    with connect() as c:
        rows = c.execute("""SELECT t.*, COALESCE(t.location_name, 'Previous / general queue') AS display_location
                            FROM tokens t ORDER BY t.id DESC""").fetchall()
    return jsonify([serialize(r) for r in rows])

@app.post("/api/tokens")
def create_token():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    service = str(data.get("service", "")).strip()
    try:
        location_id = int(data.get("location_id"))
    except (TypeError, ValueError):
        location_id = 0
    if not name:
        return jsonify(error="Please enter the customer's name."), 400
    if len(name) > 60:
        return jsonify(error="Name must be 60 characters or fewer."), 400
    if service not in SERVICES:
        return jsonify(error="Please choose a valid service category."), 400
    with connect() as c:
        location = c.execute("SELECT * FROM locations WHERE id=? AND active=1", (location_id,)).fetchone()
        if not location:
            return jsonify(error="Please choose a location from the directory."), 400
        if location["category"] != service:
            return jsonify(error="The selected service category does not match this location."), 400
        c.execute("BEGIN IMMEDIATE")
        last = c.execute("SELECT COALESCE(MAX(sequence),0) n FROM tokens WHERE service=? AND location_id=?",
                         (service, location_id)).fetchone()["n"]
        seq = int(last) + 1
        token = f"{SERVICES[service]}{location_id:02d}-{seq:03d}"
        now = datetime.now().isoformat(timespec="seconds")
        cur = c.execute("""INSERT INTO tokens(token,sequence,name,service,status,created_at,updated_at,location_id,location_name)
                           VALUES(?,?,?,?,?,?,?,?,?)""",
                        (token, seq, name, service, "Waiting", now, now, location_id, location["name"]))
        row = c.execute("""SELECT t.*, COALESCE(t.location_name, 'Previous / general queue') AS display_location
                           FROM tokens t WHERE t.id=?""", (cur.lastrowid,)).fetchone()
        c.commit()
    return jsonify(serialize(row)), 201

@app.patch("/api/tokens/<int:token_id>")
def change_status(token_id):
    data = request.get_json(silent=True) or {}
    status = data.get("status")
    if status not in {"Waiting","Serving","Completed","Cancelled"}:
        return jsonify(error="Invalid status."), 400
    now = datetime.now().isoformat(timespec="seconds")
    with connect() as c:
        row = c.execute("SELECT * FROM tokens WHERE id=?", (token_id,)).fetchone()
        if not row:
            return jsonify(error="Token not found."), 404
        if status == "Serving":
            if row["location_id"] is None:
                c.execute("""UPDATE tokens SET status='Waiting',updated_at=?
                             WHERE service=? AND location_id IS NULL AND status='Serving' AND id<>?""",
                          (now, row["service"], token_id))
            else:
                c.execute("""UPDATE tokens SET status='Waiting',updated_at=?
                             WHERE service=? AND location_id=? AND status='Serving' AND id<>?""",
                          (now, row["service"], row["location_id"], token_id))
        c.execute("UPDATE tokens SET status=?,updated_at=? WHERE id=?", (status, now, token_id))
        row = c.execute("""SELECT t.*, COALESCE(t.location_name, 'Previous / general queue') AS display_location
                           FROM tokens t WHERE t.id=?""", (token_id,)).fetchone()
        c.commit()
    return jsonify(serialize(row))

@app.post("/api/reset")
def reset():
    # Retained for compatibility with the original project. Not exposed in the UI.
    with connect() as c:
        c.execute("DELETE FROM tokens")
        c.commit()
    return jsonify(ok=True)
init_db()
if __name__ == "__main__":
    init_db()
    app.run(host="127.0.0.1", port=5001, debug=False)
