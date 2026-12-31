import tempfile, pathlib, sqlite3, importlib.util
spec=importlib.util.spec_from_file_location('eduasset',pathlib.Path(__file__).with_name('eduasset.py')); app=importlib.util.module_from_spec(spec); spec.loader.exec_module(app)
tmp=pathlib.Path(tempfile.mkdtemp()); app.DB=tmp/'test.sqlite'; app.DATA=tmp; app.BACKUPS=tmp/'backups'; app.BACKUPS.mkdir(); app.init_db()
c=app.dbconn(); cat=c.execute('SELECT id FROM categories LIMIT 1').fetchone()[0]; loc=c.execute('SELECT id FROM locations LIMIT 1').fetchone()[0]
c.execute("INSERT INTO assets(asset_code,name,category_id,location_id) VALUES('TEST-001','رایانه آزمایشی',?,?)",(cat,loc)); aid=c.execute('SELECT last_insert_rowid()').fetchone()[0]
# Snapshot inventory and scan
c.execute("INSERT INTO inventory_counts(title,created_by) VALUES('تست شمارش','test')"); cid=c.execute('SELECT last_insert_rowid()').fetchone()[0]; c.execute("INSERT INTO inventory_count_items(count_id,asset_id,scan_code) VALUES(?,?,?)",(cid,aid,'TEST-001')); c.execute("UPDATE inventory_count_items SET result='counted',scanned_at=CURRENT_TIMESTAMP WHERE count_id=? AND asset_id=?",(cid,aid)); assert c.execute("SELECT result FROM inventory_count_items WHERE count_id=?",(cid,)).fetchone()[0]=='counted'
# Transfer approval
c.execute("INSERT INTO locations(name) VALUES('مقصد آزمایشی')"); dest=c.execute("SELECT id FROM locations WHERE name='مقصد آزمایشی'").fetchone()[0]; fromloc=c.execute('SELECT name FROM locations WHERE id=?',(loc,)).fetchone()[0]
c.execute("INSERT INTO asset_transfer_requests(asset_id,from_location,to_location,requested_by) VALUES(?,?,?,'test')",(aid,fromloc,'مقصد آزمایشی')); rid=c.execute('SELECT last_insert_rowid()').fetchone()[0]
c.execute("INSERT INTO movements(asset_id,from_location,to_location,moved_at) VALUES(?,?,?,date('now'))",(aid,fromloc,'مقصد آزمایشی')); c.execute('UPDATE assets SET location_id=? WHERE id=?',(dest,aid)); c.execute("UPDATE asset_transfer_requests SET status='approved' WHERE id=?",(rid,)); c.commit()
assert c.execute('SELECT location_id FROM assets WHERE id=?',(aid,)).fetchone()[0]==dest
# maintenance and CSV-ready data
c.execute("INSERT INTO maintenance(asset_id,work_type,description,work_date) VALUES(?,'سرویس','آزمون',date('now'))",(aid,)); c.commit(); assert c.execute('SELECT COUNT(*) FROM maintenance').fetchone()[0]==1
c.close(); print('PASS: schema, asset create, inventory scan, transfer approval, maintenance')
c=app.dbconn()
# FMX-inspired work orders and preventive maintenance
c.execute("INSERT INTO work_orders(asset_id,title,description,priority,requested_by,assigned_to,due_date) VALUES(?,?,?,?,?,?,?)",(aid,'تست دستورکار','بررسی رایانه','زیاد','آزمایش','تکنسین',app.TODAY))
wid=c.execute('SELECT last_insert_rowid()').fetchone()[0]
c.execute("UPDATE work_orders SET status='در حال انجام' WHERE id=?",(wid,))
c.execute("INSERT INTO inspection_checklist_items(work_order_id,item_text) VALUES(?,?)",(wid,'بررسی کابل برق'))
assert c.execute('SELECT COUNT(*) FROM inspection_checklist_items WHERE work_order_id=?',(wid,)).fetchone()[0]==1
c.execute("INSERT INTO preventive_plans(asset_id,title,interval_days,next_due) VALUES(?,?,?,?)",(aid,'سرویس دوره‌ای آزمایشی',90,app.TODAY))
pid=c.execute('SELECT last_insert_rowid()').fetchone()[0]
plan=c.execute('SELECT * FROM preventive_plans WHERE id=?',(pid,)).fetchone()
c.execute('INSERT INTO work_orders(asset_id,title,description,priority,due_date,source) VALUES(?,?,?,?,?,?)',(plan['asset_id'],plan['title'],'سرویس پیشگیرانه','متوسط',plan['next_due'],'preventive'))
assert c.execute("SELECT COUNT(*) FROM work_orders WHERE source='preventive'").fetchone()[0]==1
c.execute("INSERT INTO spare_parts(part_code,name,quantity,min_quantity,unit_cost) VALUES('PART-01','کابل شبکه',5,2,100000)")
c.execute("INSERT INTO vendors(name,service_type) VALUES('تأمین‌کننده آزمایشی','تجهیزات شبکه')")
c.commit()
assert c.execute("SELECT COUNT(*) FROM spare_parts WHERE quantity<min_quantity").fetchone()[0]==0
c.close(); print('PASS: FMX-inspired work orders, checklist, preventive plans, parts and vendors')
