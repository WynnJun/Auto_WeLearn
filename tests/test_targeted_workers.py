import unittest
from unittest.mock import patch

from core.api import WeLearnClient
from ui.workers import TargetedInspectThread, TargetedStudyThread


class FakeResponse:
    def __init__(self, status_code=200, data=None):
        self.status_code = status_code
        self._data = data or {}
        self.text = str(self._data)

    def json(self):
        return self._data


class TargetedWorkerTests(unittest.TestCase):
    def test_inspection_loads_required_and_used_seconds(self):
        class FakeInspectClient:
            def get_sco_leaves(self, cid, uid, classid, unit_index):
                return True, [
                    {
                        "id": "m-1-1-9",
                        "location": "单元一 > 任务",
                        "iscomplete": "未完成",
                        "isvisible": "true",
                    },
                    {
                        "id": "m-1-1-8",
                        "location": "单元一 > 已完成任务",
                        "iscomplete": "已完成",
                        "isvisible": "true",
                    },
                ], "成功"

            def get_sco_details(self, cid, scoid, uid, classid=""):
                return True, {
                    "ret": 0,
                    "timelitsec": 1800,
                    "useSeconds": 838,
                    "enableview": "false",
                }, "成功"

        thread = TargetedInspectThread(
            FakeInspectClient(),
            "course",
            "user",
            "class",
            [(0, "第一单元")],
        )
        results = []
        thread.inspection_finished.connect(
            lambda success, courses, message: results.append(
                (success, courses, message)
            )
        )

        thread.run()

        success, courses, message = results[0]
        self.assertTrue(success)
        self.assertEqual(message, "")
        incomplete = next(course for course in courses if course["id"] == "m-1-1-9")
        self.assertEqual(incomplete["required_seconds"], 1800)
        self.assertEqual(incomplete["used_seconds"], 838)
        self.assertEqual(incomplete["remaining_seconds"], 962)

    def test_inspection_uses_learntime_when_time_details_are_missing(self):
        class FakeInspectClient:
            def get_sco_leaves(self, cid, uid, classid, unit_index):
                return True, [
                    {
                        "id": "m-1-1-9",
                        "location": "单元一 > 任务",
                        "iscomplete": "未完成",
                        "isvisible": "true",
                        "learntime": "00:13:58",
                    }
                ], "成功"

            def get_sco_details(self, cid, scoid, uid, classid=""):
                return False, {}, "平台未返回该课程的要求时长"

        thread = TargetedInspectThread(
            FakeInspectClient(),
            "course",
            "user",
            "class",
            [(0, "第一单元")],
        )
        results = []
        thread.inspection_finished.connect(
            lambda success, courses, message: results.append(
                (success, courses, message)
            )
        )

        thread.run()

        success, courses, message = results[0]
        self.assertTrue(success)
        self.assertIn("平台未返回", message)
        self.assertEqual(courses[0]["used_seconds"], 838)
        self.assertNotIn("remaining_seconds", courses[0])
        self.assertEqual(courses[0]["duration_detail_error"], "平台未返回该课程的要求时长")

    def test_targeted_study_uses_selected_duration(self):
        class FakeStudyClient:
            def __init__(self):
                self.calls = []

            def simulate_time_verified(self, *args, **kwargs):
                self.calls.append((args, kwargs))
                return True, "平台已接受"

        client = FakeStudyClient()
        courses = [
            {
                "id": "m-1-1-9",
                "unit_index": 0,
                "location": "单元一 > 任务",
                "duration_seconds": 962,
                "used_seconds": 838,
            }
        ]
        thread = TargetedStudyThread(
            client,
            "course",
            "user",
            "class",
            courses,
            max_concurrent=1,
        )
        results = []
        progress = []
        thread.study_finished.connect(results.append)
        thread.progress_changed.connect(
            lambda completed, total: progress.append((completed, total))
        )

        thread.run()

        self.assertEqual(client.calls[0][0][4], 962)
        self.assertEqual(client.calls[0][1]["initial_seconds"], 838)
        self.assertEqual(results[0]["success"], 1)
        self.assertEqual(progress[-1], (1, 1))

    @patch("core.api.time.sleep", return_value=None)
    def test_simulate_time_requires_platform_success(self, _sleep):
        class FakeSession:
            def post(self, *args, **kwargs):
                action = kwargs["data"]["action"]
                if action == "startsco160928":
                    return FakeResponse(
                        data={
                            "ret": 0,
                            "timelitsec": 10,
                            "enableview": "false",
                        }
                    )
                if action == "savescoinfo160928":
                    return FakeResponse(data={"ret": 0, "seconds": 2})
                return FakeResponse(data={"ret": 0})

        client = WeLearnClient()
        client.session = FakeSession()

        success, message = client.simulate_time_verified(
            "course",
            "user",
            "class",
            "sco",
            2,
            initial_seconds=8,
        )

        self.assertTrue(success)
        self.assertIn("平台已接受", message)

    @patch("core.api.time.sleep", return_value=None)
    def test_simulate_time_rejects_failed_final_save(self, _sleep):
        class FakeSession:
            def post(self, *args, **kwargs):
                action = kwargs["data"]["action"]
                if action == "startsco160928":
                    return FakeResponse(
                        data={
                            "ret": 0,
                            "timelitsec": 10,
                            "enableview": "false",
                        }
                    )
                if action == "savescoinfo160928":
                    return FakeResponse(data={"ret": 9, "msg": "平台拒绝"})
                return FakeResponse(data={"ret": 0})

        client = WeLearnClient()
        client.session = FakeSession()

        success, message = client.simulate_time_verified(
            "course",
            "user",
            "class",
            "sco",
            2,
        )

        self.assertFalse(success)
        self.assertIn("平台拒绝", message)

    def test_sco_details_sends_study_course_referer(self):
        class FakeSession:
            def __init__(self):
                self.headers = None

            def post(self, *args, **kwargs):
                self.headers = kwargs["headers"]
                return FakeResponse(
                    data={
                        "ret": 0,
                        "timelitsec": 1800,
                        "useSeconds": 838,
                    }
                )

        client = WeLearnClient()
        client.session = FakeSession()

        success, data, message = client.get_sco_details(
            "course",
            "sco",
            "user",
            "class",
        )

        self.assertTrue(success)
        self.assertEqual(data["timelitsec"], 1800)
        self.assertIn("classid=class", client.session.headers["Referer"])
        self.assertEqual(client.session.headers["X-Requested-With"], "XMLHttpRequest")
        self.assertEqual(message, "获取课程详情成功")


if __name__ == "__main__":
    unittest.main()
