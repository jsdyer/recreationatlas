import io
import json
import unittest
from unittest.mock import patch
from scripts import ridb


class DirectoryTests(unittest.TestCase):
    def test_address_columns(self):
        row = {"AddressStateCode": "99999", "PostalCode": "or"}
        self.assertEqual(ridb.state(row, "RecArea"), "OR")
        self.assertEqual(ridb.state(row, "Facility"), "")
        self.assertEqual(ridb.state({"AddressStateCode": "Oregon "}, "Facility"), "OR")

    def test_coordinates(self):
        for coords in [("0", "0"), ("-91", "4"), ("NaN", "1"), (None, None)]:
            self.assertEqual(ridb.coordinates(*coords), (None, None))
        self.assertEqual(ridb.coordinates("21", "-152.6"), (21, -152.6))

    def test_dictionary_paginates_without_credentials_in_url(self):
        with patch.object(ridb, "build_opener") as opener:
            opener.return_value.open.side_effect = [
                io.BytesIO(json.dumps({"RECDATA": [{"ActivityID": i, "ActivityName": str(i)}
                                                    for i in range(50)]}).encode()),
                io.BytesIO(b'{"RECDATA":[{"ActivityID":51,"ActivityName":"Fishing"}]}')]
            data = ridb.dictionary("activities", "Activity", "test-value")
            req = opener.return_value.open.call_args.args[0]
            self.assertEqual(req.full_url, ridb.BASE + "activities?limit=50&offset=50")
            self.assertEqual(req.get_header("Apikey"), "test-value")
            self.assertEqual(data["51"], "Fishing")
            self.assertEqual(len(data), 51)
        with self.assertRaises(ValueError):
            ridb.dictionary("other", "Activity", "test-value")
        self.assertIsNone(ridb.NoRedirect().redirect_request(None))

    def test_join_entity_type_and_reject_incomplete(self):
        common = dict(Reservable="false", Enabled="true", LastUpdatedDate="2026-12-11")
        tables = {
            "RecAreas": [dict(common, RecAreaID="1", RecAreaName="Lake", RecAreaLatitude=0,
                              RecAreaLongitude=0)],
            "Facilities": [dict(common, FacilityID="1", FacilityName="Camp", FacilityLatitude=45,
                                FacilityLongitude=-122, FacilityTypeDescription="Campground")],
            "EntityActivities": [dict(EntityType="Rec Area", EntityID="1", ActivityID="5")],
            "Campsites": [dict(FacilityID="1", CampsiteType=t) for t in ["MANAGEMENT", "CABIN"]],
        }
        with patch.object(ridb, "read", side_effect=lambda _, name: tables.get(name, [])):
            camp, area = ridb.places(None, {"5": "Fishing"}, {})
            self.assertEqual((camp[7], camp[11]), ([], 1))
            self.assertEqual((area[7], area[11]), (["5"], 0))
            with patch("zipfile.ZipFile") as archive:
                archive.getinfo.return_value.date_time = (2026, 12, 11)
                with self.assertRaises(ValueError):
                    ridb.build(archive, {}, {})
