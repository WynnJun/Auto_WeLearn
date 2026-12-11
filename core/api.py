import logging
import random
import re
import time
import requests
from typing import Dict, List, Optional, Tuple, Any
from core.crypto import generate_cipher_text
from core.messages import friendly_error


logger = logging.getLogger(__name__)


class WeLearnClient:
    BASE_URL = "https://welearn.sflep.com"

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })

    def login(self, username, password) -> Tuple[bool, str]:
        try:
            response = self.session.get(
                f"{self.BASE_URL}/user/prelogin.aspx?loginret=http://welearn.sflep.com/user/loginredirect.aspx",
                timeout=10,
            )

            if response.status_code != 200:
                return False, f"网络请求失败，状态码：{response.status_code}"

            url_parts = response.url.split("%26")
            if len(url_parts) < 7:
                return False, "登录地址格式异常"

            code_challenge = (url_parts[4].split("%3D")[1] if len(url_parts[4].split("%3D")) > 1 else "")
            state = (url_parts[6].split("%3D")[1] if len(url_parts[6].split("%3D")) > 1 else "")

            rturl = (
                f"/connect/authorize/callback?client_id=welearn_web&redirect_uri=https%3A%2F%2Fwelearn.sflep.com%2Fsignin-sflep"
                f"&response_type=code&scope=openid%20profile%20email%20phone%20address&code_challenge={code_challenge}"
                f"&code_challenge_method=S256&state={state}&x-client-SKU=ID_NET472&x-client-ver=6.32.1.0"
            )

            enpwd = generate_cipher_text(password)

            form_data = {
                "rturl": rturl,
                "account": username,
                "pwd": enpwd[0],
                "ts": enpwd[1],
            }

            response = self.session.post(
                "https://sso.sflep.com/idsvr/account/login", data=form_data, timeout=10
            )

            if response.status_code != 200:
                return False, f"登录请求失败，状态码：{response.status_code}"

            result = response.json()
            code = result.get("code", -1)

            if code == 1:
                return False, "帐号或密码错误"

            self.session.get(
                f"{self.BASE_URL}/user/prelogin.aspx?loginret=http://welearn.sflep.com/user/loginredirect.aspx",
                timeout=10,
            )

            if code == 0:
                return True, "登录成功"
            else:
                return False, "登录失败"

        except Exception as e:
            logger.exception("Login request failed for %s", username)
            return False, friendly_error(e, "登录失败")

    def get_courses(self) -> Tuple[bool, List, str]:
        try:
            url = f"{self.BASE_URL}/ajax/authCourse.aspx?action=gmc"
            response = self.session.get(
                url,
                headers={"Referer": f"{self.BASE_URL}/2019/student/index.aspx"},
                timeout=10,
            )

            if response.status_code != 200:
                return False, [], f"获取课程失败，状态码：{response.status_code}"

            data = response.json()
            if not data.get("clist"):
                return False, [], "没有找到课程"

            return True, data["clist"], "获取课程成功"
        except Exception as e:
            logger.exception("Unable to get the course list")
            return False, [], friendly_error(e, "获取课程列表失败")

    def get_course_info(self, cid) -> Tuple[bool, Optional[Dict], str]:
        try:
            url = f"{self.BASE_URL}/student/course_info.aspx?cid={cid}"
            response = self.session.get(url, timeout=10)

            if response.status_code != 200:
                return False, None, f"获取课程信息失败，状态码：{response.status_code}"

            uid_match = re.search(r'"uid":\s*(\d+),', response.text)
            classid_match = re.search(r'"classid":"(\w+)"', response.text)

            if not uid_match or not classid_match:
                return False, None, "无法解析课程信息"

            uid = uid_match.group(1)
            classid = classid_match.group(1)

            url = f"{self.BASE_URL}/ajax/StudyStat.aspx"
            response = self.session.get(
                url,
                params={"action": "courseunits", "cid": cid, "uid": uid},
                headers={"Referer": f"{self.BASE_URL}/2019/student/course_info.aspx"},
                timeout=10,
            )

            if response.status_code != 200:
                return False, None, f"获取单元信息失败，状态码：{response.status_code}"

            data = response.json()
            if "info" not in data:
                return False, None, "单元信息格式错误"

            result_data = {"uid": uid, "classid": classid, "units": data["info"]}
            return True, result_data, "获取单元信息成功"

        except Exception as e:
            logger.exception("Unable to get course information for %s", cid)
            return False, None, friendly_error(e, "获取课程单元失败")

    def get_sco_leaves(self, cid, uid, classid, unit_idx) -> Tuple[bool, List, str]:
        try:
            url = f"{self.BASE_URL}/ajax/StudyStat.aspx"
            params = {
                "action": "scoLeaves",
                "cid": cid,
                "uid": uid,
                "unitidx": unit_idx,
                "classid": classid,
            }
            headers = {
                "Referer": f"{self.BASE_URL}/2019/student/course_info.aspx?cid={cid}",
            }

            response = self.session.get(url, params=params, headers=headers, timeout=10)
            data = response.json()
            return True, data.get("info", []), "获取单元详情成功"
        except Exception as e:
            logger.exception("Unable to get course leaves for unit %s", unit_idx)
            return False, [], friendly_error(e, "获取单元详情失败")

    def get_sco_details(
        self,
        cid,
        scoid,
        uid,
        classid="",
    ) -> Tuple[bool, Dict, str]:
        """Get required and used learning time for one SCO item."""
        success, data, message = self.start_sco_session(
            cid,
            uid,
            classid,
            scoid,
        )
        if not success:
            return False, data, message

        required_seconds = self._pick_number(
            data,
            "timelitsec",
            "timelimitsec",
            "timeLimitSec",
            "required_seconds",
        )
        if required_seconds is None:
            logger.warning(
                "Start SCO response did not contain a time limit for %s; keys=%s",
                scoid,
                sorted(data.keys()),
            )
            return False, data, "平台未返回该课程的要求时长"
        return True, data, "获取课程详情成功"

    def start_sco_session(
        self,
        cid,
        uid,
        classid,
        scoid,
    ) -> Tuple[bool, Dict, str]:
        """Start one SCO and return its real time limit and used time."""
        try:
            headers = {
                "Referer": (
                    f"{self.BASE_URL}/student/StudyCourse.aspx"
                    f"?cid={cid}&classid={classid}&sco={scoid}"
                ),
                "X-Requested-With": "XMLHttpRequest",
            }
            response = self.session.post(
                f"{self.BASE_URL}/Ajax/SCO.aspx",
                params={"uid": uid},
                data={
                    "action": "startsco160928",
                    "cid": cid,
                    "scoid": scoid,
                    "uid": uid,
                    "classid": classid,
                    "tid": "-1",
                    "nocache": str(random.random()),
                },
                headers=headers,
                timeout=10,
            )
            if response.status_code != 200:
                return False, {}, f"开始课程失败，状态码：{response.status_code}"

            data = response.json()
            if data.get("ret", -1) != 0:
                return False, data, data.get("msg") or "平台拒绝读取该课程时长"
            return True, data, "获取课程时长成功"
        except Exception as exc:
            logger.exception("Unable to get SCO details for %s", scoid)
            return False, {}, friendly_error(exc, "获取课程详情失败")

    @staticmethod
    def _pick_number(data, *keys):
        for key in keys:
            if key not in data:
                continue
            try:
                return int(float(data[key]))
            except (TypeError, ValueError):
                continue
        configs = data.get("configs")
        if isinstance(configs, dict):
            for key in keys:
                if key not in configs:
                    continue
                try:
                    return int(float(configs[key]))
                except (TypeError, ValueError):
                    continue
        return None

    def submit_course_progress(self, cid, uid, classid, scoid, accuracy) -> Tuple[int, int, int, int]:
        way1_succeed, way1_failed, way2_succeed, way2_failed = 0, 0, 0, 0
        ajax_url = f"{self.BASE_URL}/Ajax/SCO.aspx"
        
        referer = f"{self.BASE_URL}/Student/StudyCourse.aspx?cid={cid}&classid={classid}&sco={scoid}"

        try:
            data = (
                '{"cmi":{"completion_status":"completed","interactions":[],"launch_data":"","progress_measure":"1",'
                f'"score":{{"scaled":"{accuracy}","raw":"100"}},"session_time":"0","success_status":"unknown",'
                '"total_time":"0","mode":"normal"},"adl":{"data":[]},"cci":{"data":[],"service":{"dictionary":'
                '{"headword":"","short_cuts":""},"new_words":[],"notes":[],"writing_marking":[],"record":'
                '{"files":[]},"play":{"offline_media_id":"9999"}},"retry_count":"0","submit_time":""}}[INTERACTIONINFO]'
            )

            # Action 1: startsco
            self.session.post(
                ajax_url,
                data={
                    "action": "startsco160928",
                    "cid": cid,
                    "scoid": scoid,
                    "uid": uid,
                },
                headers={"Referer": referer},
                timeout=10,
            )

            # Action 2: setscoinfo (Way 1)
            response = self.session.post(
                ajax_url,
                data={
                    "action": "setscoinfo",
                    "cid": cid,
                    "scoid": scoid,
                    "uid": uid,
                    "data": data,
                    "isend": "False",
                },
                headers={"Referer": referer},
                timeout=10,
            )

            if response.status_code == 200 and '"ret":0' in response.text:
                way1_succeed = 1
            else:
                way1_failed = 1

            # Action 3: savescoinfo (Way 2)
            response = self.session.post(
                ajax_url,
                data={
                    "action": "savescoinfo160928",
                    "cid": cid,
                    "scoid": scoid,
                    "uid": uid,
                    "progress": "100",
                    "crate": accuracy,
                    "status": "unknown",
                    "cstatus": "completed",
                    "trycount": "0",
                },
                headers={"Referer": referer},
                timeout=10,
            )

            if response.status_code == 200 and '"ret":0' in response.text:
                way2_succeed = 1
            else:
                way2_failed = 1

        except Exception:
            logger.exception(
                "Unable to submit progress for course %s, lesson %s", cid, scoid
            )
            way1_failed = 1
            way2_failed = 1

        return way1_succeed, way1_failed, way2_succeed, way2_failed

    def simulate_time_verified(
        self,
        cid,
        uid,
        classid,
        scoid,
        learning_time,
        stop_check=None,
        initial_seconds=0,
    ) -> Tuple[bool, str]:
        """Complete one SCO and verify that the platform accepted the record."""
        try:
            common_data = {
                "uid": uid,
                "cid": cid,
                "scoid": scoid,
            }
            common_headers = {
                "Referer": (
                    f"{self.BASE_URL}/student/StudyCourse.aspx"
                    f"?cid={cid}&classid={classid}&sco={scoid}"
                ),
                "X-Requested-With": "XMLHttpRequest",
            }
            ajax_url = f"{self.BASE_URL}/Ajax/SCO.aspx"

            started, start_data, start_message = self.start_sco_session(
                cid,
                uid,
                classid,
                scoid,
            )
            if not started:
                return False, start_message
            if str(start_data.get("enableview", "")).lower() == "true":
                return False, "该课程当前处于复习模式，平台不会记录学习时长"

            required_seconds = self._pick_number(
                start_data,
                "timelitsec",
                "timelimitsec",
                "timeLimitSec",
                "required_seconds",
            ) or learning_time
            initial_seconds = max(0, int(initial_seconds))
            total_seconds = initial_seconds

            for current_time in range(1, learning_time + 1):
                if stop_check and stop_check():
                    return False, "任务已停止"
                time.sleep(1)
                total_seconds += 1
                if current_time % 60 == 0:
                    keep_response = self.session.post(
                        ajax_url,
                        params={"uid": uid},
                        data={
                            **common_data,
                            "action": "keepsco_with_getticket_with_updatecmitime",
                            "session_time": current_time,
                            "total_time": self._format_seconds(total_seconds),
                            "timelimitsec": required_seconds,
                            "endcaltime": "false",
                        },
                        headers=common_headers,
                        timeout=10,
                    )
                    if keep_response.status_code != 200:
                        return False, f"学习心跳失败，状态码：{keep_response.status_code}"
                    keep_data = keep_response.json()
                    if keep_data.get("ret", -1) not in (0, 1):
                        return False, keep_data.get("msg") or "平台未接受学习心跳"

            finish_response = self.session.post(
                ajax_url,
                params={"uid": uid},
                data={
                    **common_data,
                    "action": "savescoinfo160928",
                    "progress": "100",
                    "crate": "0",
                    "status": "unknown",
                    "cstatus": "completed",
                    "trycount": "0",
                    "tid": "-1",
                    "endcaltime": "true",
                },
                headers=common_headers,
                timeout=10,
            )
            if finish_response.status_code != 200:
                return False, f"提交学习记录失败，状态码：{finish_response.status_code}"
            finish_data = finish_response.json()
            if finish_data.get("ret", -1) != 0:
                return False, finish_data.get("msg") or "平台未接受本次学习记录"

            accepted_seconds = finish_data.get("seconds")
            if accepted_seconds is not None:
                return True, f"平台已接受，本次记录 {accepted_seconds} 秒"
            return True, "平台已接受本次学习记录"
        except Exception as exc:
            logger.exception("Unable to simulate time for course %s, lesson %s", cid, scoid)
            return False, friendly_error(exc, "完成课程失败")

    def simulate_time(
        self,
        cid,
        uid,
        scoid,
        learning_time,
        stop_check=None,
        classid="",
        initial_seconds=0,
    ) -> bool:
        success, _ = self.simulate_time_verified(
            cid,
            uid,
            classid,
            scoid,
            learning_time,
            stop_check=stop_check,
            initial_seconds=initial_seconds,
        )
        return success

    @staticmethod
    def _format_seconds(total_seconds: int) -> str:
        hours, remainder = divmod(max(0, int(total_seconds)), 3600)
        minutes, seconds = divmod(remainder, 60)
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
