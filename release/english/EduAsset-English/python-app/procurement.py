"""Transactional procurement workflow for EduAsset."""
from __future__ import annotations
import sqlite3, math, base64, binascii, re, uuid
from pathlib import Path
from datetime import date

def ensure_schema(c: sqlite3.Connection) -> None:
    c.executescript("""
    CREATE TABLE IF NOT EXISTS purchase_requests(
      id INTEGER PRIMARY KEY, request_no TEXT UNIQUE NOT NULL, title TEXT NOT NULL,
      department TEXT DEFAULT '', purpose TEXT DEFAULT '', priority TEXT DEFAULT 'عادی',
      status TEXT NOT NULL DEFAULT 'در انتظار تأیید', created_by TEXT NOT NULL,
      decided_by TEXT DEFAULT '', decision_note TEXT DEFAULT '',
      created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS purchase_request_items(
      id INTEGER PRIMARY KEY, request_id INTEGER NOT NULL REFERENCES purchase_requests(id) ON DELETE CASCADE,
      item_name TEXT NOT NULL, quantity REAL NOT NULL CHECK(quantity>0), unit TEXT DEFAULT 'عدد',
      estimated_unit_price INTEGER NOT NULL DEFAULT 0, category TEXT DEFAULT 'سایر',
      track_as_asset INTEGER NOT NULL DEFAULT 0, notes TEXT DEFAULT ''
    );
    CREATE TABLE IF NOT EXISTS purchase_quotes(
      id INTEGER PRIMARY KEY, request_id INTEGER NOT NULL REFERENCES purchase_requests(id) ON DELETE CASCADE,
      vendor_id INTEGER NOT NULL REFERENCES vendors(id), quote_no TEXT DEFAULT '',
      quote_date TEXT DEFAULT '', total_amount INTEGER NOT NULL CHECK(total_amount>0),
      delivery_days INTEGER DEFAULT 0, valid_until TEXT DEFAULT '', notes TEXT DEFAULT '',
      selected INTEGER NOT NULL DEFAULT 0, created_by TEXT NOT NULL,
      created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS purchase_orders(
      id INTEGER PRIMARY KEY, request_id INTEGER NOT NULL REFERENCES purchase_requests(id),
      quote_id INTEGER NOT NULL REFERENCES purchase_quotes(id), order_no TEXT UNIQUE NOT NULL,
      order_date TEXT NOT NULL DEFAULT CURRENT_DATE, expected_date TEXT DEFAULT '',
      status TEXT NOT NULL DEFAULT 'سفارش‌شده', total_amount INTEGER NOT NULL,
      created_by TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS purchase_order_items(
      id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL REFERENCES purchase_orders(id) ON DELETE CASCADE,
      request_item_id INTEGER NOT NULL REFERENCES purchase_request_items(id),
      item_name TEXT NOT NULL, quantity REAL NOT NULL, received_quantity REAL NOT NULL DEFAULT 0,
      unit TEXT DEFAULT 'عدد', unit_price INTEGER NOT NULL DEFAULT 0,
      category TEXT DEFAULT 'سایر', track_as_asset INTEGER NOT NULL DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS goods_receipts(
      id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL REFERENCES purchase_orders(id),
      receipt_no TEXT UNIQUE NOT NULL, received_date TEXT NOT NULL DEFAULT CURRENT_DATE,
      received_by TEXT NOT NULL, notes TEXT DEFAULT '', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS goods_receipt_items(
      id INTEGER PRIMARY KEY, receipt_id INTEGER NOT NULL REFERENCES goods_receipts(id) ON DELETE CASCADE,
      order_item_id INTEGER NOT NULL REFERENCES purchase_order_items(id),
      received_quantity REAL NOT NULL CHECK(received_quantity>0), condition TEXT DEFAULT 'سالم',
      asset_ids TEXT DEFAULT '[]'
    );
    CREATE INDEX IF NOT EXISTS idx_purchase_requests_status ON purchase_requests(status,created_at);
    CREATE INDEX IF NOT EXISTS idx_purchase_quotes_request ON purchase_quotes(request_id,total_amount);
    CREATE INDEX IF NOT EXISTS idx_purchase_orders_status ON purchase_orders(status,order_date);
    CREATE TABLE IF NOT EXISTS purchase_approval_stages(
      id INTEGER PRIMARY KEY, request_id INTEGER NOT NULL REFERENCES purchase_requests(id) ON DELETE CASCADE,
      stage_no INTEGER NOT NULL, required_role TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'در انتظار',
      decided_by TEXT DEFAULT '', decision_note TEXT DEFAULT '', decided_at TEXT DEFAULT '',
      UNIQUE(request_id,stage_no));
    CREATE TABLE IF NOT EXISTS purchase_approval_config(
      stage_no INTEGER PRIMARY KEY, required_role TEXT NOT NULL, label TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS purchase_budgets(
      id INTEGER PRIMARY KEY, fiscal_year TEXT NOT NULL, department TEXT NOT NULL DEFAULT '',
      limit_amount INTEGER NOT NULL CHECK(limit_amount>=0), enabled INTEGER NOT NULL DEFAULT 1,
      updated_by TEXT NOT NULL, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
      UNIQUE(fiscal_year,department));
    CREATE TABLE IF NOT EXISTS vendor_evaluations(
      id INTEGER PRIMARY KEY, vendor_id INTEGER NOT NULL REFERENCES vendors(id), work_order_id INTEGER,
      quality_score INTEGER NOT NULL CHECK(quality_score BETWEEN 1 AND 5),
      delivery_score INTEGER NOT NULL CHECK(delivery_score BETWEEN 1 AND 5),
      communication_score INTEGER NOT NULL CHECK(communication_score BETWEEN 1 AND 5),
      cost_score INTEGER NOT NULL CHECK(cost_score BETWEEN 1 AND 5), notes TEXT DEFAULT '',
      evaluated_by TEXT DEFAULT '', evaluated_at TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS purchase_documents(
      id INTEGER PRIMARY KEY, parent_type TEXT NOT NULL CHECK(parent_type IN ('request','quote','order','receipt')),
      parent_id INTEGER NOT NULL, original_name TEXT NOT NULL, stored_name TEXT NOT NULL UNIQUE,
      mime_type TEXT NOT NULL, size_bytes INTEGER NOT NULL, uploaded_by TEXT NOT NULL,
      created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
    """)
    c.execute("INSERT OR IGNORE INTO purchase_approval_config(stage_no,required_role,label) VALUES(1,'school_manager','تأیید مدیر مرکز'),(2,'admin','تأیید نهایی مدیر سامانه')")
    cols={r[1] for r in c.execute('PRAGMA table_info(purchase_requests)')}
    if 'estimated_total' not in cols: c.execute('ALTER TABLE purchase_requests ADD COLUMN estimated_total INTEGER NOT NULL DEFAULT 0')

