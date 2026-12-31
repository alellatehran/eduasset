from pathlib import Path
import unittest

HTML = Path(__file__).parent / "ui" / "eduasset.html"

class DynamicEnglishLocalizationTests(unittest.TestCase):
    def test_dynamic_report_phrases_have_english_mappings(self):
        source = HTML.read_text(encoding="utf-8")
        for phrase in [
            'completed work orders', 'failed inspections', 'past expected useful life',
            'approaching end of expected useful life', 'poor physical condition',
            'No assets currently meet the elevated risk threshold.'
        ]:
            self.assertIn(phrase, source)
        self.assertIn('function englishAssetValue(value)', source)

    def test_desktop_notifications_do_not_contain_mixed_language_typos(self):
        source = (HTML.parent.parent / "webview_app.py").read_text(encoding="utf-8")
        self.assertNotIn("Exitی گزارش", source)
        self.assertNotIn("Actions تدارکات ناشناخته", source)
        self.assertIn("'نام تأمین‌کننده الزامی است.':'Vendor name is required.'", source)
        self.assertIn("'درخواست خرید پیدا نشد.':'Purchase request not found.'", source)

    def test_backend_status_and_enterprise_phrases_have_english_mappings(self):
        source = HTML.read_text(encoding="utf-8")
        expected = {
            "'امانت':'On Loan'",
            "'بازگشت':'Returned'",
            "'تأیید نهایی':'Final Approval'",
            "'سفارش صادر شد':'Purchase Order Issued'",
            "'دریافت ناقص':'Partially Received'",
            "'دریافت کامل':'Fully Received'",
            "'عبور از عمر مفید مورد انتظار':'Past Expected Useful Life'",
            "'نزدیک‌شدن به پایان عمر مفید':'Approaching End of Useful Life'",
            "'بازرسی فنی و بررسی هزینه تعمیر در برابر تعویض':'Technical Inspection and Repair-versus-Replacement Cost Review'",
        }
        for phrase in expected:
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, source)

    def test_english_release_docs_do_not_publish_demo_credentials(self):
        docs = (HTML.parent.parent.parent / "docs").joinpath("USER-GUIDE-EN.md").read_text(encoding="utf-8")
        acceptance = (HTML.parent.parent.parent / "docs").joinpath("ACCEPTANCE-TESTS-EN.md").read_text(encoding="utf-8")
        for content in (docs, acceptance):
            self.assertNotIn("EduAsset@2026", content)
            self.assertNotIn("5 active demo accounts", content)
        self.assertIn("no user accounts", docs.lower())

if __name__ == "__main__":
    unittest.main()
