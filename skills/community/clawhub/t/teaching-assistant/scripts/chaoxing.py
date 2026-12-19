# -*- coding: utf-8 -*-
"""
学习通教学闭环系统 - 核心模块
============================
登录（密码 + 扫码）、课程、作业统计、签到明细，全部已实测。

依赖: pip install requests pycryptodome
（本机已装）

用法:
  from chaoxing import ChaoxingClient, qr_login_interactive
  # 密码登录（调试用）
  cx = ChaoxingClient.password_login("你的手机号", "你的密码")
  # 扫码登录（正式）
  cx = qr_login_interactive()
"""
import requests, re, json, base64, time, sys, io

try:
    from Crypto.Cipher import AES
    from Crypto.Util.Padding import pad
except ImportError:
    AES = None
    pad = None

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
TRANSFER_KEY = "u2oh6Vu^HWe4_AES"
REFER = "https%3A%2F%2Fi.mooc.chaoxing.com%2Fspace%2Findex"
PASSPORT = "https://passport2.chaoxing.com"


def _aes(message, key=TRANSFER_KEY):
    key_b = key.encode("utf-8")
    cipher = AES.new(key_b, AES.MODE_CBC, iv=key_b)
    return base64.b64encode(cipher.encrypt(pad(message.encode("utf-8"), AES.block_size))).decode()


def match_clazz(clazzes, name):
    """班级匹配：精确 → 子串 → (中文部分+末2位数字)模糊。
    应对学习通里'大数据202601'这类把年级写进班名的情况。"""
    for c in clazzes:
        if name == (c.get("name") or "") or name in (c.get("name") or ""):
            return c

    def key(s):
        zh = re.sub(r"\d+", "", s or "")
        digits = re.sub(r"\D", "", s or "")
        return (zh, digits[-2:] if len(digits) >= 2 else digits)

    k = key(name)
    for c in clazzes:
        if key(c.get("name") or "") == k:
            return c
    return None