def _need(auth, user, permission):
    if not auth.allowed(user, permission):
        raise PermissionError("برای این عملیات مجوز لازم را ندارید.")

def _audit(c, user, action, detail):
    c.execute("INSERT INTO activity(user,action,detail) VALUES(?,?,?)",
              (user.get("display_name") or user.get("username") or "کاربر", action, detail))

def dashboard(c, auth, user):
    _need(auth, user, "purchases.read")
    ensure_schema(c)
    requests=[]
    for r in c.execute("""SELECT id,request_no,title,department,purpose,priority,status,created_by,decided_by,decision_note,created_at
                          FROM purchase_requests ORDER BY id DESC"""):
        item_rows=c.execute("""SELECT id,item_name,quantity,unit,estimated_unit_price,category,track_as_asset,notes
                               FROM purchase_request_items WHERE request_id=? ORDER BY id""",(r[0],)).fetchall()
        quotes=c.execute("""SELECT q.id,q.quote_no,q.total_amount,q.delivery_days,q.valid_until,q.notes,q.selected,
                                   v.name,v.id FROM purchase_quotes q JOIN vendors v ON v.id=q.vendor_id
                            WHERE q.request_id=? ORDER BY q.total_amount,q.id""",(r[0],)).fetchall()
        order=c.execute("SELECT id,order_no,status,total_amount,expected_date FROM purchase_orders WHERE request_id=? ORDER BY id DESC LIMIT 1",(r[0],)).fetchone()
        order_items=[]
        if order:
            order_items=[{"id":x[0],"name":x[1],"quantity":x[2],"received":x[3],"remaining":max(0,float(x[2])-float(x[3])),"unit":x[4],"unitPrice":x[5],"trackAsAsset":bool(x[6])}
                         for x in c.execute("SELECT id,item_name,quantity,received_quantity,unit,unit_price,track_as_asset FROM purchase_order_items WHERE order_id=? ORDER BY id",(order[0],))]
        stages=[{"stageNo":x[0],"role":x[1],"status":x[2],"decidedBy":x[3],"note":x[4]} for x in c.execute("SELECT stage_no,required_role,status,decided_by,decision_note FROM purchase_approval_stages WHERE request_id=? ORDER BY stage_no",(r[0],))]
        docs=[{"id":x[0],"type":x[1],"name":x[2],"size":x[3],"uploadedBy":x[4],"createdAt":x[5]} for x in c.execute("SELECT id,parent_type,original_name,size_bytes,uploaded_by,created_at FROM purchase_documents WHERE (parent_type='request' AND parent_id=?) OR (parent_type='quote' AND parent_id IN (SELECT id FROM purchase_quotes WHERE request_id=?)) OR (parent_type='order' AND parent_id IN (SELECT id FROM purchase_orders WHERE request_id=?)) ORDER BY id DESC",(r[0],r[0],r[0]))]
        requests.append({"id":r[0],"requestNo":r[1],"title":r[2],"department":r[3],"purpose":r[4],
                         "priority":r[5],"status":r[6],"createdBy":r[7],"decidedBy":r[8],"estimatedTotal":int(c.execute('SELECT estimated_total FROM purchase_requests WHERE id=?',(r[0],)).fetchone()[0] or 0),"stages":stages,"documents":docs,
                         "decisionNote":r[9],"createdAt":r[10],
                         "items":[{"id":x[0],"name":x[1],"quantity":x[2],"unit":x[3],"estimatedUnitPrice":x[4],
                                   "category":x[5],"trackAsAsset":bool(x[6]),"notes":x[7]} for x in item_rows],
                         "quotes":[{"id":x[0],"quoteNo":x[1],"amount":x[2],"deliveryDays":x[3],
                                    "validUntil":x[4],"notes":x[5],"selected":bool(x[6]),
                                    "vendor":x[7],"vendorId":x[8]} for x in quotes],
                         "order":({"id":order[0],"orderNo":order[1],"status":order[2],
                                   "amount":order[3],"expectedDate":order[4]} if order else None)})
    vendors=[{"id":r[0],"name":r[1],"evaluationCount":r[2],"averageScore":r[3]} for r in c.execute("SELECT v.id,v.name,COUNT(e.id),ROUND(AVG((e.quality_score+e.delivery_score+e.communication_score+e.cost_score)/4.0),2) FROM vendors v LEFT JOIN vendor_evaluations e ON e.vendor_id=v.id GROUP BY v.id ORDER BY v.name")]
    evaluations=[{"id":r[0],"vendor":r[1],"quality":r[2],"delivery":r[3],"communication":r[4],"cost":r[5],"average":round((r[2]+r[3]+r[4]+r[5])/4,2),"by":r[6],"date":r[7],"notes":r[8]} for r in c.execute("SELECT e.id,v.name,e.quality_score,e.delivery_score,e.communication_score,e.cost_score,e.evaluated_by,e.evaluated_at,e.notes FROM vendor_evaluations e JOIN vendors v ON v.id=e.vendor_id ORDER BY e.id DESC LIMIT 100")]
    summary={"requests":len(requests),
             "pending":sum(x["status"].startswith("در انتظار تأیید") for x in requests),
             "approved":sum(x["status"]=="تأیید شده" for x in requests),
             "ordered":sum(bool(x["order"]) for x in requests)}
    budgets=[{"year":x[0],"department":x[1],"limit":x[2],"enabled":bool(x[3])} for x in c.execute("SELECT fiscal_year,department,limit_amount,enabled FROM purchase_budgets ORDER BY fiscal_year DESC,department")]
    workflow=[{"stageNo":x[0],"role":x[1],"label":x[2]} for x in c.execute("SELECT stage_no,required_role,label FROM purchase_approval_config ORDER BY stage_no")]
    return {"requests":requests,"vendors":vendors,"evaluations":evaluations,"budgets":budgets,"workflow":workflow,"summary":summary}

