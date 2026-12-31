"""Role-based state visibility and server-side mutation authorization tests."""
import unittest
import auth

FULL={
 'equipment':[{'id':1,'name':'PC'}], 'locations':[], 'units':[], 'assetLinks':[], 'requirements':[],
 'inventory':{}, 'inventoryCompletedAt':'', 'transfers':[{'id':1}], 'repairs':[{'id':1}],
 'workOrders':[], 'services':[], 'loans':[], 'reservations':[], 'inspections':[], 'parts':[{'id':1,'quantity':4}],
 'inspectionTemplates':[], 'stockMovements':[], 'assetDocs':[{'id':1}], 'lifecycleCosts':[{'id':1}], 'auditEvents':[{'id':1}]
}

class SecurityTests(unittest.TestCase):
 def test_storekeeper_sees_only_permitted_collections(self):
  view=auth.state_for_user(FULL,{'role':'storekeeper'})
  self.assertEqual(view['equipment'],FULL['equipment'])
  self.assertEqual(view['parts'],FULL['parts'])
  self.assertEqual(view['transfers'],[])
  self.assertIn('transfers',view['__redacted__'])
 def test_hidden_state_can_round_trip_without_overwriting_database(self):
  view=auth.state_for_user(FULL,{'role':'storekeeper'})
  auth.authorize_state_update({'role':'storekeeper'},FULL,view)
  self.assertEqual(FULL['transfers'],[{'id':1}])
 def test_storekeeper_cannot_change_assets_but_can_change_stock(self):
  user={'role':'storekeeper'}; view=auth.state_for_user(FULL,user)
  changed=dict(view); changed['equipment']=[{'id':1,'name':'tampered'}]
  with self.assertRaises(PermissionError): auth.authorize_state_update(user,FULL,changed)
  changed=dict(view); changed['parts']=[{'id':1,'quantity':5}]
  auth.authorize_state_update(user,FULL,changed)
 def test_maintenance_can_change_work_orders_not_asset_master(self):
  user={'role':'maintenance'}; view=auth.state_for_user(FULL,user)
  changed=dict(view); changed['workOrders']=[{'id':1,'status':'بسته'}]
  auth.authorize_state_update(user,FULL,changed)
  changed=dict(view); changed['equipment']=[{'id':1,'name':'tampered'}]
  with self.assertRaises(PermissionError): auth.authorize_state_update(user,FULL,changed)
 def test_read_only_audit_and_documents_cannot_be_tampered(self):
  user={'role':'asset_manager'}; view=auth.state_for_user(FULL,user)
  changed=dict(view); changed['auditEvents']=[]
  with self.assertRaises(PermissionError): auth.authorize_state_update(user,FULL,changed)
  changed=dict(view); changed['assetDocs']=[]
  with self.assertRaises(PermissionError): auth.authorize_state_update(user,FULL,changed)
 def test_server_managed_read_only_collections_are_restored(self):
  user={'role':'admin'}; changed=dict(FULL); changed['auditEvents']=[]; changed['assetDocs']=[]; changed['lifecycleCosts']=[]
  safe=auth.sanitize_state_update(user,FULL,changed)
  self.assertNotIn('auditEvents',safe)
  self.assertNotIn('assetDocs',safe)
  self.assertNotIn('lifecycleCosts',safe)
  self.assertEqual(FULL['auditEvents'],[{'id':1}])
  self.assertEqual(FULL['assetDocs'],[{'id':1}])
  self.assertEqual(FULL['lifecycleCosts'],[{'id':1}])
  auth.authorize_state_update(user,FULL,safe)
 def test_sanitizer_does_not_hide_unauthorized_business_mutations(self):
  user={'role':'storekeeper'}; view=auth.state_for_user(FULL,user); changed=dict(view); changed['equipment']=[{'id':1,'name':'tampered'}]
  safe=auth.sanitize_state_update(user,FULL,changed)
  with self.assertRaises(PermissionError): auth.authorize_state_update(user,FULL,safe)
 def test_redaction_marker_cannot_be_forged(self):
  user={'role':'storekeeper'}; view=auth.state_for_user(FULL,user)
  changed=dict(view); changed['__redacted__']=[]
  with self.assertRaises(PermissionError): auth.authorize_state_update(user,FULL,changed)
 def test_viewer_cannot_change_any_business_data(self):
  user={'role':'viewer'}; view=auth.state_for_user(FULL,user)
  changed=dict(view); changed['equipment']=[{'id':1,'name':'tampered'}]
  with self.assertRaises(PermissionError): auth.authorize_state_update(user,FULL,changed)

if __name__=='__main__': unittest.main(verbosity=2)
