# cdp_browser.py
"""浏览器启动与 Chrome DevTools Protocol (CDP) 通信。

通过 --remote-debugging-port 启动 Edge/Chrome（独立 profile，避免与日常浏览器冲突），
用 Runtime.evaluate 在页面上下文执行 JS，直接调用教务系统接口并取回 JSON。
"""

import json
import os
import socket
import subprocess
import time

import requests
from websocket import create_connection

BROWSER_CANDIDATES = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
]


def find_browser():
    """返回可用的浏览器路径（优先 Edge），找不到返回 None。"""
    for path in BROWSER_CANDIDATES:
        if os.path.isfile(path):
            return path
    return None


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def launch_browser(browser_path, profile_dir, port, url="http://jwxt.neu.edu.cn"):
    # Chrome/Edge 的 --user-data-dir 必须是绝对路径；相对路径会使浏览器进程直接退出
    profile_dir = os.path.abspath(profile_dir)
    os.makedirs(profile_dir, exist_ok=True)
    return subprocess.Popen([
        browser_path,
        f"--remote-debugging-port={port}",
        f"--user-data-dir={profile_dir}",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-sync",                # 禁止账号同步，避免插件/扩展同步弹窗
        "--hide-crash-restore-bubble",   # 工具结束时会强杀浏览器进程，隐藏"未正常关闭"恢复提示
        url,
    ])


class CDPClient:
    """最小 CDP 客户端：连接教务系统所在页面，提供 evaluate()。"""

    def __init__(self, port, timeout=30):
        self._id = 0
        ws_url = None
        fallback = None
        deadline = time.time() + timeout
        # 登录过程中页面会在 jwxt/pass 之间跳转，统一匹配 neu.edu.cn；
        # fallback 仅在超时内始终找不到 neu 页面时才使用（避免误连 edge:// 特权页面）
        while time.time() < deadline and not ws_url:
            try:
                targets = requests.get(f"http://127.0.0.1:{port}/json", timeout=2).json()
                for t in targets:
                    if t.get("type") != "page":
                        continue
                    if fallback is None and t.get("url", "") not in ("about:blank", ""):
                        fallback = t["webSocketDebuggerUrl"]
                    if "neu.edu.cn" in t.get("url", ""):
                        ws_url = t["webSocketDebuggerUrl"]
                        break
            except requests.RequestException:
                pass
            if not ws_url:
                time.sleep(0.5)
        if not ws_url:
            ws_url = fallback
        if not ws_url:
            raise RuntimeError("无法连接到浏览器调试页面")
        # Chrome/Edge 会拒绝带 Origin 头的 WebSocket 连接（403），不带 Origin 的连接则始终允许
        self.ws = create_connection(ws_url, timeout=15, suppress_origin=True)

    def evaluate(self, expression, timeout=30):
        """在页面上下文执行 JS（支持 Promise），返回 returnByValue 的值。"""
        self._id += 1
        self.ws.send(json.dumps({
            "id": self._id,
            "method": "Runtime.evaluate",
            "params": {"expression": expression, "awaitPromise": True, "returnByValue": True},
        }))
        self.ws.settimeout(timeout)
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get("id") == self._id:
                break
        if "error" in msg:
            raise RuntimeError("CDP 调用出错: " + json.dumps(msg["error"], ensure_ascii=False)[:500])
        result = msg.get("result", {})
        if "exceptionDetails" in result:
            raise RuntimeError("页面内脚本执行出错: "
                               + json.dumps(result["exceptionDetails"], ensure_ascii=False)[:500])
        return result.get("result", {}).get("value")


CHECK_LOGIN_JS = """
(async () => {
  try {
    let r = await fetch('/jwapp/sys/homeapp/api/home/currentUser.do');
    let j = await r.json();
    if (!j.datas) return null;
    return {userName: j.datas.userName, userId: j.datas.userId,
            termCode: j.datas.welcomeInfo.xnxqdm, termName: j.datas.welcomeInfo.xnxqmc};
  } catch (e) { return null; }
})()
"""


def wait_for_login(client, timeout=300):
    """轮询登录态，返回 {userName, userId, termCode, termName}；超时抛 TimeoutError。"""
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            info = client.evaluate(CHECK_LOGIN_JS)
        except RuntimeError:
            info = None  # 登录跳转期间执行上下文可能被销毁，视为未就绪继续轮询
        if info:
            return info
        time.sleep(2)
    raise TimeoutError("等待登录超时")


FETCH_JS = """
(async () => {
  async function fj(url, options) {
    let r = await fetch(url, options);
    if (!r.ok) throw new Error('HTTP ' + r.status + ' ' + url);
    return await r.json();
  }
  let termCode = %s;
  let campus = await fj('/jwapp/sys/homeapp/api/home/student/getMyScheduledCampus.do?termCode=' + termCode);
  let campusCode = campus.datas[0].id;
  let fd = new URLSearchParams();
  fd.append('termCode', termCode);
  fd.append('campusCode', campusCode);
  fd.append('type', 'term');
  let schedule = await fj('/jwapp/sys/homeapp/api/home/student/getMyScheduleDetail.do', {
    method: 'POST', body: fd,
    headers: {'Content-Type': 'application/x-www-form-urlencoded;charset=UTF-8'}
  });
  let weeks = await fj('/jwapp/sys/homeapp/api/home/getTermWeeks.do?termCode=' + termCode);
  return {campusCode: campusCode, arrangedList: schedule.datas.arrangedList, firstDay: weeks.datas[0].startDate};
})()
"""


def fetch_schedule_data(client, term_code):
    """抓取指定学期的校区、课表 arrangedList、开学第一天。返回 dict。"""
    return client.evaluate(FETCH_JS % json.dumps(term_code), timeout=60)