def create_vendor(c, auth, user, data):
    _need(auth,user,"vendors.write"); ensure_schema(c)
    name=str(data.get("name","")).strip()
    if not name: raise ValueError("نام تأمین‌کننده الزامی است.")
    if c.execute("SELECT 1 FROM vendors WHERE name=? COLLATE NOCASE",(name,)).fetchone():
        raise ValueError("این تأمین‌کننده قبلاً ثبت شده است.")
    c.execute("INSERT INTO vendors(name,contact,phone,email,service_type,notes) VALUES(?,?,?,?,?,?)",
              (name,str(data.get("contact","")).strip(),str(data.get("phone","")).strip(),
               str(data.get("email","")).strip(),str(data.get("serviceType","")).strip(),str(data.get("notes","")).strip()))
    _audit(c,user,"ثبت تأمین‌کننده",name)

def evaluate_vendor(c, auth, user, data):
    _need(auth,user,"vendors.write"); ensure_schema(c)
    vendor_id=int(data.get("vendorId") or 0)
    if not c.execute("SELECT 1 FROM vendors WHERE id=?",(vendor_id,)).fetchone(): raise ValueError("Select a valid vendor.")
    scores=[]
    for key in ("quality","delivery","communication","cost"):
        try: value=int(data.get(key))
        except (TypeError,ValueError): raise ValueError("Evaluation scores must be integers from 1 to 5.")
        if value<1 or value>5: raise ValueError("Evaluation scores must be from 1 to 5.")
        scores.append(value)
    note=str(data.get("notes") or "").strip()[:1000]
    c.execute("INSERT INTO vendor_evaluations(vendor_id,quality_score,delivery_score,communication_score,cost_score,notes,evaluated_by) VALUES(?,?,?,?,?,?,?)",(vendor_id,*scores,note,user.get("display_name") or user.get("username") or "User"))
    _audit(c,user,"Vendor evaluation",f"vendor_id={vendor_id}; scores={scores}")

