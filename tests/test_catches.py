import copy
import json
import os
import shutil
import subprocess
import unittest

HARNESS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "widget_harness.js")
STARSHIP_ID = "82873f6f-dc68-46bd-a3cb-456a3871ed27"
LIFTOFF = "2026-12-21T21:13:56Z"


def make_launch(launch_id, name, net, rocket="Falcon 9", status=1):
    return {
        "id": launch_id,
        "name": name,
        "slug": launch_id,
        "net": net,
        "net_precision": {"id": 0},
        "status": {"id": status, "name": "x"},
        "launch_service_provider": {"name": "SpaceX"},
        "rocket": {"configuration": {"name": rocket, "families": []}},
        "pad": {"name": "Pad", "location": {"name": "Place"}},
    }


def make_starship(net=LIFTOFF, status=6):
    return make_launch(STARSHIP_ID, "Starship", net, "Starship", status)


def make_detail(booster=None, ship=None, booster_type=2, ship_type=2, **kwargs):
    """Flight 16 from the detailed endpoint, trimmed to the used fields."""

    def stage(success, type_id):
        return [
            {
                "landing": {
                    "attempt": True,
                    "success": success,
                    "type": {"id": type_id},
                    "landing_location": {
                        "name": "Orbital Launch Mount B",
                        "location": {"name": "Starbase"},
                    },
                }
            }
        ]

    detail = make_starship(**kwargs)
    detail["rocket"]["launcher_stage"] = stage(booster, booster_type)
    detail["rocket"]["spacecraft_stage"] = stage(ship, ship_type)
    detail["timeline"] = [
        {"type": {"id": 19}, "relative_time": "PT6M29S"},
        {"type": {"id": 98}, "relative_time": "PT22H32M1S"},
        {"type": {"id": 269}, "relative_time": "PT22H32M9S"},
    ]
    return detail


FALCON = make_launch("falcon", "Falcon", "2026-12-22T06:00:00Z")
LATER = make_launch("later", "Later", "2026-12-24T12:00:00Z")


