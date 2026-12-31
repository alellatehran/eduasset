"""Local user authentication and role permissions for EduAsset desktop."""
import hashlib, hmac, secrets, sqlite3

ITERATIONS = 310_000
ROLES = {
    'admin': {'label':'System Administrator','permissions':['*']},
    'asset_manager': {'label':'Asset Manager','permissions':['assets.read','assets.write','assets.finance.*','inventory.*','loans.*','reservations.*','transfers.*','parts.read','reports.read','audit.read']},
    'maintenance': {'label':'Maintenance Officer','permissions':['assets.read','workorders.*','maintenance.*','parts.*','reports.read','audit.read']},
    'storekeeper': {'label':'Storekeeper','permissions':['assets.read','inventory.*','parts.*','loans.read','reports.read']},
    'procurement': {'label':'Procurement Officer','permissions':['assets.read','parts.read','purchases.*','vendors.*','approvals.read','approvals.write','reports.read']},
    'school_manager': {'label':'Site Manager','permissions':['purchases.read','assets.read','assets.write','assets.finance.read','inventory.*','loans.*','reservations.*','transfers.*','maintenance.read','workorders.read','parts.read','reports.read','approvals.*','audit.read']},
    'auditor': {'label':'Auditor','permissions':['assets.read','inventory.read','reports.read','audit.read']},
    'viewer': {'label':'Viewer','permissions':['assets.read','inventory.read','reports.read']},
}
ROLE_DESCRIPTIONS = {
    'admin':'Full system, user, settings, and operations management.',
    'asset_manager':'Create and edit assets and financial data; manage inventory, loans, reservations, and transfers.',
    'maintenance':'Manage work orders, maintenance, servicing, and spare parts.',
    'storekeeper':'Manage inventory and spare-part movements; cannot edit asset records.',
    'procurement':'Manage purchasing and vendors, and approve assigned procurement workflow stages.',
    'school_manager':'Oversee site assets, approvals, and management reports.',
    'auditor':'Read-only access to reports and audit history.',
    'viewer':'Limited read-only access to assets, inventory, and reports.',
}

def hash_password(password, salt=None):
    if not isinstance(password, str) or len(password) < 12:
        raise ValueError('Password must be at least 12 characters.')
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), bytes.fromhex(salt), ITERATIONS).hex()
    return salt, digest

def verify_password(password, salt, expected):
    try:
        _, actual = hash_password(password, salt)
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False