def create_request(c, auth, user, data):
    _need(auth,user,"purchases.create"); ensure_schema(c)
    title=str(data.get("title","")).strip()
    items=data.get("items") or [data]
    if not title or not isinstance(items,list) or not items: raise ValueError("عنوان درخواست و دست‌کم یک قلم کالا الزامی است.")
    clean=[]
    for item in items:
        name=str(item.get("itemName","")).strip()
        qty=float(item.get("quantity") or 0)
        estimate=int(item.get("estimatedUnitPrice") or 0)
        track=bool(item.get("trackAsAsset"))
        if not name or not math.isfinite(qty) or qty<=0 or estimate<0: raise ValueError("نام کالا، تعداد معتبر و برآورد قیمت هر قلم را بررسی کنید.")
        if qty>1000000 or estimate>10**15: raise ValueError("مقدار واردشده خارج از محدوده مجاز است.")
        if track and not qty.is_integer(): raise ValueError("تعداد اقلامی که باید در دفتر اموال ثبت شوند باید عدد صحیح باشد.")
        clean.append((name,qty,str(item.get("unit","عدد")),estimate,str(item.get("category","سایر")),1 if track else 0,str(item.get("notes","")).strip()))
    user_name=user.get("username","")
    estimated_total=sum(int(round(q*price)) for _,q,_,price,_,_,_ in clean)
    if estimated_total>10**15: raise ValueError("جمع برآورد درخواست از سقف مجاز سامانه بیشتر است.")
    department=str(data.get("department","")).strip()
    c.execute("UPDATE purchase_budgets SET enabled=enabled WHERE fiscal_year=? AND department=?",(str(date.today().year),department))
    _check_budget(c, department, estimated_total, exclude_request=None)
    cur=c.execute("""INSERT INTO purchase_requests(request_no,title,department,purpose,priority,status,created_by)
                     VALUES('TEMP',?,?,?,?, 'در انتظار تأیید مرحله 1',?)""",
                  (title,department,str(data.get("purpose","")).strip(),
                   str(data.get("priority","عادی")),user_name))
    rid=cur.lastrowid; request_no=f"PR-{date.today():%Y%m%d}-{rid:04d}"
    c.execute("UPDATE purchase_requests SET request_no=? WHERE id=?",(request_no,rid))
    c.executemany("""INSERT INTO purchase_request_items(request_id,item_name,quantity,unit,estimated_unit_price,category,track_as_asset,notes)
                     VALUES(?,?,?,?,?,?,?,?)""",[(rid,)+x for x in clean])
    c.execute("UPDATE purchase_requests SET estimated_total=? WHERE id=?",(estimated_total,rid))
    stages=c.execute("SELECT stage_no,required_role FROM purchase_approval_config ORDER BY stage_no").fetchall()
    if not stages: raise ValueError("گردش تأیید خرید پیکربندی نشده است.")
    c.executemany("INSERT INTO purchase_approval_stages(request_id,stage_no,required_role) VALUES(?,?,?)",[(rid,x[0],x[1]) for x in stages])
    _audit(c,user,"ثبت درخواست خرید",request_no)
    return rid

