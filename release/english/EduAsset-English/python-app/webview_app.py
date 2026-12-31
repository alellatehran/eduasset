#!/usr/bin/env python3
"""EduAsset desktop shell using the approved HTML reference in WebKitGTK."""
import json, sqlite3, sys, base64, shutil, os, datetime, hashlib, uuid, mimetypes, tempfile, zipfile, time
from pathlib import Path
import gi
gi.require_version('Gtk','3.0')
gi.require_version('Gdk','3.0')
gi.require_version('WebKit2','4.1')
from gi.repository import Gtk, WebKit2, Gdk, GLib, GLib
import auth, procurement
ROOT=Path(__file__).resolve().parents[1]
DB=ROOT/'data'/'eduasset.sqlite'
HTML=ROOT/'python-app'/'ui'/'eduasset.html'
KEY='eduasset_full_v5'
BACKUP_DATA_DIRS=('attachments','purchase_documents','signatures','receipts')

def create_backup_bundle(target):
    target=Path(target); target.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='eduasset-backup-') as tmp:
        dbcopy=Path(tmp)/'eduasset.sqlite'
        src=sqlite3.connect(DB,timeout=20)
        try:
            dest=sqlite3.connect(dbcopy)
            try:
                src.backup(dest); check=dest.execute('PRAGMA integrity_check').fetchone()[0]
            finally: dest.close()
        finally: src.close()
        if check!='ok': raise RuntimeError('Backup database integrity check failed: '+str(check))
        with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
            z.write(dbcopy,'database/eduasset.sqlite')
            for name in BACKUP_DATA_DIRS:
                folder=ROOT/'data'/name
                if folder.is_dir():
                    for f in folder.rglob('*'):
                        if f.is_file() and not f.is_symlink(): z.write(f,(Path('data')/name/f.relative_to(folder)).as_posix())
            z.writestr('BACKUP-MANIFEST.txt','EduAsset full backup\nSQLite database and external document stores.\n')
    target.chmod(0o600); return target

def extract_backup_bundle(source, staging):
    source=Path(source); staging=Path(staging); staging.mkdir(parents=True,exist_ok=True)
    if zipfile.is_zipfile(source):
        with zipfile.ZipFile(source) as z:
            root=staging.resolve()
            for info in z.infolist():
                dest=(staging/info.filename).resolve()
                if dest!=root and root not in dest.parents: raise RuntimeError('Backup contains an unsafe path.')
            z.extractall(staging)
        dbfile=staging/'database'/'eduasset.sqlite'
        if not dbfile.is_file(): raise RuntimeError('Backup archive does not contain its database.')
        return dbfile,staging/'data'
    return source,None

def conn():
    c=sqlite3.connect(DB, timeout=10)
    c.execute('PRAGMA busy_timeout=10000')
    return c

