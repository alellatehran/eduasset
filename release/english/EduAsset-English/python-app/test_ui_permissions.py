from pathlib import Path
import unittest

HTML = (Path(__file__).parent / "ui" / "eduasset.html").read_text()

class UIPermissionTests(unittest.TestCase):
    def test_role_action_visibility_exists(self):
        self.assertIn("function applyRoleActionVisibility()", HTML)
        self.assertIn("applyRoleActionVisibility();", HTML)
        self.assertIn("applyRoleNavigation();\n  applyRoleActionVisibility();\n\n  renderCurrentView();", HTML)

    def test_sensitive_actions_are_mapped(self):
        required = [
            "openEquipmentModal", "openTransferModal", "openRepairModal",
            "openWorkOrderModal", "openServiceModal", "completeInventoryAudit",
            "createLoan", "returnLoan", "createReservation", "createInspection",
            "createPart", "adjustPartStock", "createLocationNode", "addAssetDocument", "insp-template-name", "switchView"
        ]
        for action in required:
            with self.subTest(action=action):
                self.assertIn(action, HTML)

    def test_procurement_ui_and_role_controls(self):
        for marker in ["export_assets_xlsx", "export_assets_pdf", "view-procurement", "procurement-create-panel", "procurement-vendor-create", "addPurchaseVendor", "submitPurchaseRequest", "addPurchaseQuote", "createPurchaseOrder", "decidePurchaseRequest", "receivePurchaseOrder", "purchases.read"]:
            with self.subTest(marker=marker):
                self.assertIn(marker, HTML)
        bridge=(Path(__file__).parent / "webview_app.py").read_text()
        self.assertIn("purchase_create_request", bridge)
        self.assertIn("purchases.receive", bridge)
        self.assertIn("report_exports.export_xlsx", bridge)
        self.assertIn("report_exports.export_pdf", bridge)

    def test_backend_state_guards_remain_present(self):
        self.assertIn("current-user-name", HTML)
        self.assertIn("current-user-role", HTML)
        self.assertIn("EDUASSET_USER", (Path(__file__).parent / "webview_app.py").read_text())
        self.assertIn("for permission in role['permissions'] if permission!='*'", (Path(__file__).parent / "webview_app.py").read_text())
        self.assertIn("STATE_WRITE_GUARDS", HTML)
        self.assertIn("saveState()", HTML)

if __name__ == "__main__":
    unittest.main()