def decide_request(c, auth, user, request_id, decision, note=""):
    _need(auth,user,"approvals.write"); ensure_schema(c)
    if user.get("role") not in ("admin","school_manager","procurement"):
        raise PermissionError("Your role cannot approve this procurement request.")
    row=c.execute("SELECT status,created_by,request_no FROM purchase_requests WHERE id=?",(int(request_id),)).fetchone()
    if not row: raise ValueError("درخواست خرید پیدا نشد.")
    if row[1]==user.get("username"): raise PermissionError("تأیید درخواست توسط ثبت‌کننده آن مجاز نیست.")
    stage=c.execute("SELECT id,stage_no,required_role FROM purchase_approval_stages WHERE request_id=? AND status='در انتظار' ORDER BY stage_no LIMIT 1",(int(request_id),)).fetchone()
    if not stage: raise ValueError("این درخواست مرحله تأیید بازی ندارد.")
    if stage[2] != user.get("role"):
        raise PermissionError("این مرحله باید توسط نقش «%s» تأیید شود." % stage[2])
    if decision not in ("approve","reject"): raise ValueError("تصمیم نامعتبر است.")
    status="رد شده" if decision=="reject" else "در انتظار تأیید مرحله %d" % (stage[1]+1)
    c.execute("UPDATE purchase_approval_stages SET status=?,decided_by=?,decision_note=?,decided_at=CURRENT_TIMESTAMP WHERE id=?",("تأیید شد" if decision=="approve" else "رد شد",user.get("username",""),str(note)[:1000],stage[0]))
    if decision=="reject":
        c.execute("UPDATE purchase_approval_stages SET status='لغو شد',decided_by=?,decision_note='Cancelled because an earlier stage rejected the request.',decided_at=CURRENT_TIMESTAMP WHERE request_id=? AND stage_no>? AND status='در انتظار'",(user.get("username",""),int(request_id),int(stage[1])))
    remaining=c.execute("SELECT COUNT(*) FROM purchase_approval_stages WHERE request_id=? AND status='در انتظار'",(int(request_id),)).fetchone()[0]
    if decision=="reject": status="رد شده"
    elif not remaining: status="تأیید شده"
    c.execute("UPDATE purchase_requests SET status=?,decided_by=?,decision_note=?,updated_at=CURRENT_TIMESTAMP WHERE id=?",(status,user.get("username",""),str(note)[:1000],int(request_id)))
    _audit(c,user,"تصمیم مرحله‌ای درخواست خرید",f"{row[2]}: مرحله {stage[1]}؛ {status}")

def add_quote(c, auth, user, request_id, data):
    _need(auth,user,"purchases.quotes"); ensure_schema(c)
    req=c.execute("SELECT status,request_no FROM purchase_requests WHERE id=?",(int(request_id),)).fetchone()
    if not req or req[0]!="تأیید شده": raise ValueError("فقط برای درخواست تأییدشده می‌توان استعلام ثبت کرد.")
    vendor_id=int(data.get("vendorId") or 0); amount=int(data.get("amount") or 0)
    if not c.execute("SELECT 1 FROM vendors WHERE id=?",(vendor_id,)).fetchone(): raise ValueError("تأمین‌کننده معتبر انتخاب نشده است.")
    if amount<=0 or amount>10**15: raise ValueError("مبلغ پیش‌فاکتور باید مثبت و معتبر باشد.")
    c.execute("""INSERT INTO purchase_quotes(request_id,vendor_id,quote_no,quote_date,total_amount,delivery_days,valid_until,notes,created_by)
                 VALUES(?,?,?,?,?,?,?,?,?)""",
              (int(request_id),vendor_id,str(data.get("quoteNo","")).strip(),str(data.get("quoteDate","")),
               amount,int(data.get("deliveryDays") or 0),str(data.get("validUntil","")),
               str(data.get("notes","")).strip(),user.get("username","")))
    _audit(c,user,"ثبت استعلام قیمت",req[1])

