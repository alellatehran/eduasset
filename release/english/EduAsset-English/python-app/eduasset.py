#!/usr/bin/env python3
"""EduAsset native Linux desktop application. Python + GTK3 + SQLite."""
import os, sys, csv, shutil, sqlite3, datetime, subprocess, json
from pathlib import Path
import gi
gi.require_version('Gtk','3.0')
from gi.repository import Gtk, Gdk, GLib
import enterprise
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'data'; DB=DATA/'eduasset.sqlite'; BACKUPS=ROOT/'backups'
DATA.mkdir(exist_ok=True); BACKUPS.mkdir(exist_ok=True)
CONFIG=DATA/'desktop-settings.json'
TODAY=datetime.date.today().isoformat()

def dbconn():
 c=sqlite3.connect(DB,timeout=8); c.row_factory=sqlite3.Row; c.execute('PRAGMA foreign_keys=ON'); c.execute('PRAGMA busy_timeout=8000'); c.execute('PRAGMA synchronous=NORMAL'); c.execute('PRAGMA cache_size=-12000'); return c

def init_db():
 c=dbconn()
 c.execute('PRAGMA journal_mode=WAL')
 c.executescript('''
 CREATE TABLE IF NOT EXISTS categories(id INTEGER PRIMARY KEY,name TEXT UNIQUE NOT NULL);
 CREATE TABLE IF NOT EXISTS locations(id INTEGER PRIMARY KEY,name TEXT UNIQUE NOT NULL);
 CREATE TABLE IF NOT EXISTS assets(id INTEGER PRIMARY KEY,asset_code TEXT UNIQUE NOT NULL,name TEXT NOT NULL,category_id INTEGER REFERENCES categories(id),brand TEXT DEFAULT '',model TEXT DEFAULT '',serial_number TEXT DEFAULT '',location_id INTEGER REFERENCES locations(id),assigned_to TEXT DEFAULT '',purchase_date TEXT DEFAULT '',purchase_price INTEGER DEFAULT 0,condition TEXT NOT NULL DEFAULT 'سالم',status TEXT NOT NULL DEFAULT 'فعال',notes TEXT DEFAULT '',created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,archived INTEGER NOT NULL DEFAULT 0,tag_code TEXT DEFAULT '',asset_type TEXT NOT NULL DEFAULT 'فیزیکی',supplier TEXT DEFAULT '',purchase_order TEXT DEFAULT '',warranty_expiry TEXT DEFAULT '',funding_source TEXT DEFAULT '',expected_life_months INTEGER DEFAULT 0,parent_asset_id INTEGER REFERENCES assets(id),disposal_date TEXT DEFAULT '',disposal_reason TEXT DEFAULT '');
 CREATE TABLE IF NOT EXISTS maintenance(id INTEGER PRIMARY KEY,asset_id INTEGER NOT NULL REFERENCES assets(id),work_type TEXT NOT NULL,description TEXT NOT NULL,cost INTEGER DEFAULT 0,performed_by TEXT DEFAULT '',work_date TEXT NOT NULL,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
 CREATE TABLE IF NOT EXISTS movements(id INTEGER PRIMARY KEY,asset_id INTEGER NOT NULL REFERENCES assets(id),from_location TEXT DEFAULT '',to_location TEXT NOT NULL,assigned_to TEXT DEFAULT '',moved_by TEXT DEFAULT '',moved_at TEXT NOT NULL,note TEXT DEFAULT '');
 CREATE TABLE IF NOT EXISTS activity(id INTEGER PRIMARY KEY,user TEXT NOT NULL,action TEXT NOT NULL,detail TEXT NOT NULL,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
 CREATE TABLE IF NOT EXISTS asset_history(id INTEGER PRIMARY KEY,asset_id INTEGER NOT NULL,user TEXT NOT NULL,action TEXT NOT NULL,snapshot TEXT NOT NULL,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
 CREATE TABLE IF NOT EXISTS inventory_counts(id INTEGER PRIMARY KEY,title TEXT NOT NULL,location_id INTEGER REFERENCES locations(id),status TEXT NOT NULL DEFAULT 'open',created_by TEXT NOT NULL,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,closed_at TEXT DEFAULT '');
 CREATE TABLE IF NOT EXISTS inventory_count_items(id INTEGER PRIMARY KEY,count_id INTEGER NOT NULL REFERENCES inventory_counts(id) ON DELETE CASCADE,asset_id INTEGER NOT NULL REFERENCES assets(id),expected_location TEXT DEFAULT '',expected_assignee TEXT DEFAULT '',scan_code TEXT DEFAULT '',result TEXT NOT NULL DEFAULT 'pending',scanned_by TEXT DEFAULT '',scanned_at TEXT DEFAULT '',UNIQUE(count_id,asset_id));
 CREATE TABLE IF NOT EXISTS asset_transfer_requests(id INTEGER PRIMARY KEY,asset_id INTEGER NOT NULL REFERENCES assets(id),from_location TEXT DEFAULT '',to_location TEXT NOT NULL,requested_assignee TEXT DEFAULT '',reason TEXT DEFAULT '',status TEXT NOT NULL DEFAULT 'pending',requested_by TEXT NOT NULL,requested_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,decided_by TEXT DEFAULT '',decided_at TEXT DEFAULT '',decision_note TEXT DEFAULT '');
 CREATE TABLE IF NOT EXISTS work_orders(id INTEGER PRIMARY KEY,asset_id INTEGER NOT NULL REFERENCES assets(id),title TEXT NOT NULL,description TEXT DEFAULT '',priority TEXT NOT NULL DEFAULT 'متوسط',status TEXT NOT NULL DEFAULT 'جدید',requested_by TEXT DEFAULT '',assigned_to TEXT DEFAULT '',created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,due_date TEXT DEFAULT '',completed_at TEXT DEFAULT '',labor_hours REAL DEFAULT 0,labor_cost INTEGER DEFAULT 0,parts_cost INTEGER DEFAULT 0,downtime_hours REAL DEFAULT 0,source TEXT DEFAULT 'manual');
 CREATE TABLE IF NOT EXISTS preventive_plans(id INTEGER PRIMARY KEY,asset_id INTEGER NOT NULL REFERENCES assets(id),title TEXT NOT NULL,interval_days INTEGER NOT NULL,last_done TEXT DEFAULT '',next_due TEXT NOT NULL,assigned_to TEXT DEFAULT '',instructions TEXT DEFAULT '',active INTEGER NOT NULL DEFAULT 1,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
 CREATE TABLE IF NOT EXISTS inspection_checklist_items(id INTEGER PRIMARY KEY,work_order_id INTEGER NOT NULL REFERENCES work_orders(id) ON DELETE CASCADE,item_text TEXT NOT NULL,is_checked INTEGER NOT NULL DEFAULT 0,note TEXT DEFAULT '');
 CREATE TABLE IF NOT EXISTS spare_parts(id INTEGER PRIMARY KEY,part_code TEXT UNIQUE NOT NULL,name TEXT NOT NULL,unit TEXT DEFAULT 'عدد',quantity REAL NOT NULL DEFAULT 0,min_quantity REAL NOT NULL DEFAULT 0,unit_cost INTEGER NOT NULL DEFAULT 0,location TEXT DEFAULT '',supplier TEXT DEFAULT '');
 CREATE TABLE IF NOT EXISTS work_order_parts(id INTEGER PRIMARY KEY,work_order_id INTEGER NOT NULL REFERENCES work_orders(id) ON DELETE CASCADE,part_id INTEGER NOT NULL REFERENCES spare_parts(id),quantity REAL NOT NULL,cost INTEGER NOT NULL DEFAULT 0);
 CREATE TABLE IF NOT EXISTS vendors(id INTEGER PRIMARY KEY,name TEXT NOT NULL,contact TEXT DEFAULT '',phone TEXT DEFAULT '',email TEXT DEFAULT '',service_type TEXT DEFAULT '',notes TEXT DEFAULT '');
 CREATE TABLE IF NOT EXISTS educational_units(id INTEGER PRIMARY KEY,parent_id INTEGER REFERENCES educational_units(id),unit_type TEXT NOT NULL,name TEXT NOT NULL,code TEXT DEFAULT '',academic_year TEXT DEFAULT '',notes TEXT DEFAULT '',UNIQUE(parent_id,unit_type,name));
 CREATE TABLE IF NOT EXISTS asset_loans(id INTEGER PRIMARY KEY,asset_id INTEGER NOT NULL REFERENCES assets(id),borrower_type TEXT DEFAULT 'کارمند',borrower_name TEXT NOT NULL,borrower_code TEXT DEFAULT '',purpose TEXT DEFAULT '',checkout_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,due_date TEXT NOT NULL,returned_at TEXT DEFAULT '',condition_out TEXT DEFAULT 'سالم',condition_in TEXT DEFAULT '',signed_by TEXT DEFAULT '',signature_data TEXT DEFAULT '',photo_path TEXT DEFAULT '',status TEXT NOT NULL DEFAULT 'امانت',notes TEXT DEFAULT '');
 CREATE INDEX IF NOT EXISTS idx_asset_loans_status_due ON asset_loans(status,due_date);
 CREATE TABLE IF NOT EXISTS asset_kits(id INTEGER PRIMARY KEY,name TEXT NOT NULL,description TEXT DEFAULT '',unit_id INTEGER REFERENCES educational_units(id),active INTEGER NOT NULL DEFAULT 1);
 CREATE TABLE IF NOT EXISTS asset_kit_items(id INTEGER PRIMARY KEY,kit_id INTEGER NOT NULL REFERENCES asset_kits(id) ON DELETE CASCADE,asset_id INTEGER NOT NULL REFERENCES assets(id),quantity INTEGER NOT NULL DEFAULT 1,UNIQUE(kit_id,asset_id));
 CREATE TABLE IF NOT EXISTS inspection_templates(id INTEGER PRIMARY KEY,name TEXT NOT NULL,asset_category_id INTEGER REFERENCES categories(id),frequency_days INTEGER DEFAULT 90,active INTEGER NOT NULL DEFAULT 1,created_at TEXT DEFAULT CURRENT_TIMESTAMP);
 CREATE TABLE IF NOT EXISTS inspection_template_items(id INTEGER PRIMARY KEY,template_id INTEGER NOT NULL REFERENCES inspection_templates(id) ON DELETE CASCADE,item_text TEXT NOT NULL,required INTEGER NOT NULL DEFAULT 1,sort_order INTEGER DEFAULT 0);
 CREATE TABLE IF NOT EXISTS inspections(id INTEGER PRIMARY KEY,asset_id INTEGER NOT NULL REFERENCES assets(id),template_id INTEGER REFERENCES inspection_templates(id),inspected_by TEXT DEFAULT '',inspection_date TEXT NOT NULL,overall_result TEXT NOT NULL DEFAULT 'قبول',notes TEXT DEFAULT '',next_due TEXT DEFAULT '');
 CREATE TABLE IF NOT EXISTS inspection_results(id INTEGER PRIMARY KEY,inspection_id INTEGER NOT NULL REFERENCES inspections(id) ON DELETE CASCADE,item_text TEXT NOT NULL,result TEXT NOT NULL DEFAULT 'قبول',note TEXT DEFAULT '');
 CREATE TABLE IF NOT EXISTS lifecycle_costs(id INTEGER PRIMARY KEY,asset_id INTEGER NOT NULL REFERENCES assets(id),cost_type TEXT NOT NULL,amount INTEGER NOT NULL DEFAULT 0,cost_date TEXT NOT NULL,description TEXT DEFAULT '',vendor_id INTEGER REFERENCES vendors(id));
 CREATE TABLE IF NOT EXISTS usage_readings(id INTEGER PRIMARY KEY,asset_id INTEGER NOT NULL REFERENCES assets(id),reading_type TEXT NOT NULL,value REAL NOT NULL,unit TEXT DEFAULT '',recorded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,recorded_by TEXT DEFAULT '');
 CREATE TABLE IF NOT EXISTS asset_reservations(id INTEGER PRIMARY KEY,asset_id INTEGER NOT NULL REFERENCES assets(id),reserved_for TEXT NOT NULL,start_at TEXT NOT NULL,end_at TEXT NOT NULL,purpose TEXT DEFAULT '',status TEXT NOT NULL DEFAULT 'رزرو',created_by TEXT DEFAULT '');
 CREATE TABLE IF NOT EXISTS offline_sync_queue(id INTEGER PRIMARY KEY,device_id TEXT NOT NULL,entity_type TEXT NOT NULL,entity_id TEXT NOT NULL,payload_json TEXT NOT NULL,created_at TEXT DEFAULT CURRENT_TIMESTAMP,synced_at TEXT DEFAULT '',sync_status TEXT NOT NULL DEFAULT 'pending',error TEXT DEFAULT '');
 CREATE TABLE IF NOT EXISTS external_integrations(id INTEGER PRIMARY KEY,name TEXT NOT NULL,provider_type TEXT NOT NULL,endpoint TEXT DEFAULT '',config_json TEXT DEFAULT '{}',enabled INTEGER NOT NULL DEFAULT 0,last_sync TEXT DEFAULT '',status TEXT DEFAULT 'تنظیم‌نشده');
 CREATE TABLE IF NOT EXISTS api_clients(id INTEGER PRIMARY KEY,name TEXT NOT NULL,token_hash TEXT NOT NULL,scopes TEXT DEFAULT '',active INTEGER NOT NULL DEFAULT 1,created_at TEXT DEFAULT CURRENT_TIMESTAMP,last_used TEXT DEFAULT '');
 CREATE TABLE IF NOT EXISTS webhooks(id INTEGER PRIMARY KEY,name TEXT NOT NULL,target_url TEXT NOT NULL,event_types TEXT NOT NULL,secret_hash TEXT DEFAULT '',active INTEGER NOT NULL DEFAULT 1,created_at TEXT DEFAULT CURRENT_TIMESTAMP);
 CREATE TABLE IF NOT EXISTS maintenance_vendors(id INTEGER PRIMARY KEY,vendor_id INTEGER REFERENCES vendors(id),asset_id INTEGER REFERENCES assets(id),rating INTEGER DEFAULT 0,response_days REAL DEFAULT 0,notes TEXT DEFAULT '');
 CREATE TABLE IF NOT EXISTS organizations(id INTEGER PRIMARY KEY,name TEXT NOT NULL,code TEXT UNIQUE NOT NULL,country_code TEXT DEFAULT '',currency TEXT DEFAULT 'IRR',timezone TEXT DEFAULT 'Asia/Tehran',active INTEGER DEFAULT 1);
 CREATE TABLE IF NOT EXISTS campuses(id INTEGER PRIMARY KEY,organization_id INTEGER NOT NULL REFERENCES organizations(id),name TEXT NOT NULL,code TEXT NOT NULL,address TEXT DEFAULT '',city TEXT DEFAULT '',active INTEGER DEFAULT 1,UNIQUE(organization_id,code));
 CREATE TABLE IF NOT EXISTS asset_unit_links(id INTEGER PRIMARY KEY,asset_id INTEGER NOT NULL REFERENCES assets(id) ON DELETE CASCADE,unit_id INTEGER NOT NULL REFERENCES educational_units(id) ON DELETE CASCADE,relationship TEXT DEFAULT 'مستقر',quantity INTEGER DEFAULT 1,assigned_at TEXT DEFAULT CURRENT_TIMESTAMP,UNIQUE(asset_id,unit_id));
 CREATE TABLE IF NOT EXISTS unit_asset_requirements(id INTEGER PRIMARY KEY,unit_id INTEGER NOT NULL REFERENCES educational_units(id) ON DELETE CASCADE,category_id INTEGER REFERENCES categories(id),asset_name TEXT NOT NULL,required_quantity INTEGER NOT NULL DEFAULT 1,priority TEXT DEFAULT 'عادی',notes TEXT DEFAULT '',UNIQUE(unit_id,asset_name));
 CREATE TABLE IF NOT EXISTS approval_policies(id INTEGER PRIMARY KEY,name TEXT NOT NULL,entity_type TEXT NOT NULL,active INTEGER DEFAULT 1,created_at TEXT DEFAULT CURRENT_TIMESTAMP);
 CREATE TABLE IF NOT EXISTS approval_steps(id INTEGER PRIMARY KEY,policy_id INTEGER NOT NULL REFERENCES approval_policies(id) ON DELETE CASCADE,step_order INTEGER NOT NULL,role_name TEXT NOT NULL,approver_name TEXT DEFAULT '',required INTEGER DEFAULT 1,UNIQUE(policy_id,step_order));
 CREATE TABLE IF NOT EXISTS approval_instances(id INTEGER PRIMARY KEY,policy_id INTEGER NOT NULL REFERENCES approval_policies(id),entity_type TEXT NOT NULL,entity_id INTEGER NOT NULL,status TEXT DEFAULT 'در انتظار',current_step INTEGER DEFAULT 1,created_by TEXT DEFAULT '',created_at TEXT DEFAULT CURRENT_TIMESTAMP,completed_at TEXT DEFAULT '');
 CREATE TABLE IF NOT EXISTS approval_decisions(id INTEGER PRIMARY KEY,instance_id INTEGER NOT NULL REFERENCES approval_instances(id) ON DELETE CASCADE,step_order INTEGER NOT NULL,approver TEXT NOT NULL,decision TEXT NOT NULL,note TEXT DEFAULT '',decided_at TEXT DEFAULT CURRENT_TIMESTAMP,UNIQUE(instance_id,step_order));
 CREATE TABLE IF NOT EXISTS vendor_evaluations(id INTEGER PRIMARY KEY,vendor_id INTEGER NOT NULL REFERENCES vendors(id),work_order_id INTEGER REFERENCES work_orders(id),quality_score INTEGER NOT NULL,delivery_score INTEGER NOT NULL,communication_score INTEGER NOT NULL,cost_score INTEGER NOT NULL,notes TEXT DEFAULT '',evaluated_by TEXT DEFAULT '',evaluated_at TEXT DEFAULT CURRENT_TIMESTAMP,CHECK(quality_score BETWEEN 1 AND 5),CHECK(delivery_score BETWEEN 1 AND 5),CHECK(communication_score BETWEEN 1 AND 5),CHECK(cost_score BETWEEN 1 AND 5));
 CREATE TABLE IF NOT EXISTS asset_failure_signals(id INTEGER PRIMARY KEY,asset_id INTEGER NOT NULL REFERENCES assets(id),signal_type TEXT NOT NULL,severity INTEGER NOT NULL DEFAULT 1,observed_at TEXT DEFAULT CURRENT_TIMESTAMP,source TEXT DEFAULT 'manual',details TEXT DEFAULT '',CHECK(severity BETWEEN 1 AND 5));
 CREATE TABLE IF NOT EXISTS predictive_alerts(id INTEGER PRIMARY KEY,asset_id INTEGER NOT NULL REFERENCES assets(id),risk_score REAL NOT NULL,risk_level TEXT NOT NULL,reason TEXT NOT NULL,recommended_action TEXT DEFAULT '',generated_at TEXT DEFAULT CURRENT_TIMESTAMP,acknowledged INTEGER DEFAULT 0);
 CREATE INDEX IF NOT EXISTS idx_work_orders_status_due ON work_orders(status,due_date);
 CREATE INDEX IF NOT EXISTS idx_work_orders_asset ON work_orders(asset_id,created_at);
 CREATE INDEX IF NOT EXISTS idx_preventive_due ON preventive_plans(active,next_due);
 CREATE INDEX IF NOT EXISTS idx_spare_parts_name ON spare_parts(name);
 CREATE INDEX IF NOT EXISTS idx_assets_active_code ON assets(archived,asset_code);
 CREATE INDEX IF NOT EXISTS idx_assets_active_location ON assets(archived,location_id);
 CREATE INDEX IF NOT EXISTS idx_assets_warranty ON assets(archived,warranty_expiry);
 CREATE INDEX IF NOT EXISTS idx_inventory_count_status ON inventory_counts(status,created_at);
 ''')
 # Add organization scope columns while keeping legacy local records assigned to the default tenant.
 for table,cols in {'assets':[('organization_id','INTEGER DEFAULT 1'),('campus_id','INTEGER DEFAULT 1')],'educational_units':[('organization_id','INTEGER DEFAULT 1'),('campus_id','INTEGER DEFAULT 1')]}.items():
  existing={r['name'] for r in c.execute(f'PRAGMA table_info({table})')}
  for col,decl in cols:
   if col not in existing:c.execute(f'ALTER TABLE {table} ADD COLUMN {col} {decl}')
 c.execute("INSERT OR IGNORE INTO organizations(id,name,code) VALUES(1,'سازمان پیش‌فرض','DEFAULT')")
 c.execute("INSERT OR IGNORE INTO campuses(id,organization_id,name,code) VALUES(1,1,'مرکز اصلی','MAIN')")
 c.execute('UPDATE assets SET organization_id=1,campus_id=1 WHERE organization_id IS NULL OR campus_id IS NULL')
 c.execute('UPDATE educational_units SET organization_id=1,campus_id=1 WHERE organization_id IS NULL OR campus_id IS NULL')
 # Secure webhook signing material is stored separately from legacy hash field.
 whcols={r['name'] for r in c.execute('PRAGMA table_info(webhooks)')}
 if 'secret_key' not in whcols:c.execute("ALTER TABLE webhooks ADD COLUMN secret_key TEXT DEFAULT ''")
 # Ensure optional columns exist in older databases.
 cols={r['name'] for r in c.execute('PRAGMA table_info(assets)')}
 for name,decl in [('tag_code',"TEXT DEFAULT ''"),('asset_type',"TEXT NOT NULL DEFAULT 'فیزیکی'"),('supplier',"TEXT DEFAULT ''"),('purchase_order',"TEXT DEFAULT ''"),('warranty_expiry',"TEXT DEFAULT ''"),('funding_source',"TEXT DEFAULT ''"),('expected_life_months','INTEGER DEFAULT 0'),('parent_asset_id','INTEGER'),('disposal_date',"TEXT DEFAULT ''"),('disposal_reason',"TEXT DEFAULT ''")]:
  if name not in cols: c.execute(f'ALTER TABLE assets ADD COLUMN {name} {decl}')
 if c.execute('SELECT COUNT(*) FROM categories').fetchone()[0]==0:
  c.executemany('INSERT OR IGNORE INTO categories(name) VALUES(?)',[(x,) for x in ['رایانه و تجهیزات IT','تجهیزات شبکه','آزمایشگاهی','اداری و دفتری','آموزشی و کمک‌آموزشی','مبلمان','سایر']])
 if c.execute('SELECT COUNT(*) FROM locations').fetchone()[0]==0:
  c.executemany('INSERT OR IGNORE INTO locations(name) VALUES(?)',[(x,) for x in ['انبار مرکزی','ساختمان اداری','کارگاه کامپیوتر','آزمایشگاه','کلاس‌ها','سایر']])
 c.commit(); c.close()