class ChaoxingClient:
    """学习通教师端客户端（所有请求绕过本机代理直连）"""

    def __init__(self, session=None):
        self.s = session or self._new_session()
        self._fid = None

    @staticmethod
    def _new_session():
        s = requests.Session()
        s.trust_env = False
        s.headers.update({"User-Agent": UA})
        return s

    # ---------------- 登录 ----------------
    @classmethod
    def password_login(cls, phone, password):
        """密码登录（调试/测试用）"""
        s = cls._new_session()
        r = s.post(f"{PASSPORT}/fanyalogin", data={
            "fid": "-1", "uname": _aes(phone), "password": _aes(password),
            "refer": REFER, "t": "true", "forbidotherlogin": "0", "validate": "",
            "doubleFactorLogin": "0", "independentId": "0", "independentNameId": "0",
        }, timeout=15)
        j = r.json()
        if not j.get("status"):
            raise RuntimeError(f"登录失败: {j.get('mes')}")
        return cls(s)

    @classmethod
    def qr_prepare(cls):
        """扫码登录第一步：返回 (client, uuid, enc, 二维码png字节)"""
        s = cls._new_session()
        r = s.get(f"{PASSPORT}/login", params={"fid": "-1", "newversion": "true", "refer": REFER}, timeout=15)

        def _hidden(field):
            m = (re.search(rf'id="{field}"\s+value="([^"]+)"', r.text)
                 or re.search(rf'<input[^>]*value="([^"]+)"[^>]*id="{field}"', r.text)
                 or re.search(rf'<input[^>]*id="{field}"[^>]*value="([^"]+)"', r.text))
            return m.group(1) if m else None

        uuid, enc = _hidden("uuid"), _hidden("enc")
        if not (uuid and enc):
            raise RuntimeError("登录页解析失败（uuid/enc缺失）")
        r2 = s.get(f"{PASSPORT}/createqr", params={"uuid": uuid, "fid": "-1"}, timeout=15)
        return cls(s), uuid, enc, r2.content

    def qr_poll(self, uuid, enc, timeout=180):
        """扫码登录第二步：轮询直到扫码成功或超时。成功返回True"""
        t0 = time.time()
        while time.time() - t0 < timeout:
            r = self.s.post(f"{PASSPORT}/getauthstatus/v2",
                            data={"enc": enc, "uuid": uuid,
                                  "doubleFactorLogin": "0", "forbidotherlogin": "0"},
                            timeout=15)
            try:
                if r.json().get("status"):
                    return True
            except Exception:
                pass
            time.sleep(2)
        return False

    # ---------------- 课程 ----------------
    def get_courses(self):
        """我教的课列表: [{courseId, personId, name, enc}]"""
        r = self.s.post("https://mooc1-1.chaoxing.com/mooc-ans/visit/courselistdata",
                        data={"courseType": "0", "courseFolderId": "0", "searchName": "",
                              "courseFolderSize": "0", "courseManage": "0"}, timeout=15)
        courses = []
        for m in re.finditer(
                r'<li class="course clearfix" courseId="(\d+)"[^>]*personId="(\d+)"', r.text):
            cid, pid = m.groups()
            seg = r.text[m.start():m.start() + 4000]
            nm = re.search(r'title="([^"]{2,60})"', seg)
            enc = re.search(r'enc=([0-9a-f]{32})', seg)
            courses.append({"courseId": cid, "personId": pid,
                            "name": nm.group(1) if nm else "",
                            "enc": enc.group(1) if enc else ""})
        return courses

    def enter_course(self, courseId, enc, personId):
        """进入课程空间，返回token(dict含courseid/clazzid/cpi/enc等)。
        兼容两类课程:
        - 老课程: 302到 mooc2-ans/mycourse/tch, 从hidden input拿完整token
        - 新版vue课程: 302到 mooc2-ans-vue/fanyav3/tch, 页面无token,
          从URL拿clazzId, 其余字段留空(work/statistics接口不强制要求)
        一门课多个班时此处返回默认班，配合get_all_clazzes+match_clazz使用。"""
        r = self.s.get("https://mooc1-1.chaoxing.com/mooc-ans/coursecontroller/isNewCourse",
                       params={"courseId": courseId, "edit": "true", "enc": enc, "v": "2",
                               "cpi": personId, "baseEducation": "0"},
                       timeout=15, allow_redirects=True)
        if len(r.text) < 5000:
            raise RuntimeError("进入课程失败（enc可能过期，重新get_courses）")
        # vue课程: 从final url提取
        m = re.search(r"clazzId=(\d+)", r.url)
        if "mooc2-ans-vue" in r.url and m:
            return {"courseid": str(courseId), "clazzid": m.group(1),
                    "cpi": str(personId), "fid": self.fid or ""}
        # 老课程: hidden input
        tok = {}
        for k in ["courseid", "clazzid", "cpi", "enc", "enc2", "openc", "oldenc",
                  "t", "userId", "fid", "bbsid", "cfid", "chapterId"]:
            m2 = (re.search(rf'<input[^>]*id="{k}"[^>]*value="([^"]*)"', r.text)
                  or re.search(rf'<input[^>]*value="([^"]*)"[^>]*id="{k}"', r.text))
            if m2:
                tok[k] = m2.group(1)
        return tok

    @property
    def fid(self):
        """从cookie提取fid（学校id）"""
        if self._fid is None:
            for c in self.s.cookies:
                if c.name == "fid":
                    self._fid = c.value
                    break
        return self._fid or ""

    def get_all_clazzes(self, tok):
        """课程下的所有班级。从work列表页提取: [{clazzid, name}]
        兼容vue新课程（无需enc，courseid+clazzid+cpi即可）"""
        params = {"courseid": tok["courseid"], "clazzid": tok["clazzid"],
                  "courseId": tok["courseid"], "classId": tok["clazzid"],
                  "clazzId": tok["clazzid"], "cpi": tok["cpi"], "ut": "t"}
        for k in ("enc", "openc", "t", "userId", "enc2"):
            if tok.get(k):
                params[k] = tok[k]
        r = self.s.get("https://mooc2-ans.chaoxing.com/mooc2-ans/work/list",
                       params=params, timeout=15)
        clazzes = []
        for m in re.finditer(r'data="(\d{6,})"\s+onclick="selectClass\(this\);"\s+title="([^"]*)"', r.text):
            clazzes.append({"clazzid": m.group(1), "name": m.group(2)})
        if not clazzes and tok.get("clazzid"):
            clazzes = [{"clazzid": tok["clazzid"], "name": "默认班"}]
        return clazzes

    # ---------------- 作业 ----------------
    def get_work_stats(self, tok, clazzid=None, page_size=100):
        """按作业统计: [{workName,totalPublish,workSubmit,avgScore,questionNum,...}]"""
        r = self.s.get("https://stat2-ans.chaoxing.com/stat2/work-stastics/works",
                       params={"courseid": tok["courseid"], "clazzid": clazzid or tok["clazzid"],
                               "cpi": tok["cpi"], "ut": "t", "page": "1", "pageSize": str(page_size)},
                       timeout=15)
        return r.json().get("data", []) or []

    def get_student_works(self, tok, clazzid=None, page_size=200):
        """按学生统计: [{userName,workSubmited,completeNum,avg,...}] 漏交=workSubmited<completeNum"""
        r = self.s.get("https://stat2-ans.chaoxing.com/stat2/work-stastics/student-works",
                       params={"courseid": tok["courseid"], "clazzid": clazzid or tok["clazzid"],
                               "cpi": tok["cpi"], "ut": "t", "page": "1", "pageSize": str(page_size)},
                       timeout=15)
        return r.json().get("data", []) or []

    # ---------------- 签到 ----------------
    def get_sign_activities(self, tok, clazzid=None):
        """签到活动列表(按时间倒序): [{activeId, title, createtime,...}]"""
        r = self.s.get("https://mobilelearn.chaoxing.com/v2/apis/active/pcActivelist",
                       params={"courseId": tok["courseid"], "classId": clazzid or tok["clazzid"],
                               "cpi": tok["cpi"], "ut": "t"}, timeout=15)
        j = r.json()
        return [a for a in j.get("data", {}).get("activeList", []) if a.get("otherId") == 4]

    def get_sign_detail(self, tok, activeId, clazzid=None):
        """单次签到明细: {signRate, signedInList, notSignedInList}"""
        r = self.s.get(
            "https://mobilelearn.chaoxing.com/v2/apis/sign/sign-in-and-sign-out/user-attends/page",
            params={"activeId": activeId, "appType": "15",
                    "classId": clazzid or tok["clazzid"], "courseId": tok["courseid"],
                    "fid": tok.get("fid", ""), "queryType": "0", "queryMode": "1",
                    "keyword": "", "DB_STRATEGY": "PRIMARY_KEY", "STRATEGY_PARA": "activeId"},
            timeout=15)
        return r.json().get("data", {}) or {}