def create_order(c, auth, user, request_id, quote_id, expected_date=""):
    _need(auth,user,"purchases.orders"); ensure_schema(c)
    req=c.execute("SELECT status,request_no FROM purchase_requests WHERE id=?",(int(request_id),)).fetchone()
    quote=c.execute("SELECT id,vendor_id,total_amount FROM purchase_quotes WHERE id=? AND request_id=?",
                    (int(quote_id),int(request_id))).fetchone()
    if not req or req[0]!="تأیید شده" or not quote: raise ValueError("درخواست تأییدشده یا پیش‌فاکتور معتبر پیدا نشد.")
    dept,=c.execute("SELECT department FROM purchase_requests WHERE id=?",(int(request_id),)).fetchone()
    c.execute("UPDATE purchase_budgets SET enabled=enabled WHERE fiscal_year=? AND department=?",(str(date.today().year),dept or ""))
    _check_budget(c, dept or "", int(quote[2]), exclude_request=int(request_id))
    if c.execute("SELECT 1 FROM purchase_orders WHERE request_id=?",(int(request_id),)).fetchone():
        raise ValueError("برای این درخواست قبلاً سفارش خرید صادر شده است.")
    items=c.execute("SELECT id,item_name,quantity,unit,estimated_unit_price,category,track_as_asset FROM purchase_request_items WHERE request_id=? ORDER BY id",(int(request_id),)).fetchall()
    if not items: raise ValueError("درخواست فاقد اقلام خرید است.")
    c.execute("UPDATE purchase_quotes SET selected=CASE WHEN id=? THEN 1 ELSE 0 END WHERE request_id=?",
              (int(quote_id),int(request_id)))
    order_no=f"PO-{date.today():%Y%m%d}-{int(request_id):04d}"
    cur=c.execute("""INSERT INTO purchase_orders(request_id,quote_id,order_no,expected_date,status,total_amount,created_by)
                     VALUES(?,?,?,?,'سفارش‌شده',?,?)""",
                  (int(request_id),int(quote_id),order_no,str(expected_date),int(quote[2]),user.get("username","")))
    oid=cur.lastrowid
    estimated_total=sum(float(x[2])*int(x[4] or 0) for x in items)
    for x in items:
        unit_price=round(int(quote[2])*float(x[2])*int(x[4] or 0)/estimated_total/float(x[2])) if estimated_total else 0
        c.execute("""INSERT INTO purchase_order_items(order_id,request_item_id,item_name,quantity,unit,unit_price,category,track_as_asset)
                     VALUES(?,?,?,?,?,?,?,?)""",(oid,x[0],x[1],x[2],x[3],unit_price,x[5],x[6]))
    c.execute("UPDATE purchase_requests SET status='سفارش صادر شد',estimated_total=?,updated_at=CURRENT_TIMESTAMP WHERE id=?",(int(quote[2]),int(request_id)))
    _audit(c,user,"صدور سفارش خرید",order_no)
    return oid

def receive_order(c, auth, user, order_id, data):
    _need(auth,user,"purchases.receive"); ensure_schema(c)
    order=c.execute("""SELECT o.order_no,o.status,o.total_amount,q.vendor_id,v.name
                       FROM purchase_orders o JOIN purchase_quotes q ON q.id=o.quote_id
                       JOIN vendors v ON v.id=q.vendor_id WHERE o.id=?""",(int(order_id),)).fetchone()
    if not order: raise ValueError("سفارش خرید پیدا نشد.")
    if order[1] not in ("سفارش‌شده","دریافت ناقص"): raise ValueError("این سفارش در وضعیت قابل دریافت نیست.")
    quantities=data.get("quantities") or {}
    rows=c.execute("SELECT id,item_name,quantity,received_quantity,unit,unit_price,category,track_as_asset FROM purchase_order_items WHERE order_id=? ORDER BY id",(int(order_id),)).fetchall()
    received=[]; location=str(data.get("location","انبار مرکزی")).strip() or "انبار مرکزی"
    for r in rows:
        amount=float(quantities.get(str(r[0]),max(0,float(r[2])-float(r[3]))) or 0)
        remaining=float(r[2])-float(r[3])
        if not math.isfinite(amount) or amount<0 or amount>remaining: raise ValueError(f"مقدار دریافتی «{r[1]}» بیشتر از مقدار باقیمانده است.")
        if amount: received.append((r,amount))
    if not received: raise ValueError("حداقل مقدار دریافتی یک قلم را وارد کنید.")
    receipt_no=f"GR-{date.today():%Y%m%d}-{int(order_id):04d}-{c.execute('SELECT COUNT(*) FROM goods_receipts WHERE order_id=?',(int(order_id),)).fetchone()[0]+1:02d}"
    cur=c.execute("INSERT INTO goods_receipts(order_id,receipt_no,received_by,notes) VALUES(?,?,?,?)",
                  (int(order_id),receipt_no,user.get("username",""),str(data.get("notes",""))[:1000]))
    receipt_id=cur.lastrowid
    for r,amount in received:
        c.execute("UPDATE purchase_order_items SET received_quantity=received_quantity+? WHERE id=?",(amount,r[0]))
        asset_ids=[]
        if r[7]:
            cat_name=str(r[6] or "سایر")
            cat=c.execute("SELECT id FROM categories WHERE name=?",(cat_name,)).fetchone()
            if not cat: cat_id=c.execute("INSERT INTO categories(name) VALUES(?)",(cat_name,)).lastrowid
            else: cat_id=cat[0]
            loc=c.execute("SELECT id FROM locations WHERE name=?",(location,)).fetchone()
            if not loc: loc_id=c.execute("INSERT INTO locations(name) VALUES(?)",(location,)).lastrowid
            else: loc_id=loc[0]
            for seq in range(int(amount)):
                code=f"{order[0]}-{r[0]:03d}-{int(float(r[3]))+seq+1:03d}"
                cur_asset=c.execute("""INSERT INTO assets(asset_code,name,category_id,location_id,purchase_date,purchase_price,
                                       supplier,purchase_order,status,condition)
                                       VALUES(?,?,?,?,CURRENT_DATE,?,?,?,'فعال','سالم')""",
                                    (code,r[1],cat_id,loc_id,int(r[5] or 0),order[4],order[0]))
                asset_ids.append(cur_asset.lastrowid)
        import json
        c.execute("INSERT INTO goods_receipt_items(receipt_id,order_item_id,received_quantity,condition,asset_ids) VALUES(?,?,?,?,?)",
                  (receipt_id,r[0],amount,str(data.get("condition","سالم")),json.dumps(asset_ids)))
    pending=c.execute("SELECT COUNT(*) FROM purchase_order_items WHERE order_id=? AND received_quantity<quantity",(int(order_id),)).fetchone()[0]
    new_status="دریافت ناقص" if pending else "دریافت کامل"
    c.execute("UPDATE purchase_orders SET status=? WHERE id=?",(new_status,int(order_id)))
    if not pending:
        c.execute("UPDATE purchase_requests SET status='تحویل کامل',updated_at=CURRENT_TIMESTAMP WHERE id=(SELECT request_id FROM purchase_orders WHERE id=?)",(int(order_id),))
    _audit(c,user,"ثبت رسید دریافت کالا",f"{receipt_no}; assets={sum(len(__import__('json').loads(c.execute('SELECT asset_ids FROM goods_receipt_items WHERE receipt_id=?',(receipt_id,)).fetchone()[0])) for _ in [0])}")
    return receipt_id


