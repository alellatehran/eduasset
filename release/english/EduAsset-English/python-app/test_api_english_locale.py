import unittest
from pathlib import Path

class EnglishAPILocalizationTests(unittest.TestCase):
    def test_loan_api_uses_english_receipt_and_status(self):
        source=(Path(__file__).parent/'api_server.py').read_text(encoding='utf-8')
        self.assertIn('receipt(lid,language="en")',source)
        self.assertIn("'status':'Pending Approval'",source)
        self.assertNotIn("'status':'در انتظار تأیید'",source)

if __name__=='__main__': unittest.main()
