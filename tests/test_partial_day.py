"""Tests for the partial day helpers, loaded directly from data.py."""
import importlib.util
import pathlib
import unittest

_PATH = pathlib.Path(__file__).resolve().parents[1] / "custom_components" / "eloverblik" / "data.py"
_spec = importlib.util.spec_from_file_location("eloverblik_data", _PATH)
data = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(data)


def _response(qualities):
    points = [{"position": str(i + 1), "out_Quantity.quantity": "0.5", "out_Quantity.quality": q}
              for i, q in enumerate(qualities)]
    return {"result": [{"MyEnergyData_MarketDocument": {"TimeSeries": [{
        "Period": [{
            "timeInterval": {"start": "2026-12-24T00:00:00+01:00", "end": "2026-12-25T00:00:00+01:00"},
            "Point": points,
        }]
    }]}}]}


class Day:
    def __init__(self, hours):
        self._metering_data = [0.5] * hours


class IncompleteHoursTest(unittest.TestCase):
    def test_complete_day_counts_every_hour(self):
        measured = data.incomplete_hours_by_day(_response(["A01"] * 24))
        self.assertEqual(list(measured.values()), [24])

    def test_first_incomplete_hour_stops_the_count(self):
        measured = data.incomplete_hours_by_day(_response(["A01"] * 18 + ["A02"] * 6))
        self.assertEqual(list(measured.values()), [18])

    def test_incomplete_quality_variant_is_recognised(self):
        measured = data.incomplete_hours_by_day(_response(["A01"] * 5 + ["A05"] * 19))
        self.assertEqual(list(measured.values()), [5])

    def test_broken_payload_gives_empty_result(self):
        self.assertEqual(data.incomplete_hours_by_day({}), {})
        self.assertEqual(data.incomplete_hours_by_day(None), {})


class CutTest(unittest.TestCase):
    def test_cuts_to_measured_hours(self):
        day = Day(24)
        self.assertEqual(data.cut_at_last_measured_hour(day, 18), 18)
        self.assertEqual(len(day._metering_data), 18)
        self.assertEqual(day._metering_data, [0.5] * 18)

    def test_complete_day_is_left_alone(self):
        day = Day(24)
        self.assertIsNone(data.cut_at_last_measured_hour(day, 24))
        self.assertEqual(len(day._metering_data), 24)

    def test_unknown_hour_count_is_ignored(self):
        day = Day(24)
        self.assertIsNone(data.cut_at_last_measured_hour(day, None))
        self.assertEqual(len(day._metering_data), 24)


if __name__ == '__main__':
    unittest.main()