def _check_budget(c, department, amount, exclude_request=None):
    year=str(date.today().year)
    row=c.execute("SELECT limit_amount FROM purchase_budgets WHERE fiscal_year=? AND department=? AND enabled=1",(year,str(department or "").strip())).fetchone()
    if not row: return
    params=[year,str(department or "").strip()]
    sql="SELECT COALESCE(SUM(CASE WHEN status='رد شده' THEN 0 ELSE estimated_total END),0) FROM purchase_requests WHERE substr(created_at,1,4)=? AND department=?"
    if exclude_request is not None: sql+=" AND id<>?"; params.append(int(exclude_request))
    committed=int(c.execute(sql,params).fetchone()[0] or 0)
    if committed+int(amount)>int(row[0]):
        raise ValueError("سقف بودجه واحد «%s» برای سال %s کافی نیست. بودجه: %s، مصرف/تعهد قبلی: %s، مبلغ جدید: %s ریال."%(department or "عمومی",year,f'{int(row[0]):,}',f'{committed:,}',f'{int(amount):,}'))

def set_budget(c, auth, user, fiscal_year, department, limit_amount, enabled=True):
    if user.get("role")!="admin": raise PermissionError("فقط مدیر سامانه می‌تواند سقف بودجه را تنظیم کند.")
    ensure_schema(c); year=str(fiscal_year).strip(); dept=str(department or "").strip(); amount=int(limit_amount)
    if not re.fullmatch(r"20[0-9]{2}",year) or amount<0 or amount>10**15: raise ValueError("سال یا مبلغ بودجه معتبر نیست.")
    committed=int(c.execute("SELECT COALESCE(SUM(CASE WHEN status='رد شده' THEN 0 ELSE estimated_total END),0) FROM purchase_requests WHERE substr(created_at,1,4)=? AND department=?",(year,dept)).fetchone()[0] or 0)
    if enabled and amount<committed: raise ValueError("سقف جدید از تعهدهای ثبت‌شده کمتر است (%s ریال)."%f'{committed:,}')
    c.execute("INSERT INTO purchase_budgets(fiscal_year,department,limit_amount,enabled,updated_by,updated_at) VALUES(?,?,?,?,?,CURRENT_TIMESTAMP) ON CONFLICT(fiscal_year,department) DO UPDATE SET limit_amount=excluded.limit_amount,enabled=excluded.enabled,updated_by=excluded.updated_by,updated_at=CURRENT_TIMESTAMP",(year,dept,amount,1 if enabled else 0,user.get("username","")))
    _audit(c,user,"تنظیم سقف بودجه خرید",f"{year}/{dept}: {amount}")