def qr_login_interactive(save_path=None):
    """交互式扫码登录：终端/弹窗显示二维码 → 用户学习通App扫码 → 返回client。
    save_path: 保存cookie的路径，下次可load跳过扫码"""
    c = ChaoxingClient
    client, uuid, enc, png = c.qr_prepare()
    # 保存二维码图片
    import os
    save_path = save_path or os.path.join(os.path.expanduser("~"), ".chaoxing_qr.png")
    with open(save_path, "wb") as f:
        f.write(png)
    print(f"[扫码登录] 二维码已保存: {save_path}")
    print("[扫码登录] 请用学习通App扫码（5分钟内有效）...")
    # 尝试用系统默认看图器打开
    try:
        os.startfile(save_path)  # Windows
    except Exception:
        pass
    if client.qr_poll(uuid, enc, timeout=300):
        print("[扫码登录] 登录成功")
        return client
    raise RuntimeError("扫码超时/失败，请重试")


if __name__ == "__main__":
    # 自测：密码登录 → 课程 → 作业/签到
    import os
    phone = os.environ.get("XX_PHONE", "")
    pwd = os.environ.get("XX_PWD", "")
    if not phone:
        print("设置 XX_PHONE / XX_PWD 环境变量后运行，或用 qr_login_interactive()")
        sys.exit(1)
    cx = ChaoxingClient.password_login(phone, pwd)
    print("✓ 登录成功")
    courses = cx.get_courses()
    for cc in courses:
        print(f"  {cc['name']} (id={cc['courseId']})")
    target = [x for x in courses if x["name"] == "人工智能"]
    if target:
        tok = cx.enter_course(target[0]["courseId"], target[0]["enc"], target[0]["personId"])
        print(f"✓ 班级: {cx.get_all_clazzes(tok)}")
        works = cx.get_work_stats(tok)
        print(f"✓ 作业: {len(works)}次, 最新: {works[0]['workName'] if works else '-'}")
        signs = cx.get_sign_activities(tok)
        print(f"✓ 签到: {len(signs)}次")
