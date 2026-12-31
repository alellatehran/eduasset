"""Educational asset allocation, approval, vendor score and explainable risk rules."""
import sqlite3, datetime
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; DB=ROOT/'data/eduasset.sqlite'
def db():
 c=sqlite3.connect(DB,timeout=10);c.row_factory=sqlite3.Row;c.execute('PRAGMA foreign_keys=ON');return c

def link_asset(asset_id,unit_id,relationship='مستقر',quantity=1):
 c=db();c.execute('INSERT INTO asset_unit_links(asset_id,unit_id,relationship,quantity) VALUES(?,?,?,?) ON CONFLICT(asset_id,unit_id) DO UPDATE SET relationship=excluded.relationship,quantity=excluded.quantity',(asset_id,unit_id,relationship,quantity));c.commit();c.close()
def shortage_report():
 c=db(); rows=c.execute('''SELECT u.id unit_id,u.name unit_name,r.asset_name,r.required_quantity,COALESCE(SUM(CASE WHEN a.id IS NOT NULL THEN l.quantity ELSE 0 END),0) actual,MAX(0,r.required_quantity-COALESCE(SUM(CASE WHEN a.id IS NOT NULL THEN l.quantity ELSE 0 END),0)) shortage,r.priority FROM unit_asset_requirements r JOIN educational_units u ON u.id=r.unit_id LEFT JOIN asset_unit_links l ON l.unit_id=u.id LEFT JOIN assets a ON a.id=l.asset_id AND (a.name=r.asset_name OR a.category_id=r.category_id) GROUP BY r.id ORDER BY shortage DESC,u.name''').fetchall();c.close();return [dict(x) for x in rows]
def ensure_default_policy(entity_type):
 c=db();p=c.execute('SELECT id FROM approval_policies WHERE entity_type=? AND active=1 ORDER BY id LIMIT 1',(entity_type,)).fetchone()
 if not p:
  name={'asset_transfer':'تأیید انتقال تجهیزات','asset_loan':'تأیید امانت تجهیزات','purchase':'تأیید درخواست خرید'}.get(entity_type,'تأیید '+entity_type)
  c.execute('INSERT INTO approval_policies(name,entity_type) VALUES(?,?)',(name,entity_type));pid=c.execute('SELECT last_insert_rowid()').fetchone()[0]
  c.executemany('INSERT INTO approval_steps(policy_id,step_order,role_name) VALUES(?,?,?)',[(pid,1,'مسئول تجهیزات'),(pid,2,'مدیر مرکز')]);c.commit()
 else:pid=p['id']
 c.close();return pid
def start_approval(entity_type,entity_id,created_by):
 pid=ensure_default_policy(entity_type);c=db();c.execute('INSERT INTO approval_instances(policy_id,entity_type,entity_id,created_by) VALUES(?,?,?,?)',(pid,entity_type,entity_id,created_by));iid=c.execute('SELECT last_insert_rowid()').fetchone()[0];c.commit();c.close();return iid
def decide_approval(instance_id,approver,decision,note=''):
 if decision not in ('تأیید','رد'):raise ValueError('تصمیم نامعتبر است')
 c=db();row=c.execute('SELECT * FROM approval_instances WHERE id=?',(instance_id,)).fetchone()
 if not row or row['status']!='در انتظار':c.close();raise ValueError('درخواست فعال پیدا نشد')
 step=c.execute('SELECT * FROM approval_steps WHERE policy_id=? AND step_order=?',(row['policy_id'],row['current_step'])).fetchone()
 if not step:c.close();raise ValueError('مرحله تأیید تعریف نشده است')
 if step['approver_name'] and step['approver_name']!=approver:c.close();raise ValueError('این کاربر تأییدکننده این مرحله نیست')
 c.execute('INSERT INTO approval_decisions(instance_id,step_order,approver,decision,note) VALUES(?,?,?,?,?)',(instance_id,row['current_step'],approver,decision,note))
 if decision=='رد':c.execute("UPDATE approval_instances SET status='رد شده',completed_at=CURRENT_TIMESTAMP WHERE id=?",(instance_id,))
 else:
  nxt=c.execute('SELECT step_order FROM approval_steps WHERE policy_id=? AND step_order>? ORDER BY step_order LIMIT 1',(row['policy_id'],row['current_step'])).fetchone()
  if nxt:c.execute('UPDATE approval_instances SET current_step=? WHERE id=?',(nxt['step_order'],instance_id))
  else:c.execute("UPDATE approval_instances SET status='تأیید نهایی',completed_at=CURRENT_TIMESTAMP WHERE id=?",(instance_id,))
 c.commit();state=c.execute('SELECT status,current_step FROM approval_instances WHERE id=?',(instance_id,)).fetchone();c.close();return dict(state)