def ensure_extended_schema(c):
    cols={r[1] for r in c.execute('PRAGMA table_info(locations)')}
    for name,decl in [('parent_id','INTEGER REFERENCES locations(id)'),('location_type',"TEXT NOT NULL DEFAULT 'Location'"),('code',"TEXT DEFAULT ''")]:
        if name not in cols: c.execute(f'ALTER TABLE locations ADD COLUMN {name} {decl}')
    c.execute("CREATE TABLE IF NOT EXISTS spare_part_movements(id INTEGER PRIMARY KEY,part_id INTEGER NOT NULL REFERENCES spare_parts(id),movement_type TEXT NOT NULL,quantity REAL NOT NULL,balance_after REAL NOT NULL,reference TEXT DEFAULT '',note TEXT DEFAULT '',created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
    c.execute('CREATE INDEX IF NOT EXISTS idx_part_movements_part_date ON spare_part_movements(part_id,created_at)')
    c.execute("CREATE TABLE IF NOT EXISTS inspection_check_results(id INTEGER PRIMARY KEY,inspection_id INTEGER NOT NULL REFERENCES inspections(id) ON DELETE CASCADE,item_text TEXT NOT NULL,result TEXT NOT NULL,note TEXT DEFAULT '')")

def state_from_database(c):
    equipment=[]
    rows=c.execute('''SELECT a.id,a.asset_code,a.name,COALESCE(cat.name,''),COALESCE(loc.name,''),a.assigned_to,a.status,a.condition,a.serial_number,a.purchase_price,a.purchase_date,a.warranty_expiry,a.tag_code,a.expected_life_months FROM assets a LEFT JOIN categories cat ON cat.id=a.category_id LEFT JOIN locations loc ON loc.id=a.location_id WHERE a.archived=0 ORDER BY a.id DESC''').fetchall()
    for r in rows:
        equipment.append({'id':r[0],'code':r[1],'name':r[2],'cat':r[3] or 'Other','loc':r[4] or '—','holder':r[5] or '—','status':r[6] or 'Active','health':r[7] or 'Good','serial':r[8] or '', 'value':float(r[9] or 0),'purchaseDate':r[10] or '', 'warranty':r[11] or '', 'tagCode':r[12] or r[1],'expectedLifeMonths':r[13] or 0})
    transfers=[]
    for r in c.execute('''SELECT t.id,t.asset_id,COALESCE(a.name,''),t.from_location,t.to_location,t.requested_assignee,t.reason,t.status,t.requested_at FROM asset_transfer_requests t LEFT JOIN assets a ON a.id=t.asset_id ORDER BY t.id DESC'''):
        status={'pending':'در انتظار','approved':'تأیید شده','rejected':'رد شده'}.get(r[7],r[7])
        transfers.append({'id':r[0],'eqId':r[1],'eqName':r[2],'fromLoc':r[3],'toLoc':r[4],'toHolder':r[5],'reason':r[6],'status':status,'date':(r[8] or '')[:10]})
    repairs=[]
    for r in c.execute('''SELECT m.id,m.asset_id,COALESCE(a.name,''),m.description,m.performed_by,m.cost,m.work_date FROM maintenance m LEFT JOIN assets a ON a.id=m.asset_id ORDER BY m.id DESC'''):
        repairs.append({'id':r[0],'eqId':r[1],'eqName':r[2],'desc':r[3],'tech':r[4],'cost':float(r[5] or 0),'date':r[6] or '', 'status':'تکمیل شده'})
    work=[]
    for r in c.execute('''SELECT w.id,w.asset_id,COALESCE(a.name,''),w.title,w.priority,w.requested_by,w.status,w.created_at FROM work_orders w LEFT JOIN assets a ON a.id=w.asset_id ORDER BY w.id DESC'''):
        status={'جدید':'باز','در انتظار':'باز','در حال انجام':'در حال انجام','تکمیل شده':'بسته','بسته':'بسته'}.get(r[6],r[6])
        work.append({'id':r[0],'eqId':r[1],'eqName':r[2],'title':r[3],'priority':r[4],'requester':r[5],'status':status,'date':(r[7] or '')[:10]})
    services=[]
    for r in c.execute('''SELECT p.id,p.asset_id,COALESCE(a.name,''),p.title,p.next_due,p.active,p.interval_days,p.last_done FROM preventive_plans p LEFT JOIN assets a ON a.id=p.asset_id ORDER BY p.next_due'''):
        services.append({'id':r[0],'eqId':r[1],'eqName':r[2],'type':r[3],'dueDate':r[4],'status':('Inactive' if not r[5] else ('انجام شده' if r[7] and r[7] == datetime.date.today().isoformat() else ('سررسید شده' if r[4] and r[4] < datetime.date.today().isoformat() else 'پیش‌رو'))),'intervalDays':r[6],'lastDone':r[7] or ''})
    loans=[]
    for r in c.execute('''SELECT l.id,l.asset_id,a.name,l.borrower_type,l.borrower_name,l.borrower_code,l.purpose,l.checkout_at,l.due_date,l.returned_at,l.condition_out,l.condition_in,l.status,l.signed_by,l.photo_path FROM asset_loans l JOIN assets a ON a.id=l.asset_id ORDER BY l.id DESC'''):
        loans.append({'id':r[0],'assetId':r[1],'assetName':r[2],'borrowerType':r[3],'borrower':r[4],'borrowerCode':r[5],'purpose':r[6],'checkout':r[7],'due':r[8],'returned':r[9],'conditionOut':r[10],'conditionIn':r[11],'status':r[12],'signedBy':r[13],'photo':r[14]})
    reservations=[]
    for r in c.execute('''SELECT r.id,r.asset_id,a.name,r.reserved_for,r.start_at,r.end_at,r.purpose,r.status,r.created_by FROM asset_reservations r JOIN assets a ON a.id=r.asset_id ORDER BY r.start_at DESC'''):
        reservations.append({'id':r[0],'assetId':r[1],'assetName':r[2],'reservedFor':r[3],'start':r[4],'end':r[5],'purpose':r[6],'status':r[7],'createdBy':r[8]})
    inspections=[]
    for r in c.execute('''SELECT i.id,i.asset_id,a.name,i.inspected_by,i.inspection_date,i.overall_result,i.notes,i.next_due FROM inspections i JOIN assets a ON a.id=i.asset_id ORDER BY i.inspection_date DESC'''):
        inspections.append({'id':r[0],'assetId':r[1],'assetName':r[2],'inspector':r[3],'date':r[4],'result':r[5],'notes':r[6],'nextDue':r[7]})
    templates=[]
    for t in c.execute('SELECT id,name FROM inspection_templates WHERE active=1 ORDER BY name'):
        templates.append({'id':t[0],'name':t[1],'items':[x[0] for x in c.execute('SELECT item_text FROM inspection_template_items WHERE template_id=? ORDER BY sort_order,id',(t[0],))]})
    stock_movements=[]
    for r in c.execute('SELECT m.id,m.part_id,p.name,m.movement_type,m.quantity,m.balance_after,m.created_at,m.note FROM spare_part_movements m JOIN spare_parts p ON p.id=m.part_id ORDER BY m.id DESC LIMIT 200'):
        stock_movements.append({'id':r[0],'partId':r[1],'partName':r[2],'delta':(r[4] if r[3]=='Sign In' else -r[4]),'balance':r[5],'date':r[6],'note':r[7]})
    parts=[]
    for r in c.execute('SELECT id,part_code,name,unit,quantity,min_quantity,unit_cost,location,supplier FROM spare_parts ORDER BY name'):
        parts.append({'id':r[0],'code':r[1],'name':r[2],'unit':r[3],'quantity':r[4],'minimum':r[5],'unitCost':r[6],'location':r[7],'supplier':r[8]})
    units=[]
    for r in c.execute('SELECT id,parent_id,unit_type,name,code,academic_year FROM educational_units ORDER BY name'):
        units.append({'id':r[0],'parentId':r[1],'type':r[2],'name':r[3],'code':r[4],'year':r[5]})
    links=[]
    for r in c.execute('SELECT id,asset_id,unit_id,relationship,quantity FROM asset_unit_links ORDER BY id DESC'):
        links.append({'id':r[0],'assetId':r[1],'unitId':r[2],'relationship':r[3],'quantity':r[4]})
    locations=[{'id':r[0],'parentId':r[1],'type':r[2] or 'Location','name':r[3],'code':r[4] or ''} for r in c.execute('SELECT id,parent_id,location_type,name,code FROM locations ORDER BY parent_id,name')]
    inventory={}; inventory_completed=''
    session=c.execute("SELECT id,status,closed_at FROM inventory_counts ORDER BY id DESC LIMIT 1").fetchone()
    if session:
        for r in c.execute('SELECT asset_id,scan_code,result FROM inventory_count_items WHERE count_id=?',(session[0],)):
            inventory[int(r[0])]={'checked':r[2] in ('matched','mismatch'),'observedLoc':r[1] or ''}
        if session[1]=='closed': inventory_completed=session[2] or ''
    requirements=[]
    for r in c.execute('SELECT id,unit_id,asset_name,required_quantity,priority,notes FROM unit_asset_requirements ORDER BY id DESC'):
        requirements.append({'id':r[0],'unitId':r[1],'assetName':r[2],'required':r[3],'priority':r[4],'notes':r[5]})
    lifecycle_costs=[{'id':r[0],'assetId':r[1],'assetName':r[2],'type':r[3],'amount':float(r[4] or 0),'date':r[5] or '', 'description':r[6] or ''} for r in c.execute('SELECT x.id,x.asset_id,a.name,x.cost_type,x.amount,x.cost_date,x.description FROM lifecycle_costs x JOIN assets a ON a.id=x.asset_id ORDER BY x.cost_date DESC,x.id DESC LIMIT 2000')]
    audit_events=[{'id':r[0],'user':r[1],'action':r[2],'detail':r[3],'date':r[4]} for r in c.execute('SELECT id,user,action,detail,created_at FROM activity ORDER BY id DESC LIMIT 500')]
    for r in c.execute('SELECT id,user,action,snapshot,created_at FROM asset_history ORDER BY id DESC LIMIT 300'):
        audit_events.append({'id':1000000000+int(r[0]),'user':r[1],'action':r[2],'detail':r[3],'date':r[4]})
    for r in c.execute('SELECT id,username,event,detail,created_at FROM auth_events ORDER BY id DESC LIMIT 200'):
        auth_labels={'login_success':'Successful Login','successful login':'Successful Login','login_denied':'Login Denied','login_failed':'Login Failed','permission_denied':'Permission Denied','first_admin_created':'Initial Administrator Created','user_created':'User Created','user_enabled':'User Enabled','user_disabled':'User Disabled','logout':'Logout'}
        event=str(r[2] or '').strip()
        event_label=auth_labels.get(event.lower(),event.replace('_',' ').strip().title() or 'Authentication Event')
        audit_events.append({'id':2000000000+int(r[0]),'user':r[1],'action':'Authentication: '+event_label,'detail':r[3],'date':r[4]})
    audit_events.sort(key=lambda x:x.get('date') or '',reverse=True)
    audit_events=audit_events[:700]
    asset_docs=[{'id':r[0],'assetId':r[1],'fileName':r[2],'mimeType':r[3],'filePath':r[4],'fileSize':r[5],'uploadedBy':r[6],'createdAt':r[7]} for r in c.execute('SELECT id,asset_id,file_name,mime_type,file_path,file_size,uploaded_by,created_at FROM asset_attachments ORDER BY id DESC LIMIT 1000')]
    return {'equipment':equipment,'transfers':transfers,'repairs':repairs,'workOrders':work,'services':services,'inventory':inventory,'inventoryCompletedAt':inventory_completed,'loans':loans,'reservations':reservations,'inspections':inspections,'parts':parts,'inspectionTemplates':templates,'stockMovements':stock_movements,'units':units,'assetLinks':links,'requirements':requirements,'locations':locations,'auditEvents':audit_events,'assetDocs':asset_docs,'lifecycleCosts':lifecycle_costs}

def ensure_native_usd_currency(c):
    """One-time migration for legacy English installations; no runtime FX conversion."""
    rate=2931000.0
    c.execute('CREATE TABLE IF NOT EXISTS eduasset_migrations (migration_id TEXT PRIMARY KEY, applied_at TEXT NOT NULL, details TEXT NOT NULL)')
    def applied(key):
        return c.execute('SELECT 1 FROM eduasset_migrations WHERE migration_id=?',(key,)).fetchone() is not None
    def mark(key,details):
        c.execute('INSERT OR IGNORE INTO eduasset_migrations(migration_id,applied_at,details) VALUES(?,?,?)',(key,datetime.datetime.now().isoformat(timespec='seconds'),details))
    if not applied('english_native_usd_v1'):
        money={'assets':['purchase_price'],'lifecycle_costs':['amount'],'maintenance':['cost'],'purchase_budgets':['limit_amount'],'purchase_order_items':['unit_price'],'purchase_orders':['total_amount'],'purchase_quotes':['total_amount'],'purchase_request_items':['estimated_unit_price'],'purchase_requests':['estimated_total'],'spare_parts':['unit_cost'],'work_order_parts':['cost'],'work_orders':['labor_cost','parts_cost']}
        for table,columns in money.items():
            present={r[1] for r in c.execute(f'PRAGMA table_info("{table}")')}
            for column in columns:
                if column in present:c.execute(f'UPDATE "{table}" SET "{column}"=ROUND(COALESCE("{column}",0)/?,2) WHERE "{column}" IS NOT NULL',(rate,))
        mark('english_native_usd_v1',f'Legacy database monetary columns converted once to USD at {rate} IRR/USD.')
    if not applied('english_native_usd_state_v1'):
        row=c.execute('SELECT payload_json FROM desktop_ui_state WHERE id=1').fetchone()
        if row:
            data=json.loads(row[0])
            for key,field in [('equipment','value'),('repairs','cost'),('lifecycleCosts','amount'),('parts','unitCost')]:
                for item in data.get(key,[]) if isinstance(data.get(key,[]),list) else []:
                    if item.get(field) is not None:item[field]=round(float(item[field] or 0)/rate,2)
            c.execute('UPDATE desktop_ui_state SET payload_json=?,updated_at=CURRENT_TIMESTAMP WHERE id=1',(json.dumps(data,ensure_ascii=False),))
            # Keep relational monetary columns aligned with the UI state snapshot, which is
            # the state retained by the application across upgrades.
            for item in data.get('equipment',[]):
                if item.get('code'):c.execute('UPDATE assets SET purchase_price=? WHERE asset_code=?',(float(item.get('value') or 0),str(item['code'])))
            for item in data.get('repairs',[]):
                if item.get('id'):c.execute('UPDATE maintenance SET cost=? WHERE id=?',(float(item.get('cost') or 0),int(item['id'])))
            for item in data.get('lifecycleCosts',[]):
                if item.get('id'):c.execute('UPDATE lifecycle_costs SET amount=? WHERE id=?',(float(item.get('amount') or 0),int(item['id'])))
            for item in data.get('parts',[]):
                if item.get('id'):c.execute('UPDATE spare_parts SET unit_cost=? WHERE id=?',(float(item.get('unitCost') or 0),int(item['id'])))
        mark('english_native_usd_state_v1','Legacy desktop UI state monetary fields converted once to native USD.')

def init_state_table():
    with conn() as c:
        ensure_extended_schema(c)
        ensure_native_usd_currency(c)
        c.execute('''CREATE TABLE IF NOT EXISTS desktop_ui_state(id INTEGER PRIMARY KEY CHECK(id=1),payload_json TEXT NOT NULL,updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)''')
        row=c.execute('SELECT payload_json FROM desktop_ui_state WHERE id=1').fetchone()
        if row:
            saved=json.loads(row[0]); fresh=state_from_database(c)
            for key,value in fresh.items():
                if key in ('auditEvents','assetDocs'): saved[key]=value
                elif key=='equipment' and isinstance(saved.get(key),list):
                    db_by_code={str(x.get('code')):x for x in value}
                    for item in saved[key]:
                        current=db_by_code.get(str(item.get('code')))
                        if current: item['expectedLifeMonths']=current.get('expectedLifeMonths',0)
                else: saved.setdefault(key,value)
            return saved
        state=state_from_database(c)
        c.execute('INSERT INTO desktop_ui_state(id,payload_json) VALUES(1,?)',(json.dumps(state,ensure_ascii=False),))
        return state

class EduAssetWeb(Gtk.Window):
    def __init__(self):
        self.language='en'
        super().__init__(title='EduAsset | Educational Asset Management System')
        self.set_default_size(1440,900); self.set_position(Gtk.WindowPosition.CENTER)
        self.connect('destroy',Gtk.main_quit)
        self.state=init_state_table()
        self.current_user=self.login_gate()
        if not self.current_user: raise SystemExit(0)
        self.auto_backup()
        self.manager=WebKit2.UserContentManager()
        self.manager.register_script_message_handler('eduasset')
        self.manager.connect('script-message-received::eduasset',self.on_state_message)
        state_json=json.dumps(json.dumps(auth.state_for_user(self.state,self.current_user),ensure_ascii=False))
        identity_json=json.dumps({'username':self.current_user.get('username',''),'display_name':self.current_user.get('display_name',''),'role_label':auth.ROLES.get(self.current_user.get('role'),{}).get('label',self.current_user.get('role',''))},ensure_ascii=False)
        all_permissions=set(auth.STATE_READ_PERMISSIONS.values())|set(auth.STATE_WRITE_PERMISSIONS.values())|{permission for role in auth.ROLES.values() for permission in role['permissions'] if permission!='*'}|{'purchases.read','purchases.create','purchases.quotes','purchases.orders','purchases.receive','approvals.write','vendors.write','assets.finance.write'}
        access_json=json.dumps({perm:auth.allowed(self.current_user,perm) for perm in sorted(all_permissions)}|{'__admin__':self.current_user.get('role')=='admin'},ensure_ascii=False)
        bridge=f'''(function(){{window.EDUASSET_ACCESS={access_json};window.EDUASSET_USER={json.dumps(json.loads(identity_json),ensure_ascii=False)};window.EDUASSET_SUPPRESS_SYNC=true;const original=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){{original.call(this,k,v);if(k==={json.dumps(KEY)}&&!window.EDUASSET_SUPPRESS_SYNC&&window.webkit&&window.webkit.messageHandlers&&window.webkit.messageHandlers.eduasset)window.webkit.messageHandlers.eduasset.postMessage(String(v));}};try{{localStorage.setItem({json.dumps(KEY)},{state_json});}}catch(e){{}}window.EDUASSET_SUPPRESS_SYNC=false;}})();'''
        script=WebKit2.UserScript.new(bridge,WebKit2.UserContentInjectedFrames.ALL_FRAMES,WebKit2.UserScriptInjectionTime.START,None,None)
        self.manager.add_script(script)
        self.view=WebKit2.WebView.new_with_user_content_manager(self.manager)
        settings=self.view.get_settings(); settings.set_enable_javascript(True); settings.set_enable_page_cache(True)
        self._last_activity=time.monotonic()
        self.view.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.POINTER_MOTION_MASK | Gdk.EventMask.KEY_PRESS_MASK | Gdk.EventMask.SCROLL_MASK)
        for event_name in ('button-press-event','motion-notify-event','key-press-event','scroll-event'):
            self.view.connect(event_name,self._mark_activity)
        GLib.timeout_add_seconds(30,self._check_idle_session)
        self.view.connect('load-changed',self.on_load)
        self.view.connect('load-failed',self.on_load_failed)
        self.view.connect('permission-request',self.on_permission_request)
        self.add(self.view); self.view.load_uri(HTML.as_uri()); self.show_all()
    def _mark_activity(self,widget,event):
        self._last_activity=time.monotonic()
        return False

    def _check_idle_session(self):
        # Close the authenticated desktop session after 15 minutes without input.
        if time.monotonic()-self._last_activity < 15*60:
            return GLib.SOURCE_CONTINUE
        try:
            with self._auth_conn() as c:
                c.execute('INSERT INTO auth_events(user_id,username,event,detail) VALUES(?,?,?,?)',
                          (self.current_user['id'],self.current_user['username'],'session_timeout','15 minutes of inactivity'))
        except Exception:
            pass
        self._notify('نشست قفل شد' if getattr(self,'language','fa')!='en' else 'Session Locked',
                     'به دلیل ۱۵ دقیقه عدم فعالیت، نشست بسته شد. دوباره وارد شوید.' if getattr(self,'language','fa')!='en' else 'The session was closed after 15 minutes of inactivity. Please sign in again.',True)
        self.destroy()
        return GLib.SOURCE_REMOVE

    def _ensure_lookup(self,c,table,name):
        name=(name or '').strip() or ('Other' if table=='categories' else 'Main Warehouse')
        row=c.execute(f'SELECT id FROM {table} WHERE name=?',(name,)).fetchone()
        if row:return row[0]
        cur=c.execute(f'INSERT INTO {table}(name) VALUES(?)',(name,))
        return cur.lastrowid

    def _sync_state(self,c,old,new):
        permission_by_key={'equipment':'assets.write','locations':'assets.write','units':'assets.write','assetLinks':'assets.write','requirements':'assets.write','inventory':'inventory.write','inventoryCompletedAt':'inventory.write','transfers':'transfers.write','repairs':'maintenance.write','workOrders':'workorders.write','services':'maintenance.write','loans':'loans.write','reservations':'reservations.write','inspections':'maintenance.write','parts':'parts.write','inspectionTemplates':'maintenance.write','stockMovements':'parts.write'}
        for key,permission in permission_by_key.items():
            if old.get(key)!=new.get(key) and not auth.allowed(self.current_user,permission):
                with self._auth_conn() as audit:
                    audit.execute('INSERT INTO auth_events(user_id,username,event,detail) VALUES(?,?,?,?)',(self.current_user['id'],self.current_user['username'],'permission_denied',key+':'+permission))
                raise PermissionError('Your account is not authorized to perform this operation: '+key)
        oldeq={str(x.get('code')):x for x in old.get('equipment',[])}
        neweq={str(x.get('code')):x for x in new.get('equipment',[])}
        for code,item in neweq.items():
            if not code or code=='None': continue
            cat=self._ensure_lookup(c,'categories',item.get('cat'))
            loc=self._ensure_lookup(c,'locations',item.get('loc'))
            values=(item.get('name','').strip() or 'Unnamed Asset',cat,item.get('serial',''),loc,item.get('holder',''),item.get('purchaseDate',''),float(item.get('value') or 0),item.get('health') or 'Good',item.get('status') or 'Active',item.get('warranty',''))
            row=c.execute('SELECT id FROM assets WHERE asset_code=?',(code,)).fetchone()
            if row:
                aid=row[0]
                c.execute('''UPDATE assets SET name=?,category_id=?,serial_number=?,location_id=?,assigned_to=?,purchase_date=?,purchase_price=?,condition=?,status=?,warranty_expiry=?,updated_at=CURRENT_TIMESTAMP WHERE id=?''',values+(aid,))
                item['id']=aid
            else:
                desired=int(item.get('id') or 0)
                exists=c.execute('SELECT 1 FROM assets WHERE id=?',(desired,)).fetchone() if desired>0 else None
                if desired>0 and not exists:
                    cur=c.execute('''INSERT INTO assets(id,asset_code,name,category_id,serial_number,location_id,assigned_to,purchase_date,purchase_price,condition,status,warranty_expiry) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)''',(desired,code)+values)
                    aid=desired
                else:
                    cur=c.execute('''INSERT INTO assets(asset_code,name,category_id,serial_number,location_id,assigned_to,purchase_date,purchase_price,condition,status,warranty_expiry) VALUES(?,?,?,?,?,?,?,?,?,?,?)''',(code,)+values); aid=cur.lastrowid
                item['id']=aid
            previous=oldeq.get(code)
            if previous is None:
                c.execute('INSERT INTO asset_history(asset_id,user,action,snapshot) VALUES(?,?,?,?)',(aid,self.current_user.get('display_name','Local User'),'Add Asset',json.dumps({'after':item},ensure_ascii=False)))
                c.execute('INSERT INTO activity(user,action,detail) VALUES(?,?,?)',(self.current_user.get('display_name','Local User'),'Add Asset',f'{code} | {item.get("name","")}'))
            elif previous!=item:
                c.execute('INSERT INTO asset_history(asset_id,user,action,snapshot) VALUES(?,?,?,?)',(aid,self.current_user.get('display_name','Local User'),'Edit Asset Record',json.dumps({'before':previous,'after':item},ensure_ascii=False)))
                c.execute('INSERT INTO activity(user,action,detail) VALUES(?,?,?)',(self.current_user.get('display_name','Local User'),'Edit Asset Record',f'{code} | {item.get("name","")}'))
        # Never physically delete asset history; removals from the UI archive the asset.
        for code,item in oldeq.items():
            if code not in neweq:
                c.execute('UPDATE assets SET archived=1,updated_at=CURRENT_TIMESTAMP WHERE asset_code=?',(code,))
                archived=c.execute('SELECT id,name FROM assets WHERE asset_code=?',(code,)).fetchone()
                if archived:
                    c.execute('INSERT INTO asset_history(asset_id,user,action,snapshot) VALUES(?,?,?,?)',(archived[0],self.current_user.get('display_name','Local User'),'بایگانی تجهیز',json.dumps({'code':code,'name':archived[1]},ensure_ascii=False)))
                    c.execute('INSERT INTO activity(user,action,detail) VALUES(?,?,?)',(self.current_user.get('display_name','Local User'),'بایگانی تجهیز',f'{code} | {archived[1]}'))
        # Hierarchical locations (campus/building/floor/room/workshop).
        oldloc={int(x.get('id') or 0) for x in old.get('locations',[])}
        location_map={}
        for loc in new.get('locations',[]):
            lid=int(loc.get('id') or 0); parent=int(loc.get('parentId') or 0) or None
            if lid not in oldloc:
                cur=c.execute('INSERT INTO locations(name,parent_id,location_type,code) VALUES(?,?,?,?)',(loc.get('name','').strip(),None,loc.get('type','Location'),loc.get('code','')))
                loc['id']=cur.lastrowid; location_map[lid]=cur.lastrowid
            elif lid>0:
                c.execute('UPDATE locations SET name=?,parent_id=?,location_type=?,code=? WHERE id=?',(loc.get('name','').strip(),parent,loc.get('type','Location'),loc.get('code',''),lid))
        for loc in new.get('locations',[]):
            if int(loc.get('parentId') or 0) in location_map: loc['parentId']=location_map[int(loc['parentId'])]
            if int(loc.get('id') or 0) in location_map.values(): c.execute('UPDATE locations SET parent_id=? WHERE id=?',(int(loc.get('parentId') or 0) or None,int(loc['id'])))
        # Stock changes are recorded as append-only movements.
        oldparts={int(x.get('id') or 0):x for x in old.get('parts',[])}
        for part in new.get('parts',[]):
            pid=int(part.get('id') or 0); before=oldparts.get(pid)
            if before and float(before.get('quantity') or 0)!=float(part.get('quantity') or 0):
                delta=float(part.get('quantity') or 0)-float(before.get('quantity') or 0)
                c.execute('INSERT INTO spare_part_movements(part_id,movement_type,quantity,balance_after,reference,note) VALUES(?,?,?,?,?,?)',(pid,'Sign In' if delta>0 else 'Exit',abs(delta),float(part.get('quantity') or 0),'اصلاح موجودی از رابط دسکتاپ','ثبت تغییر موجودی'))
        # Transfer requests: create, approve/reject, and record actual movements.
        oldtr={int(x.get('id') or 0):x for x in old.get('transfers',[])}
        for tr in new.get('transfers',[]):
            tid=int(tr.get('id') or 0); before=oldtr.get(tid)
            status={'در انتظار':'pending','تایید شده':'approved','Confirm شده':'approved','رد شده':'rejected'}.get(tr.get('status'),'pending')
            if before is None:
                eq=neweq.get(next((k for k,v in neweq.items() if int(v.get('id') or 0)==int(tr.get('eqId') or 0)),''),{})
                asset=c.execute('SELECT id FROM assets WHERE id=?',(int(tr.get('eqId') or 0),)).fetchone()
                if asset:
                    cur=c.execute('''INSERT INTO asset_transfer_requests(id,asset_id,from_location,to_location,requested_assignee,reason,status,requested_by) VALUES(?,?,?,?,?,?,?,?)''',(tid if tid>0 and not c.execute('SELECT 1 FROM asset_transfer_requests WHERE id=?',(tid,)).fetchone() else None,asset[0],tr.get('fromLoc',''),tr.get('toLoc',''),tr.get('toHolder',''),tr.get('reason',''),'pending','Local Operator'))
                    tr['id']=cur.lastrowid
            else:
                prev={'در انتظار':'pending','تایید شده':'approved','تایید شده':'approved','رد شده':'rejected'}.get(before.get('status'),'pending')
                if prev!=status:
                    dbrow=c.execute('SELECT asset_id,from_location,to_location,requested_assignee,status FROM asset_transfer_requests WHERE id=?',(tid,)).fetchone()
                    if dbrow:
                        c.execute('UPDATE asset_transfer_requests SET status=?,decided_by=?,decided_at=CURRENT_TIMESTAMP WHERE id=?',(status,'مدیر دارایی‌ها',tid))
                        if status=='approved' and prev=='pending':
                            aid,fr,to,ass,_=dbrow; loc=self._ensure_lookup(c,'locations',to)
                            c.execute('UPDATE assets SET location_id=?,assigned_to=?,updated_at=CURRENT_TIMESTAMP WHERE id=?',(loc,ass,aid))
                            c.execute('INSERT INTO movements(asset_id,from_location,to_location,assigned_to,moved_by,moved_at,note) VALUES(?,?,?,?,?,?,?)',(aid,fr,to,ass,'مدیر دارایی‌ها',__import__('datetime').date.today().isoformat(),'Confirm انتقال از رابط دسکتاپ'))
        # Maintenance history (append-only; a closed/open state is retained in work_type).
        oldrep={int(x.get('id') or 0) for x in old.get('repairs',[])}
        for r in new.get('repairs',[]):
            rid=int(r.get('id') or 0)
            if rid not in oldrep:
                aid=int(r.get('eqId') or 0)
                if c.execute('SELECT 1 FROM assets WHERE id=?',(aid,)).fetchone():
                    c.execute('INSERT INTO maintenance(id,asset_id,work_type,description,cost,performed_by,work_date) VALUES(?,?,?,?,?,?,?)',(rid if rid>0 and not c.execute('SELECT 1 FROM maintenance WHERE id=?',(rid,)).fetchone() else None,aid,'تعمیر - '+str(r.get('status','ثبت‌شده')),r.get('desc',''),float(r.get('cost') or 0),r.get('tech',''),r.get('date') or __import__('datetime').date.today().isoformat()))
        # Work orders: persist new orders and status transitions.
        oldwo={int(x.get('id') or 0):x for x in old.get('workOrders',[])}
        for w in new.get('workOrders',[]):
            wid=int(w.get('id') or 0); before=oldwo.get(wid)
            aid=int(w.get('eqId') or 0)
            status={'باز':'جدید','در حال انجام':'در حال انجام','بسته شده':'تکمیل شده','بسته':'تکمیل شده'}.get(w.get('status'),'جدید')
            if before is None:
                if c.execute('SELECT 1 FROM assets WHERE id=?',(aid,)).fetchone():
                    c.execute('INSERT INTO work_orders(id,asset_id,title,priority,status,requested_by,created_at) VALUES(?,?,?,?,?,?,?)',(wid if wid>0 and not c.execute('SELECT 1 FROM work_orders WHERE id=?',(wid,)).fetchone() else None,aid,w.get('title',''),w.get('priority') or 'عادی',status,w.get('requester',''),w.get('date') or __import__('datetime').date.today().isoformat()))
            elif before.get('status')!=w.get('status'):
                c.execute("UPDATE work_orders SET status=?,completed_at=CASE WHEN ?='تکمیل شده' THEN CURRENT_TIMESTAMP ELSE completed_at END WHERE id=?",(status,status,wid))
        # Preventive plans: persist new plans and mark completed services with next due date.
        oldsv={int(x.get('id') or 0):x for x in old.get('services',[])}
        for sv in new.get('services',[]):
            sid=int(sv.get('id') or 0); before=oldsv.get(sid); aid=int(sv.get('eqId') or 0)
            if before is None:
                if c.execute('SELECT 1 FROM assets WHERE id=?',(aid,)).fetchone():
                    due=sv.get('dueDate') or __import__('datetime').date.today().isoformat()
                    c.execute('INSERT INTO preventive_plans(id,asset_id,title,interval_days,next_due,assigned_to) VALUES(?,?,?,?,?,?)',(sid if sid>0 and not c.execute('SELECT 1 FROM preventive_plans WHERE id=?',(sid,)).fetchone() else None,aid,sv.get('type','سرویس دوره‌ای'),int(sv.get('intervalDays') or 90),due,''))
            elif sv.get('lastDone') and sv.get('lastDone')!=before.get('lastDone'):
                c.execute('UPDATE preventive_plans SET last_done=?,next_due=? WHERE id=?',(sv.get('lastDone'),sv.get('dueDate'),sid))
        # Inventory: save the audit as a real count session and update each item result.
        oldinv=old.get('inventory') or {}; newinv=new.get('inventory') or {}
        changed=any(oldinv.get(k)!=v for k,v in newinv.items())
        if changed:
            row=c.execute("SELECT id FROM inventory_counts WHERE title='انبارگردانی رابط دسکتاپ' AND status='open' ORDER BY id DESC LIMIT 1").fetchone()
            if row: cid=row[0]
            else:
                cid=c.execute("INSERT INTO inventory_counts(title,created_by) VALUES('انبارگردانی رابط دسکتاپ','Local Operator')").lastrowid
            for key,val in newinv.items():
                try: aid=int(key)
                except: continue
                if not c.execute('SELECT 1 FROM assets WHERE id=?',(aid,)).fetchone(): continue
                asset=c.execute('SELECT location_id,assigned_to FROM assets WHERE id=?',(aid,)).fetchone()
                locrow=c.execute('SELECT name FROM locations WHERE id=?',(asset[0],)).fetchone(); expected=locrow[0] if locrow else ''
                result='matched' if val.get('checked') and (val.get('observedLoc') or expected)==expected else ('mismatch' if val.get('checked') else 'pending')
                c.execute('''INSERT INTO inventory_count_items(count_id,asset_id,expected_location,expected_assignee,scan_code,result,scanned_by,scanned_at) VALUES(?,?,?,?,?,?,?,CURRENT_TIMESTAMP) ON CONFLICT(count_id,asset_id) DO UPDATE SET result=excluded.result,scan_code=excluded.scan_code,scanned_at=excluded.scanned_at''',(cid,aid,expected,asset[1] or '',str(val.get('observedLoc') or ''),result,'Local Operator'))
        if new.get('inventoryCompletedAt') and new.get('inventoryCompletedAt') != old.get('inventoryCompletedAt'):
            c.execute("UPDATE inventory_count_items SET result='not_found',scanned_at=CURRENT_TIMESTAMP WHERE result='pending' AND count_id IN (SELECT id FROM inventory_counts WHERE title='انبارگردانی رابط دسکتاپ' AND status='open')")
            c.execute("UPDATE inventory_counts SET status='closed',closed_at=CURRENT_TIMESTAMP WHERE title='انبارگردانی رابط دسکتاپ' AND status='open'")
        # Equipment loans: persist new checkouts and return/status transitions.
        oldlo={int(x.get('id') or 0):x for x in old.get('loans',[])}
        for x in new.get('loans',[]):
            xid=int(x.get('id') or 0); before=oldlo.get(xid); aid=int(x.get('assetId') or 0)
            if before is None and c.execute('SELECT 1 FROM assets WHERE id=?',(aid,)).fetchone():
                active_loan=c.execute("SELECT 1 FROM asset_loans WHERE asset_id=? AND status='امانت' LIMIT 1",(aid,)).fetchone()
                if active_loan: raise ValueError('این تجهیز در حال حاضر به فرد دیگری امانت داده شده است')
                sig_path=''
                data=x.get('signatureData','')
                if data.startswith('data:image/png;base64,'):
                    raw_sig=base64.b64decode(data.split(',',1)[1],validate=True)
                    if len(raw_sig)>1024*1024 or not raw_sig.startswith(b'\x89PNG\r\n\x1a\n'): raise ValueError('امضای دیجیتال معتبر نیست')
                    sig_dir=ROOT/'data'/'signatures'; sig_dir.mkdir(parents=True,exist_ok=True)
                    sig_file=sig_dir/f'loan-{aid}-{len(list(sig_dir.glob("*.png")))+1}.png'; sig_file.write_bytes(raw_sig); sig_path=str(sig_file.relative_to(ROOT))
                cur=c.execute('''INSERT INTO asset_loans(asset_id,borrower_type,borrower_name,borrower_code,purpose,due_date,condition_out,signed_by,signature_data,status,notes) VALUES(?,?,?,?,?,?,?,?,?,?,?)''',(aid,x.get('borrowerType','کارمند'),x.get('borrower',''),x.get('borrowerCode',''),x.get('purpose',''),x.get('due',''),x.get('conditionOut','Good'),x.get('signedBy',''),sig_path,'امانت',x.get('notes','')))
                x['id']=cur.lastrowid
            elif before and before.get('status')!=x.get('status'):
                if x.get('status') in ('بازگشته','عودت‌شده','عودت شده'):
                    c.execute("UPDATE asset_loans SET status='بازگشته',returned_at=CURRENT_TIMESTAMP,condition_in=? WHERE id=?",(x.get('conditionIn','Good'),xid))
                elif x.get('status') in ('لغو شده','لغوشده'):
                    c.execute("UPDATE asset_loans SET status='لغو شده' WHERE id=?",(xid,))
        # Reservations: reject overlapping active reservations for the same asset.
        oldrs={int(x.get('id') or 0):x for x in old.get('reservations',[])}
        for x in new.get('reservations',[]):
            xid=int(x.get('id') or 0); before=oldrs.get(xid); aid=int(x.get('assetId') or 0)
            if before is None and c.execute('SELECT 1 FROM assets WHERE id=?',(aid,)).fetchone():
                overlap=c.execute("SELECT 1 FROM asset_reservations WHERE asset_id=? AND status NOT IN ('لغو شده','رد شده') AND start_at < ? AND end_at > ?",(aid,x.get('end',''),x.get('start',''))).fetchone()
                if overlap: raise ValueError('این تجهیز در بازه انتخابی قبلاً رزرو شده است')
                cur=c.execute('INSERT INTO asset_reservations(asset_id,reserved_for,start_at,end_at,purpose,status,created_by) VALUES(?,?,?,?,?,?,?)',(aid,x.get('reservedFor',''),x.get('start',''),x.get('end',''),x.get('purpose',''),'رزرو',x.get('createdBy','Local Operator'))); x['id']=cur.lastrowid
            elif before and before.get('status')!=x.get('status'):
                c.execute('UPDATE asset_reservations SET status=? WHERE id=?',(x.get('status','رزرو'),xid))
        # Safety inspections and calibration results.
        oldins={int(x.get('id') or 0) for x in old.get('inspections',[])}
        for x in new.get('inspections',[]):
            xid=int(x.get('id') or 0); aid=int(x.get('assetId') or 0)
            if xid not in oldins and c.execute('SELECT 1 FROM assets WHERE id=?',(aid,)).fetchone():
                c.execute('INSERT INTO inspections(asset_id,template_id,inspected_by,inspection_date,overall_result,notes,next_due) VALUES(?,?,?,?,?,?,?)',(aid,x.get('templateId'),x.get('inspector',''),x.get('date',''),x.get('result','قبول'),x.get('notes',''),x.get('nextDue','')))
                x['id']=c.execute('SELECT last_insert_rowid()').fetchone()[0]
                for answer in x.get('checklist',[]):
                    c.execute('INSERT INTO inspection_check_results(inspection_id,item_text,result) VALUES(?,?,?)',(x['id'],answer.get('item',''),answer.get('answer','ثبت‌نشده')))
        # Persist inspection form templates without overwriting existing records.
        oldtpl={int(x.get('id') or 0) for x in old.get('inspectionTemplates',[])}
        for t in new.get('inspectionTemplates',[]):
            tid=int(t.get('id') or 0)
            if tid not in oldtpl:
                cur=c.execute('INSERT INTO inspection_templates(name,frequency_days,active) VALUES(?,?,1)',(t.get('name','الگوی بازرسی'),int(t.get('frequencyDays') or 90)))
                t['id']=cur.lastrowid
                c.executemany('INSERT INTO inspection_template_items(template_id,item_text,required,sort_order) VALUES(?,?,1,?)',[(t['id'],item,i) for i,item in enumerate(t.get('items',[]),1)])
        # New spare parts are created here; existing quantities are tracked in an immutable movement ledger.
        oldparts={int(x.get('id') or 0):x for x in old.get('parts',[])}
        for x in new.get('parts',[]):
            xid=int(x.get('id') or 0)
            if xid not in oldparts:
                cur=c.execute('INSERT INTO spare_parts(part_code,name,unit,quantity,min_quantity,unit_cost,location,supplier) VALUES(?,?,?,?,?,?,?,?)',(x.get('code',''),x.get('name',''),x.get('unit','عدد'),float(x.get('quantity') or 0),float(x.get('minimum') or 0),int(x.get('unitCost') or 0),x.get('location',''),x.get('supplier',''))); x['id']=cur.lastrowid
            else:
                prev=oldparts[xid]; before=float(prev.get('quantity') or 0); after=float(x.get('quantity') or 0); delta=round(after-before,4)
                if delta:
                    c.execute('INSERT INTO spare_part_movements(part_id,movement_type,quantity,balance_after,reference,note) VALUES(?,?,?,?,?,?)',(xid,'Sign In' if delta>0 else 'Exit',abs(delta),after,'desktop-ui','ثبت خودکار تغییر موجودی'))
                c.execute('UPDATE spare_parts SET quantity=?,min_quantity=?,unit_cost=?,location=?,supplier=? WHERE id=?',(after,float(x.get('minimum') or 0),int(x.get('unitCost') or 0),x.get('location',''),x.get('supplier',''),xid))
        # Educational units and asset-to-class/workshop links.
        oldunits={int(x.get('id') or 0) for x in old.get('units',[])}
        unit_id_map={}
        for x in new.get('units',[]):
            xid=int(x.get('id') or 0)
            if xid not in oldunits:
                cur=c.execute('INSERT INTO educational_units(unit_type,name,code,academic_year) VALUES(?,?,?,?)',(x.get('type','کلاس'),x.get('name',''),x.get('code',''),x.get('year','')))
                x['id']=cur.lastrowid
                unit_id_map[xid]=cur.lastrowid
        oldlinks={(int(x.get('assetId') or 0),int(x.get('unitId') or 0)) for x in old.get('assetLinks',[])}
        for x in new.get('assetLinks',[]):
            raw_unit=int(x.get('unitId') or 0)
            if raw_unit in unit_id_map: x['unitId']=unit_id_map[raw_unit]
            key=(int(x.get('assetId') or 0),int(x.get('unitId') or 0))
            if key not in oldlinks and all(key) and c.execute('SELECT 1 FROM assets WHERE id=?',(key[0],)).fetchone() and c.execute('SELECT 1 FROM educational_units WHERE id=?',(key[1],)).fetchone():
                c.execute('INSERT OR IGNORE INTO asset_unit_links(asset_id,unit_id,relationship,quantity) VALUES(?,?,?,?)',(key[0],key[1],x.get('relationship','مستقر'),int(x.get('quantity') or 1)))
        oldreq={int(x.get('id') or 0) for x in old.get('requirements',[])}
        for x in new.get('requirements',[]):
            xid=int(x.get('id') or 0)
            raw_unit=int(x.get('unitId') or 0)
            if raw_unit in unit_id_map: x['unitId']=unit_id_map[raw_unit]
            if xid not in oldreq and int(x.get('unitId') or 0):
                c.execute('INSERT OR IGNORE INTO unit_asset_requirements(unit_id,asset_name,required_quantity,priority,notes) VALUES(?,?,?,?,?)',(int(x['unitId']),x.get('assetName',''),int(x.get('required') or 1),x.get('priority','عادی'),x.get('notes','')))
        # Keep a lightweight audit trail for every persisted UI state change.
        c.execute('INSERT INTO activity(user,action,detail) VALUES(?,?,?)',(self.current_user.get('display_name','Local User') if getattr(self,'current_user',None) else 'Local User','همگام‌سازی رابط دسکتاپ','Save Changes رابط به جداول اصلی'))

    def _run_equipment_print(self):
        try:
            settings=Gtk.PrintSettings.new()
            settings.set_orientation(Gtk.PageOrientation.LANDSCAPE)
            paper=Gtk.PaperSize.new('iso_a4')
            settings.set_paper_size(paper)
            page_setup=Gtk.PageSetup.new()
            page_setup.set_paper_size(paper)
            page_setup.set_orientation(Gtk.PageOrientation.LANDSCAPE)
            operation=WebKit2.PrintOperation.new(self.view)
            operation.set_print_settings(settings)
            operation.set_page_setup(page_setup)
            operation.run_dialog(self)
        except Exception as exc:
            self._notify('Print Failed',str(exc),True)
        return GLib.SOURCE_REMOVE

    def on_state_message(self,manager,result):
        try:
            raw=result.get_js_value().to_string(); obj=json.loads(raw)
            with self._auth_conn() as session_db: session_valid=auth.session_is_valid(session_db,self.current_user)
            if not session_valid:
                self._notify('Session Ended','Your account was disabled or its role changed. Please sign in again.',True)
                self.destroy(); return
            if isinstance(obj,dict) and obj.get('action')=='print_equipment_report':
                if not auth.allowed(self.current_user,'reports.read'):
                    self._notify('Access Denied','Your account cannot print reports.',True); return
                # Defer printing until WebKit has returned from the JS bridge and
                # completed layout of the dynamically-created report section.
                GLib.timeout_add(450, self._run_equipment_print)
                return
            if isinstance(obj,dict) and obj.get('action')=='save_csv':
                filename=str(obj.get('filename') or 'EduAsset-Export.csv')
                if not filename.lower().endswith('.csv'): filename += '.csv'
                dialog=Gtk.FileChooserDialog(title='Save CSV File',parent=self,action=Gtk.FileChooserAction.SAVE)
                dialog.add_buttons('Cancel',Gtk.ResponseType.CANCEL,'Save',Gtk.ResponseType.ACCEPT)
                dialog.set_current_name(filename)
                dialog.set_do_overwrite_confirmation(True)
                filt=Gtk.FileFilter(); filt.set_name('CSV files (*.csv)'); filt.add_pattern('*.csv'); dialog.add_filter(filt)
                response=dialog.run(); target=dialog.get_filename() if response==Gtk.ResponseType.ACCEPT else None; dialog.destroy()
                if not target: return
                try:
                    target_path=Path(target)
                    if target_path.suffix.lower()!='.csv': target_path=target_path.with_name(target_path.name+'.csv')
                    target_path.write_text(str(obj.get('content') or ''),encoding='utf-8-sig')
                    self._notify('File Saved',f'CSV file saved to:\n{target_path}')
                except Exception as exc:
                    self._notify('Save Failed',str(exc),True)
                return
            if isinstance(obj,dict) and obj.get('action') in ('export_assets_xlsx','export_assets_pdf'):
                if not auth.allowed(self.current_user,'reports.read'):
                    self._notify('Access Denied','برای خروجی گزارش، مجوز مشاهده گزارش‌ها لازم است.',True); return
                try:
                    import subprocess
                    import report_exports
                    output_dir=ROOT/'reports'/'exports'
                    if obj.get('action')=='export_assets_xlsx':
                        path=report_exports.export_xlsx(DB,output_dir,language="en")
                    else:
                        path=report_exports.export_pdf(DB,output_dir,language="en")
                    with conn() as audit:
                        audit.execute('INSERT INTO activity(user,action,detail) VALUES(?,?,?)',
                            (self.current_user.get('display_name','User'), 'Export report '+path.suffix.lstrip('.').upper(), path.name))
                    subprocess.Popen(['xdg-open',str(path)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                    self._notify('Report Ready',f'Report file created:\\n{path}')
                except Exception as exc:
                    self._notify('Report Generation Failed',str(exc),True)
                return
            if isinstance(obj,dict) and str(obj.get('action','')).startswith(('procurement_','purchase_')):
                action=obj.get('action')
                try:
                    with conn() as c:
                        procurement.ensure_schema(c)
                        if action=='procurement_refresh':
                            data=procurement.dashboard(c,auth,self.current_user)
                        elif action=='purchase_add_vendor':
                            procurement.create_vendor(c,auth,self.current_user,obj)
                            data=procurement.dashboard(c,auth,self.current_user)
                        elif action=='purchase_evaluate_vendor':
                            procurement.evaluate_vendor(c,auth,self.current_user,obj)
                            data=procurement.dashboard(c,auth,self.current_user)
                        elif action=='purchase_create_request':
                            procurement.create_request(c,auth,self.current_user,obj)
                            data=procurement.dashboard(c,auth,self.current_user)
                        elif action=='purchase_decide_request':
                            procurement.decide_request(c,auth,self.current_user,int(obj.get('requestId') or 0),obj.get('decision',''),obj.get('note',''))
                            data=procurement.dashboard(c,auth,self.current_user)
                        elif action=='purchase_add_quote':
                            procurement.add_quote(c,auth,self.current_user,int(obj.get('requestId') or 0),obj)
                            data=procurement.dashboard(c,auth,self.current_user)
                        elif action=='purchase_create_order':
                            procurement.create_order(c,auth,self.current_user,int(obj.get('requestId') or 0),int(obj.get('quoteId') or 0),obj.get('expectedDate',''))
                            data=procurement.dashboard(c,auth,self.current_user)
                        elif action=='purchase_receive':
                            procurement.receive_order(c,auth,self.current_user,int(obj.get('orderId') or 0),obj)
                            data=procurement.dashboard(c,auth,self.current_user)
                        elif action=='purchase_set_budget':
                            procurement.set_budget(c,auth,self.current_user,obj.get('year'),obj.get('department',''),obj.get('limitAmount'),obj.get('enabled',True))
                            data=procurement.dashboard(c,auth,self.current_user)
                        elif action=='purchase_set_workflow':
                            procurement.set_approval_workflow(c,auth,self.current_user,obj.get('stages') or [])
                            data=procurement.dashboard(c,auth,self.current_user)
                        elif action=='purchase_add_document':
                            procurement.add_document(c,auth,self.current_user,obj.get('parentType'),int(obj.get('parentId') or 0),obj.get('fileName'),obj.get('dataBase64'))
                            data=procurement.dashboard(c,auth,self.current_user)
                        elif action=='purchase_open_document':
                            path,name=procurement.open_document(c,auth,self.current_user,int(obj.get('documentId') or 0))
                            subprocess.Popen(['xdg-open',str(path)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                            data=procurement.dashboard(c,auth,self.current_user)
                        else:
                            raise ValueError('عملیات تدارکات ناشناخته است.')
                    payload=json.dumps(data,ensure_ascii=False)
                    self.view.run_javascript(f'window.setProcurementData({json.dumps(payload)});',None,None,None)
                    if action!='procurement_refresh':
                        self.view.run_javascript("showToast('Procurement action saved successfully','success');",None,None,None)
                except Exception as exc:
                    print('Procurement action failed:',repr(exc),flush=True)
                    self._notify('عملیات تدارکات انجام نشد',str(exc),True)
                return
            if isinstance(obj,dict) and obj.get('action')=='change_own_password':
                dialog=Gtk.Dialog(title='Change Your Password',parent=self,flags=Gtk.DialogFlags.MODAL)
                dialog.add_buttons('Cancel',Gtk.ResponseType.CANCEL,'Change Password',Gtk.ResponseType.OK)
                box=dialog.get_content_area(); box.set_border_width(14); box.set_spacing(8)
                def password_field(label):
                    box.pack_start(Gtk.Label(label=label,xalign=0),False,False,0)
                    entry=Gtk.Entry(); entry.set_visibility(False); entry.set_activates_default(True); box.pack_start(entry,False,False,0); return entry
                current=password_field('Current Password'); new=password_field('New Password (at least 12 characters)'); confirm=password_field('Confirm New Password')
                dialog.set_default_response(Gtk.ResponseType.OK); dialog.show_all(); response=dialog.run()
                values=(current.get_text(),new.get_text(),confirm.get_text()); dialog.destroy()
                if response==Gtk.ResponseType.OK:
                    if values[1]!=values[2]: self._notify('Password Change Failed','New password and confirmation do not match.',True)
                    else:
                        try:
                            with self._auth_conn() as c: auth.change_own_password(c,self.current_user,values[0],values[1])
                            self._notify('Password Changed','Your password was changed successfully.')
                        except (ValueError,PermissionError,sqlite3.Error) as exc: self._notify('Password Change Failed',str(exc),True)
                return
            if isinstance(obj,dict) and obj.get('action')=='print_asset_labels':
                if not auth.allowed(self.current_user,'assets.read'):
                    self._notify('Access Denied','Your account cannot access asset labels.',True); return
                try:
                    import subprocess, qr_labels
                    path,count=qr_labels.generate_labels(obj.get('assetIds') or [])
                    with conn() as audit: audit.execute('INSERT INTO activity(user,action,detail) VALUES(?,?,?)',(self.current_user.get('display_name','User'),'Print asset labels',f'{count} labels; {path.name}'))
                    subprocess.Popen(['xdg-open',str(path)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                    self._notify('Labels Ready',f'{count} asset labels were generated in a multi-page PDF.')
                except Exception as exc: self._notify('Label Generation Failed',str(exc),True)
                return
            if isinstance(obj,dict) and obj.get('action')=='add_lifecycle_cost':
                if not auth.allowed(self.current_user,'assets.finance.write'):
                    self._notify('Access Denied','Your account cannot record asset financial costs.',True); return
                try:
                    asset_id=int(obj.get('assetId') or 0); amount=int(obj.get('amount') or 0)
                    cost_type=str(obj.get('costType') or '').strip(); cost_date=str(obj.get('date') or '').strip(); description=str(obj.get('description') or '').strip()
                    datetime.date.fromisoformat(cost_date)
                    if amount<0 or amount>10**15 or not cost_type or len(cost_type)>80: raise ValueError('Cost type or amount is invalid.')
                    with conn() as cost_db:
                        if not cost_db.execute('SELECT 1 FROM assets WHERE id=? AND archived=0',(asset_id,)).fetchone(): raise ValueError('Select a valid asset.')
                        cost_db.execute('INSERT INTO lifecycle_costs(asset_id,cost_type,amount,cost_date,description) VALUES(?,?,?,?,?)',(asset_id,cost_type,amount,cost_date,description[:1000]))
                        cost_db.execute('INSERT INTO activity(user,action,detail) VALUES(?,?,?)',(self.current_user.get('display_name','User'),'Record lifecycle cost',f'{asset_id}; {cost_type}; {amount}'))
                        fresh=state_from_database(cost_db)
                    payload=json.dumps(fresh.get('lifecycleCosts',[]),ensure_ascii=False)
                    self.view.run_javascript(f"state.lifecycleCosts={payload};renderLifecycleFinance();showToast('Lifecycle cost recorded','success');",None,None,None)
                except Exception as exc: self._notify('Cost Entry Failed',str(exc),True)
                return
            if isinstance(obj,dict) and obj.get('action') in ('manage_users','refresh_users'):
                if self.current_user.get('role')!='admin': self._notify('Access Denied','Only the system administrator can manage users.',True); return
                self.refresh_users_view(); return
            if isinstance(obj,dict) and obj.get('action')=='add_user':
                if self.current_user.get('role')!='admin': self._notify('Access Denied','فقط System Administrator می‌تواند User اضافه کند.',True); return
                data=self._password_dialog('Add User',True,True,True)
                if data:
                    try:
                        with self._auth_conn() as c: auth.create_user(c,data['username'],data['display_name'],data['password'],data['role'])
                        self.refresh_users_view()
                    except (sqlite3.IntegrityError,ValueError) as exc: self._notify('Could not Add User',str(exc),True)
                return
            if isinstance(obj,dict) and obj.get('action')=='edit_user':
                if self.current_user.get('role')!='admin': self._notify('Access Denied','فقط System Administrator می‌تواند Userان را ویرایش کند.',True); return
                self.edit_user(None,int(obj.get('userId') or 0)); self.refresh_users_view(); return
            if isinstance(obj,dict) and obj.get('action')=='toggle_user':
                if self.current_user.get('role')!='admin': self._notify('Access Denied','فقط System Administrator می‌تواند Status Userان را تغییر دهد.',True); return
                try:
                    with self._auth_conn() as c: auth.set_user_active(c,int(obj.get('userId') or 0),not bool(obj.get('active')),self.current_user['id'])
                    self.refresh_users_view()
                except ValueError as exc: self._notify('Cannot Change Status',str(exc),True)
                return
            if isinstance(obj,dict) and obj.get('action')=='backup_database':
                if self.current_user.get('role')!='admin': self._notify('Access Denied','پشتیبان‌گیری فقط برای System Administrator مجاز است.',True); return
                self.backup_database(); return
            if isinstance(obj,dict) and obj.get('action')=='restore_database':
                if self.current_user.get('role')!='admin': self._notify('Access Denied','بازیابی پایگاه داده فقط برای System Administrator مجاز است.',True); return
                self.restore_database(); return
            if isinstance(obj,dict) and obj.get('action')=='add_asset_attachment':
                aid=int(obj.get('assetId') or 0)
                if not auth.allowed(self.current_user,'assets.write'):
                    self._notify('Access Denied','برای افزودن سند مجوز ویرایش تجهیزات لازم است.',True); return
                with conn() as c:
                    if not c.execute('SELECT 1 FROM assets WHERE id=?',(aid,)).fetchone():
                        self._notify('تجهیز پیدا نشد','ابتدا تجهیز معتبر را انتخاب کنید.',True); return
                dialog=Gtk.FileChooserDialog(title='انتخاب سند تجهیز',parent=self,action=Gtk.FileChooserAction.OPEN)
                dialog.add_buttons('Cancel',Gtk.ResponseType.CANCEL,'Attach File' if getattr(self,'language','en')=='en' else 'افزودن سند',Gtk.ResponseType.ACCEPT)
                response=dialog.run(); source=Path(dialog.get_filename()) if response==Gtk.ResponseType.ACCEPT else None; dialog.destroy()
                if not source:return
                if not source.is_file() or source.stat().st_size>20*1024*1024:
                    self._notify('فایل نامعتبر','فقط فایل‌های حداکثر ۲۰ مگابایت قابل افزودن هستند.',True); return
                ext=source.suffix.lower()
                allowed={'.pdf','.png','.jpg','.jpeg','.webp','.txt','.csv','.doc','.docx','.xls','.xlsx'}
                if ext not in allowed:
                    self._notify('نوع فایل پشتیبانی نمی‌شود','PDF، تصویر، متن و فایل‌های متداول Office مجاز هستند.',True); return
                digest=hashlib.sha256(source.read_bytes()).hexdigest()
                target_dir=ROOT/'data'/'attachments'; target_dir.mkdir(parents=True,exist_ok=True); target_dir.chmod(0o700)
                target=target_dir/(uuid.uuid4().hex+ext); shutil.copy2(source,target); target.chmod(0o600)
                mime=mimetypes.guess_type(source.name)[0] or 'application/octet-stream'
                with conn() as c:
                    c.execute('INSERT INTO asset_attachments(asset_id,file_name,mime_type,file_path,file_size,uploaded_by) VALUES(?,?,?,?,?,?)',(aid,source.name,mime,str(target.relative_to(ROOT)),target.stat().st_size,self.current_user.get('display_name','Local User')))
                    c.execute('INSERT INTO activity(user,action,detail) VALUES(?,?,?)',(self.current_user.get('display_name','Local User'),'افزودن سند تجهیز',f'asset_id={aid}; file={source.name}; sha256={digest}'))
                    self.state=state_from_database(c)
                payload=json.dumps(json.dumps(self.state,ensure_ascii=False))
                self.view.run_javascript(f'localStorage.setItem({json.dumps(KEY)},{payload});location.reload();',None,None,None)
                self._notify('سند اضافه شد','فایل به‌صورت کپی محافظت‌شده ذخیره شد و فهرست پرونده به‌روزرسانی می‌شود.')
                return
            if isinstance(obj,dict) and obj.get('action')=='open_asset_attachment':
                if not auth.allowed(self.current_user,'assets.read'):
                    self._notify('Access Denied','مجوز مشاهده پرونده تجهیزات لازم است.',True); return
                doc_id=int(obj.get('documentId') or 0)
                with conn() as c: row=c.execute('SELECT file_path FROM asset_attachments WHERE id=?',(doc_id,)).fetchone()
                if not row:self._notify('سند پیدا نشد','رکورد پیوست وجود ندارد.',True); return
                target=(ROOT/row[0]).resolve()
                if ROOT/'data'/'attachments' not in target.parents or not target.is_file():
                    self._notify('مسیر سند نامعتبر است','فایل در مسیر مجاز پیوست‌ها یافت نشد.',True); return
                import subprocess
                subprocess.Popen(['xdg-open',str(target)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                return
            if isinstance(obj,dict) and obj.get('action')=='qr_label':
                if not auth.allowed(self.current_user,'assets.read'):
                    self._notify('Access Denied','مجوز مشاهده تجهیزات لازم است.',True); return
                from qr_labels import generate_label
                import subprocess
                path=generate_label(int(obj.get('assetId') or 0))
                subprocess.Popen(['xdg-open',str(path)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                return
            if isinstance(obj,dict) and obj.get('action')=='receipt':
                if not auth.allowed(self.current_user,'loans.read'):
                    self._notify('Access Denied','مجوز مشاهده امانت‌ها لازم است.',True); return
                from receipt_pdf import receipt
                import subprocess
                path=receipt(int(obj.get('loanId') or 0),language="en")
                subprocess.Popen(['xdg-open',str(path)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                return
            if not isinstance(obj,dict) or not isinstance(obj.get('equipment'),list): return
            with conn() as c:
                # The persisted UI snapshot may be from an older schema and omit
                # collections (for example locations). Use the database as the
                # canonical before-state so a change to one section cannot replay
                # every location as a new row and violate unique constraints.
                old=state_from_database(c)
                safe_obj=auth.sanitize_state_update(self.current_user,old,obj)
                auth.authorize_state_update(self.current_user,old,safe_obj)
                merged=dict(old)
                for key,value in safe_obj.items():
                    if key in auth.STATE_READ_PERMISSIONS:
                        if old.get(key)!=value and key not in auth.STATE_WRITE_PERMISSIONS:
                            raise PermissionError('این بخش فقط‌خواندنی است: '+key)
                        merged[key]=value
                if old != merged:
                    self._sync_state(c,old,merged)
                c.execute('''INSERT INTO desktop_ui_state(id,payload_json,updated_at) VALUES(1,?,CURRENT_TIMESTAMP) ON CONFLICT(id) DO UPDATE SET payload_json=excluded.payload_json,updated_at=CURRENT_TIMESTAMP''',(json.dumps(merged,ensure_ascii=False),))
            self.state=merged
        except PermissionError as e:
            try:
                with conn() as c: self.state=state_from_database(c)
                payload=json.dumps(json.dumps(auth.state_for_user(self.state,self.current_user),ensure_ascii=False))
                msg=json.dumps(str(e),ensure_ascii=False)
                self.view.run_javascript(f'window.EDUASSET_SUPPRESS_SYNC=true;localStorage.setItem({json.dumps(KEY)},{payload});state=JSON.parse({payload});window.EDUASSET_SUPPRESS_SYNC=false;renderCurrentView();showAccessDenied({msg});',None,None,None)
                with self._auth_conn() as audit:
                    audit.execute('INSERT INTO auth_events(user_id,username,event,detail) VALUES(?,?,?,?)',(self.current_user['id'],self.current_user['username'],'permission_denied',str(e)))
            except Exception as recovery_error: print('Permission recovery failed:',recovery_error,file=sys.stderr)
        except Exception as e: print('SQLite sync error:',e,file=sys.stderr)
    def _choose_file(self, title, action, suggested=None):
        if getattr(self,'language','en')=='en':
            title_map={'ذخیره پشتیبان کامل پایگاه داده':'Save Full Database Backup','انتخاب فایل پشتیبان برای بازیابی':'Select Backup File to Restore','انتخاب سند تجهیز':'Select Asset Document'}
            title=title_map.get(title,title)
        dialog=Gtk.FileChooserDialog(title=title,parent=self,action=action)
        if action==Gtk.FileChooserAction.SAVE:
            dialog.add_buttons('Cancel',Gtk.ResponseType.CANCEL,'Save' if getattr(self,'language','en')=='en' else 'ذخیره',Gtk.ResponseType.ACCEPT)
            if suggested: dialog.set_current_name(suggested)
            dialog.set_do_overwrite_confirmation(True)
        else:
            dialog.add_buttons('Cancel',Gtk.ResponseType.CANCEL,'Choose File' if getattr(self,'language','en')=='en' else 'انتخاب فایل',Gtk.ResponseType.ACCEPT)
        filt=Gtk.FileFilter(); filt.set_name('EduAsset backup (*.zip, *.sqlite, *.db)'); [filt.add_pattern(x) for x in ('*.zip','*.sqlite','*.db')]; dialog.add_filter(filt)
        result=dialog.run(); filename=dialog.get_filename() if result==Gtk.ResponseType.ACCEPT else None
        dialog.destroy(); return Path(filename) if filename else None

    def _notify(self, title, message, error=False):
        if getattr(self,'language','en') == 'en':
            translations={
                'برای خروجی گزارش، مجوز مشاهده گزارش‌ها لازم است.':'You are not authorized to export reports.',
                'گزارش آماده شد':'Report Ready','فایل گزارش ساخته شد:':'Report file created:',
                'ساخت گزارش ناموفق بود':'Report Generation Failed','تجهیز پیدا نشد':'Asset Not Found',
                'ابتدا تجهیز معتبر را انتخاب کنید.':'Select a valid asset first.',
                'فایل نامعتبر':'Invalid File','فقط فایل‌های حداکثر ۲۰ مگابایت قابل افزودن هستند.':'Only files up to 20 MB can be attached.',
                'نوع فایل پشتیبانی نمی‌شود':'Unsupported File Type',
                'PDF، تصویر، متن و فایل‌های متداول Office مجاز هستند.':'PDF, image, text, and common Office files are supported.',
                'سند اضافه شد':'Document Added','فایل به‌صورت کپی محافظت‌شده ذخیره شد و فهرست پرونده به‌روزرسانی می‌شود.':'A protected copy was saved. The asset record will be refreshed.',
                'سند پیدا نشد':'Document Not Found','رکورد پیوست وجود ندارد.':'The attachment record does not exist.',
                'مسیر سند نامعتبر است':'Invalid Document Path','فایل در مسیر مجاز پیوست‌ها یافت نشد.':'The file was not found in the permitted attachment directory.',
                'مجوز مشاهده تجهیزات لازم است.':'You are not authorized to view assets.',
                'مجوز مشاهده امانت‌ها لازم است.':'You are not authorized to view loans.',
                'برای افزودن سند مجوز ویرایش تجهیزات لازم است.':'Asset edit permission is required to attach a document.',
                'پشتیبان‌گیری فقط برای System Administrator مجاز است.':'Only the system administrator can create backups.',
                'بازیابی پایگاه داده فقط برای System Administrator مجاز است.':'Only the system administrator can restore backups.',
                'فقط System Administrator می‌تواند User اضافه کند.':'Only the system administrator can add users.',
                'فقط System Administrator می‌تواند Userان را ویرایش کند.':'Only the system administrator can edit users.',
                'فقط System Administrator می‌تواند Status Userان را تغییر دهد.':'Only the system administrator can change user status.',
                'Access Denied':'Access Denied','گزارش‌ها':'Reports',
                'فقط System Administrator می‌تواند User اضافه کند.':'Only the system administrator can add users.',
                'فقط System Administrator می‌تواند Userان را ویرایش کند.':'Only the system administrator can edit users.',
                'فقط System Administrator می‌تواند Status Userان را تغییر دهد.':'Only the system administrator can change user status.',
                'پشتیبان‌گیری فقط برای System Administrator مجاز است.':'Only the system administrator can create backups.',
                'بازیابی پایگاه داده فقط برای System Administrator مجاز است.':'Only the system administrator can restore backups.',
                'برای افزودن سند مجوز ویرایش تجهیزات لازم است.':'Asset edit permission is required to attach a document.',
                'مجوز مشاهده پرونده تجهیزات لازم است.':'You are not authorized to view asset documents.',
                'رکورد پیوست وجود ندارد.':'The attachment record does not exist.',
                'فایل در مسیر مجاز پیوست‌ها یافت نشد.':'The file was not found in the permitted attachment directory.',
                'عملیات تدارکات انجام نشد':'Procurement action failed',
                'عملیات تدارکات ناشناخته است.':'Unknown procurement action.',
                'این فایل پشتیبان معتبر EduAsset نیست یا ساختار آن ناقص است.':'This is not a valid EduAsset backup or its structure is incomplete.',
                'این بخش فقط‌خواندنی است: ':'This section is read-only: ',
                'امضای ثبت‌شده معتبر نیست':'The recorded signature is invalid.',
                'این تجهیز در حال حاضر به فرد دیگری امانت داده شده است':'This asset is currently loaned to another person.',
                'این تجهیز در بازه انتخابی قبلاً رزرو شده است':'This asset is already reserved for the selected time range.',
                'فقط فایل‌های حداکثر ۲۰ مگابایت قابل افزودن هستند.':'Only files up to 20 MB can be attached.',
                'PDF، تصویر، متن و فایل‌های متداول Office مجاز هستند.':'PDF, image, text, and common Office files are supported.',
                'ابتدا تجهیز معتبر را انتخاب کنید.':'Select a valid asset first.',
                'برای خروجی گزارش، مجوز مشاهده گزارش‌ها لازم است.':'You are not authorized to export reports.',
                'گزارش آماده شد':'Report Ready','فایل گزارش ساخته شد:':'Report file created:',
                'ساخت گزارش ناموفق بود':'Report Generation Failed','تجهیز پیدا نشد':'Asset Not Found',
                'فایل نامعتبر':'Invalid File','نوع فایل پشتیبانی نمی‌شود':'Unsupported File Type',
                'سند اضافه شد':'Document Added','سند پیدا نشد':'Document Not Found',
                'مسیر سند نامعتبر است':'Invalid Document Path',
                'مجوز مشاهده تجهیزات لازم است.':'You are not authorized to view assets.',
                'مجوز مشاهده امانت‌ها لازم است.':'You are not authorized to view loans.',
                'برای این عملیات مجوز لازم را ندارید.':'You are not authorized to perform this operation.',
                'نام تأمین‌کننده الزامی است.':'Vendor name is required.',
                'این تأمین‌کننده قبلاً ثبت شده است.':'This vendor is already registered.',
                'عنوان درخواست و دست‌کم یک قلم کالا الزامی است.':'A request title and at least one item are required.',
                'نام کالا، تعداد معتبر و برآورد قیمت هر قلم را بررسی کنید.':'Check each item name, valid quantity, and estimated unit price.',
                'مقدار واردشده خارج از محدوده مجاز است.':'The entered value is outside the permitted range.',
                'تعداد اقلامی که باید در دفتر اموال ثبت شوند باید عدد صحیح باشد.':'Asset-tracked item quantities must be whole numbers.',
                'جمع برآورد درخواست از سقف مجاز سامانه بیشتر است.':'The estimated request total exceeds the configured system limit.',
                'گردش تأیید خرید پیکربندی نشده است.':'The purchase approval workflow is not configured.',
                'فقط مدیر مرکز یا مدیر سامانه می‌تواند مرحله تأیید را انجام دهد.':'Only the site manager or system administrator can approve this stage.',
                'درخواست خرید پیدا نشد.':'Purchase request not found.',
                'تأیید درخواست توسط ثبت‌کننده آن مجاز نیست.':'A requester cannot approve their own request.',
                'این درخواست مرحله تأیید بازی ندارد.':'This request has no active approval stage.',
                'تصمیم نامعتبر است.':'Invalid decision.',
                'فقط برای درخواست تأییدشده می‌توان استعلام ثبت کرد.':'Quotations can only be added to an approved request.',
                'تأمین‌کننده معتبر انتخاب نشده است.':'A valid vendor has not been selected.',
                'مبلغ پیش‌فاکتور باید مثبت و معتبر باشد.':'The quotation amount must be a valid positive value.',
                'درخواست تأییدشده یا پیش‌فاکتور معتبر پیدا نشد.':'No approved request or valid quotation was found.',
                'برای این درخواست قبلاً سفارش خرید صادر شده است.':'A purchase order has already been issued for this request.',
                'درخواست فاقد اقلام خرید است.':'The request contains no purchase items.',
                'سفارش خرید پیدا نشد.':'Purchase order not found.',
                'این سفارش در وضعیت قابل دریافت نیست.':'This order is not in a receivable state.',
                'حداقل مقدار دریافتی یک قلم را وارد کنید.':'Enter a received quantity for at least one item.',
                'فقط مدیر سامانه می‌تواند سقف بودجه را تنظیم کند.':'Only the system administrator can set budget limits.',
                'سال یا مبلغ بودجه معتبر نیست.':'The budget year or amount is invalid.',
                'فقط مدیر سامانه می‌تواند گردش تأیید را تنظیم کند.':'Only the system administrator can configure the approval workflow.',
                'گردش تأیید باید بین ۱ تا ۲ مرحله داشته باشد.':'The approval workflow must contain one or two stages.',
                'نقش تأییدکننده معتبر نیست.':'The approver role is invalid.',
                'نقش تکراری در مراحل تأیید مجاز نیست.':'Duplicate roles are not allowed in approval stages.',
                'تا تعیین تکلیف درخواست‌های در جریان، گردش تأیید قابل تغییر نیست.':'The approval workflow cannot be changed while requests are in progress.',
                'برای پیوست اسناد خرید مجوز تدارکات لازم است.':'Procurement permission is required to attach purchase documents.',
                'نوع سند معتبر نیست.':'The document type is invalid.',
                'فقط PDF، تصویر JPG/PNG/WEBP و فایل DOCX/XLSX مجاز است.':'Only PDF, JPG/PNG/WEBP images, and DOCX/XLSX files are allowed.',
                'محتوای فایل معتبر نیست.':'The file content is invalid.',
                'حجم فایل باید حداکثر ۱۲ مگابایت باشد.':'The file must be no larger than 12 MB.',
                'محتوای فایل با پسوند آن مطابقت ندارد.':'The file content does not match its extension.',
                'رکورد مقصد برای پیوست پیدا نشد.':'The target record for this attachment was not found.',
                'مسیر ذخیره‌سازی پایگاه داده مشخص نیست.':'The database storage path is not configured.',
                'فایل پیوست در دسترس نیست.':'The attached file is unavailable.',
            }
            for fa,en_text in translations.items():
                title=title.replace(fa,en_text); message=message.replace(fa,en_text)
        dialog=Gtk.MessageDialog(transient_for=self,flags=Gtk.DialogFlags.MODAL,message_type=Gtk.MessageType.ERROR if error else Gtk.MessageType.INFO,buttons=Gtk.ButtonsType.OK,text=title)
        dialog.format_secondary_text(message); dialog.run(); dialog.destroy()

    def backup_database(self):
        suggested='EduAsset-full-backup-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'.zip'
        target=self._choose_file('ذخیره پشتیبان کامل پایگاه داده',Gtk.FileChooserAction.SAVE,suggested)
        if not target:return
        try:
            create_backup_bundle(target)
            with zipfile.ZipFile(target) as bundle:
                bad=bundle.testzip()
            if bad: raise RuntimeError('Backup archive verification failed: '+bad)
            self._notify('Backup Completed','Database and external attachments were saved in one verified archive.\n'+str(target))
        except Exception as exc:
            self._notify('Backup Failed',str(exc),True)

    def restore_database(self):
        source=self._choose_file('انتخاب فایل پشتیبان برای بازیابی',Gtk.FileChooserAction.OPEN)
        if not source:return
        try:
            restore_tmp=Path(tempfile.mkdtemp(prefix='eduasset-restore-'))
            restore_db,restore_data=extract_backup_bundle(source,restore_tmp)
            checkdb=sqlite3.connect('file:'+str(restore_db.resolve())+'?mode=ro',uri=True)
            try:
                check=checkdb.execute('PRAGMA integrity_check').fetchone()[0]
                tables={r[0] for r in checkdb.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            finally: checkdb.close()
            required={'assets','categories','locations','desktop_ui_state'}
            if check!='ok' or not required.issubset(tables):
                raise RuntimeError('این فایل پشتیبان معتبر EduAsset نیست یا ساختار آن ناقص است.')
            confirm=Gtk.MessageDialog(transient_for=self,flags=Gtk.DialogFlags.MODAL,message_type=Gtk.MessageType.WARNING,buttons=Gtk.ButtonsType.OK_CANCEL,text='Restore Database?' if getattr(self,'language','en')=='en' else 'بازیابی پایگاه داده؟')
            confirm.format_secondary_text('Current data will be replaced by the selected backup. A safety backup will be created first. The application will restart after restoration.' if getattr(self,'language','en')=='en' else 'اطلاعات فعلی با محتوای فایل انتخاب‌شده جایگزین می‌شود. قبل از جایگزینی، از پایگاه داده فعلی یک نسخه ایمنی ساخته خواهد شد. برنامه پس از بازیابی دوباره اجرا می‌شود.')
            approved=confirm.run()==Gtk.ResponseType.OK; confirm.destroy()
            if not approved:return
            stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
            safe=ROOT/'backups'/('eduasset-before-restore-'+stamp+'.zip'); safe.parent.mkdir(exist_ok=True)
            create_backup_bundle(safe)
            staged=DB.with_suffix('.restore.sqlite')
            shutil.copy2(restore_db,staged); staged.chmod(0o600)
            verify=sqlite3.connect(str(staged))
            try:
                if verify.execute('PRAGMA integrity_check').fetchone()[0]!='ok': raise RuntimeError('The temporary restore file is invalid.')
            finally: verify.close()
            for suffix in ('-wal','-shm'):
                side=Path(str(DB)+suffix)
                if side.exists(): side.unlink()
            os.replace(staged,DB)
            if restore_data and restore_data.is_dir():
                for name in BACKUP_DATA_DIRS:
                    incoming=restore_data/name
                    live=ROOT/'data'/name
                    previous=ROOT/'backups'/('before-restore-'+stamp)/name
                    if live.exists():
                        previous.parent.mkdir(parents=True,exist_ok=True)
                        shutil.move(str(live),str(previous))
                    if incoming.is_dir(): shutil.copytree(incoming,live)
                    else: live.mkdir(parents=True,exist_ok=True)
                    live.chmod(0o700)
                    for f in live.rglob('*'):
                        if f.is_file(): f.chmod(0o600)
            shutil.rmtree(restore_tmp,ignore_errors=True)
            self._notify('Restore Completed','The database and included document stores have been restored. The application will restart now.\nPrevious safety backup: '+str(safe))
            os.execv(sys.executable,[sys.executable,str(Path(__file__).resolve())])
        except Exception as exc:
            self._notify('Restore Failed',str(exc),True)

    def _auth_conn(self):
        c=conn(); auth.ensure_schema(c); return c

    def _password_dialog(self,title,need_username=True,need_name=True,need_role=True):
        d=Gtk.Dialog(title=title,parent=self,flags=Gtk.DialogFlags.MODAL)
        d.add_buttons('Cancel',Gtk.ResponseType.CANCEL,'Confirm',Gtk.ResponseType.OK)
        box=d.get_content_area(); box.set_spacing(8); box.set_border_width(14)
        def field(label,secret=False):
            box.pack_start(Gtk.Label(label=label,xalign=1),False,False,0)
            e=Gtk.Entry(); e.set_visibility(not secret); e.set_activates_default(True); box.pack_start(e,False,False,0); return e
        username=field('Username') if need_username else None
        name=field('Display Name') if need_name else None
        password=field('Password',True); confirm=field('Confirm Password',True) if need_name else None
        role=None
        if need_role:
            box.pack_start(Gtk.Label(label='User Role',xalign=1),False,False,0); role=Gtk.ComboBoxText()
            for key,val in auth.ROLES.items(): role.append(key,val['label'])
            role.set_active_id('admin' if not need_username else 'viewer'); box.pack_start(role,False,False,0)
        d.set_default_response(Gtk.ResponseType.OK); d.show_all()
        while True:
            response=d.run()
            if response!=Gtk.ResponseType.OK: d.destroy(); return None
            u=username.get_text().strip() if username else ''
            n=name.get_text().strip() if name else ''
            pw=password.get_text(); cp=confirm.get_text() if confirm else pw
            if (need_username and not u) or (need_name and not n) or pw!=cp or len(pw)<12:
                self._notify('Invalid Information','Username and display name are required. Password must be at least 12 characters and both entries must match.',True); continue
            result={'username':u,'display_name':n,'password':pw,'role':role.get_active_id() if role else 'admin'}
            d.destroy(); return result

    def login_gate(self):
        with self._auth_conn() as c:
            count=c.execute('SELECT COUNT(*) FROM users').fetchone()[0]
        if not count:
            data=self._password_dialog('Secure EduAsset Setup - Create Initial Administrator',True,True,False)
            if not data:return None
            try:
                salt,digest=auth.hash_password(data['password'])
                with self._auth_conn() as c:
                    c.execute("INSERT INTO users(username,display_name,password_hash,salt,role) VALUES(?,?,?,?, 'admin')",(data['username'],data['display_name'],digest,salt))
                    c.execute('INSERT INTO auth_events(username,event,detail) VALUES(?,?,?)',(data['username'],'first_admin_created','initial_setup'))
            except sqlite3.IntegrityError:
                self._notify('Error','This username already exists.',True); return None
        while True:
            d=Gtk.Dialog(title='Sign in to EduAsset',parent=self,flags=Gtk.DialogFlags.MODAL)
            d.add_buttons('Exit',Gtk.ResponseType.CANCEL,'Sign In',Gtk.ResponseType.OK)
            box=d.get_content_area(); box.set_spacing(8); box.set_border_width(18)
            box.pack_start(Gtk.Label(label='Username',xalign=1),False,False,0); u=Gtk.Entry(); box.pack_start(u,False,False,0)
            box.pack_start(Gtk.Label(label='Password',xalign=1),False,False,0); pw=Gtk.Entry(); pw.set_visibility(False); pw.set_activates_default(True); box.pack_start(pw,False,False,0)
            d.set_default_response(Gtk.ResponseType.OK); d.show_all(); resp=d.run(); username=u.get_text(); password=pw.get_text(); d.destroy()
            if resp!=Gtk.ResponseType.OK:return None
            with self._auth_conn() as c: user=auth.authenticate(c,username,password)
            if user:return user
            self._notify('Sign-in Failed','Incorrect username or password, or the account is inactive or temporarily locked.',True)

    def auto_backup(self):
        try:
            folder=ROOT/'backups'/'automatic'; folder.mkdir(parents=True,exist_ok=True); folder.chmod(0o700)
            today=datetime.date.today().isoformat(); marker=folder/(today+'.bundle.done')
            if marker.exists(): return
            target=folder/('eduasset-'+today+'.zip')
            create_backup_bundle(target)
            with zipfile.ZipFile(target) as bundle:
                bad=bundle.testzip()
            if bad: target.unlink(missing_ok=True); raise RuntimeError('backup archive verification failed: '+bad)
            marker.write_text('ok'); marker.chmod(0o600)
            backups=sorted(folder.glob('eduasset-*.zip'),key=lambda x:x.stat().st_mtime,reverse=True)
            for old in backups[14:]: old.unlink(missing_ok=True)
        except Exception as exc: print('Automatic backup failed:',exc,file=sys.stderr)

    def refresh_users_view(self):
        with self._auth_conn() as c:
            rows=c.execute('SELECT id,username,display_name,role,active,last_login FROM users ORDER BY id').fetchall()
        users=[{'id':r[0],'username':r[1],'display_name':r[2],'role':r[3],'role_label':auth.ROLES.get(r[3],{}).get('label',r[3]),'active':bool(r[4]),'last_login':r[5] or ''} for r in rows]
        roles=[{'label':v.get('label',k),'description':auth.ROLE_DESCRIPTIONS.get(k,'')} for k,v in auth.ROLES.items()]
        payload=json.dumps({'users':users,'roles':roles},ensure_ascii=False).replace('\\','\\\\').replace("'","\\'")
        self.view.evaluate_javascript(f"renderUsersPage(JSON.parse('{payload}'))",-1,None,None,None,None)

    def manage_users(self):
        if self.current_user.get('role')!='admin':
            self._notify('Access Denied','Only the system administrator can manage users.',True); return
        while True:
            with self._auth_conn() as c:
                rows=c.execute('SELECT id,username,display_name,role,active,last_login,failed_attempts,locked_until FROM users ORDER BY id').fetchall()
            d=Gtk.Dialog(title='User & Role Management',parent=self,flags=Gtk.DialogFlags.MODAL)
            d.set_default_size(900,560); d.add_buttons('Close',Gtk.ResponseType.CLOSE,'Add User',Gtk.ResponseType.APPLY)
            outer=d.get_content_area(); outer.set_border_width(14); outer.set_spacing(10)
            outer.pack_start(Gtk.Label(label='Roles have different permissions. Role and password changes take effect immediately and are recorded in the security log.',xalign=0),False,False,0)
            scroll=Gtk.ScrolledWindow(); scroll.set_policy(Gtk.PolicyType.AUTOMATIC,Gtk.PolicyType.AUTOMATIC); scroll.set_min_content_height(300)
            grid=Gtk.Grid(column_spacing=12,row_spacing=8); grid.set_border_width(6)
            headers=['User','Display Name','Role','Status','Last Login','Actions']
            for col,title in enumerate(headers): grid.attach(Gtk.Label(label=title,xalign=0),col,0,1,1)
            for idx,r in enumerate(rows,1):
                values=[r[1],r[2],auth.ROLES.get(r[3],{}).get('label',r[3]),'Active' if r[4] else 'Inactive',r[5] or '—']
                for col,value in enumerate(values): grid.attach(Gtk.Label(label=str(value),xalign=0),col,idx,1,1)
                actions=Gtk.Box(spacing=5)
                edit=Gtk.Button(label='Edit / Password'); edit.connect('clicked',self.edit_user,r[0]); actions.pack_start(edit,False,False,0)
                toggle=Gtk.Button(label='Deactivate' if r[4] else 'Activate'); toggle.connect('clicked',self.toggle_user,r[0],bool(r[4])); actions.pack_start(toggle,False,False,0)
                grid.attach(actions,5,idx,1,1)
            scroll.add(grid); outer.pack_start(scroll,True,True,0)
            roles_text='  |  '.join(v['label']+' — '+auth.ROLE_DESCRIPTIONS.get(k,'') for k,v in auth.ROLES.items())
            outer.pack_start(Gtk.Label(label='Defined roles: '+roles_text,xalign=0,wrap=True),False,False,0)
            d.show_all(); response=d.run(); d.destroy()
            if response!=Gtk.ResponseType.APPLY: break
            data=self._password_dialog('Add User',True,True,True)
            if not data: continue
            try:
                with self._auth_conn() as c: auth.create_user(c,data['username'],data['display_name'],data['password'],data['role'])
            except (sqlite3.IntegrityError,ValueError) as exc: self._notify('Could not Add User',str(exc),True)

    def edit_user(self,button,user_id):
        with self._auth_conn() as c:
            row=c.execute('SELECT username,display_name,role FROM users WHERE id=?',(user_id,)).fetchone()
        if not row:return
        d=Gtk.Dialog(title='Edit User Account',parent=self,flags=Gtk.DialogFlags.MODAL)
        d.add_buttons('Cancel',Gtk.ResponseType.CANCEL,'Save Changes',Gtk.ResponseType.OK)
        box=d.get_content_area(); box.set_border_width(14); box.set_spacing(8)
        box.pack_start(Gtk.Label(label='Username: '+row[0],xalign=0),False,False,0)
        box.pack_start(Gtk.Label(label='Display Name',xalign=0),False,False,0)
        name=Gtk.Entry(); name.set_text(row[1]); box.pack_start(name,False,False,0)
        box.pack_start(Gtk.Label(label='User Role',xalign=0),False,False,0)
        role=Gtk.ComboBoxText()
        for key,val in auth.ROLES.items(): role.append(key,val['label'])
        role.set_active_id(row[2]); box.pack_start(role,False,False,0)
        box.pack_start(Gtk.Label(label='New Password (optional; at least 12 characters)',xalign=0),False,False,0)
        password=Gtk.Entry(); password.set_visibility(False); box.pack_start(password,False,False,0)
        box.pack_start(Gtk.Label(label='Confirm New Password',xalign=0),False,False,0)
        confirm=Gtk.Entry(); confirm.set_visibility(False); box.pack_start(confirm,False,False,0)
        d.show_all(); response=d.run()
        data=(name.get_text().strip(),role.get_active_id(),password.get_text(),confirm.get_text())
        d.destroy()
        if response!=Gtk.ResponseType.OK:return
        if data[2]!=data[3]: self._notify('Passwords Do Not Match','Please check the password confirmation.',True); return
        try:
            with self._auth_conn() as c: auth.update_user(c,user_id,data[0],data[1],data[2])
            self._notify('User Account Updated','Role and account details were saved. Password changes apply on the next sign-in.')
        except (ValueError,sqlite3.Error) as exc: self._notify('Update Failed',str(exc),True)

    def toggle_user(self,button,user_id,active):
        try:
            with self._auth_conn() as c: auth.set_user_active(c,user_id,not active,self.current_user['id'])
            button.set_label('Activate' if active else 'Deactivate')
        except ValueError as exc: self._notify('Cannot Change Status',str(exc),True)

    def on_load(self,view,event):
        if event==WebKit2.LoadEvent.FINISHED:
            print('EduAsset reference UI loaded in WebKitGTK')
            startup_js="window.eduassetIsAdmin=" + ("true" if self.current_user.get("role")=="admin" else "false") + ";window.eduassetUserRole=" + json.dumps(self.current_user.get("role", "")) + ";applyRoleNavigation();switchView('dashboard');"
            if auth.allowed(self.current_user,'purchases.read'):
                startup_js += "if(window.webkit&&window.webkit.messageHandlers&&window.webkit.messageHandlers.eduasset){window.webkit.messageHandlers.eduasset.postMessage(JSON.stringify({action:'procurement_refresh'}));}"
            self.view.run_javascript(startup_js,None,None,None)
            if self.current_user.get('role')=='admin':
                try: self.refresh_users_view()
                except Exception as exc: print('Users view refresh failed:',exc,file=sys.stderr)
    def on_permission_request(self,view,request):
        if isinstance(request,WebKit2.UserMediaPermissionRequest):
            request.allow(); return True
        return False
    def on_load_failed(self,view,event,uri,error):
        print('WebKit load failed:',uri,error,file=sys.stderr); return False

if __name__=='__main__':
    EduAssetWeb(); Gtk.main()