def ensure_schema(c):
    c.execute("""CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY, username TEXT NOT NULL UNIQUE,
        display_name TEXT NOT NULL, password_hash TEXT NOT NULL, salt TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'viewer', active INTEGER NOT NULL DEFAULT 1,
        failed_attempts INTEGER NOT NULL DEFAULT 0, locked_until TEXT DEFAULT '',
        last_login TEXT DEFAULT '', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
    cols={r[1] for r in c.execute('PRAGMA table_info(users)')}
    for name,decl in [('failed_attempts','INTEGER NOT NULL DEFAULT 0'),('locked_until',"TEXT DEFAULT ''"),('last_login',"TEXT DEFAULT ''"),('updated_at','TEXT DEFAULT CURRENT_TIMESTAMP')]:
        if name not in cols: c.execute(f'ALTER TABLE users ADD COLUMN {name} {decl}')
    c.execute('CREATE UNIQUE INDEX IF NOT EXISTS idx_users_username ON users(username COLLATE NOCASE)')
    c.execute("CREATE TABLE IF NOT EXISTS auth_events(id INTEGER PRIMARY KEY,user_id INTEGER,username TEXT NOT NULL,event TEXT NOT NULL,detail TEXT DEFAULT '',created_at TEXT DEFAULT CURRENT_TIMESTAMP)")

def authenticate(c, username, password):
    row=c.execute('SELECT id,username,display_name,password_hash,salt,role,active,failed_attempts,locked_until FROM users WHERE username=? COLLATE NOCASE',(username.strip(),)).fetchone()
    if not row or not row[6]:
        c.execute('INSERT INTO auth_events(username,event,detail) VALUES(?,?,?)',(username.strip(),'login_denied','unknown_or_inactive'))
        return None
    if row[8]:
        import datetime
        try:
            if datetime.datetime.fromisoformat(row[8]) > datetime.datetime.now(): return None
        except ValueError: pass
    if not verify_password(password,row[4],row[3]):
        attempts=int(row[7] or 0)+1
        locked=''
        if attempts>=5:
            import datetime
            locked=(datetime.datetime.now()+datetime.timedelta(minutes=15)).isoformat(timespec='seconds')
            attempts=0
        c.execute('UPDATE users SET failed_attempts=?,locked_until=?,updated_at=CURRENT_TIMESTAMP WHERE id=?',(attempts,locked,row[0]))
        c.execute('INSERT INTO auth_events(user_id,username,event,detail) VALUES(?,?,?,?)',(row[0],row[1],'login_denied','bad_password'))
        return None
    c.execute("UPDATE users SET failed_attempts=0,locked_until='',last_login=CURRENT_TIMESTAMP,updated_at=CURRENT_TIMESTAMP WHERE id=?",(row[0],))
    c.execute('INSERT INTO auth_events(user_id,username,event) VALUES(?,?,?)',(row[0],row[1],'login_success'))
    return {'id':row[0],'username':row[1],'display_name':row[2],'role':row[5],'role_label':ROLES.get(row[5],ROLES['viewer'])['label']}

def allowed(user, permission):
    if not user: return False
    rules=ROLES.get(user.get('role'),ROLES['viewer'])['permissions']
    return '*' in rules or permission in rules or any(x.endswith('.*') and permission.startswith(x[:-1]) for x in rules)


def create_user(c, username, display_name, password, role):
    username=(username or '').strip()
    display_name=(display_name or '').strip()
    if not username or not display_name: raise ValueError('Username و Display Name الزامی است.')
    if role not in ROLES: raise ValueError('The selected role is invalid.')
    salt,digest=hash_password(password)
    cur=c.execute('INSERT INTO users(username,display_name,password_hash,salt,role) VALUES(?,?,?,?,?)',(username,display_name,digest,salt,role))
    c.execute('INSERT INTO auth_events(user_id,username,event,detail) VALUES(?,?,?,?)',(cur.lastrowid,username,'user_created',role))
    return cur.lastrowid

def update_user(c, user_id, display_name, role, password=''):
    display_name=(display_name or '').strip()
    if not display_name: raise ValueError('Display Name الزامی است.')
    if role not in ROLES: raise ValueError('The selected role is invalid.')
    row=c.execute('SELECT username,role FROM users WHERE id=?',(user_id,)).fetchone()
    if not row: raise ValueError('User پیدا نشد.')
    if row[1]=='admin' and role!='admin' and c.execute("SELECT COUNT(*) FROM users WHERE active=1 AND role='admin'").fetchone()[0]<=1:
        raise ValueError('حداقل یک System Administrator Active باید باقی بماند.')
    if password:
        salt,digest=hash_password(password)
        c.execute("UPDATE users SET display_name=?,role=?,password_hash=?,salt=?,failed_attempts=0,locked_until='',updated_at=CURRENT_TIMESTAMP WHERE id=?",(display_name,role,digest,salt,user_id))
        event='user_updated_password'
    else:
        c.execute('UPDATE users SET display_name=?,role=?,updated_at=CURRENT_TIMESTAMP WHERE id=?',(display_name,role,user_id))
        event='user_updated'
    c.execute('INSERT INTO auth_events(user_id,username,event,detail) VALUES(?,?,?,?)',(user_id,row[0],event,role))

def session_is_valid(c, user):
    if not user or not user.get('id'): return False
    row=c.execute('SELECT active,role FROM users WHERE id=?',(int(user['id']),)).fetchone()
    return bool(row and row[0] and row[1]==user.get('role'))

def change_own_password(c, user, current_password, new_password):
    if not user or not user.get('id'): raise PermissionError('Invalid user session.')
    row=c.execute('SELECT username,password_hash,salt,active FROM users WHERE id=?',(int(user['id']),)).fetchone()
    if not row or not row[3]: raise PermissionError('User account is inactive.')
    if not verify_password(current_password,row[2],row[1]):
        c.execute('INSERT INTO auth_events(user_id,username,event,detail) VALUES(?,?,?,?)',(user['id'],row[0],'password_change_denied','incorrect_current_password'))
        raise ValueError('Current password is incorrect.')
    if verify_password(new_password,row[2],row[1]): raise ValueError('New password must be different from the current password.')
    salt,digest=hash_password(new_password)
    c.execute("UPDATE users SET password_hash=?,salt=?,failed_attempts=0,locked_until='',updated_at=CURRENT_TIMESTAMP WHERE id=?",(digest,salt,int(user['id'])))
    c.execute('INSERT INTO auth_events(user_id,username,event,detail) VALUES(?,?,?,?)',(user['id'],row[0],'password_changed','self_service'))

def set_user_active(c, user_id, active, actor_id=None):
    row=c.execute('SELECT username,role,active FROM users WHERE id=?',(user_id,)).fetchone()
    if not row: raise ValueError('User پیدا نشد.')
    if not active and actor_id==user_id: raise ValueError('نمی‌توانید حسابی را که با آن وارد شده‌اید Inactive کنید.')
    if not active and row[1]=='admin' and row[2] and c.execute("SELECT COUNT(*) FROM users WHERE active=1 AND role='admin'").fetchone()[0]<=1:
        raise ValueError('حداقل یک مدیر Active باید باقی بماند.')
    c.execute('UPDATE users SET active=?,updated_at=CURRENT_TIMESTAMP WHERE id=?',(1 if active else 0,user_id))
    c.execute('INSERT INTO auth_events(user_id,username,event,detail) VALUES(?,?,?,?)',(user_id,row[0],'user_enabled' if active else 'user_disabled',''))

# Explicit allow-lists: unknown state fields are read-only by default.
STATE_READ_PERMISSIONS = {
    'equipment':'assets.read', 'locations':'assets.read', 'units':'assets.read',
    'assetLinks':'assets.read', 'requirements':'assets.read', 'inventory':'inventory.read',
    'inventoryCompletedAt':'inventory.read', 'transfers':'transfers.read',
    'repairs':'maintenance.read', 'workOrders':'workorders.read', 'services':'maintenance.read',
    'loans':'loans.read', 'reservations':'reservations.read', 'inspections':'maintenance.read',
    'parts':'parts.read', 'inspectionTemplates':'maintenance.read', 'stockMovements':'parts.read',
    'assetDocs':'assets.read', 'lifecycleCosts':'assets.finance.read', 'auditEvents':'audit.read',
}
STATE_WRITE_PERMISSIONS = {
    'equipment':'assets.write', 'locations':'assets.write', 'units':'assets.write',
    'assetLinks':'assets.write', 'requirements':'assets.write', 'inventory':'inventory.write',
    'inventoryCompletedAt':'inventory.write', 'transfers':'transfers.write',
    'repairs':'maintenance.write', 'workOrders':'workorders.write', 'services':'maintenance.write',
    'loans':'loans.write', 'reservations':'reservations.write', 'inspections':'maintenance.write',
    'parts':'parts.write', 'inspectionTemplates':'maintenance.write', 'stockMovements':'parts.write',
}

def state_for_user(state, user):
    """Return only collections the signed-in role may read."""
    result={}; redacted=[]
    for key,value in state.items():
        permission=STATE_READ_PERMISSIONS.get(key)
        if permission is not None and allowed(user,permission):
            result[key]=value
        else:
            redacted.append(key)
            result[key]=[] if isinstance(value,list) else {} if isinstance(value,dict) else ''
    if redacted: result['__redacted__']=sorted(redacted)
    return result

def sanitize_state_update(user, old, incoming):
    """Restore server-managed collections before validating client state.

    Readable but non-writable collections (audit log, attachments and lifecycle
    costs) are authoritative on the server. Ignore stale/client-generated edits
    to these collections while continuing to reject unauthorized business edits.
    """
    cleaned=dict(incoming)
    for key, read_permission in STATE_READ_PERMISSIONS.items():
        if key in cleaned and key not in STATE_WRITE_PERMISSIONS and allowed(user, read_permission):
            # Never accept client copies of server-managed collections. Omit them
            # entirely: a first-time/legacy desktop_ui_state row may not contain
            # the key, and substituting [] would still look like a mutation.
            cleaned.pop(key, None)
    return cleaned


def authorize_state_update(user, old, incoming):
    """Fail closed for unknown or unauthorized state mutations."""
    expected_redacted=sorted(k for k,v in STATE_READ_PERMISSIONS.items() if not allowed(user,v))
    supplied_redacted=sorted(incoming.get('__redacted__',[]))
    if supplied_redacted!=expected_redacted:
        raise PermissionError('ساختار دسترسی ارسالی معتبر نیست.')
    for key,new_value in incoming.items():
        if key=='__redacted__': continue
        if key in expected_redacted:
            expected=[] if isinstance(old.get(key),list) else {} if isinstance(old.get(key),dict) else ''
            if new_value!=expected: raise PermissionError('تغییر داده پنهان‌شده مجاز نیست: '+key)
            continue
        if key not in STATE_READ_PERMISSIONS:
            if old.get(key)!=new_value:
                raise PermissionError('فیلد ناشناخته یا غیرقابل‌ویرایش است: '+str(key))
            continue
        previous=old.get(key)
        if previous!=new_value:
            permission=STATE_WRITE_PERMISSIONS.get(key)
            if not permission or not allowed(user,permission):
                raise PermissionError('حساب Userی شما مجوز تغییر این بخش را ندارد: '+key)