def evaluate_vendor(vendor_id,quality,delivery,communication,cost,notes='',by=''):
 vals=[int(x) for x in (quality,delivery,communication,cost)]
 if any(x<1 or x>5 for x in vals):raise ValueError('امتیازها باید بین ۱ تا ۵ باشند')
 c=db();c.execute('INSERT INTO vendor_evaluations(vendor_id,quality_score,delivery_score,communication_score,cost_score,notes,evaluated_by) VALUES(?,?,?,?,?,?,?)',(vendor_id,*vals,notes,by));c.commit();c.close();return round(sum(vals)/4,2)
def calculate_risks():
 """Explainable heuristic only; not an ML diagnosis. Requires real history for reliability."""
 c=db();assets=c.execute('SELECT id,name,asset_code,purchase_date,expected_life_months FROM assets WHERE archived=0').fetchall();now=datetime.date.today();out=[]
 for a in assets:
  score=0;why=[]
  repairs=c.execute('SELECT COUNT(*) n,COALESCE(SUM(downtime_hours),0) down FROM work_orders WHERE asset_id=? AND status IN (\'انجام‌شده\',\'تکمیل‌شده\',\'completed\')',(a['id'],)).fetchone()
  if repairs['n']>=4:score+=25;why.append(f"{repairs['n']} دستورکار تکمیل‌شده")
  elif repairs['n']>=2:score+=12;why.append(f"{repairs['n']} دستورکار تکمیل‌شده")
  if repairs['down']>=24:score+=15;why.append(f"{repairs['down']} ساعت توقف")
  failed=c.execute("SELECT COUNT(*) FROM inspections WHERE asset_id=? AND overall_result IN ('مردود','نیازمند پیگیری')",(a['id'],)).fetchone()[0]
  if failed:score+=min(25,failed*10);why.append(f'{failed} بازرسی نیازمند پیگیری')
  signals=c.execute('SELECT COALESCE(SUM(severity),0) FROM asset_failure_signals WHERE asset_id=? AND observed_at>=date(\'now\',\'-180 day\')',(a['id'],)).fetchone()[0]
  if signals:score+=min(25,signals*5);why.append(f'سیگنال خرابی با شدت تجمعی {signals}')
  if a['purchase_date'] and a['expected_life_months']:
   try:
    age=(now-datetime.date.fromisoformat(a['purchase_date'])).days/30.44
    if age>=a['expected_life_months']:score+=20;why.append('عبور از عمر مفید مورد انتظار')
    elif age>=a['expected_life_months']*.8:score+=10;why.append('نزدیک‌شدن به پایان عمر مفید')
   except ValueError:pass
  score=min(100,score);level='زیاد' if score>=60 else ('متوسط' if score>=30 else 'کم')
  if score>=30:
   reason='؛ '.join(why) or 'نیازمند بررسی داده‌های تجهیز';action='بازرسی فنی و بررسی هزینه تعمیر در برابر تعویض' if score>=60 else 'بازرسی دوره‌ای و ثبت وضعیت'
   c.execute('INSERT INTO predictive_alerts(asset_id,risk_score,risk_level,reason,recommended_action) VALUES(?,?,?,?,?)',(a['id'],score,level,reason,action));out.append({'asset_id':a['id'],'asset_code':a['asset_code'],'score':score,'level':level,'reason':reason,'action':action})
 c.commit();c.close();return out