@unittest.skipUnless(shutil.which("node"), "Node.js is required to run the widget")
class TestCatches(unittest.TestCase):
    def run_widget(self, now, launches, detail=None, **scenario):
        scenario.update(now=now, launches=launches)
        if detail:
            scenario["details"] = {STARSHIP_ID: detail}
        return json.loads(
            subprocess.run(
                ["node", HARNESS],
                input=json.dumps(scenario),
                capture_output=True,
                text=True,
                check=True,
                timeout=30,
            ).stdout
        )

    def test_catches_sorted_around_launch_in_between(self):
        """A launch between both catches keeps its place in time."""
        out = self.run_widget(
            "2026-12-21T22:30:00Z",
            [make_starship(), FALCON, LATER],
            make_detail(booster=True),
            steps=[{"click": "next"}] * 5,
        )
        self.assertEqual(
            [(s["index"], s["title"], s["status"]) for s in out["snapshots"]],
            [
                ("3/5", "Upcoming Launch", "Go for Launch"),
                ("4/5", "Ship Catch", "Catch Planned"),
                ("5/5", "Upcoming Launch", "Go for Launch"),
                ("1/5", "Recent Launch", "In Flight"),
                ("2/5", "Booster Catch", "Caught"),
                ("3/5", "Upcoming Launch", "Go for Launch"),
            ],
        )
        self.assertEqual(
            out["snapshots"][1]["place"], "SpaceX • Orbital Launch Mount B, Starbase"
        )
        self.assertEqual(out["snapshots"][1]["timer"], "T- 00 21 16 05")

    def test_focus_moves_through_the_flight(self):
        """Each event gets focus while it is the closest one."""
        times = [
            "2026-12-21T21:15:00Z",
            "2026-12-21T21:19:00Z",
            "2026-12-21T21:21:00Z",
            "2026-12-21T22:00:00Z",
            "2026-12-22T06:10:00Z",
            "2026-12-22T06:31:00Z",
            "2026-12-22T19:46:10Z",
            "2026-12-22T20:20:00Z",
        ]
        out = self.run_widget(
            "2026-12-21T21:00:00Z",
            [make_starship(status=1), FALCON, LATER],
            make_detail(status=1),
            steps=[{"at": at} for at in times],
        )
        self.assertEqual(
            [
                (s["name"], s["title"], s["timer"].split()[0])
                for s in out["snapshots"][1:]
            ],
            [
                ("Starship", "Recent Launch", "T+"),
                ("Starship", "Booster Catch", "T-"),
                ("Starship", "Booster Catch", "T+"),
                ("Falcon", "Upcoming Launch", "T-"),
                ("Falcon", "Recent Launch", "T+"),
                ("Starship", "Ship Catch", "T-"),
                ("Starship", "Ship Catch", "T+"),
                ("Later", "Upcoming Launch", "T-"),
            ],
        )
        self.assertEqual(out["snapshots"][7]["status"], "Awaiting Catch Result")

    def test_manual_choice_is_kept_until_home(self):
        """Switching pauses after a click and resumes with home."""
        out = self.run_widget(
            "2026-12-21T21:00:00Z",
            [make_starship(status=1), FALCON, LATER],
            make_detail(status=1),
            steps=[
                {"click": "prev"},
                {"at": "2026-12-21T21:19:00Z"},
                {"click": "home"},
            ],
        )
        self.assertEqual(
            [s["name"] for s in out["snapshots"]],
            ["Starship", "Later", "Later", "Starship"],
        )
        self.assertEqual(out["snapshots"][3]["title"], "Booster Catch")

    def test_catches_follow_a_launch_slip(self):
        """A new launch time moves the catches without another detail request."""
        out = self.run_widget(
            "2026-12-21T12:00:00Z",
            [make_starship("2026-12-21T23:13:56Z", 1)],
            storage=self.run_widget(
                "2026-12-21T10:00:00Z", [make_starship(status=1)], make_detail(status=1)
            )["storage"],
            steps=[{"click": "next"}],
        )
        self.assertNotIn(f"/launches/{STARSHIP_ID}/", out["requests"])
        self.assertEqual(out["snapshots"][1]["timer"], "T- 00 11 20 25")

    def test_ship_catch_survives_launch_leaving_the_list(self):
        """The ship result still shows once the API delisted the launch."""
        out = self.run_widget(
            "2026-12-22T19:55:00Z",
            [LATER],
            make_detail(booster=True, ship=True, status=3),
            storage=self.run_widget(
                "2026-12-21T22:30:00Z", [make_starship()], make_detail(booster=True)
            )["storage"],
        )
        self.assertIn(f"/launches/{STARSHIP_ID}/", out["requests"])
        self.assertEqual(out["snapshots"][0]["title"], "Ship Catch")
        self.assertEqual(out["snapshots"][0]["status"], "Caught")

    def test_no_entry_without_a_planned_catch(self):
        """Splashdowns, holds and failed launches get no open catch entries."""
        for name, (launch, detail) in {
            "splashdown": (make_starship(), make_detail(booster_type=3, ship_type=3)),
            "hold": (make_starship(status=5), make_detail(status=5)),
            "failure": (make_starship(status=4), make_detail(status=4)),
        }.items():
            with self.subTest(name):
                self.assertEqual(
                    self.run_widget("2026-12-21T21:15:00Z", [launch, FALCON], detail)[
                        "snapshots"
                    ][0]["index"][-2:],
                    "/2",
                )

    def test_failed_ship_catch(self):
        """A failed catch is reported as such."""
        self.assertEqual(
            self.run_widget(
                "2026-12-22T19:55:00Z", [make_starship()], make_detail(ship=False)
            )["snapshots"][0]["status"],
            "Catch Failed",
        )

    def test_detail_request_budget(self):
        """The extra request needs a nearby allowed Starship and spare quota."""
        far = make_starship("2026-12-26T00:00:00Z", 1)
        mock = copy.deepcopy(make_starship())
        mock["id"] = "mock-launch-id-2"
        for name, (launches, attrs, used, expected) in {
            "spent": ([make_starship()], {}, 0, 3),
            "low quota": ([make_starship()], {}, 11, 2),
            "far away": ([far], {}, 0, 2),
            "no starship": ([FALCON], {}, 0, 2),
            "preview id": ([mock], {}, 0, 2),
            "filtered out": ([make_starship()], {"data-rockets": "falcon"}, 0, 2),
        }.items():
            with self.subTest(name):
                self.assertEqual(
                    len(
                        self.run_widget(
                            "2026-12-21T21:15:00Z",
                            launches,
                            make_detail(),
                            attrs=attrs,
                            used=used,
                        )["requests"]
                    ),
                    expected,
                )

    def test_tampered_catch_cache_is_ignored(self):
        """Malformed stored records neither crash the widget nor add entries."""
        for raw in (
            "{",
            "null",
            json.dumps(
                [
                    None,
                    {"launch": None},
                    {
                        "launch": {"id": "falcon"},
                        "catches": [None, {"kind": "x"}],
                        "ts": "?",
                    },
                ]
            ),
        ):
            with self.subTest(raw):
                self.assertEqual(
                    self.run_widget(
                        "2026-12-21T21:15:00Z",
                        [FALCON],
                        storage={"space_launch_catches": raw},
                    )["snapshots"][0]["name"],
                    "Falcon",
                )


if __name__ == "__main__":
    unittest.main()