def set_approval_workflow(c, auth, user, stages):
    if user.get("role")!="admin": raise PermissionError("فقط مدیر سامانه می‌تواند گردش تأیید را تنظیم کند.")
    ensure_schema(c); allowed={"procurement","school_manager","admin"}
    if not isinstance(stages,list) or not 1<=len(stages)<=3: raise ValueError("Approval workflow must have between 1 and 3 stages.")
    clean=[]
    for i,x in enumerate(stages,1):
        role=str(x.get("role","")); label=str(x.get("label","")).strip() or ("مرحله %d"%i)
        if role not in allowed: raise ValueError("نقش تأییدکننده معتبر نیست.")
        clean.append((i,role,label[:80]))
    if len({x[1] for x in clean})!=len(clean): raise ValueError("نقش تکراری در مراحل تأیید مجاز نیست.")
    if c.execute("SELECT COUNT(*) FROM purchase_requests WHERE status NOT IN ('تأیید شده','رد شده','سفارش صادر شد','تحویل کامل')").fetchone()[0]: raise ValueError("تا تعیین تکلیف درخواست‌های در جریان، گردش تأیید قابل تغییر نیست.")
    c.execute("DELETE FROM purchase_approval_config"); c.executemany("INSERT INTO purchase_approval_config(stage_no,required_role,label) VALUES(?,?,?)",clean)
    _audit(c,user,"تنظیم گردش تأیید خرید",str(clean))

def add_document(c, auth, user, parent_type, parent_id, original_name, data_b64):
    if not (auth.allowed(user,"purchases.create") or auth.allowed(user,"purchases.quotes")):
        raise PermissionError("برای پیوست اسناد خرید مجوز تدارکات لازم است.")
    ensure_schema(c)
    if parent_type not in ("request","quote","order","receipt"): raise ValueError("نوع سند معتبر نیست.")
    name=Path(str(original_name or "")).name.strip()
    ext=Path(name).suffix.lower()
    allowed={".pdf":"application/pdf",".png":"image/png",".jpg":"image/jpeg",".jpeg":"image/jpeg",".webp":"image/webp",".docx":"application/vnd.openxmlformats-officedocument.wordprocessingml.document",".xlsx":"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}
    if not name or ext not in allowed: raise ValueError("فقط PDF، تصویر JPG/PNG/WEBP و فایل DOCX/XLSX مجاز است.")
    try: raw=base64.b64decode(str(data_b64).split(",")[-1],validate=True)
    except (binascii.Error,ValueError): raise ValueError("محتوای فایل معتبر نیست.")
    if not raw or len(raw)>12*1024*1024: raise ValueError("حجم فایل باید حداکثر ۱۲ مگابایت باشد.")
    signatures={".pdf":raw.startswith(b"%PDF-"),".png":raw.startswith(b"\x89PNG\r\n\x1a\n"),".jpg":raw.startswith(b"\xff\xd8\xff"),".jpeg":raw.startswith(b"\xff\xd8\xff"),".webp":len(raw)>12 and raw[:4]==b"RIFF" and raw[8:12]==b"WEBP", ".docx":raw.startswith(b"PK\x03\x04"),".xlsx":raw.startswith(b"PK\x03\x04")}
    if not signatures.get(ext,False): raise ValueError("محتوای فایل با پسوند آن مطابقت ندارد.")
    tables={"request":"purchase_requests","quote":"purchase_quotes","order":"purchase_orders","receipt":"goods_receipts"}
    if not c.execute("SELECT 1 FROM "+tables[parent_type]+" WHERE id=?",(int(parent_id),)).fetchone(): raise ValueError("رکورد مقصد برای پیوست پیدا نشد.")
    db_path=c.execute("PRAGMA database_list").fetchone()[2]
    if not db_path or db_path==":memory:": raise ValueError("مسیر ذخیره‌سازی پایگاه داده مشخص نیست.")
    folder=Path(db_path).resolve().parent/"purchase_documents"; folder.mkdir(mode=0o700,parents=True,exist_ok=True); folder.chmod(0o700)
    stored=uuid.uuid4().hex+ext; target=folder/stored
    target.write_bytes(raw); target.chmod(0o600)
    try:
        c.execute("INSERT INTO purchase_documents(parent_type,parent_id,original_name,stored_name,mime_type,size_bytes,uploaded_by) VALUES(?,?,?,?,?,?,?)",(parent_type,int(parent_id),name,stored,allowed[ext],len(raw),user.get("username","")))
    except Exception:
        target.unlink(missing_ok=True); raise
    _audit(c,user,"پیوست سند خرید",f"{parent_type}:{parent_id}:{name}")

def open_document(c, auth, user, document_id):
    _need(auth,user,"purchases.read"); row=c.execute("SELECT stored_name,original_name FROM purchase_documents WHERE id=?",(int(document_id),)).fetchone()
    if not row: raise ValueError("سند پیدا نشد.")
    db_path=c.execute("PRAGMA database_list").fetchone()[2]; path=Path(db_path).resolve().parent/"purchase_documents"/row[0]
    if not path.is_file() or path.parent.resolve()!=(Path(db_path).resolve().parent/"purchase_documents").resolve(): raise ValueError("فایل پیوست در دسترس نیست.")
    return path,row[1]
