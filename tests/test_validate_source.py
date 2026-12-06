"""Regression tests for track source validation."""
import json
import tempfile
import unittest
from pathlib import Path

from tools.validate_source import validate_track, validate_scenery


class ValidatorTests(unittest.TestCase):
    def write_geojson(self, feature, collection=True):
        temp = tempfile.NamedTemporaryFile(mode="w", suffix=".geojson", encoding="utf-8", delete=False)
        data = {"type": "FeatureCollection", "features": [feature]} if collection else feature
        json.dump(data, temp)
        temp.close()
        self.addCleanup(Path(temp.name).unlink, missing_ok=True)
        return temp.name

    def route_feature(self, coords):
        return {"type": "Feature", "properties": {"kind": "main", "width_m": 12},
                "geometry": {"type": "LineString", "coordinates": coords}}

    def test_accepts_closed_monaco_length_route(self):
        # Approximately 3.34 km, represented by a simple closed square.
        # Each side is ~835 m at this latitude.
        coords = [[7.0, 43.0], [7.0103, 43.0], [7.0103, 43.00755],
                  [7.0, 43.00755], [7.0, 43.0]]
        path = self.write_geojson(self.route_feature(coords))
        mains, pits, lengths = validate_track(path)
        self.assertEqual((mains, pits), (1, 0))
        self.assertTrue(3003 <= lengths[0] <= 3671)

    def test_checked_in_2025_candidate_is_valid_and_provenanced(self):
        candidate = Path(__file__).resolve().parents[1] / "data" / "track.geojson"
        with candidate.open(encoding="utf-8") as source:
            feature = json.load(source)
        props = feature["properties"]
        self.assertEqual(props.get("kind"), "main")
        self.assertEqual(props.get("source_license"), "MIT")
        self.assertEqual(props.get("source_point_count"), 160)
        self.assertIn("provisional", props.get("note", "").lower())
        self.assertNotIn("elevation_m", props)
        mains, pits, lengths = validate_track(str(candidate))
        self.assertEqual((mains, pits), (1, 0))
        self.assertAlmostEqual(lengths[0], 3337, delta=100)

    def test_checked_in_historical_reference_is_valid_and_labeled(self):
        reference = Path(__file__).resolve().parents[1] / "data" / "monaco_centerline.geojson"
        with reference.open(encoding="utf-8") as source:
            feature = json.load(source)
        self.assertEqual(feature["properties"].get("source_license"), "MIT")
        self.assertIn("Historic", feature["properties"].get("note", ""))
        mains, pits, lengths = validate_track(str(reference))
        self.assertEqual((mains, pits), (1, 0))
        self.assertAlmostEqual(lengths[0], 3337, delta=100)

    def test_rejects_open_route(self):
        coords = [[7.0, 43.0], [7.01, 43.0], [7.01, 43.01]]
        path = self.write_geojson(self.route_feature(coords))
        with self.assertRaisesRegex(ValueError, "not closed"):
            validate_track(path)

    def test_rejects_route_with_small_but_visible_closure_gap(self):
        # A sub-5 m gap used to pass validation but leave a visible road seam.
        coords = [[7.0, 43.0], [7.0103, 43.0], [7.0103, 43.00755],
                  [7.0, 43.00755], [7.00001, 43.0]]
        path = self.write_geojson(self.route_feature(coords))
        with self.assertRaisesRegex(ValueError, "maximum 0.5 m"):
            validate_track(path)

    def test_rejects_duplicate_consecutive_points(self):
        coords = [[7.0, 43.0], [7.005, 43.0], [7.005, 43.0],
                  [7.01, 43.01], [7.0, 43.0]]
        path = self.write_geojson(self.route_feature(coords))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            validate_track(path)

    def test_rejects_invalid_track_width(self):
        feature = self.route_feature([[7.0, 43.0], [7.01, 43.0], [7.01, 43.01],
                                      [7.0, 43.0]])
        feature["properties"]["width_m"] = 80
        path = self.write_geojson(feature)
        with self.assertRaisesRegex(ValueError, "width_m"):
            validate_track(path)

    def test_rejects_building_polygon_holes_until_supported(self):
        feature = {"type": "Feature", "properties": {"kind": "building"},
                   "geometry": {"type": "Polygon", "coordinates": [
                       [[7, 43], [7.01, 43], [7.01, 43.01], [7, 43.01], [7, 43]],
                       [[7.002, 43.002], [7.003, 43.002], [7.003, 43.003],
                        [7.002, 43.003], [7.002, 43.002]]]}}
        path = self.write_geojson(feature)
        with self.assertRaisesRegex(ValueError, "holes are not supported"):
            validate_scenery(path)

    def test_rejects_duplicate_building_vertices(self):
        feature = {"type": "Feature", "properties": {"kind": "building"},
                   "geometry": {"type": "Polygon", "coordinates": [[
                       [7, 43], [7.01, 43], [7.01, 43], [7, 43.01], [7, 43]]]}}
        path = self.write_geojson(feature)
        with self.assertRaisesRegex(ValueError, "duplicate consecutive"):
            validate_scenery(path)

    def test_rejects_malformed_feature_properties(self):
        feature = {"type": "Feature", "properties": ["not", "an", "object"],
                   "geometry": {"type": "LineString", "coordinates": [
                       [7, 43], [7.01, 43], [7.01, 43.01], [7, 43.01], [7, 43]]}}
        path = self.write_geojson(feature)
        with self.assertRaisesRegex(ValueError, "properties must be an object"):
            validate_track(path)

    def test_rejects_unclosed_building_polygon(self):
        feature = {"type": "Feature", "properties": {"kind": "building"},
                   "geometry": {"type": "Polygon", "coordinates": [[[7, 43], [7.01, 43],
                       [7.01, 43.01], [7, 43.01]]]}}
        path = self.write_geojson(feature)
        with self.assertRaisesRegex(ValueError, "not closed"):
            validate_scenery(path)


if __name__ == "__main__":
    unittest.main()
