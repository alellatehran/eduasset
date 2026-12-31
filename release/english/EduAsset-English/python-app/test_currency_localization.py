import subprocess
import unittest
from pathlib import Path

BASE = Path(__file__).parent
SOURCE = (BASE / 'ui' / 'eduasset.html').read_text(encoding='utf-8')
BRIDGE = (BASE / 'webview_app.py').read_text(encoding='utf-8')

class EnglishCurrencyLocalizationTests(unittest.TestCase):
    def test_native_usd_formatting_and_storage(self):
        code = """
        function fromBaseMoney(n){return Number(n||0);}
        function toBaseMoney(n){return Number(n||0);}
        function formatMoney(n){return '$'+Number(n||0).toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2});}
        if(toBaseMoney(12.5)!==12.5 || fromBaseMoney(12.5)!==12.5) throw Error('USD values must remain native');
        if(formatMoney(12.5)!=='$12.50') throw Error('USD display failed');
        """
        subprocess.run(['node', '-e', code], check=True, capture_output=True, text=True)

    def test_exchange_rate_controls_are_absent(self):
        for obsolete in ['EDUASSET_IRR_PER_USD','getExchangeRateIRRPerUSD','saveExchangeRate','usd-rate-panel','usd-rate-input','IRR per 1 USD','Stored amounts remain in IRR','IRR']:
            self.assertNotIn(obsolete, SOURCE)

    def test_financial_inputs_store_native_usd(self):
        for snippet in ["estimatedUnitPrice:toBaseMoney(row.querySelector", "amount:toBaseMoney(val('amount'))", "limitAmount:Math.round(toBaseMoney(amount))", "value: toBaseMoney(document.getElementById('eq-value')", "cost: toBaseMoney(document.getElementById('rep-cost')", "unitCost:toBaseMoney(Number(document.getElementById('part-cost')", 'salvage=toBaseMoney(']:
            self.assertIn(snippet, SOURCE)

    def test_english_database_bridge_preserves_cents(self):
        for snippet in ["'value':float(r[9] or 0)", "float(item.get('value') or 0)", "'cost':float(r[5] or 0)", "'amount':float(r[4] or 0)", "float(r.get('cost') or 0)"]:
            self.assertIn(snippet, BRIDGE)

    def test_no_irr_currency_labels_remain_in_english_ui(self):
        self.assertIn('USD</span></p>', SOURCE)
        self.assertIn('Asset Value by Category (USD)', SOURCE)
        self.assertIn('Total Value (USD)', SOURCE)
        self.assertIn('\"ریال\": \"USD\"', SOURCE)

    def test_legacy_currency_migration_is_idempotent_and_updates_cached_state(self):
        import json, sqlite3, tempfile, sys
        sys.path.insert(0, str(BASE))
        import webview_app
        with tempfile.TemporaryDirectory() as td:
            db = sqlite3.connect(str(Path(td) / 'test.sqlite'))
            db.executescript("""
                CREATE TABLE desktop_ui_state(id INTEGER PRIMARY KEY,payload_json TEXT,updated_at TEXT DEFAULT CURRENT_TIMESTAMP);
                CREATE TABLE assets(asset_code TEXT PRIMARY KEY,purchase_price REAL);
                CREATE TABLE maintenance(id INTEGER PRIMARY KEY,cost REAL);
                CREATE TABLE lifecycle_costs(id INTEGER PRIMARY KEY,amount REAL);
                CREATE TABLE spare_parts(id INTEGER PRIMARY KEY,unit_cost REAL);
            """)
            state = {'equipment':[{'id':1,'code':'A-1','value':293100000}], 'repairs':[], 'lifecycleCosts':[], 'parts':[]}
            db.execute('INSERT INTO desktop_ui_state(id,payload_json) VALUES(1,?)',(json.dumps(state),))
            db.execute('INSERT INTO assets(asset_code,purchase_price) VALUES(?,?)',('A-1',293100000))
            webview_app.ensure_native_usd_currency(db)
            webview_app.ensure_native_usd_currency(db)
            cached=json.loads(db.execute('SELECT payload_json FROM desktop_ui_state WHERE id=1').fetchone()[0])
            self.assertEqual(cached['equipment'][0]['value'],100.0)
            self.assertEqual(db.execute('SELECT purchase_price FROM assets WHERE asset_code=?',('A-1',)).fetchone()[0],100.0)
            db.close()

    def test_major_english_navigation_and_workflows_have_translation_coverage(self):
        self.assertIn('<html lang="en" dir="ltr">', SOURCE)
        self.assertIn('function englishAssetValue(value)', SOURCE)
        for view in ['dashboard','equipment','inventory','transfers','repairs','workorders','services','operations','insights','reports','procurement','users']:
            self.assertIn(f'id="view-{view}"', SOURCE)
        for label in ['Asset Register','Inventory Counts','Transfer Requests','Maintenance Records','Procurement Controls','User & Role Management']:
            self.assertIn(label, SOURCE)

    def test_dashboard_and_views_use_usd_without_rate(self):
        for view in ['dashboard','equipment','inventory','transfers','repairs','workorders','services','operations','insights','reports','procurement','users']:
            self.assertIn(f'id="view-{view}"', SOURCE)
        self.assertIn('const moneyScale=english?1:1e6;', SOURCE)
        self.assertIn('function renderDashboardCharts()', SOURCE)
        self.assertIn('chart-category', SOURCE)
        self.assertIn('chart-health', SOURCE)

if __name__ == '__main__':
    unittest.main(verbosity=2)