def money(v):
 try:return f'{int(v or 0):,} ریال'
 except:return '۰ ریال'
def combo_values(table):
 c=dbconn(); rows=c.execute(f'SELECT id,name FROM {table} ORDER BY name').fetchall(); c.close(); return rows

def record_activity(action,detail):
 c=dbconn(); c.execute('INSERT INTO activity(user,action,detail) VALUES(?,?,?)',('اپراتور محلی',action,detail)); c.commit(); c.close()

class EduAsset(Gtk.Window):
 def __init__(self):
  super().__init__(title='EduAsset | مدیریت دارایی‌های آموزشی')
  self.set_default_size(1280,820); self.set_position(Gtk.WindowPosition.CENTER); self.set_size_request(980,650)
  self.connect('destroy',Gtk.main_quit); self.current_page='dashboard'; self.language='fa'
  try:self.language=json.loads(CONFIG.read_text()).get('language','fa')
  except Exception:pass
  self.apply_css(); self.build(); self.show_all(); self.show_page('dashboard')
 def apply_css(self):
  css=b'''
  window{background:#f1f5f9;color:#172033;font-family:'Vazirmatn','Noto Sans Arabic','DejaVu Sans',sans-serif}
  .sidebar{background:#111827;color:#d7deea}
  .brand{font-size:20px;font-weight:800;color:#fff;padding:22px 15px 25px;border-bottom:1px solid #263244;margin-bottom:12px}
  .nav{background:transparent;color:#cbd5e1;border:0;border-radius:11px;padding:12px 13px;margin:3px 10px;font-size:13px;font-weight:600;min-height:42px}
  .nav:checked{background:#4f46e5;color:#fff;box-shadow:0 4px 14px alpha(#4f46e5,.28)} .nav:hover{background:#273449;color:#fff}
  .topbar{background:rgba(255,255,255,.98);border-bottom:1px solid #e2e8f0;padding:14px 25px}
  .page-title{font-size:20px;font-weight:800;color:#172033}
  .muted{color:#64748b;font-size:11px}
  .panel{background:#fff;border:1px solid #e8edf5;border-radius:14px;padding:16px}
  .metric{background:#fff;border:1px solid #e8edf5;border-radius:14px;padding:17px}
  .metric-num{font-size:25px;font-weight:800;color:#4f46e5}
  button{padding:8px 14px;border-radius:9px;min-height:36px;border:1px solid #e2e8f0;background:#fff;color:#334155;font-weight:600}
  button:hover{background:#eef2ff;color:#4338ca;border-color:#c7d2fe}
  entry,combobox,spinbutton,textview{padding:8px;border-radius:8px;border:1px solid #dbe3ee;background:#fff}
  treeview{background:#fff;color:#263449} treeview.view:selected{background:#e0e7ff;color:#312e81}
  treeview header button{background:#f8fafc;color:#475569;font-weight:700;border:0;border-radius:0;padding:11px}
  scrolledwindow{border:1px solid #e5eaf2;border-radius:10px}
  progressbar trough{background:#eef2f7;border-radius:99px;min-height:8px} progressbar progress{background:#6366f1;border-radius:99px;min-height:8px}
  .primary{background:#4f46e5;color:#fff;border-color:#4f46e5} .primary:hover{background:#4338ca;color:#fff}
  .subtitle{color:#64748b;font-size:11px}
  '''
  p=Gtk.CssProvider(); p.load_from_data(css); Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),p,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
 def build(self):
  root=Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL,spacing=0); self.add(root)
  side=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=5); side.set_size_request(258,-1); side.get_style_context().add_class('sidebar')
  side_scroll=Gtk.ScrolledWindow(); side_scroll.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC); side_scroll.set_min_content_width(258); side_scroll.add(side); root.pack_start(side_scroll,False,False,0)
  brand=Gtk.Label(label='◆  EduAsset\nمدیریت دارایی‌های آموزشی'); self.brand=brand; brand.get_style_context().add_class('brand'); side.pack_start(brand,False,False,8)
  self.stack=Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE); self.stack.set_transition_duration(140)
  self.navs={}
  for key,label,ico in [('dashboard','نمای کلی','▦'),('assets','فهرست تجهیزات','▣'),('inventory','انبارگردانی','⌕'),('transfers','درخواست‌های انتقال','⇄'),('maintenance','سوابق تعمیرات','⚒'),('workorders','درخواست‌های کار','▧'),('preventive','سرویس دوره‌ای','◷'),('reports','گزارش‌ها و پشتیبان','▤'),('loans','امانت و تحویل','⇥'),('education','ساختار آموزشی','▦'),('inspections','بازرسی تجهیزات','✓'),('analytics','هزینه و چرخه عمر','◫'),('integrations','اتصال‌های سازمانی','⌘'),('resources','کیت و رزرو','▣'),('costs','ثبت هزینه‌ها','₨'),('shortages','نیازسنجی تجهیزات','▥'),('approvals','تأییدهای چندمرحله‌ای','✓'),('vendors','ارزیابی پیمانکاران','★'),('risks','هشدار ریسک خرابی','⚑')]:
   b=Gtk.ToggleButton(label=f'{ico}   {label}'); b.set_halign(Gtk.Align.FILL); b.get_child().set_xalign(1.0); b.get_style_context().add_class('nav'); b.connect('toggled',self.nav_toggled,key); side.pack_start(b,False,False,0); self.navs[key]=b
  side.pack_start(Gtk.Label(label=''),True,True,0)
  profile=Gtk.Label(label='●  مدیر دارایی‌ها\n     محیط دسکتاپ محلی',xalign=1); profile.set_margin_start(14); profile.set_margin_end(14); profile.set_margin_top(12); profile.set_margin_bottom(10); profile.set_line_wrap(True); profile.get_style_context().add_class('muted'); side.pack_start(profile,False,False,0)
  self.footer=Gtk.Label(label='نسخه دسکتاپ Python • 1.3.2',xalign=.5); self.footer.set_margin_bottom(15); side.pack_end(self.footer,False,False,8)
  main=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=0); root.pack_start(main,True,True,0)
  top=Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL,spacing=12); top.get_style_context().add_class('topbar'); main.pack_start(top,False,False,0)
  title_box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=2)
  self.heading=Gtk.Label(label='نمای کلی',xalign=0); self.heading.get_style_context().add_class('page-title'); title_box.pack_start(self.heading,False,False,0)
  self.page_subtitle=Gtk.Label(label='گزارش لحظه‌ای وضعیت دارایی‌های آموزشی',xalign=0); self.page_subtitle.get_style_context().add_class('subtitle'); title_box.pack_start(self.page_subtitle,False,False,0)
  top.pack_start(title_box,True,True,0)
  self.global_search=Gtk.SearchEntry(); self.global_search.set_placeholder_text('جستجوی سریع تجهیزات…'); self.global_search.set_size_request(230,-1); self.global_search.connect('activate',self.global_search_go); top.pack_start(self.global_search,False,False,4)
  self.status=Gtk.Label(label='● آماده',xalign=1); self.status.get_style_context().add_class('muted'); top.pack_end(self.status,False,False,0)
  self.lang_button=Gtk.Button(label='English'); self.lang_button.connect('clicked',self.toggle_language); top.pack_end(self.lang_button,False,False,0)
  self.content=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=16); self.content.set_border_width(18)
  self.content_scroll=Gtk.ScrolledWindow(); self.content_scroll.set_policy(Gtk.PolicyType.AUTOMATIC,Gtk.PolicyType.AUTOMATIC); self.content_scroll.set_shadow_type(Gtk.ShadowType.NONE); self.content_scroll.add(self.content); main.pack_start(self.content_scroll,True,True,0)
 def global_search_go(self,*a):
  query=self.global_search.get_text().strip()
  if not query:return
  self.show_page('assets')
  if hasattr(self,'search'):
   self.search.set_text(query)
   self.refresh_assets()
 def nav_toggled(self,b,key):
  if b.get_active():
   for k,x in self.navs.items():
    if k!=key:x.handler_block_by_func(self.nav_toggled); x.set_active(False); x.handler_unblock_by_func(self.nav_toggled)
   self.show_page(key)
 def show_page(self,key):
  self.current_page=key; labels={'dashboard':'نمای کلی','assets':'مدیریت تجهیزات','inventory':'شمارش و تطبیق موجودی','transfers':'گردش‌کار انتقال تجهیزات','maintenance':'سوابق تعمیرات','workorders':'درخواست‌های کار','preventive':'سرویس دوره‌ای','reports':'گزارش‌ها و پشتیبان‌گیری','loans':'امانت و تحویل تجهیزات','education':'ساختار آموزشی','inspections':'بازرسی تجهیزات','analytics':'هزینه و چرخه عمر','integrations':'اتصال‌های سازمانی','resources':'کیت و رزرو منابع','costs':'ثبت هزینه‌های چرخه عمر','shortages':'نیازسنجی تجهیزات','approvals':'گردش‌کار تأیید چندمرحله‌ای','vendors':'ارزیابی پیمانکاران','risks':'تحلیل ریسک خرابی'}
  self.heading.set_text(labels[key])
  subtitles={'dashboard':'گزارش لحظه‌ای وضعیت دارایی‌های آموزشی','assets':'بانک اطلاعات و شناسنامه تجهیزات','inventory':'شمارش فیزیکی و تطبیق موجودی','transfers':'پیگیری و تأیید جابه‌جایی تجهیزات','maintenance':'تاریخچه سرویس و تعمیرات','workorders':'مدیریت درخواست‌ها و دستورکارها','preventive':'برنامه‌ریزی سرویس‌های دوره‌ای','reports':'گزارش‌گیری و حفاظت از اطلاعات','loans':'تحویل، امانت و بازگشت تجهیزات','education':'مدیریت ساختار مراکز آموزشی','inspections':'بازرسی و کنترل سلامت تجهیزات','analytics':'تحلیل هزینه و چرخه عمر دارایی','integrations':'اتصال سرویس‌ها و API سازمانی','resources':'کیت‌ها و رزرو منابع مشترک','costs':'ثبت هزینه‌های نگهداری و بهره‌برداری','shortages':'نیازسنجی و کسری تجهیزات','approvals':'تأیید مرحله‌ای عملیات','vendors':'پایش کیفیت پیمانکاران','risks':'هشدارهای ریسک خرابی'}
  subtitles_en={'dashboard':'Live overview of educational assets','assets':'Asset register and equipment records','inventory':'Physical count and inventory reconciliation','transfers':'Track and approve equipment movements','maintenance':'Maintenance and repair history','workorders':'Manage requests and work orders','preventive':'Plan recurring maintenance','reports':'Reports and data protection','loans':'Equipment checkout, loans and returns','education':'Manage educational locations','inspections':'Equipment inspections and condition checks','analytics':'Asset lifecycle and cost analysis','integrations':'Organization APIs and integrations','resources':'Equipment kits and shared reservations','costs':'Record lifecycle and operating costs','shortages':'Equipment needs and shortages','approvals':'Multi-step operation approvals','vendors':'Contractor performance','risks':'Equipment failure risk alerts'}
  self.page_subtitle.set_text((subtitles_en if self.language=='en' else subtitles).get(key,''))
  self.clear()
  {'dashboard':self.page_dashboard,'assets':self.page_assets,'inventory':self.page_inventory,'transfers':self.page_transfers,'maintenance':self.page_maintenance,'workorders':self.page_workorders,'preventive':self.page_preventive,'reports':self.page_reports,'loans':self.page_loans,'education':self.page_education,'inspections':self.page_inspections,'analytics':self.page_analytics,'integrations':self.page_integrations,'resources':self.page_resources,'costs':self.page_costs,'shortages':self.page_shortages,'approvals':self.page_approvals,'vendors':self.page_vendors,'risks':self.page_risks}[key]()
  self.content.show_all(); self.apply_language(); GLib.timeout_add(250,self.scroll_content_top)
 def scroll_content_top(self):
  try:self.content_scroll.get_vadjustment().set_value(0)
  except Exception:pass
  return False
 def toggle_language(self,*a):
  self.language='en' if self.language=='fa' else 'fa'; CONFIG.write_text(json.dumps({'language':self.language},ensure_ascii=False)); self.apply_language()
 def apply_language(self):
  en=self.language=='en'; self.lang_button.set_label('فارسی' if en else 'English')
  self.set_title('EduAsset | Educational Asset Management' if en else 'EduAsset | مدیریت دارایی‌های آموزشی')
  self.heading.set_text({'dashboard':'Dashboard','assets':'Asset Management','inventory':'Inventory Count & Reconciliation','transfers':'Asset Transfer Workflow','maintenance':'Maintenance History','workorders':'Work Orders','preventive':'Preventive Maintenance','reports':'Reports & Backup','loans':'Loans & Handover','education':'Educational Structure','inspections':'Inspections','analytics':'Lifecycle & Costs','integrations':'Integrations','resources':'Kits & Reservations','costs':'Lifecycle Costs','shortages':'Equipment Needs','approvals':'Multi-step Approvals','vendors':'Vendor Evaluation','risks':'Failure Risk Alerts'}.get(self.current_page,'') if en else {'dashboard':'نمای کلی','assets':'مدیریت تجهیزات','inventory':'شمارش و تطبیق موجودی','transfers':'گردش‌کار انتقال تجهیزات','maintenance':'سوابق تعمیرات','workorders':'درخواست‌های کار','preventive':'سرویس دوره‌ای','reports':'گزارش‌ها و پشتیبان‌گیری','loans':'امانت و تحویل تجهیزات','education':'ساختار آموزشی','inspections':'بازرسی تجهیزات','analytics':'هزینه و چرخه عمر','integrations':'اتصال‌های سازمانی','resources':'کیت و رزرو منابع','costs':'ثبت هزینه‌های چرخه عمر','shortages':'نیازسنجی تجهیزات','approvals':'گردش‌کار تأیید چندمرحله‌ای','vendors':'ارزیابی پیمانکاران','risks':'تحلیل ریسک خرابی'}.get(self.current_page,''))
  self.status.set_text('Ready' if en and self.status.get_text()=='آماده' else ('آماده' if not en and self.status.get_text()=='Ready' else self.status.get_text()))
  labels_fa={'▦   نمای کلی':'▦   Dashboard','▣   فهرست تجهیزات':'▣   Assets','⌕   انبارگردانی':'⌕   Inventory','⇄   درخواست‌های انتقال':'⇄   Transfers','⚒   سوابق تعمیرات':'⚒   Maintenance History','▧   درخواست‌های کار':'▧   Work Orders','◷   سرویس دوره‌ای':'◷   Preventive Maintenance','▤   گزارش‌ها و پشتیبان':'▤   Reports','⇥   امانت و تحویل':'⇥   Loans','▦   ساختار آموزشی':'▦   Education Structure','✓   بازرسی تجهیزات':'✓   Inspections','◫   هزینه و چرخه عمر':'◫   Lifecycle Costs','⌘   اتصال‌های سازمانی':'⌘   Integrations'}
  labels_en={v:k for k,v in labels_fa.items()}
  for b in self.navs.values():
   old=b.get_label(); b.set_label((labels_fa if en else labels_en).get(old,old))
  self.brand.set_text('EduAsset\nEducational Asset Management' if en else 'EduAsset\nمدیریت دارایی آموزشی')
  self.footer.set_text('Python Desktop • Version 1.3.2' if en else 'نسخه دسکتاپ Python • 1.3.2')
  self.set_direction(Gtk.TextDirection.LTR if en else Gtk.TextDirection.RTL)
  self.apply_widget_translations(self.content)
 def apply_widget_translations(self,widget):
  translations={'＋ ثبت تجهیز':'＋ Add Asset','＋ درخواست تعمیر':'＋ Repair Request','＋ انبارگردانی':'＋ Inventory Count','＋ ثبت تجهیز جدید':'＋ Add Asset','بانک اطلاعات تجهیزات':'Asset Register','خروجی CSV':'Export CSV','ویرایش':'Edit','ثبت تعمیر':'Log Maintenance','بایگانی':'Archive','کد اموال':'Asset Tag','نام تجهیز':'Asset Name','دسته‌بندی':'Category','محل استقرار':'Location','تحویل‌گیرنده':'Assigned To','وضعیت':'Status','وضعیت فیزیکی':'Condition','شناسه':'ID','کل تجهیزات':'Total Assets','تجهیزات فعال':'Active Assets','نیازمند رسیدگی':'Needs Attention','ارزش خرید ثبت‌شده':'Recorded Purchase Value','انتقال در انتظار':'Pending Transfers','پایان گارانتی تا ۳۰ روز':'Warranty Expiring in 30 Days','کد':'Asset Tag','نام':'Name','تجهیز':'Asset','مبدأ':'From','مقصد':'To','زمان':'Date / Time','نتیجه':'Result','شمارش‌شده':'Counted','شمارش نشده':'Not Counted','شناسه':'ID','برند':'Brand','مدل':'Model','شماره سریال':'Serial Number','کد برچسب':'Label Code','تاریخ خرید (YYYY-MM-DD)':'Purchase Date (YYYY-MM-DD)','قیمت خرید (ریال)':'Purchase Price','تأمین‌کننده':'Supplier','شماره سفارش خرید':'Purchase Order','پایان گارانتی (YYYY-MM-DD)':'Warranty Expiry','منبع تأمین اعتبار':'Funding Source','عمر مفید (ماه)':'Useful Life (months)','توضیحات':'Notes','نوع دارایی':'Asset Type','وضعیت فیزیکی':'Condition','سالم':'Good','نیازمند تعمیر':'Needs Repair','خراب':'Damaged','فرسوده':'Worn','فعال':'Active','غیرفعال':'Inactive','در تعمیر':'Under Repair','اسقاط‌شده':'Disposed','فیزیکی':'Physical','دیجیتال':'Digital','مجوز نرم‌افزار':'Software License','— انتخاب کنید —':'— Select —','انصراف':'Cancel','ذخیره اطلاعات':'Save','ثبت تجهیز جدید':'Add New Asset','کد اموال و نام تجهیز الزامی است.':'Asset tag and asset name are required.','ابتدا یک تجهیز را انتخاب کنید.':'Select an asset first.','یک تجهیز را انتخاب کنید.':'Select an asset.','تجهیزات ثبت‌شده':'Recently Registered Assets','کل تجهیزات':'Total Assets','تجهیزات فعال':'Active Assets','نیازمند رسیدگی':'Needs Attention','ارزش خرید ثبت‌شده':'Recorded Purchase Value','انتقال در انتظار':'Pending Transfers','پایان گارانتی تا ۳۰ روز':'Warranty Expiring in 30 Days','＋ شروع شمارش جدید':'＋ Start New Count','دوره‌های انبارگردانی':'Inventory Count Sessions','عنوان دوره':'Session Name','محدوده':'Scope','همه مکان‌ها':'All Locations','ایجاد دوره':'Create Session','باز کردن دوره انتخاب‌شده':'Open Selected Session','باز کردن پوشه داده‌ها':'Open Data Folder','پشتیبان‌گیری از پایگاه داده':'Back Up Database','اجرا':'Run','سوابق تعمیر و نگهداری':'Maintenance History','＋ ثبت درخواست جدید':'＋ New Work Request','درخواست‌ها و دستورکارهای تعمیراتی':'Work Orders & Maintenance Requests','درخواست تعمیر یا پشتیبانی':'Repair or Support Request','درخواست‌دهنده':'Requested By','مسئول رسیدگی':'Assigned Technician','اولویت':'Priority','مهلت':'Due Date','＋ تعریف برنامه':'＋ Add Plan','برنامه سرویس و نگهداری پیشگیرانه':'Preventive Maintenance Plans','برنامه‌های فعال':'Active Plans','سرویس‌های سررسیدشده':'Overdue Maintenance','ایجاد دستورکار برای برنامه انتخاب‌شده':'Generate Work Order for Selected Plan','ذخیره برنامه':'Save Plan','عنوان برنامه':'Plan Name','فاصله (روز)':'Interval (days)','موعد بعدی':'Next Due Date','دستورالعمل':'Instructions','تجهیز':'Asset','عنوان':'Title','شرح':'Description','مسئول':'Assigned To','شروع کار':'Start Work','تکمیل کار':'Complete Work','لغو':'Cancel','جدید':'New','در حال انجام':'In Progress','تکمیل‌شده':'Completed','لغوشده':'Cancelled','کم':'Low','متوسط':'Medium','زیاد':'High','فوری':'Urgent','سررسید شده':'Overdue','برنامه‌ریزی شده':'Scheduled','＋ درخواست انتقال':'＋ Request Transfer','تأیید انتقال':'Approve Transfer','رد درخواست':'Reject Request','محل مقصد':'Destination','تحویل‌گیرنده جدید':'New Assignee','علت انتقال':'Reason','درخواست‌های انتقال':'Transfer Requests','گزارش‌ها و نگهداری اطلاعات':'Reports & Data Protection','گزارش تعمیرات (CSV)':'Maintenance Report (CSV)','خروجی کامل تجهیزات (CSV)':'Full Asset Export (CSV)','نسخه دسکتاپ Python • 1.0.0':'Python Desktop • Version 1.3.2'}
  if self.language!='en':translations={v:k for k,v in translations.items()}
  if isinstance(widget,Gtk.Label):
   t=translations.get(widget.get_text());
   if t:widget.set_text(t)
  elif isinstance(widget,Gtk.Button):
   t=translations.get(widget.get_label());
   if t:widget.set_label(t)
  elif isinstance(widget,Gtk.Entry):
   t=translations.get(widget.get_placeholder_text());
   if t:widget.set_placeholder_text(t)
  elif isinstance(widget,Gtk.Container):
   for child in widget.get_children():self.apply_widget_translations(child)
  if isinstance(widget,Gtk.TreeView):
   for col in widget.get_columns():
    t=translations.get(col.get_title());
    if t:col.set_title(t)
 def clear(self):
  for x in self.content.get_children():self.content.remove(x)
 def panel(self):
  b=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=10); b.set_border_width(14); b.get_style_context().add_class('panel'); return b
 def title_row(self,title,button=None,cb=None):
  r=Gtk.Box(spacing=8); l=Gtk.Label(label=title,xalign=0); l.get_style_context().add_class('page-title'); r.pack_start(l,True,True,0)
  if button:
   b=Gtk.Button(label=button); b.get_style_context().add_class('primary'); b.connect('clicked',cb); r.pack_end(b,False,False,0)
  self.content.pack_start(r,False,False,0)
 def metrics(self,items):
  grid=Gtk.Grid(column_spacing=7,row_spacing=12); grid.set_column_homogeneous(True)
  for i,(label,value) in enumerate(items):
   p=self.panel(); p.set_size_request(150,92); p.get_style_context().add_class('metric')
   l=Gtk.Label(label=label,xalign=1); l.get_style_context().add_class('muted')
   v=Gtk.Label(label=str(value),xalign=1); v.get_style_context().add_class('metric-num')
   p.pack_start(l,False,False,4); p.pack_start(v,False,False,7)
   grid.attach(p,i%4,i//4,1,1)
  self.content.pack_start(grid,False,False,0)
 def quick_actions(self):
  bar=Gtk.Box(spacing=8)
  for label,cb in [('＋ ثبت تجهیز',lambda *_:self.asset_dialog()),('＋ درخواست تعمیر',self.new_work_order),('＋ انبارگردانی',self.new_count)]:
   b=Gtk.Button(label=label); b.connect('clicked',cb)
   if label=='＋ ثبت تجهیز':b.get_style_context().add_class('primary')
   bar.pack_start(b,False,False,0)
  self.content.pack_start(bar,False,False,0)
 def tree(self,headers,rows,weights=None):
  store=Gtk.ListStore(*([int]+[str]*(len(headers)-1))) if rows and isinstance(rows[0][0],int) else Gtk.ListStore(*([str]*len(headers)))
  for row in rows:store.append([x if i==0 and isinstance(x,int) else str(x) if x is not None else '' for i,x in enumerate(row)])
  view=Gtk.TreeView(model=store); view.set_headers_clickable(True); view.set_enable_search(True); view.set_search_column(1 if len(headers)>1 else 0); view.set_grid_lines(Gtk.TreeViewGridLines.HORIZONTAL); view.get_selection().set_mode(Gtk.SelectionMode.SINGLE)
  view.set_fixed_height_mode(False); view.set_activate_on_single_click(False)
  for i,h in enumerate(headers):
   r=Gtk.CellRendererText(); r.set_padding(8,7); col=Gtk.TreeViewColumn(h,r,text=i); col.set_resizable(True); col.set_clickable(True); col.set_sort_column_id(i); col.set_min_width((weights or {}).get(i,105)); col.set_sizing(Gtk.TreeViewColumnSizing.GROW_ONLY); col.set_alignment(.5 if i==0 else 0); view.append_column(col)
  sc=Gtk.ScrolledWindow(); sc.set_policy(Gtk.PolicyType.AUTOMATIC,Gtk.PolicyType.AUTOMATIC); sc.set_min_content_height(300); sc.add(view); return sc,view,store
 def page_dashboard(self):
  c=dbconn(); total=c.execute('SELECT COUNT(*) FROM assets WHERE archived=0').fetchone()[0]; active=c.execute("SELECT COUNT(*) FROM assets WHERE archived=0 AND status='فعال'").fetchone()[0]; repair=c.execute("SELECT COUNT(*) FROM assets WHERE archived=0 AND (condition LIKE '%خراب%' OR status LIKE '%تعمیر%')").fetchone()[0]; value=c.execute('SELECT COALESCE(SUM(purchase_price),0) FROM assets WHERE archived=0').fetchone()[0]; pending=c.execute("SELECT COUNT(*) FROM asset_transfer_requests WHERE status='pending'").fetchone()[0]; open_work=c.execute("SELECT COUNT(*) FROM work_orders WHERE status IN ('جدید','در حال انجام')").fetchone()[0]; pm_due=c.execute("SELECT COUNT(*) FROM preventive_plans WHERE active=1 AND next_due<=?",(TODAY,)).fetchone()[0]; warranty=c.execute("SELECT COUNT(*) FROM assets WHERE archived=0 AND warranty_expiry<>'' AND warranty_expiry BETWEEN ? AND date(?, '+30 day')",(TODAY,TODAY)).fetchone()[0]
  self.metrics([('کل تجهیزات',total),('تجهیزات فعال',active),('نیازمند رسیدگی',repair),('ارزش خرید ثبت‌شده',f'{value/1_000_000_000:.2f} میلیارد ریال'),('انتقال در انتظار',pending),('درخواست کار باز',open_work),('سرویس سررسیدشده',pm_due),('پایان گارانتی تا ۳۰ روز',warranty)])
  self.quick_actions()
  chart_row=Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL,spacing=16)
  cat_panel=self.panel(); cat_panel.set_hexpand(True); cat_panel.pack_start(Gtk.Label(label='ارزش و تعداد تجهیزات به تفکیک دسته‌بندی',xalign=1),False,False,4)
  cat_rows=c.execute("SELECT COALESCE(cat.name,'سایر'),COUNT(a.id),COALESCE(SUM(a.purchase_price),0) FROM assets a LEFT JOIN categories cat ON cat.id=a.category_id WHERE a.archived=0 GROUP BY cat.name ORDER BY COUNT(a.id) DESC LIMIT 6").fetchall()
  max_count=max([int(x[1]) for x in cat_rows] or [1])
  for name,count,amount in cat_rows:
   line=Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL,spacing=8); label=Gtk.Label(label=f'{name}  ({count})',xalign=1); label.set_size_request(180,-1); line.pack_start(label,False,False,0)
   bar=Gtk.ProgressBar(); bar.set_fraction(float(count)/max_count); bar.set_show_text(False); bar.set_hexpand(True); line.pack_start(bar,True,True,0); cat_panel.pack_start(line,False,False,5)
  health_panel=self.panel(); health_panel.set_size_request(280,-1); health_panel.pack_start(Gtk.Label(label='وضعیت سلامت تجهیزات',xalign=1),False,False,4)
  health_rows=c.execute('SELECT condition,COUNT(*) FROM assets WHERE archived=0 GROUP BY condition ORDER BY COUNT(*) DESC').fetchall()
  health_total=max(1,sum(int(x[1]) for x in health_rows))
  for name,count in health_rows:
   line=Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL,spacing=8); label=Gtk.Label(label=f'{name}  ·  {count}',xalign=1); label.set_size_request(125,-1); line.pack_start(label,False,False,0)
   bar=Gtk.ProgressBar(); bar.set_fraction(float(count)/health_total); bar.set_hexpand(True); line.pack_start(bar,True,True,0); health_panel.pack_start(line,False,False,6)
  chart_row.pack_start(cat_panel,True,True,0); chart_row.pack_start(health_panel,False,False,0); self.content.pack_start(chart_row,False,False,0)
  self.title_row('تجهیزات ثبت‌شده')
  rows=c.execute('''SELECT a.asset_code,a.name,COALESCE(cat.name,''),COALESCE(loc.name,''),a.assigned_to,a.status FROM assets a LEFT JOIN categories cat ON cat.id=a.category_id LEFT JOIN locations loc ON loc.id=a.location_id WHERE a.archived=0 ORDER BY a.id DESC LIMIT 12''').fetchall(); c.close()
  sc,_,_=self.tree(['کد اموال','نام تجهیز','دسته‌بندی','محل استقرار','تحویل‌گیرنده','وضعیت'],[tuple(r) for r in rows]); self.content.pack_start(sc,True,True,0)
 def page_assets(self):
  self.title_row('بانک اطلاعات تجهیزات', '＋ ثبت تجهیز جدید',lambda *_:self.asset_dialog())
  bar=Gtk.Box(spacing=8); self.search=Gtk.SearchEntry(); self.search.set_placeholder_text('جست‌وجو در کد، نام، سریال، محل یا تحویل‌گیرنده…'); self.search.connect('search-changed',lambda *_:self.refresh_assets()); bar.pack_start(self.search,True,True,0)
  exp=Gtk.Button(label='خروجی CSV'); exp.connect('clicked',self.export_assets); bar.pack_end(exp,False,False,0); self.content.pack_start(bar,False,False,0)
  self.asset_store=Gtk.ListStore(int,str,str,str,str,str,str,str)
  self.asset_view=Gtk.TreeView(model=self.asset_store); self.asset_view.set_headers_clickable(True); self.asset_view.set_enable_search(True); self.asset_view.set_search_column(2); self.asset_view.set_grid_lines(Gtk.TreeViewGridLines.HORIZONTAL); self.asset_view.get_selection().set_mode(Gtk.SelectionMode.SINGLE)
  for i,h in enumerate(['شناسه','کد اموال','نام تجهیز','دسته‌بندی','محل استقرار','تحویل‌گیرنده','وضعیت عملیاتی','سلامت فیزیکی']):
   r=Gtk.CellRendererText(); col=Gtk.TreeViewColumn(h,r,text=i); col.set_resizable(True); col.set_clickable(True); col.set_sort_column_id(i); col.set_min_width(105); self.asset_view.append_column(col)
  self.asset_view.connect('row-activated',self.asset_row_activated)
  sc=Gtk.ScrolledWindow(); sc.set_min_content_height(440); sc.set_policy(Gtk.PolicyType.AUTOMATIC,Gtk.PolicyType.AUTOMATIC); sc.add(self.asset_view); self.content.pack_start(sc,True,True,0)
  actions=Gtk.Box(spacing=8)
  for label,cb in [('ویرایش',self.edit_selected),('ثبت تعمیر',self.maintain_selected),('بایگانی',self.archive_selected)]:
   b=Gtk.Button(label=label); b.connect('clicked',cb); actions.pack_start(b,False,False,0)
  self.content.pack_start(actions,False,False,0); self.refresh_assets()
 def refresh_assets(self):
  if not hasattr(self,'asset_store'):return
  q=self.search.get_text().strip() if hasattr(self,'search') else ''; c=dbconn(); rows=c.execute('''SELECT a.id,a.asset_code,a.name,COALESCE(cat.name,''),COALESCE(loc.name,''),a.assigned_to,a.status,a.condition FROM assets a LEFT JOIN categories cat ON cat.id=a.category_id LEFT JOIN locations loc ON loc.id=a.location_id WHERE a.archived=0 AND (a.asset_code LIKE ? OR a.name LIKE ? OR a.serial_number LIKE ? OR loc.name LIKE ? OR a.assigned_to LIKE ?) ORDER BY a.id DESC''',tuple(['%'+q+'%']*5)).fetchall(); c.close(); self.asset_store.clear()
  for r in rows:self.asset_store.append(list(r))
 def selected_asset(self):
  model,it=self.asset_view.get_selection().get_selected(); return model[it][0] if it else None
 def asset_row_activated(self,*a):self.edit_selected()
 def edit_selected(self,*a):
  i=self.selected_asset()
  if i:self.asset_dialog(i)
  else:self.info('ابتدا یک تجهیز را انتخاب کنید.')
 def asset_dialog(self,asset_id=None):
  c=dbconn(); row=c.execute('SELECT * FROM assets WHERE id=?',(asset_id,)).fetchone() if asset_id else None
  d=Gtk.Dialog(title='ویرایش شناسنامه تجهیز' if row else 'ثبت تجهیز جدید',transient_for=self,flags=Gtk.DialogFlags.MODAL); d.add_buttons('انصراف',Gtk.ResponseType.CANCEL,'ذخیره تجهیز',Gtk.ResponseType.OK); d.set_default_size(760,680); d.set_resizable(True)
  area=d.get_content_area(); area.set_spacing(10)
  intro=Gtk.Label(label='اطلاعات را در سه مرحله وارد کنید. موارد ستاره‌دار الزامی هستند.',xalign=1); intro.get_style_context().add_class('muted'); intro.set_margin_start(18); intro.set_margin_top(12); area.pack_start(intro,False,False,0)
  book=Gtk.Notebook(); book.set_scrollable(True); book.set_border_width(12); area.pack_start(book,True,True,0)
  entries={}; combos={}
  def page(title,description):
   box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=12); box.set_border_width(16)
   note=Gtk.Label(label=description,xalign=1); note.get_style_context().add_class('muted'); box.pack_start(note,False,False,0)
   grid=Gtk.Grid(column_spacing=14,row_spacing=12); box.pack_start(grid,False,False,0); book.append_page(box,Gtk.Label(label=title)); return grid
  def entry_field(grid,key,label,placeholder='',value='',required=False):
   rownum=max([grid.child_get_property(w,'top-attach') for w in grid.get_children()],default=-1)+1
   lab=Gtk.Label(label=label+('  *' if required else ''),xalign=1); lab.set_width_chars(22)
   e=Gtk.Entry(); e.set_hexpand(True); e.set_placeholder_text(placeholder); e.set_text(str(value or ''))
   grid.attach(lab,1,rownum,1,1); grid.attach(e,0,rownum,1,1); entries[key]=e
  def combo_field(grid,key,label,values,selected=None,with_ids=False):
   rownum=max([grid.child_get_property(w,'top-attach') for w in grid.get_children()],default=-1)+1
   lab=Gtk.Label(label=label,xalign=1); lab.set_width_chars(22); cb=Gtk.ComboBoxText()
   if with_ids: cb.append('','— انتخاب کنید —')
   for val in values:
    if with_ids: cb.append(str(val['id']),val['name'])
    else: cb.append_text(val)
   if selected is not None:
    if with_ids: cb.set_active_id(str(selected))
    else: cb.set_active(values.index(selected) if selected in values else 0)
   else: cb.set_active(0)
   cb.set_hexpand(True); grid.attach(lab,1,rownum,1,1); grid.attach(cb,0,rownum,1,1); combos[key]=cb
  g=page('۱. مشخصات اصلی','شناسه و مشخصات فنی تجهیز را وارد کنید.')
  entry_field(g,'asset_code','کد اموال','مثلاً EDU-IT-0001',row['asset_code'] if row else '',True)
  entry_field(g,'name','نام تجهیز','مثلاً رایانه آزمایشگاه',row['name'] if row else '',True)
  combo_field(g,'category','دسته‌بندی',combo_values('categories'),row['category_id'] if row else None,True)
  entry_field(g,'brand','برند','مثلاً Dell یا HP',row['brand'] if row else '')
  entry_field(g,'model','مدل','مدل یا شماره محصول',row['model'] if row else '')
  entry_field(g,'serial_number','شماره سریال','شماره درج‌شده روی دستگاه',row['serial_number'] if row else '')
  g=page('۲. محل و وضعیت','محل استقرار و شخص تحویل‌گیرنده را مشخص کنید.')
  combo_field(g,'location','محل استقرار',combo_values('locations'),row['location_id'] if row else None,True)
  entry_field(g,'assigned_to','تحویل‌گیرنده','نام شخص یا واحد',row['assigned_to'] if row else '')
  entry_field(g,'tag_code','کد برچسب / QR','در صورت متفاوت بودن با کد اموال',row['tag_code'] if row else '')
  combo_field(g,'asset_type','نوع دارایی',['فیزیکی','دیجیتال','مجوز نرم‌افزار'],row['asset_type'] if row else 'فیزیکی')
  combo_field(g,'status','وضعیت عملیاتی',['فعال','غیرفعال','در تعمیر','اسقاط‌شده'],row['status'] if row else 'فعال')
  combo_field(g,'condition','سلامت فیزیکی',['سالم','نیازمند تعمیر','خراب','فرسوده'],row['condition'] if row else 'سالم')
  g=page('۳. خرید و گارانتی','اطلاعات مالی و ضمانت را در صورت موجود بودن تکمیل کنید.')
  entry_field(g,'purchase_date','تاریخ خرید','YYYY-MM-DD',row['purchase_date'] if row else '')
  entry_field(g,'purchase_price','قیمت خرید (ریال)','فقط عدد؛ نمونه: 250000000',row['purchase_price'] if row else '0')
  entry_field(g,'supplier','تأمین‌کننده','نام فروشنده یا شرکت',row['supplier'] if row else '')
  entry_field(g,'purchase_order','شماره سفارش','شماره فاکتور یا سفارش',row['purchase_order'] if row else '')
  entry_field(g,'warranty_expiry','پایان گارانتی','YYYY-MM-DD',row['warranty_expiry'] if row else '')
  entry_field(g,'funding_source','منبع تأمین اعتبار','مثلاً بودجه تجهیز کارگاه',row['funding_source'] if row else '')
  entry_field(g,'expected_life_months','عمر مفید (ماه)','مثلاً 60',row['expected_life_months'] if row else '0')
  entry_field(g,'notes','توضیحات','اطلاعات تکمیلی و نکات مهم',row['notes'] if row else '')
  d.show_all(); response=d.run()
  if response==Gtk.ResponseType.OK:
   v={k:e.get_text().strip() for k,e in entries.items()}; errors=[]
   if not v['asset_code']:errors.append('کد اموال وارد نشده است.')
   if not v['name']:errors.append('نام تجهیز وارد نشده است.')
   for key,label in [('purchase_price','قیمت خرید'),('expected_life_months','عمر مفید')]:
    try:
     if v[key] and int(v[key])<0: raise ValueError()
    except ValueError:errors.append(label+' باید عدد صحیح و غیرمنفی باشد.')
   for key,label in [('purchase_date','تاریخ خرید'),('warranty_expiry','پایان گارانتی')]:
    if v[key]:
     try:datetime.date.fromisoformat(v[key])
     except ValueError:errors.append(label+' باید به شکل YYYY-MM-DD باشد.')
   if errors:self.info('لطفاً موارد زیر را اصلاح کنید:\n• '+'\n• '.join(errors))
   else:
    try:
     catid=int(combos['category'].get_active_id()) if combos['category'].get_active_id() else None; locid=int(combos['location'].get_active_id()) if combos['location'].get_active_id() else None
     values=(v['asset_code'],v['name'],v['brand'],v['model'],v['serial_number'],v['tag_code'],v['assigned_to'],v['purchase_date'],int(v['purchase_price'] or 0),v['supplier'],v['purchase_order'],v['warranty_expiry'],v['funding_source'],int(v['expected_life_months'] or 0),catid,locid,combos['asset_type'].get_active_text(),combos['status'].get_active_text(),combos['condition'].get_active_text(),v['notes'])
     c.execute('BEGIN IMMEDIATE')
     if asset_id:
      c.execute('UPDATE assets SET asset_code=?,name=?,brand=?,model=?,serial_number=?,tag_code=?,assigned_to=?,purchase_date=?,purchase_price=?,supplier=?,purchase_order=?,warranty_expiry=?,funding_source=?,expected_life_months=?,category_id=?,location_id=?,asset_type=?,status=?,condition=?,notes=?,updated_at=CURRENT_TIMESTAMP WHERE id=?',values+(asset_id,)); action='ویرایش تجهیز'
     else:
      c.execute('INSERT INTO assets(asset_code,name,brand,model,serial_number,tag_code,assigned_to,purchase_date,purchase_price,supplier,purchase_order,warranty_expiry,funding_source,expected_life_months,category_id,location_id,asset_type,status,condition,notes) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',values); action='ثبت تجهیز جدید'
     c.commit(); record_activity(action,v['asset_code']+' | '+v['name']); self.status.set_text('اطلاعات ذخیره شد')
    except Exception as e:c.rollback(); self.info('ذخیره انجام نشد. احتمالاً کد اموال تکراری است.\n'+str(e))
  d.destroy(); c.close(); self.refresh_assets()
 def archive_selected(self,*a):
  i=self.selected_asset()
  if not i:return self.info('یک تجهیز را انتخاب کنید.')
  if self.confirm('تجهیز بایگانی شود؟ اطلاعات آن حذف دائمی نمی‌شود.'):
   c=dbconn(); c.execute('UPDATE assets SET archived=1,updated_at=CURRENT_TIMESTAMP WHERE id=?',(i,)); c.commit(); c.close(); record_activity('بایگانی تجهیز',str(i)); self.refresh_assets()
 def maintain_selected(self,*a):
  i=self.selected_asset()
  if not i:return self.info('یک تجهیز را انتخاب کنید.')
  d=Gtk.Dialog(title='ثبت عملیات تعمیر و نگهداری',transient_for=self,flags=0); d.add_buttons('انصراف',Gtk.ResponseType.CANCEL,'ثبت',Gtk.ResponseType.OK); g=Gtk.Grid(column_spacing=10,row_spacing=8); g.set_border_width(14); d.get_content_area().add(g); es=[]
  for n,(lab,val) in enumerate([('نوع عملیات','تعمیر'),('شرح کار',''),('هزینه (ریال)','0'),('تعمیرکار',''),('تاریخ (YYYY-MM-DD)',TODAY)]):
   g.attach(Gtk.Label(label=lab),1,n,1,1); e=Gtk.Entry(); e.set_text(val); g.attach(e,0,n,1,1); es.append(e)
  d.show_all()
  if d.run()==Gtk.ResponseType.OK:
   c=dbconn(); c.execute('INSERT INTO maintenance(asset_id,work_type,description,cost,performed_by,work_date) VALUES(?,?,?,?,?,?)',(i,es[0].get_text(),es[1].get_text(),int(es[2].get_text() or 0),es[3].get_text(),es[4].get_text())); c.commit(); c.close(); record_activity('ثبت تعمیر',str(i))
  d.destroy()
 def page_inventory(self):
  self.title_row('دوره‌های انبارگردانی','＋ شروع شمارش جدید',self.new_count)
  c=dbconn(); rows=c.execute('''SELECT ic.id,ic.title,COALESCE(l.name,'همه مکان‌ها'),ic.status,ic.created_at,(SELECT COUNT(*) FROM inventory_count_items x WHERE x.count_id=ic.id),(SELECT COUNT(*) FROM inventory_count_items x WHERE x.count_id=ic.id AND x.result='counted') FROM inventory_counts ic LEFT JOIN locations l ON l.id=ic.location_id ORDER BY ic.id DESC''').fetchall(); c.close()
  sc,v,store=self.tree(['شناسه','عنوان دوره','محدوده','وضعیت','تاریخ ایجاد','کل اقلام','شمارش‌شده'],[tuple(r) for r in rows]); self.content.pack_start(sc,True,True,0)
  b=Gtk.Button(label='باز کردن دوره انتخاب‌شده'); b.connect('clicked',lambda *_:self.open_count(v,store)); self.content.pack_start(b,False,False,0)
 def new_count(self,*a):
  d=Gtk.Dialog(title='شروع دوره انبارگردانی',transient_for=self,flags=0); d.add_buttons('انصراف',Gtk.ResponseType.CANCEL,'ایجاد دوره',Gtk.ResponseType.OK); g=Gtk.Grid(column_spacing=10,row_spacing=10); g.set_border_width(15); d.get_content_area().add(g); e=Gtk.Entry(); e.set_text('انبارگردانی '+TODAY); g.attach(Gtk.Label(label='عنوان دوره'),1,0,1,1); g.attach(e,0,0,1,1); cb=Gtk.ComboBoxText(); cb.append('','همه مکان‌ها')
  for x in combo_values('locations'):cb.append(str(x['id']),x['name'])
  cb.set_active(0); g.attach(Gtk.Label(label='محدوده'),1,1,1,1); g.attach(cb,0,1,1,1); d.show_all()
  if d.run()==Gtk.ResponseType.OK and e.get_text().strip():
   c=dbconn(); c.execute('INSERT INTO inventory_counts(title,location_id,created_by) VALUES(?,?,?)',(e.get_text().strip(),int(cb.get_active_id()) if cb.get_active_id() else None,'اپراتور محلی')); cid=c.execute('SELECT last_insert_rowid()').fetchone()[0]
   sql='SELECT a.id,a.location_id,a.assigned_to,COALESCE(a.tag_code,a.asset_code) FROM assets a WHERE archived=0'; args=[]
   if cb.get_active_id():sql+=' AND location_id=?'; args.append(int(cb.get_active_id()))
   for x in c.execute(sql,args).fetchall():
    loc=c.execute('SELECT name FROM locations WHERE id=?',(x['location_id'],)).fetchone(); c.execute('INSERT INTO inventory_count_items(count_id,asset_id,expected_location,expected_assignee,scan_code) VALUES(?,?,?,?,?)',(cid,x['id'],loc['name'] if loc else '',x['assigned_to'],x[3]))
   c.commit(); c.close(); record_activity('شروع انبارگردانی',str(cid))
  d.destroy(); self.show_page('inventory')
 def open_count(self,view,store):
  model,it=view.get_selection().get_selected()
  if not it:return self.info('یک دوره را انتخاب کنید.')
  cid=int(model[it][0]); c=dbconn(); cnt=c.execute('SELECT * FROM inventory_counts WHERE id=?',(cid,)).fetchone(); items=c.execute('''SELECT a.asset_code,a.name,ici.expected_location,ici.result,ici.scanned_at,ici.id FROM inventory_count_items ici JOIN assets a ON a.id=ici.asset_id WHERE ici.count_id=? ORDER BY a.asset_code''',(cid,)).fetchall(); c.close()
  d=Gtk.Dialog(title='انبارگردانی: '+cnt['title'],transient_for=self,flags=0); d.add_button('بستن',Gtk.ResponseType.CLOSE); d.set_default_size(800,550); box=d.get_content_area(); box.set_spacing(8); box.set_border_width(12)
  if cnt['status']=='open':
   r=Gtk.Box(spacing=8); e=Gtk.Entry(); e.set_placeholder_text('کد اموال یا QR را وارد کنید و Enter بزنید'); e.set_hexpand(True); r.pack_start(e,True,True,0); scan=Gtk.Button(label='ثبت اسکن'); r.pack_start(scan,False,False,0); box.pack_start(r,False,False,0)
   def do_scan(*_):
    code=e.get_text().strip();
    if not code:return
    cx=dbconn(); item=cx.execute('''SELECT ici.id FROM inventory_count_items ici JOIN assets a ON a.id=ici.asset_id WHERE ici.count_id=? AND (a.asset_code=? OR a.tag_code=?)''',(cid,code,code)).fetchone()
    if item:cx.execute("UPDATE inventory_count_items SET result='counted',scanned_by='اپراتور محلی',scanned_at=CURRENT_TIMESTAMP WHERE id=?",(item['id'],)); cx.commit(); self.status.set_text('اسکن ثبت شد: '+code)
    else:self.status.set_text('کد در این دوره وجود ندارد: '+code)
    cx.close(); e.set_text('')
   scan.connect('clicked',do_scan); e.connect('activate',do_scan)
  rows=[[x['asset_code'],x['name'],x['expected_location'],('شمارش شد' if x['result']=='counted' else 'شمارش نشده'),x['scanned_at']] for x in items]; sc,_,_=self.tree(['کد','نام','محل مورد انتظار','نتیجه','زمان اسکن'],rows); box.pack_start(sc,True,True,0)
  if cnt['status']=='open':
   close=Gtk.Button(label='بستن دوره شمارش'); close.connect('clicked',lambda *_:self.close_count(cid,d)); box.pack_end(close,False,False,0)
  d.show_all(); d.run(); d.destroy(); self.show_page('inventory')
 def close_count(self,cid,d):
  if self.confirm('پس از بستن، اسکن جدید در این دوره ثبت نمی‌شود. ادامه می‌دهید؟'):
   c=dbconn(); c.execute("UPDATE inventory_counts SET status='closed',closed_at=CURRENT_TIMESTAMP WHERE id=? AND status='open'",(cid,)); c.commit(); c.close(); record_activity('بستن دوره انبارگردانی',str(cid)); d.response(Gtk.ResponseType.CLOSE)
 def page_transfers(self):
  self.title_row('درخواست‌های انتقال تجهیزات','＋ درخواست انتقال',self.new_transfer)
  c=dbconn(); rows=c.execute('''SELECT tr.id,a.asset_code,a.name,tr.from_location,tr.to_location,tr.requested_assignee,tr.status,tr.requested_at FROM asset_transfer_requests tr JOIN assets a ON a.id=tr.asset_id ORDER BY tr.id DESC''').fetchall(); c.close()
  sc,v,store=self.tree(['شناسه','کد اموال','تجهیز','مبدأ','مقصد','تحویل‌گیرنده جدید','وضعیت','زمان'],[tuple(r) for r in rows]); self.content.pack_start(sc,True,True,0)
  actions=Gtk.Box(spacing=8)
  for label,decision in [('تأیید انتقال','approved'),('رد درخواست','rejected')]:
   b=Gtk.Button(label=label); b.connect('clicked',self.decide_transfer,v,decision); actions.pack_start(b,False,False,0)
  self.content.pack_start(actions,False,False,0)
 def new_transfer(self,*a):
  c=dbconn(); assets=c.execute('SELECT id,asset_code,name,location_id FROM assets WHERE archived=0 ORDER BY asset_code').fetchall(); c.close()
  if not assets:return self.info('ابتدا تجهیزات را ثبت کنید.')
  d=Gtk.Dialog(title='درخواست انتقال تجهیز',transient_for=self,flags=0); d.add_buttons('انصراف',Gtk.ResponseType.CANCEL,'ثبت درخواست',Gtk.ResponseType.OK); g=Gtk.Grid(column_spacing=10,row_spacing=9); g.set_border_width(15); d.get_content_area().add(g); cb=Gtk.ComboBoxText()
  for a in assets:cb.append(str(a['id']),a['asset_code']+' — '+a['name'])
  cb.set_active(0); dest=Gtk.Entry(); dest.set_placeholder_text('محل مقصد'); ass=Gtk.Entry(); ass.set_placeholder_text('تحویل‌گیرنده جدید'); reason=Gtk.Entry(); reason.set_placeholder_text('علت انتقال')
  for n,(lab,w) in enumerate([('تجهیز',cb),('محل مقصد',dest),('تحویل‌گیرنده',ass),('علت',reason)]):g.attach(Gtk.Label(label=lab),1,n,1,1); g.attach(w,0,n,1,1)
  d.show_all()
  if d.run()==Gtk.ResponseType.OK and dest.get_text().strip():
   a=next(x for x in assets if x['id']==int(cb.get_active_id())); loc=dbconn(); l=loc.execute('SELECT name FROM locations WHERE id=?',(a['location_id'],)).fetchone(); loc.close(); c=dbconn(); c.execute('INSERT INTO asset_transfer_requests(asset_id,from_location,to_location,requested_assignee,reason,requested_by) VALUES(?,?,?,?,?,?)',(a['id'],l['name'] if l else '',dest.get_text().strip(),ass.get_text(),reason.get_text(),'اپراتور محلی')); rid=c.execute('SELECT last_insert_rowid()').fetchone()[0]; c.commit(); c.close(); enterprise.start_approval('asset_transfer',rid,'اپراتور محلی'); record_activity('درخواست انتقال برای تأیید دومرحله‌ای',a['asset_code'])
  d.destroy(); self.show_page('transfers')
 def decide_transfer(self,button,view,decision):
  model,it=view.get_selection().get_selected()
  if not it:return self.info('درخواست را انتخاب کنید.')
  rid=int(model[it][0]); c=dbconn(); tr=c.execute('SELECT * FROM asset_transfer_requests WHERE id=?',(rid,)).fetchone(); c.close()
  if not tr or tr['status']!='pending':return self.info('این درخواست قبلاً تعیین تکلیف شده است.')
  c=dbconn(); inst=c.execute("SELECT id FROM approval_instances WHERE entity_type='asset_transfer' AND entity_id=? ORDER BY id DESC LIMIT 1",(rid,)).fetchone(); c.close()
  if not inst:
   iid=enterprise.start_approval('asset_transfer',rid,'اپراتور محلی')
  else:iid=inst['id']
  d=Gtk.Dialog(title='تأیید مرحله‌ای انتقال',transient_for=self,flags=0); d.add_buttons('انصراف',Gtk.ResponseType.CANCEL,'ثبت تصمیم',Gtk.ResponseType.OK)
  g=Gtk.Grid(column_spacing=10,row_spacing=9);g.set_border_width(15);d.get_content_area().add(g)
  name=Gtk.Entry();name.set_placeholder_text('نام مسئول تجهیزات یا مدیر مرکز');note=Gtk.Entry();note.set_placeholder_text('یادداشت تصمیم')
  for n,(lab,w) in enumerate([('تأییدکننده این مرحله',name),('یادداشت',note)]):g.attach(Gtk.Label(label=lab),1,n,1,1);g.attach(w,0,n,1,1)
  d.show_all();ok=d.run()==Gtk.ResponseType.OK;d.destroy()
  if not ok:return
  try:
   state=enterprise.decide_approval(iid,name.get_text().strip(),('تأیید' if decision=='approved' else 'رد'),note.get_text().strip())
  except Exception as e:return self.info('تصمیم ثبت نشد: '+str(e))
  if state['status']=='رد شده':
   c=dbconn();c.execute("UPDATE asset_transfer_requests SET status='rejected',decided_by=?,decided_at=CURRENT_TIMESTAMP,decision_note=? WHERE id=?",(name.get_text().strip(),note.get_text(),rid));c.commit();c.close();record_activity('رد درخواست انتقال',str(rid))
  elif state['status']=='تأیید نهایی':
   c=dbconn();tr=c.execute('SELECT * FROM asset_transfer_requests WHERE id=?',(rid,)).fetchone();a=c.execute("SELECT a.*,COALESCE(l.name,'') current_location FROM assets a LEFT JOIN locations l ON l.id=a.location_id WHERE a.id=? AND archived=0",(tr['asset_id'],)).fetchone()
   if not a or a['current_location']!=tr['from_location']:
    c.execute("UPDATE asset_transfer_requests SET status='rejected',decision_note='مبدأ تغییر کرده؛ درخواست نیازمند ثبت مجدد است' WHERE id=?",(rid,));c.commit();c.close();return self.info('محل فعلی تجهیز تغییر کرده است؛ درخواست رد شد و باید دوباره ثبت شود.')
   c.execute('INSERT OR IGNORE INTO locations(name) VALUES(?)',(tr['to_location'],));lid=c.execute('SELECT id FROM locations WHERE name=?',(tr['to_location'],)).fetchone()[0]
   c.execute('INSERT INTO movements(asset_id,from_location,to_location,assigned_to,moved_by,moved_at,note) VALUES(?,?,?,?,?,?,?)',(a['id'],tr['from_location'],tr['to_location'],tr['requested_assignee'],name.get_text().strip(),TODAY,tr['reason']))
   c.execute('UPDATE assets SET location_id=?,assigned_to=?,updated_at=CURRENT_TIMESTAMP WHERE id=?',(lid,tr['requested_assignee'] or a['assigned_to'],a['id']))
   c.execute("UPDATE asset_transfer_requests SET status='approved',decided_by=?,decided_at=CURRENT_TIMESTAMP,decision_note=? WHERE id=?",(name.get_text().strip(),note.get_text(),rid));c.commit();c.close();record_activity('انتقال پس از دو تأیید نهایی',str(rid))
  self.show_page('transfers')
 def page_maintenance(self):
  self.title_row('سوابق تعمیر و نگهداری')
  c=dbconn(); rows=c.execute('''SELECT m.id,a.asset_code,a.name,m.work_type,m.description,m.cost,m.performed_by,m.work_date FROM maintenance m JOIN assets a ON a.id=m.asset_id ORDER BY m.id DESC''').fetchall(); c.close(); sc,_,_=self.tree(['شناسه','کد اموال','تجهیز','نوع عملیات','شرح','هزینه (ریال)','تعمیرکار','تاریخ'],[tuple(r) for r in rows]); self.content.pack_start(sc,True,True,0)
 def page_workorders(self):
  self.title_row('درخواست‌ها و دستورکارهای تعمیراتی','＋ ثبت درخواست جدید',self.new_work_order)
  c=dbconn(); rows=c.execute("""SELECT w.id,a.asset_code,a.name,w.title,w.priority,w.status,w.assigned_to,w.due_date,w.created_at FROM work_orders w JOIN assets a ON a.id=w.asset_id ORDER BY CASE w.status WHEN 'جدید' THEN 0 WHEN 'در حال انجام' THEN 1 ELSE 2 END,w.id DESC""").fetchall(); c.close()
  sc,v,store=self.tree(['شناسه','کد اموال','تجهیز','عنوان درخواست','اولویت','وضعیت','مسئول','مهلت','تاریخ ثبت'],[tuple(r) for r in rows]); self.content.pack_start(sc,True,True,0)
  actions=Gtk.Box(spacing=8)
  for label,status in [('شروع کار','در حال انجام'),('تکمیل کار','تکمیل‌شده'),('لغو','لغوشده')]:
   b=Gtk.Button(label=label); b.connect('clicked',self.set_work_order_status,v,status); actions.pack_start(b,False,False,0)
  self.content.pack_start(actions,False,False,0)
 def new_work_order(self,*a):
  c=dbconn(); assets=c.execute('SELECT id,asset_code,name FROM assets WHERE archived=0 ORDER BY asset_code').fetchall(); c.close()
  if not assets:return self.info('ابتدا یک تجهیز ثبت کنید.')
  d=Gtk.Dialog(title='ثبت درخواست تعمیر یا پشتیبانی',transient_for=self,flags=0); d.add_buttons('انصراف',Gtk.ResponseType.CANCEL,'ثبت درخواست',Gtk.ResponseType.OK); d.set_default_size(540,420)
  g=Gtk.Grid(column_spacing=10,row_spacing=9); g.set_border_width(15); d.get_content_area().add(g)
  asset=Gtk.ComboBoxText()
  for x in assets:asset.append(str(x['id']),x['asset_code']+' — '+x['name'])
  asset.set_active(0); title=Gtk.Entry(); title.set_placeholder_text('مثلاً خرابی رایانه یا درخواست نصب نرم‌افزار')
  desc=Gtk.Entry(); desc.set_placeholder_text('شرح مشکل یا درخواست'); requester=Gtk.Entry(); requester.set_placeholder_text('درخواست‌دهنده')
  assignee=Gtk.Entry(); assignee.set_placeholder_text('تکنسین یا مسئول رسیدگی'); due=Gtk.Entry(); due.set_placeholder_text('مهلت YYYY-MM-DD')
  priority=Gtk.ComboBoxText()
  for x in ['کم','متوسط','زیاد','فوری']:priority.append_text(x)
  priority.set_active(1)
  for n,(lab,w) in enumerate([('تجهیز',asset),('عنوان',title),('شرح',desc),('درخواست‌دهنده',requester),('مسئول رسیدگی',assignee),('اولویت',priority),('مهلت',due)]):g.attach(Gtk.Label(label=lab,xalign=1),1,n,1,1); g.attach(w,0,n,1,1)
  d.show_all()
  if d.run()==Gtk.ResponseType.OK and title.get_text().strip():
   c=dbconn(); c.execute('INSERT INTO work_orders(asset_id,title,description,priority,requested_by,assigned_to,due_date) VALUES(?,?,?,?,?,?,?)',(int(asset.get_active_id()),title.get_text().strip(),desc.get_text().strip(),priority.get_active_text(),requester.get_text().strip(),assignee.get_text().strip(),due.get_text().strip())); c.commit(); c.close(); record_activity('ثبت دستورکار تعمیراتی',title.get_text().strip())
  d.destroy(); self.show_page('workorders')
 def set_work_order_status(self,button,view,status):
  model,it=view.get_selection().get_selected()
  if not it:return self.info('یک درخواست را انتخاب کنید.')
  wid=int(model[it][0]); c=dbconn(); w=c.execute('SELECT * FROM work_orders WHERE id=?',(wid,)).fetchone()
  if not w:c.close(); return self.info('درخواست پیدا نشد.')
  completed=TODAY if status=='تکمیل‌شده' else ''
  c.execute('UPDATE work_orders SET status=?,completed_at=? WHERE id=?',(status,completed,wid))
  if status=='در حال انجام':
   c.execute("UPDATE assets SET status='در تعمیر',updated_at=CURRENT_TIMESTAMP WHERE id=?",(w['asset_id'],))
  if status=='تکمیل‌شده':
   c.execute("UPDATE assets SET status='فعال',updated_at=CURRENT_TIMESTAMP WHERE id=? AND status='در تعمیر'",(w['asset_id'],))
   c.execute('INSERT INTO maintenance(asset_id,work_type,description,cost,performed_by,work_date) VALUES(?,?,?,?,?,?)',(w['asset_id'],'دستورکار تکمیل‌شده',w['title']+' — '+w['description'],int(w['labor_cost'] or 0)+int(w['parts_cost'] or 0),w['assigned_to'],TODAY))
  c.commit(); c.close(); record_activity('تغییر وضعیت دستورکار',str(wid)+' '+status); self.show_page('workorders')
 def page_preventive(self):
  c=dbconn(); due=c.execute("SELECT COUNT(*) FROM preventive_plans WHERE active=1 AND next_due<=?",(TODAY,)).fetchone()[0]; total=c.execute('SELECT COUNT(*) FROM preventive_plans WHERE active=1').fetchone()[0]; c.close()
  self.metrics([('برنامه‌های فعال',total),('سرویس‌های سررسیدشده',due)])
  self.title_row('برنامه سرویس و نگهداری پیشگیرانه','＋ تعریف برنامه',self.new_preventive_plan)
  c=dbconn(); rows=c.execute("""SELECT p.id,a.asset_code,a.name,p.title,p.interval_days,p.last_done,p.next_due,p.assigned_to,CASE WHEN p.next_due<=? THEN 'سررسید شده' ELSE 'برنامه‌ریزی شده' END FROM preventive_plans p JOIN assets a ON a.id=p.asset_id WHERE p.active=1 ORDER BY p.next_due""",(TODAY,)).fetchall(); c.close()
  sc,v,store=self.tree(['شناسه','کد اموال','تجهیز','شرح سرویس','فاصله (روز)','آخرین سرویس','سرویس بعدی','مسئول','وضعیت'],[tuple(r) for r in rows]); self.content.pack_start(sc,True,True,0)
  b=Gtk.Button(label='ایجاد دستورکار برای برنامه انتخاب‌شده'); b.connect('clicked',self.generate_preventive_work_order,v); self.content.pack_start(b,False,False,0)
 def new_preventive_plan(self,*a):
  c=dbconn(); assets=c.execute('SELECT id,asset_code,name FROM assets WHERE archived=0 ORDER BY asset_code').fetchall(); c.close()
  if not assets:return self.info('ابتدا یک تجهیز ثبت کنید.')
  d=Gtk.Dialog(title='تعریف سرویس دوره‌ای',transient_for=self,flags=0); d.add_buttons('انصراف',Gtk.ResponseType.CANCEL,'ذخیره برنامه',Gtk.ResponseType.OK); g=Gtk.Grid(column_spacing=10,row_spacing=9); g.set_border_width(15); d.get_content_area().add(g)
  asset=Gtk.ComboBoxText()
  for x in assets:asset.append(str(x['id']),x['asset_code']+' — '+x['name'])
  asset.set_active(0); title=Gtk.Entry(); title.set_placeholder_text('مثلاً سرویس فصلی رایانه‌ها'); interval=Gtk.Entry(); interval.set_text('90'); due=Gtk.Entry(); due.set_text(TODAY); assigned=Gtk.Entry(); assigned.set_placeholder_text('مسئول سرویس'); notes=Gtk.Entry(); notes.set_placeholder_text('دستورالعمل یا چک‌لیست خلاصه')
  for n,(lab,w) in enumerate([('تجهیز',asset),('عنوان برنامه',title),('فاصله (روز)',interval),('موعد بعدی',due),('مسئول',assigned),('دستورالعمل',notes)]):g.attach(Gtk.Label(label=lab,xalign=1),1,n,1,1); g.attach(w,0,n,1,1)
  d.show_all()
  if d.run()==Gtk.ResponseType.OK and title.get_text().strip():
   try:
    days=max(1,int(interval.get_text()))
    datetime.date.fromisoformat(due.get_text().strip())
    c=dbconn(); c.execute('INSERT INTO preventive_plans(asset_id,title,interval_days,next_due,assigned_to,instructions) VALUES(?,?,?,?,?,?)',(int(asset.get_active_id()),title.get_text().strip(),days,due.get_text().strip(),assigned.get_text().strip(),notes.get_text().strip())); c.commit(); c.close(); record_activity('تعریف برنامه سرویس دوره‌ای',title.get_text().strip())
   except Exception as e:self.info('اطلاعات برنامه معتبر نیست: '+str(e))
  d.destroy(); self.show_page('preventive')
 def generate_preventive_work_order(self,button,view):
  model,it=view.get_selection().get_selected()
  if not it:return self.info('یک برنامه را انتخاب کنید.')
  pid=int(model[it][0]); c=dbconn(); p=c.execute('SELECT * FROM preventive_plans WHERE id=? AND active=1',(pid,)).fetchone()
  if not p:c.close(); return self.info('برنامه فعال پیدا نشد.')
  c.execute('INSERT INTO work_orders(asset_id,title,description,priority,assigned_to,due_date,source) VALUES(?,?,?,?,?,?,?)',(p['asset_id'],p['title'],'سرویس پیشگیرانه: '+p['instructions'],'متوسط',p['assigned_to'],p['next_due'],'preventive'))
  c.commit(); c.close(); record_activity('ایجاد دستورکار سرویس پیشگیرانه',p['title']); self.info('دستورکار سرویس ایجاد شد. برای پیگیری به بخش درخواست‌های کار بروید.')
 def page_loans(self):
  c=dbconn(); active=c.execute("SELECT COUNT(*) FROM asset_loans WHERE status='امانت'").fetchone()[0]; late=c.execute("SELECT COUNT(*) FROM asset_loans WHERE status='امانت' AND due_date<?",(TODAY,)).fetchone()[0]
  self.metrics([('امانت‌های فعال',active),('امانت‌های دیرکرد',late)])
  self.title_row('امانت و تحویل تجهیزات','＋ ثبت امانت',self.new_loan)
  rows=c.execute("SELECT l.id,a.asset_code,a.name,l.borrower_type,l.borrower_name,l.due_date,l.status,l.signed_by FROM asset_loans l JOIN assets a ON a.id=l.asset_id ORDER BY l.id DESC").fetchall(); c.close()
  sc,v,_=self.tree(['شناسه','کد','تجهیز','نوع دریافت‌کننده','تحویل‌گیرنده','موعد بازگشت','وضعیت','ثبت امضا'],[tuple(x) for x in rows]); self.content.pack_start(sc,True,True,0)
  b=Gtk.Button(label='ثبت بازگشت تجهیز انتخاب‌شده'); b.connect('clicked',self.return_loan,v); self.content.pack_start(b,False,False,0)
 def new_loan(self,*a):
  c=dbconn(); assets=c.execute("SELECT id,asset_code,name FROM assets WHERE archived=0 AND id NOT IN (SELECT asset_id FROM asset_loans WHERE status IN ('امانت','در انتظار تأیید')) ORDER BY asset_code").fetchall(); c.close()
  if not assets:return self.info('تجهیز آزاد برای امانت وجود ندارد.')
  d=Gtk.Dialog(title='ثبت امانت و تحویل',transient_for=self,flags=0); d.add_buttons('انصراف',Gtk.ResponseType.CANCEL,'ثبت امانت',Gtk.ResponseType.OK); g=Gtk.Grid(column_spacing=12,row_spacing=10); g.set_border_width(16); d.get_content_area().add(g)
  asset=Gtk.ComboBoxText(); [asset.append(str(x['id']),x['asset_code']+' — '+x['name']) for x in assets]; asset.set_active(0)
  typ=Gtk.ComboBoxText(); [typ.append_text(x) for x in ['کارمند','هنرجو','معلم','واحد آموزشی']]; typ.set_active(0)
  name=Gtk.Entry(); name.set_placeholder_text('نام و نام خانوادگی / واحد'); code=Gtk.Entry(); code.set_placeholder_text('شماره پرسنلی یا دانش‌آموزی'); due=Gtk.Entry(); due.set_text((datetime.date.today()+datetime.timedelta(days=7)).isoformat()); purpose=Gtk.Entry(); purpose.set_placeholder_text('هدف استفاده'); signer=Gtk.Entry(); signer.set_placeholder_text('نام تأییدکننده تحویل');
  for n,(lab,w) in enumerate([('تجهیز',asset),('نوع دریافت‌کننده',typ),('نام دریافت‌کننده',name),('شناسه',code),('موعد بازگشت',due),('هدف',purpose),('تأییدکننده',signer)]):g.attach(Gtk.Label(label=lab,xalign=1),1,n,1,1); g.attach(w,0,n,1,1)
  d.show_all(); ok=d.run()==Gtk.ResponseType.OK
  if ok:
   try:
    datetime.date.fromisoformat(due.get_text().strip())
    if not name.get_text().strip():raise ValueError('نام دریافت‌کننده الزامی است')
    c=dbconn(); c.execute("INSERT INTO asset_loans(asset_id,borrower_type,borrower_name,borrower_code,purpose,due_date,signed_by,status) VALUES(?,?,?,?,?,?,?,'در انتظار تأیید')",(int(asset.get_active_id()),typ.get_active_text(),name.get_text().strip(),code.get_text().strip(),purpose.get_text().strip(),due.get_text().strip(),signer.get_text().strip())); lid=c.execute('SELECT last_insert_rowid()').fetchone()[0]; c.commit(); c.close(); enterprise.start_approval('asset_loan',lid,'اپراتور محلی'); record_activity('درخواست امانت برای تأیید دومرحله‌ای',name.get_text().strip())
   except Exception as e:self.info('ثبت امانت انجام نشد: '+str(e))
  d.destroy(); self.show_page('loans')
 def return_loan(self,b,view):
  model,it=view.get_selection().get_selected()
  if not it:return self.info('یک امانت را انتخاب کنید.')
  lid=int(model[it][0]); c=dbconn(); c.execute("UPDATE asset_loans SET status='بازگشت',returned_at=CURRENT_TIMESTAMP WHERE id=? AND status='امانت'",(lid,)); changed=c.total_changes; c.commit(); c.close()
  if changed:record_activity('بازگشت امانت',str(lid))
  self.show_page('loans')
 def page_education(self):
  self.title_row('ساختار آموزشی: مرکز، ساختمان، کلاس، رشته و کارگاه','＋ افزودن بخش',self.new_education_unit)
  c=dbconn(); rows=c.execute("SELECT u.id,COALESCE(p.name,'—'),u.unit_type,u.name,u.code,u.academic_year FROM educational_units u LEFT JOIN educational_units p ON p.id=u.parent_id ORDER BY u.unit_type,u.name").fetchall(); c.close()
  sc,_,_=self.tree(['شناسه','بخش بالادست','نوع بخش','نام','کد','سال تحصیلی'],[tuple(x) for x in rows]); self.content.pack_start(sc,True,True,0)
  self.info_note('دارایی‌ها در مرحله بعد به این ساختار متصل می‌شوند تا گزارش تجهیزات هر کلاس، رشته و کارگاه قابل تهیه باشد.')
 def info_note(self,msg):
  p=self.panel(); l=Gtk.Label(label=msg,xalign=1,wrap=True); l.get_style_context().add_class('muted'); p.pack_start(l,False,False,4); self.content.pack_start(p,False,False,0)
 def new_education_unit(self,*a):
  d=Gtk.Dialog(title='افزودن بخش آموزشی',transient_for=self,flags=0); d.add_buttons('انصراف',Gtk.ResponseType.CANCEL,'ذخیره',Gtk.ResponseType.OK); g=Gtk.Grid(column_spacing=10,row_spacing=9); g.set_border_width(15); d.get_content_area().add(g)
  typ=Gtk.ComboBoxText(); [typ.append_text(x) for x in ['مرکز آموزشی','ساختمان','طبقه','کلاس','رشته','کارگاه','آزمایشگاه','انبار']]; typ.set_active(0)
  parent=Gtk.ComboBoxText(); parent.append('','بدون والد'); c=dbconn(); parents=c.execute('SELECT id,name FROM educational_units ORDER BY name').fetchall(); c.close(); [parent.append(str(x['id']),x['name']) for x in parents]; parent.set_active(0)
  name=Gtk.Entry(); code=Gtk.Entry(); year=Gtk.Entry(); year.set_placeholder_text('مثلاً ۱۴۰۵-۱۴۰۶')
  for n,(lab,w) in enumerate([('نوع',typ),('بخش بالادست',parent),('نام',name),('کد',code),('سال تحصیلی',year)]):g.attach(Gtk.Label(label=lab),1,n,1,1); g.attach(w,0,n,1,1)
  d.show_all()
  if d.run()==Gtk.ResponseType.OK and name.get_text().strip():
   c=dbconn(); c.execute('INSERT INTO educational_units(parent_id,unit_type,name,code,academic_year) VALUES(?,?,?,?,?)',(int(parent.get_active_id()) if parent.get_active_id() else None,typ.get_active_text(),name.get_text().strip(),code.get_text().strip(),year.get_text().strip())); c.commit(); c.close(); record_activity('افزودن ساختار آموزشی',name.get_text().strip())
  d.destroy(); self.show_page('education')
 def page_inspections(self):
  c=dbconn(); total=c.execute('SELECT COUNT(*) FROM inspections').fetchone()[0]; failed=c.execute("SELECT COUNT(*) FROM inspections WHERE overall_result NOT IN ('قبول','سالم')").fetchone()[0]
  self.metrics([('کل بازرسی‌ها',total),('نیازمند پیگیری',failed)])
  self.title_row('بازرسی و چک‌لیست سلامت تجهیزات','＋ ثبت بازرسی',self.new_inspection)
  rows=c.execute("SELECT i.id,a.asset_code,a.name,i.inspected_by,i.inspection_date,i.overall_result,i.next_due FROM inspections i JOIN assets a ON a.id=i.asset_id ORDER BY i.id DESC").fetchall(); c.close()
  sc,_,_=self.tree(['شناسه','کد','تجهیز','بازرس','تاریخ','نتیجه','بازرسی بعدی'],[tuple(x) for x in rows]); self.content.pack_start(sc,True,True,0)
  self.info_note('نتایج هر بازرسی ذخیره می‌شوند. الگوهای چک‌لیست قابل تعریف در ساختار داده هستند؛ سازنده گرافیکی الگو در مرحله بعد تکمیل می‌شود.')
 def new_inspection(self,*a):
  c=dbconn(); assets=c.execute('SELECT id,asset_code,name FROM assets WHERE archived=0 ORDER BY asset_code').fetchall(); c.close()
  if not assets:return self.info('ابتدا تجهیز ثبت کنید.')
  d=Gtk.Dialog(title='ثبت بازرسی تجهیز',transient_for=self,flags=0); d.add_buttons('انصراف',Gtk.ResponseType.CANCEL,'ثبت بازرسی',Gtk.ResponseType.OK); g=Gtk.Grid(column_spacing=10,row_spacing=9); g.set_border_width(15); d.get_content_area().add(g)
  asset=Gtk.ComboBoxText(); [asset.append(str(x['id']),x['asset_code']+' — '+x['name']) for x in assets]; asset.set_active(0)
  inspector=Gtk.Entry(); inspector.set_placeholder_text('نام بازرس'); result=Gtk.ComboBoxText(); [result.append_text(x) for x in ['قبول','نیازمند پیگیری','مردود']]; result.set_active(0)
  date=Gtk.Entry(); date.set_text(TODAY); nextd=Gtk.Entry(); nextd.set_placeholder_text('تاریخ بازرسی بعدی YYYY-MM-DD'); notes=Gtk.Entry(); notes.set_placeholder_text('شرح ایرادها و نکات ایمنی')
  for n,(lab,w) in enumerate([('تجهیز',asset),('بازرس',inspector),('نتیجه کلی',result),('تاریخ',date),('موعد بعدی',nextd),('یادداشت',notes)]):g.attach(Gtk.Label(label=lab),1,n,1,1); g.attach(w,0,n,1,1)
  d.show_all()
  if d.run()==Gtk.ResponseType.OK:
   try:
    datetime.date.fromisoformat(date.get_text().strip())
    if nextd.get_text().strip():datetime.date.fromisoformat(nextd.get_text().strip())
    c=dbconn(); c.execute('INSERT INTO inspections(asset_id,inspected_by,inspection_date,overall_result,notes,next_due) VALUES(?,?,?,?,?,?)',(int(asset.get_active_id()),inspector.get_text().strip(),date.get_text().strip(),result.get_active_text(),notes.get_text().strip(),nextd.get_text().strip())); c.commit(); c.close(); record_activity('ثبت بازرسی',asset.get_active_id())
   except Exception as e:self.info('اطلاعات بازرسی معتبر نیست: '+str(e))
  d.destroy(); self.show_page('inspections')
 def page_analytics(self):
  c=dbconn(); rows=c.execute("SELECT a.id,a.asset_code,a.name,a.purchase_price,COALESCE((SELECT SUM(m.cost) FROM maintenance m WHERE m.asset_id=a.id),0),COALESCE((SELECT SUM(lc.amount) FROM lifecycle_costs lc WHERE lc.asset_id=a.id),0),a.expected_life_months,a.purchase_date FROM assets a WHERE a.archived=0 ORDER BY a.id DESC").fetchall(); c.close()
  self.title_row('تحلیل هزینه کل مالکیت و عمر تجهیزات')
  data=[]
  for x in rows:
   months=0
   try: months=max(0,(datetime.date.today()-datetime.date.fromisoformat(x['purchase_date'])).days//30)
   except: pass
   total=int(x['purchase_price'] or 0)+int(x[4] or 0)+int(x[5] or 0)
   state='بررسی تعویض' if x['expected_life_months'] and months>=x['expected_life_months'] else 'در عمر مفید'
   data.append((x['id'],x['asset_code'],x['name'],money(x['purchase_price']),money(int(x[4])+int(x[5])),money(total),months,state))
  sc,_,_=self.tree(['شناسه','کد','تجهیز','خرید','تعمیر و هزینه‌های ثبت‌شده','هزینه کل','عمر (ماه)','ارزیابی عمر'],data); self.content.pack_start(sc,True,True,0)
  self.info_note('این گزارش بر اساس داده‌های ثبت‌شده محاسبه می‌شود؛ پیش‌بینی خرابی مبتنی بر هوش مصنوعی یا حسگر هنوز فعال نیست و به داده تاریخی کافی نیاز دارد.')

 def page_shortages(self):
  self.title_row('نیازسنجی تجهیزات کلاس، رشته و کارگاه','＋ تعریف نیاز تجهیز',self.new_asset_requirement)
  self.title_row('اتصال تجهیزات موجود به بخش آموزشی','＋ اتصال تجهیز',self.link_asset_unit)
  rows=enterprise.shortage_report()
  data=[(x['unit_id'],x['unit_name'],x['asset_name'],x['required_quantity'],x['actual'],x['shortage'],x['priority']) for x in rows]
  sc,_,_=self.tree(['شناسه بخش','کلاس / رشته / کارگاه','تجهیز موردنیاز','تعداد موردنیاز','موجودی متصل','کسری','اولویت'],data);self.content.pack_start(sc,True,True,0)
  self.info_note('موجودی هر بخش از روی پیوندهای ثبت‌شده محاسبه می‌شود. برای گزارش دقیق، تجهیزات را به کلاس، رشته یا کارگاه مربوط متصل کنید.')
 def new_asset_requirement(self,*a):
  c=dbconn();units=c.execute('SELECT id,name FROM educational_units ORDER BY name').fetchall();cats=c.execute('SELECT id,name FROM categories ORDER BY name').fetchall();c.close()
  if not units:return self.info('ابتدا در بخش ساختار آموزشی، کلاس یا کارگاه ایجاد کنید.')
  d=Gtk.Dialog(title='تعریف نیاز تجهیز',transient_for=self,flags=0);d.add_buttons('انصراف',Gtk.ResponseType.CANCEL,'ذخیره نیاز',Gtk.ResponseType.OK);g=Gtk.Grid(column_spacing=10,row_spacing=9);g.set_border_width(15);d.get_content_area().add(g)
  unit=Gtk.ComboBoxText();[unit.append(str(x['id']),x['name']) for x in units];unit.set_active(0)
  cat=Gtk.ComboBoxText();cat.append('','بدون دسته‌بندی');[cat.append(str(x['id']),x['name']) for x in cats];cat.set_active(0)
  name=Gtk.Entry();name.set_placeholder_text('مثلاً رایانه رومیزی');qty=Gtk.SpinButton.new_with_range(1,10000,1);prio=Gtk.ComboBoxText();[prio.append_text(x) for x in ['عادی','مهم','ضروری']];prio.set_active(0);note=Gtk.Entry()
  for n,(lab,w) in enumerate([('کلاس / رشته / کارگاه',unit),('دسته‌بندی',cat),('نام تجهیز',name),('تعداد موردنیاز',qty),('اولویت',prio),('توضیحات',note)]):g.attach(Gtk.Label(label=lab),1,n,1,1);g.attach(w,0,n,1,1)
  d.show_all()
  if d.run()==Gtk.ResponseType.OK and name.get_text().strip():
   c=dbconn();c.execute('INSERT INTO unit_asset_requirements(unit_id,category_id,asset_name,required_quantity,priority,notes) VALUES(?,?,?,?,?,?)',(int(unit.get_active_id()),int(cat.get_active_id()) if cat.get_active_id() else None,name.get_text().strip(),qty.get_value_as_int(),prio.get_active_text(),note.get_text().strip()));c.commit();c.close()
  d.destroy();self.show_page('shortages')
 def link_asset_unit(self,*a):
  c=dbconn();assets=c.execute('SELECT id,asset_code,name FROM assets WHERE archived=0 ORDER BY asset_code').fetchall();units=c.execute('SELECT id,name FROM educational_units ORDER BY name').fetchall();c.close()
  if not assets or not units:return self.info('برای اتصال، ابتدا تجهیز و بخش آموزشی بسازید.')
  d=Gtk.Dialog(title='اتصال تجهیز به بخش آموزشی',transient_for=self,flags=0);d.add_buttons('انصراف',Gtk.ResponseType.CANCEL,'اتصال',Gtk.ResponseType.OK);g=Gtk.Grid(column_spacing=10,row_spacing=9);g.set_border_width(15);d.get_content_area().add(g)
  a=Gtk.ComboBoxText();[a.append(str(x['id']),x['asset_code']+' — '+x['name']) for x in assets];a.set_active(0);u=Gtk.ComboBoxText();[u.append(str(x['id']),x['name']) for x in units];u.set_active(0);qty=Gtk.SpinButton.new_with_range(1,1000,1)
  for n,(lab,w) in enumerate([('تجهیز',a),('کلاس / رشته / کارگاه',u),('تعداد',qty)]):g.attach(Gtk.Label(label=lab),1,n,1,1);g.attach(w,0,n,1,1)
  d.show_all()
  if d.run()==Gtk.ResponseType.OK:enterprise.link_asset(int(a.get_active_id()),int(u.get_active_id()),quantity=qty.get_value_as_int())
  d.destroy();self.show_page('shortages')
 def page_approvals(self):
  self.title_row('درخواست‌های دارای گردش‌کار تأیید','＋ ایجاد درخواست تأیید',self.new_approval)
  c=dbconn();rows=c.execute('SELECT i.id,p.name,i.entity_type,i.entity_id,i.status,i.current_step,i.created_by,i.created_at FROM approval_instances i JOIN approval_policies p ON p.id=i.policy_id ORDER BY i.id DESC').fetchall();c.close()
  sc,view,store=self.tree(['شناسه','سیاست','نوع درخواست','شناسه رکورد','وضعیت','مرحله','درخواست‌کننده','تاریخ'],[tuple(x) for x in rows]);self.content.pack_start(sc,True,True,0)
  bar=Gtk.Box(spacing=8)
  for label,decision in [('تأیید این مرحله','تأیید'),('رد درخواست','رد')]:
   b=Gtk.Button(label=label);b.connect('clicked',self.decide_selected_approval,view,decision);bar.pack_start(b,False,False,0)
  self.content.pack_start(bar,False,False,0);self.info_note('درخواست‌های انتقال مستقیماً از همین گردش‌کار عبور می‌کنند. هر انتقال فقط پس از تأیید مسئول تجهیزات و مدیر مرکز اعمال می‌شود؛ رد در هر مرحله مانع جابه‌جایی است.')
 def new_approval(self,*a):
  d=Gtk.Dialog(title='ایجاد گردش‌کار تأیید',transient_for=self,flags=0);d.add_buttons('انصراف',Gtk.ResponseType.CANCEL,'ایجاد',Gtk.ResponseType.OK);g=Gtk.Grid(column_spacing=10,row_spacing=9);g.set_border_width(15);d.get_content_area().add(g)
  typ=Gtk.ComboBoxText();[(typ.append(x,x)) for x in ['asset_transfer','asset_loan','purchase']];typ.set_active(0);eid=Gtk.SpinButton.new_with_range(1,99999999,1);who=Gtk.Entry();who.set_text('اپراتور محلی')
  for n,(lab,w) in enumerate([('نوع درخواست',typ),('شناسه رکورد مرتبط',eid),('ایجادکننده',who)]):g.attach(Gtk.Label(label=lab),1,n,1,1);g.attach(w,0,n,1,1)
  d.show_all()
  if d.run()==Gtk.ResponseType.OK:
   try:enterprise.start_approval(typ.get_active_id(),eid.get_value_as_int(),who.get_text().strip())
   except Exception as e:self.info(str(e))
  d.destroy();self.show_page('approvals')
 def decide_selected_approval(self,b,view,decision):
  model,it=view.get_selection().get_selected()
  if not it:return self.info('ابتدا یک درخواست را انتخاب کنید.')
  iid=int(model.get_value(it,0)); c=dbconn(); ent=c.execute('SELECT entity_type FROM approval_instances WHERE id=?',(iid,)).fetchone(); c.close();
  if ent and ent['entity_type']=='asset_transfer':return self.info('تأیید انتقال را فقط از صفحه «گردش‌کار انتقال تجهیزات» انجام دهید تا پس از تأیید نهایی، جابه‌جایی نیز ثبت شود.')
  d=Gtk.Dialog(title='ثبت تصمیم تأیید',transient_for=self,flags=0);d.add_buttons('انصراف',Gtk.ResponseType.CANCEL,'ثبت تصمیم',Gtk.ResponseType.OK);g=Gtk.Grid(column_spacing=10,row_spacing=9);g.set_border_width(15);d.get_content_area().add(g);name=Gtk.Entry();name.set_placeholder_text('نام تأییدکننده');note=Gtk.Entry();note.set_placeholder_text('یادداشت تصمیم')
  for n,(lab,w) in enumerate([('نام تأییدکننده',name),('یادداشت',note)]):g.attach(Gtk.Label(label=lab),1,n,1,1);g.attach(w,0,n,1,1)
  d.show_all()
  if d.run()==Gtk.ResponseType.OK:
   try:
    state=enterprise.decide_approval(iid,name.get_text().strip(),decision,note.get_text().strip())
    if state['status']=='تأیید نهایی':
     c=dbconn(); inst=c.execute('SELECT entity_type,entity_id FROM approval_instances WHERE id=?',(iid,)).fetchone()
     if inst and inst['entity_type']=='asset_loan':c.execute("UPDATE asset_loans SET status='امانت' WHERE id=? AND status='در انتظار تأیید'",(inst['entity_id'],))
     c.commit();c.close()
    elif state['status']=='رد شده':
     c=dbconn(); inst=c.execute('SELECT entity_type,entity_id FROM approval_instances WHERE id=?',(iid,)).fetchone()
     if inst and inst['entity_type']=='asset_loan':c.execute("UPDATE asset_loans SET status='رد شده' WHERE id=? AND status='در انتظار تأیید'",(inst['entity_id'],))
     c.commit();c.close()
   except Exception as e:self.info('تصمیم ثبت نشد: '+str(e))
  d.destroy();self.show_page('approvals')
 def page_vendors(self):
  self.title_row('ارزیابی عملکرد پیمانکار و تأمین‌کننده','＋ ثبت ارزیابی',self.new_vendor_evaluation)
  c=dbconn();rows=c.execute('SELECT v.id,v.name,COUNT(e.id),ROUND(AVG((e.quality_score+e.delivery_score+e.communication_score+e.cost_score)/4.0),2) FROM vendors v LEFT JOIN vendor_evaluations e ON e.vendor_id=v.id GROUP BY v.id ORDER BY v.name').fetchall();history=c.execute('SELECT e.id,v.name,e.quality_score,e.delivery_score,e.communication_score,e.cost_score,e.evaluated_by,e.evaluated_at,e.notes FROM vendor_evaluations e JOIN vendors v ON v.id=e.vendor_id ORDER BY e.id DESC').fetchall();c.close()
  sc,_,_=self.tree(['شناسه','پیمانکار','تعداد ارزیابی','میانگین امتیاز از ۵'],[tuple(x) for x in rows]);self.content.pack_start(sc,True,True,0);self.title_row('سوابق ارزیابی');sc,_,_=self.tree(['شناسه','پیمانکار','کیفیت','تحویل','ارتباط','هزینه','ارزیاب','تاریخ','یادداشت'],[tuple(x) for x in history]);self.content.pack_start(sc,True,True,0)
 def new_vendor_evaluation(self,*a):
  c=dbconn();vendors=c.execute('SELECT id,name FROM vendors ORDER BY name').fetchall();c.close()
  if not vendors:return self.info('ابتدا در بخش تأمین‌کنندگان، پیمانکار ثبت کنید.')
  d=Gtk.Dialog(title='ارزیابی پیمانکار',transient_for=self,flags=0);d.add_buttons('انصراف',Gtk.ResponseType.CANCEL,'ثبت ارزیابی',Gtk.ResponseType.OK);g=Gtk.Grid(column_spacing=10,row_spacing=9);g.set_border_width(15);d.get_content_area().add(g);v=Gtk.ComboBoxText();[v.append(str(x['id']),x['name']) for x in vendors];v.set_active(0);sp=[]
  for n,lab in enumerate(['کیفیت کار','تحویل به‌موقع','ارتباط و پاسخگویی','مناسب‌بودن هزینه']):
   x=Gtk.SpinButton.new_with_range(1,5,1);x.set_value(3);sp.append(x);g.attach(Gtk.Label(label=lab),1,n+1,1,1);g.attach(x,0,n+1,1,1)
  by=Gtk.Entry();by.set_placeholder_text('نام ارزیاب');note=Gtk.Entry();note.set_placeholder_text('توضیحات')
  for n,(lab,w) in enumerate([('پیمانکار',v),('ارزیاب',by),('توضیحات',note)]):g.attach(Gtk.Label(label=lab),1,n,1,1);g.attach(w,0,n,1,1)
  d.show_all()
  if d.run()==Gtk.ResponseType.OK:
   try:enterprise.evaluate_vendor(int(v.get_active_id()),*[x.get_value_as_int() for x in sp],notes=note.get_text(),by=by.get_text())
   except Exception as e:self.info(str(e))
  d.destroy();self.show_page('vendors')
 def page_risks(self):
  self.title_row('هشدارهای ریسک خرابی تجهیزات','محاسبه دوباره ریسک',self.run_risk_analysis)
  c=dbconn();rows=c.execute('SELECT p.id,a.asset_code,a.name,p.risk_score,p.risk_level,p.reason,p.recommended_action,p.generated_at FROM predictive_alerts p JOIN assets a ON a.id=p.asset_id WHERE p.acknowledged=0 ORDER BY p.risk_score DESC,p.id DESC').fetchall();c.close()
  sc,_,_=self.tree(['شناسه','کد اموال','تجهیز','امتیاز ریسک','سطح','دلایل قابل بررسی','اقدام پیشنهادی','تاریخ'],[tuple(x) for x in rows]);self.content.pack_start(sc,True,True,0)
  self.info_note('این نسخه از امتیازدهی قاعده‌محور و قابل توضیح استفاده می‌کند؛ مدل یادگیری ماشین محسوب نمی‌شود. دقت آن با تکمیل تاریخچه تعمیر، بازرسی و خرابی بهتر می‌شود.')
 def run_risk_analysis(self,*a):
  try:rows=enterprise.calculate_risks();self.info(f'تحلیل انجام شد؛ {len(rows)} هشدار جدید ثبت شد.')
  except Exception as e:self.info('تحلیل انجام نشد: '+str(e))
  self.show_page('risks')

 def page_integrations(self):
  self.title_row('امنیت API، Webhook و اتصال LDAP')
  bar=Gtk.Box(spacing=8)
  for label,cb in [('＋ ساخت توکن API',self.create_api_token),('＋ افزودن Webhook',self.create_webhook)]:
   b=Gtk.Button(label=label);b.connect('clicked',cb);bar.pack_start(b,False,False,0)
  self.content.pack_start(bar,False,False,0)
  c=dbconn();clients=c.execute('SELECT id,name,scopes,active,created_at,last_used FROM api_clients ORDER BY id DESC').fetchall();hooks=c.execute('SELECT id,name,target_url,event_types,active,created_at FROM webhooks ORDER BY id DESC').fetchall();c.close()
  self.title_row('توکن‌های API (مقدار توکن نمایش داده نمی‌شود)')
  sc,tv,_=self.tree(['شناسه','نام کلاینت','مجوزها','فعال','ساخته‌شده','آخرین استفاده'],[tuple(x) for x in clients]);self.content.pack_start(sc,True,True,0);rb=Gtk.Button(label='غیرفعال‌کردن توکن انتخاب‌شده');rb.connect('clicked',self.revoke_api_token,tv);self.content.pack_start(rb,False,False,0)
  self.title_row('Webhookهای ثبت‌شده')
  sc,hv,_=self.tree(['شناسه','نام','نشانی مقصد','رویدادها','فعال','تاریخ'],[tuple(x) for x in hooks]);self.content.pack_start(sc,True,True,0);hb=Gtk.Button(label='غیرفعال‌کردن Webhook انتخاب‌شده');hb.connect('clicked',self.disable_webhook,hv);self.content.pack_start(hb,False,False,0)
  self.info_note('API به‌صورت پیش‌فرض فقط روی 127.0.0.1 گوش می‌دهد. برای دسترسی LAN/اینترنت، گواهی TLS معتبر لازم است؛ بدون گواهی، bind غیرمحلی رد می‌شود. محدودیت نرخ و scope توکن فعال است. Webhook فقط به HTTPS یا localhost ارسال می‌شود.')
  p=self.panel();h=Gtk.Label(label='اتصال LDAP / Active Directory',xalign=1);h.get_style_context().add_class('page-title');p.pack_start(h,False,False,2)
  t=Gtk.Label(label='آداپتور LDAP با اعتبارسنجی گواهی و LDAPS/StartTLS آماده است؛ برای فعال‌سازی باید آدرس LDAP، Base DN، حساب سرویس و گواهی CA سازمان تنظیم شود. تا پیش از اتصال به سرور واقعی، ورود LDAP فعال نیست.',xalign=1,wrap=True);p.pack_start(t,False,False,2);self.content.pack_start(p,False,False,0)
 def revoke_api_token(self,b,view):
  model,it=view.get_selection().get_selected()
  if not it:return self.info('یک توکن را انتخاب کنید.')
  cid=int(model[it][0]);c=dbconn();c.execute('UPDATE api_clients SET active=0 WHERE id=?',(cid,));c.commit();c.close();record_activity('غیرفعال‌سازی توکن API',str(cid));self.show_page('integrations')
 def disable_webhook(self,b,view):
  model,it=view.get_selection().get_selected()
  if not it:return self.info('یک Webhook را انتخاب کنید.')
  wid=int(model[it][0]);c=dbconn();c.execute('UPDATE webhooks SET active=0 WHERE id=?',(wid,));c.commit();c.close();record_activity('غیرفعال‌سازی Webhook',str(wid));self.show_page('integrations')
 def create_api_token(self,*a):
  import secrets,hashlib
  d=Gtk.Dialog(title='ساخت توکن API',transient_for=self,flags=0);d.add_buttons('انصراف',Gtk.ResponseType.CANCEL,'ساخت توکن',Gtk.ResponseType.OK);g=Gtk.Grid(column_spacing=10,row_spacing=9);g.set_border_width(15);d.get_content_area().add(g);name=Gtk.Entry();name.set_placeholder_text('مثلاً اپلیکیشن همراه');scopes=Gtk.Entry();scopes.set_text('read,sync,loan')
  for n,(lab,w) in enumerate([('نام کلاینت',name),('مجوزها',scopes)]):g.attach(Gtk.Label(label=lab),1,n,1,1);g.attach(w,0,n,1,1)
  d.show_all();ok=d.run()==Gtk.ResponseType.OK;d.destroy()
  if not ok:return
  if not name.get_text().strip():return self.info('نام کلاینت الزامی است.')
  allowed={'read','sync','loan'};requested={x.strip() for x in scopes.get_text().split(',') if x.strip()}
  if not requested or not requested<=allowed:return self.info('مجوزهای مجاز: read,sync,loan')
  token=secrets.token_urlsafe(40);c=dbconn();c.execute('INSERT INTO api_clients(name,token_hash,scopes) VALUES(?,?,?)',(name.get_text().strip(),hashlib.sha256(token.encode()).hexdigest(),','.join(sorted(requested))));c.commit();c.close()
  dlg=Gtk.MessageDialog(transient_for=self,flags=0,message_type=Gtk.MessageType.INFO,buttons=Gtk.ButtonsType.OK,text='توکن ساخته شد؛ این مقدار فقط همین یک‌بار نمایش داده می‌شود.')
  dlg.format_secondary_text(token+'\nآن را در محل امن نگهداری کنید؛ بعداً قابل بازیابی نیست.');dlg.run();dlg.destroy();self.show_page('integrations')
 def create_webhook(self,*a):
  import secrets
  d=Gtk.Dialog(title='ثبت Webhook',transient_for=self,flags=0);d.add_buttons('انصراف',Gtk.ResponseType.CANCEL,'ثبت Webhook',Gtk.ResponseType.OK);g=Gtk.Grid(column_spacing=10,row_spacing=9);g.set_border_width(15);d.get_content_area().add(g);name=Gtk.Entry();name.set_placeholder_text('نام اتصال');url=Gtk.Entry();url.set_placeholder_text('https://example.org/webhook');events=Gtk.Entry();events.set_text('loan.created,mobile.sync')
  for n,(lab,w) in enumerate([('نام',name),('نشانی HTTPS',url),('رویدادها با کاما',events)]):g.attach(Gtk.Label(label=lab),1,n,1,1);g.attach(w,0,n,1,1)
  d.show_all();ok=d.run()==Gtk.ResponseType.OK;d.destroy()
  if not ok:return
  from api_server import secure_target
  if not name.get_text().strip() or not secure_target(url.get_text().strip()):return self.info('نشانی Webhook باید HTTPS و دارای نشانی عمومی باشد؛ آدرس‌های محلی و خصوصی مجاز نیستند.')
  key=__import__('secrets').token_urlsafe(40);c=dbconn();c.execute('INSERT INTO webhooks(name,target_url,event_types,secret_key,active) VALUES(?,?,?,?,1)',(name.get_text().strip(),url.get_text().strip(),events.get_text().strip(),key));c.commit();c.close()
  dlg=Gtk.MessageDialog(transient_for=self,flags=0,message_type=Gtk.MessageType.INFO,buttons=Gtk.ButtonsType.OK,text='Webhook ثبت شد؛ کلید امضا فقط یک‌بار نمایش داده می‌شود.')
  dlg.format_secondary_text(key+'\nدر سمت دریافت‌کننده، HMAC-SHA256 را با همین کلید و بدنه خام JSON بررسی کنید.');dlg.run();dlg.destroy();self.show_page('integrations')
 def page_resources(self):
  self.title_row('کیت‌های تجهیزات و رزرو منابع')
  bar=Gtk.Box(spacing=8)
  for label,cb in [('＋ تعریف کیت تجهیزات',self.new_kit),('＋ رزرو تجهیز',self.new_reservation)]:
   b=Gtk.Button(label=label); b.connect('clicked',cb)
   if label=='＋ ثبت تجهیز':b.get_style_context().add_class('primary')
   bar.pack_start(b,False,False,0)
  self.content.pack_start(bar,False,False,0)
  c=dbconn(); kits=c.execute("SELECT k.id,k.name,COALESCE(u.name,''),k.description,(SELECT COUNT(*) FROM asset_kit_items i WHERE i.kit_id=k.id) FROM asset_kits k LEFT JOIN educational_units u ON u.id=k.unit_id WHERE k.active=1 ORDER BY k.name").fetchall(); res=c.execute("SELECT r.id,a.asset_code,a.name,r.reserved_for,r.start_at,r.end_at,r.status FROM asset_reservations r JOIN assets a ON a.id=r.asset_id ORDER BY r.start_at DESC").fetchall(); c.close()
  self.title_row('کیت‌های آماده تحویل')
  sc,_,_=self.tree(['شناسه','نام کیت','بخش آموزشی','توضیحات','تعداد تجهیزات'],[tuple(x) for x in kits]); self.content.pack_start(sc,True,True,0)
  self.title_row('رزرو تجهیزات')
  sc,_,_=self.tree(['شناسه','کد','تجهیز','رزروکننده','شروع','پایان','وضعیت'],[tuple(x) for x in res]); self.content.pack_start(sc,True,True,0)
 def new_kit(self,*a):
  c=dbconn(); assets=c.execute('SELECT id,asset_code,name FROM assets WHERE archived=0 ORDER BY asset_code').fetchall(); units=c.execute('SELECT id,name FROM educational_units ORDER BY name').fetchall(); c.close()
  if not assets:return self.info('ابتدا تجهیزات را ثبت کنید.')
  d=Gtk.Dialog(title='تعریف کیت تجهیزات',transient_for=self,flags=0); d.add_buttons('انصراف',Gtk.ResponseType.CANCEL,'ذخیره کیت',Gtk.ResponseType.OK); g=Gtk.Grid(column_spacing=10,row_spacing=9); g.set_border_width(15); d.get_content_area().add(g)
  name=Gtk.Entry(); name.set_placeholder_text('مثلاً کیت راه‌اندازی کارگاه شبکه'); desc=Gtk.Entry(); desc.set_placeholder_text('شرح و کاربرد کیت'); unit=Gtk.ComboBoxText(); unit.append('','بدون تخصیص'); [unit.append(str(x['id']),x['name']) for x in units]; unit.set_active(0)
  checks=[]
  for n,x in enumerate(assets):
   chk=Gtk.CheckButton(label=x['asset_code']+' — '+x['name']); checks.append((chk,x['id']))
  for n,(lab,w) in enumerate([('نام کیت',name),('توضیحات',desc),('کلاس/کارگاه',unit)]):g.attach(Gtk.Label(label=lab),1,n,1,1); g.attach(w,0,n,1,1)
  box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=4); box.pack_start(Gtk.Label(label='تجهیزات عضو کیت',xalign=1),False,False,0)
  for chk,_ in checks:box.pack_start(chk,False,False,0)
  g.attach(box,0,3,2,1); d.show_all()
  if d.run()==Gtk.ResponseType.OK and name.get_text().strip():
   c=dbconn(); c.execute('INSERT INTO asset_kits(name,description,unit_id) VALUES(?,?,?)',(name.get_text().strip(),desc.get_text().strip(),int(unit.get_active_id()) if unit.get_active_id() else None)); kid=c.execute('SELECT last_insert_rowid()').fetchone()[0]
   for chk,aid in checks:
    if chk.get_active():c.execute('INSERT INTO asset_kit_items(kit_id,asset_id,quantity) VALUES(?,?,1)',(kid,aid))
   c.commit(); c.close(); record_activity('تعریف کیت تجهیزات',name.get_text().strip())
  d.destroy(); self.show_page('resources')
 def new_reservation(self,*a):
  c=dbconn(); assets=c.execute('SELECT id,asset_code,name FROM assets WHERE archived=0 ORDER BY asset_code').fetchall(); c.close()
  if not assets:return self.info('ابتدا تجهیزات را ثبت کنید.')
  d=Gtk.Dialog(title='رزرو تجهیز',transient_for=self,flags=0); d.add_buttons('انصراف',Gtk.ResponseType.CANCEL,'ثبت رزرو',Gtk.ResponseType.OK); g=Gtk.Grid(column_spacing=10,row_spacing=9); g.set_border_width(15); d.get_content_area().add(g)
  asset=Gtk.ComboBoxText(); [asset.append(str(x['id']),x['asset_code']+' — '+x['name']) for x in assets]; asset.set_active(0)
  who=Gtk.Entry(); who.set_placeholder_text('نام کلاس، معلم یا واحد'); start=Gtk.Entry(); start.set_text(TODAY+' 08:00'); end=Gtk.Entry(); end.set_text(TODAY+' 10:00'); purpose=Gtk.Entry(); purpose.set_placeholder_text('هدف رزرو')
  for n,(lab,w) in enumerate([('تجهیز',asset),('رزروکننده',who),('شروع (YYYY-MM-DD HH:MM)',start),('پایان (YYYY-MM-DD HH:MM)',end),('هدف',purpose)]):g.attach(Gtk.Label(label=lab),1,n,1,1); g.attach(w,0,n,1,1)
  d.show_all()
  if d.run()==Gtk.ResponseType.OK:
   try:
    a1=datetime.datetime.fromisoformat(start.get_text().strip()); a2=datetime.datetime.fromisoformat(end.get_text().strip())
    if a2<=a1:raise ValueError('زمان پایان باید بعد از شروع باشد')
    c=dbconn(); clash=c.execute("SELECT COUNT(*) FROM asset_reservations WHERE asset_id=? AND status='رزرو' AND start_at<? AND end_at>?",(int(asset.get_active_id()),end.get_text().strip(),start.get_text().strip())).fetchone()[0]
    if clash:raise ValueError('این تجهیز در بازه انتخابی قبلاً رزرو شده است')
    c.execute('INSERT INTO asset_reservations(asset_id,reserved_for,start_at,end_at,purpose,created_by) VALUES(?,?,?,?,?,?)',(int(asset.get_active_id()),who.get_text().strip(),start.get_text().strip(),end.get_text().strip(),purpose.get_text().strip(),'اپراتور محلی')); c.commit(); c.close(); record_activity('رزرو تجهیز',who.get_text().strip())
   except Exception as e:self.info('رزرو ثبت نشد: '+str(e))
  d.destroy(); self.show_page('resources')
 def page_costs(self):
  self.title_row('هزینه‌های چرخه عمر تجهیزات','＋ ثبت هزینه',self.new_lifecycle_cost)
  c=dbconn(); rows=c.execute("SELECT x.id,a.asset_code,a.name,x.cost_type,x.amount,x.cost_date,x.description FROM lifecycle_costs x JOIN assets a ON a.id=x.asset_id ORDER BY x.cost_date DESC,x.id DESC").fetchall(); c.close()
  sc,_,_=self.tree(['شناسه','کد','تجهیز','نوع هزینه','مبلغ (ریال)','تاریخ','شرح'],[tuple(x) for x in rows]); self.content.pack_start(sc,True,True,0)
 def new_lifecycle_cost(self,*a):
  c=dbconn(); assets=c.execute('SELECT id,asset_code,name FROM assets WHERE archived=0 ORDER BY asset_code').fetchall(); c.close()
  if not assets:return self.info('ابتدا تجهیزات را ثبت کنید.')
  d=Gtk.Dialog(title='ثبت هزینه چرخه عمر',transient_for=self,flags=0); d.add_buttons('انصراف',Gtk.ResponseType.CANCEL,'ثبت هزینه',Gtk.ResponseType.OK); g=Gtk.Grid(column_spacing=10,row_spacing=9); g.set_border_width(15); d.get_content_area().add(g)
  asset=Gtk.ComboBoxText(); [asset.append(str(x['id']),x['asset_code']+' — '+x['name']) for x in assets]; asset.set_active(0)
  typ=Gtk.ComboBoxText(); [typ.append_text(x) for x in ['تعمیر','قطعه','حمل‌ونقل','نصب','بیمه','کالیبراسیون','سایر']]; typ.set_active(0)
  amount=Gtk.Entry(); amount.set_text('0'); date=Gtk.Entry(); date.set_text(TODAY); desc=Gtk.Entry(); desc.set_placeholder_text('شرح هزینه')
  for n,(lab,w) in enumerate([('تجهیز',asset),('نوع هزینه',typ),('مبلغ ریال',amount),('تاریخ',date),('شرح',desc)]):g.attach(Gtk.Label(label=lab),1,n,1,1); g.attach(w,0,n,1,1)
  d.show_all()
  if d.run()==Gtk.ResponseType.OK:
   try:
    value=int(amount.get_text().strip()); datetime.date.fromisoformat(date.get_text().strip())
    if value<0:raise ValueError('مبلغ منفی مجاز نیست')
    c=dbconn(); c.execute('INSERT INTO lifecycle_costs(asset_id,cost_type,amount,cost_date,description) VALUES(?,?,?,?,?)',(int(asset.get_active_id()),typ.get_active_text(),value,date.get_text().strip(),desc.get_text().strip())); c.commit(); c.close(); record_activity('ثبت هزینه چرخه عمر',desc.get_text().strip())
   except Exception as e:self.info('هزینه ثبت نشد: '+str(e))
  d.destroy(); self.show_page('costs')
 def page_reports(self):
  self.title_row('گزارش‌ها و نگهداری اطلاعات')
  for label,desc,cb in [('خروجی کامل تجهیزات (CSV)','فهرست تجهیزات و مشخصات اصلی',self.export_assets),('گزارش تعمیرات (CSV)','سوابق هزینه و تعمیرات',self.export_maintenance),('پشتیبان‌گیری از پایگاه داده','یک نسخه امن از اطلاعات فعلی در پوشه backups ایجاد می‌کند.',self.backup_db),('باز کردن پوشه داده‌ها','مشاهده پایگاه داده و فایل‌های مرتبط',self.open_data)]:
   p=self.panel(); r=Gtk.Box(spacing=10); t=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=3); h=Gtk.Label(label=label,xalign=1); h.get_style_context().add_class('page-title'); t.pack_start(h,False,False,0); z=Gtk.Label(label=desc,xalign=1); z.get_style_context().add_class('muted'); t.pack_start(z,False,False,0); r.pack_start(t,True,True,0); b=Gtk.Button(label='اجرا'); b.connect('clicked',cb); r.pack_end(b,False,False,0); p.pack_start(r,False,False,0); self.content.pack_start(p,False,False,0)
 def export_assets(self,*a):
  path=self.save_csv('eduasset-assets.csv');
  if not path:return
  c=dbconn(); rows=c.execute('''SELECT a.asset_code,a.name,COALESCE(cat.name,''),a.brand,a.model,a.serial_number,COALESCE(l.name,''),a.assigned_to,a.status,a.condition,a.purchase_date,a.purchase_price,a.supplier,a.warranty_expiry,a.notes FROM assets a LEFT JOIN categories cat ON cat.id=a.category_id LEFT JOIN locations l ON l.id=a.location_id WHERE a.archived=0 ORDER BY a.asset_code''').fetchall(); c.close()
  with open(path,'w',encoding='utf-8-sig',newline='') as f:w=csv.writer(f); w.writerow(['کد اموال','نام','دسته‌بندی','برند','مدل','سریال','محل','تحویل‌گیرنده','وضعیت','وضعیت فیزیکی','تاریخ خرید','قیمت ریال','تأمین‌کننده','پایان گارانتی','توضیحات']); w.writerows([tuple(r) for r in rows])
  self.info(f'فایل گزارش ذخیره شد:\n{path}')
 def export_maintenance(self,*a):
  path=self.save_csv('eduasset-maintenance.csv');
  if not path:return
  c=dbconn(); rows=c.execute('SELECT a.asset_code,a.name,m.work_type,m.description,m.cost,m.performed_by,m.work_date FROM maintenance m JOIN assets a ON a.id=m.asset_id ORDER BY m.id DESC').fetchall(); c.close()
  with open(path,'w',encoding='utf-8-sig',newline='') as f:w=csv.writer(f); w.writerow(['کد اموال','تجهیز','نوع عملیات','شرح','هزینه ریال','تعمیرکار','تاریخ']); w.writerows([tuple(r) for r in rows])
  self.info('گزارش تعمیرات ذخیره شد:\n'+str(path))
 def save_csv(self,name):
  d=Gtk.FileChooserDialog(title='ذخیره گزارش',parent=self,action=Gtk.FileChooserAction.SAVE); d.add_buttons('انصراف',Gtk.ResponseType.CANCEL,'ذخیره',Gtk.ResponseType.ACCEPT); d.set_current_name(name); p=d.get_filename() if d.run()==Gtk.ResponseType.ACCEPT else None; d.destroy(); return p
 def backup_db(self,*a):
  target=BACKUPS/('eduasset-python-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'.sqlite'); src=dbconn(); dest=sqlite3.connect(target); src.backup(dest); dest.close(); src.close(); self.info('پشتیبان با موفقیت ایجاد شد:\n'+str(target))
 def open_data(self,*a):subprocess.Popen(['xdg-open',str(DATA)])
 def info(self,msg):
  d=Gtk.MessageDialog(transient_for=self,flags=0,message_type=Gtk.MessageType.INFO,buttons=Gtk.ButtonsType.OK,text=msg); d.run(); d.destroy()
 def confirm(self,msg):
  d=Gtk.MessageDialog(transient_for=self,flags=0,message_type=Gtk.MessageType.QUESTION,buttons=Gtk.ButtonsType.YES_NO,text=msg); r=d.run(); d.destroy(); return r==Gtk.ResponseType.YES

if __name__=='__main__':
 init_db(); win=EduAsset(); Gtk.main()
