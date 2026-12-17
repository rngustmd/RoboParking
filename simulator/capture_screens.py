"""포트폴리오·트러블슈팅용 화면 자동 캡처

시뮬레이터처럼 시계를 직접 돌리면서, 원하는 순간에 시계를 멈추고 관제 웹을 캡처한다.
결과는 docs/images/ 에 PNG 로 저장된다.

  [포트폴리오] 정상 운영
    web_01_대기.png        실행 시작 직후: 로봇 2대가 충전소·대기칸에 있음
    web_02_출차중.png       로봇 2대가 동시에 출차 작업 중 (차를 싣고 이동)
    web_03_충전복귀.png     작업을 마친 로봇이 충전소로 돌아와 충전 중
    web_04_작업로그.png     페이지 전체 (작업 로그 포함)
  [트러블슈팅] 칸 예약이 없어서 생기는 충돌 (2단계에서 해결할 문제)
    trouble_01_같은칸_직전.png / trouble_02_같은칸_충돌.png   두 로봇이 같은 칸에 들어감
    trouble_03_마주봄_직전.png / trouble_04_마주봄_통과.png   마주 오던 두 로봇이 서로를 뚫고 지나감
    collision_log.txt        충돌 순간의 로봇 위치·명령 기록
  [트러블슈팅 해결 후] 같은 상황을 앞 칸 감지·양보·우회(통로 2차선)로 처리한 모습
    trouble_05_해결_같은칸_멈춤.png / trouble_06_해결_같은칸_우회.png
    trouble_07_해결_마주봄_멈춤.png / trouble_08_해결_마주봄_우회.png
    (충돌이 재현되면 01~04 를, 재현되지 않으면 05~08 을 찍는다. 01~04 는 해결 전 기록이라 덮어쓰지 않음)
  [--app 을 붙이면] 입주민 앱 (안드로이드 에뮬레이터 화면을 adb 로 캡처)
    app_01_로그인.png, app_02_내차.png, app_03_출차진행.png, app_04_출차완료.png

준비 (처음 한 번, 가상환경 켠 상태):
    pip install playwright
    (브라우저는 윈도우에 있는 Edge 를 쓰므로 따로 받지 않아도 됨)

실행 (Spring, 엔진, 관제 웹(npm run dev)이 켜져 있어야 함. 시뮬레이터는 꺼 둘 것):
    python simulator/capture_screens.py
    python simulator/capture_screens.py --app     (에뮬레이터에 입주민 앱을 띄워 둔 상태)
"""
import argparse
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "images"
SPRING_URL = "http://localhost:8080"
ENGINE_URL = "http://localhost:8000"
WEB_URL = "http://localhost:5173"
TICK = timedelta(seconds=3)
MOVE_COST = {False: 1, True: 2}       # map.json batteryPerCellEmpty / Loaded
CHARGE_PER_TICK = 0.25                # 분당 5% × 3초


def check_servers():
    ok = True
    for name, url in (("Spring", f"{SPRING_URL}/api/health"), ("관제 엔진", f"{ENGINE_URL}/health"), ("관제 웹", WEB_URL)):
        try:
            requests.get(url, timeout=3).raise_for_status()
        except requests.exceptions.RequestException:
            print(f"[연결 안 됨] {name} ({url})")
            ok = False
    return ok


# ---------- 시뮬레이션 (시계를 한 틱씩 직접 돌림) ----------

class Sim:
    def __init__(self, title):
        body = {"robotCount": 2, "strategy": "NEAREST", "timeScale": 60}
        res = requests.post(f"{SPRING_URL}/api/simulations", json=body, timeout=5)
        if res.status_code == 409:
            for run in requests.get(f"{SPRING_URL}/api/simulations", timeout=5).json():
                if run["running"]:
                    requests.post(f"{SPRING_URL}/api/simulations/{run['id']}/stop", timeout=5)
            res = requests.post(f"{SPRING_URL}/api/simulations", json=body, timeout=5)
        res.raise_for_status()
        self.run_id = res.json()["id"]
        print(f"\n== {title} (실행 {self.run_id}번) ==")
        self.robots = {}
        for r in sorted(requests.get(f"{SPRING_URL}/api/robots", timeout=5).json(), key=lambda r: r["id"])[:2]:
            self.robots[r["id"]] = {"id": r["id"], "x": r["x"], "y": r["y"], "battery": r["battery"], "carrying": False}
        self.vehicle_at = {v["slotId"]: v for v in requests.get(f"{SPRING_URL}/api/vehicles", timeout=5).json() if v["slotId"]}
        self.clock = datetime.combine(datetime.now().date(), datetime.strptime("07:30:00", "%H:%M:%S").time())
        self.t = 0
        self.done = 0
        self.tick_once(apply=True)   # 시뮬레이션 시각을 Spring 에 한 번 알려 둠 (앱 요청 시각용)

    def request_exit(self, slot_id):
        v = self.vehicle_at[slot_id]
        body = {"type": "EXIT", "vehicleId": v["id"], "requestedAt": self.clock.isoformat()}
        requests.post(f"{SPRING_URL}/api/tasks", json=body, timeout=5).raise_for_status()
        print(f"  {self.t}틱: 출차 요청 {v['plateNumber']} ({slot_id})")

    def get_commands(self):
        """엔진에 현재 상태를 보내고 이번 틱 명령을 받는다 (아직 적용 전)"""
        res = requests.post(f"{ENGINE_URL}/tick",
                            json={"simTime": self.clock.isoformat(), "robots": list(self.robots.values())}, timeout=5)
        res.raise_for_status()
        body = res.json()
        self.done += sum(1 for e in body.get("events", []) if e["status"] == "DONE")
        return body["commands"]

    def apply(self, commands):
        for c in commands:
            r = self.robots.get(c["robotId"])
            if r is None:
                continue
            if c["action"] == "MOVE":
                r["battery"] = max(0, r["battery"] - MOVE_COST[r["carrying"]])
                r["x"], r["y"] = c["x"], c["y"]
            elif c["action"] == "LOAD":
                r["carrying"] = True
            elif c["action"] == "UNLOAD":
                r["carrying"] = False
            elif c["action"] == "CHARGE":
                r["battery"] = min(100, r["battery"] + CHARGE_PER_TICK)
        self.clock += TICK
        self.t += 1

    def tick_once(self, apply=True):
        commands = self.get_commands()
        if apply:
            self.apply(commands)
        return commands

    def positions(self):
        return {rid: (r["x"], r["y"]) for rid, r in self.robots.items()}

    def predict(self, commands):
        nxt = self.positions()
        for c in commands:
            if c["action"] == "MOVE":
                nxt[c["robotId"]] = (c["x"], c["y"])
        return nxt

    def stop(self):
        requests.post(f"{SPRING_URL}/api/simulations/{self.run_id}/stop", timeout=5)


# ---------- 캡처 ----------

class Camera:
    def __init__(self, pw, app):
        browser = None
        for channel in ("msedge", "chrome", None):
            try:
                browser = pw.chromium.launch(channel=channel) if channel else pw.chromium.launch()
                break
            except Exception:
                continue
        if browser is None:
            sys.exit("브라우저를 열 수 없습니다. Edge 또는 Chrome 이 설치돼 있는지 확인하세요.")
        self.browser = browser
        self.page = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=1.5)
        self.page.goto(WEB_URL)
        self.page.wait_for_selector(".grid", timeout=15000)
        self.adb = find_adb() if app else None
        if app and not self.adb:
            print("[앱 캡처 건너뜀] adb 를 찾지 못했습니다 (Android SDK platform-tools)")

    def web(self, name, full=False):
        time.sleep(2.3)               # 관제 웹 폴링(지도 0.5초, 로그 2초)이 화면을 새로 그릴 때까지
        path = OUT / name
        self.page.screenshot(path=str(path), full_page=full)
        print(f"  [저장] {path.relative_to(ROOT)}")

    def app(self, name, wait=2.5):
        if not self.adb:
            return
        time.sleep(wait)              # 앱 폴링(2초) 대기
        res = subprocess.run([self.adb, "exec-out", "screencap", "-p"], capture_output=True)
        if res.returncode != 0 or not res.stdout:
            print(f"  [앱 캡처 실패] {res.stderr.decode(errors='ignore').strip()}")
            return
        (OUT / name).write_bytes(res.stdout)
        print(f"  [저장] {(OUT / name).relative_to(ROOT)}")


def find_adb():
    found = shutil.which("adb")
    if found:
        return found
    local = Path(os.environ.get("LOCALAPPDATA", "")) / "Android" / "Sdk" / "platform-tools" / "adb.exe"
    return str(local) if local.exists() else None


# ---------- 장면 ----------

def scene_normal(cam, use_app):
    sim = Sim("정상 운영: 출차 2건 → 충전소 복귀")
    cam.web("web_01_대기.png")

    if cam.adb:
        input("\n[앱] 에뮬레이터에 입주민 앱 '로그인 화면'을 띄우고 Enter ")
        cam.app("app_01_로그인.png", wait=0.5)
        input("[앱] 101 / 1234 로 로그인해서 '내 차 화면'이 보이면 Enter ")
        cam.app("app_02_내차.png", wait=0.5)
        # 앱에서 출차 버튼을 누른 것과 같은 요청을 입주민 API 로 보냄
        token = requests.post(f"{SPRING_URL}/api/residents/login", json={"loginId": "101", "password": "1234"},
                              timeout=5).json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        me = requests.get(f"{SPRING_URL}/api/residents/me", headers=headers, timeout=5).json()
        requests.post(f"{SPRING_URL}/api/residents/me/tasks", headers=headers,
                      json={"type": "EXIT", "vehicleId": me["vehicles"][0]["id"]}, timeout=5).raise_for_status()
        print(f"  {sim.t}틱: 출차 요청 (입주민 앱 101호)")
    else:
        sim.request_exit("P1")

    start = sim.t
    shot_busy = shot_app = False
    for _ in range(800):
        if sim.t - start == 16:
            sim.request_exit("P3")
        commands = sim.get_commands()
        actions = {c["robotId"]: c["action"] for c in commands}
        busy = all(a in ("MOVE", "LOAD", "UNLOAD") for a in actions.values())
        carrying = any(r["carrying"] for r in sim.robots.values())
        if cam.adb and not shot_app and carrying:
            cam.app("app_03_출차진행.png")
            shot_app = True
        if not shot_busy and busy and carrying and sim.t - start > 16:
            cam.web("web_02_출차중.png")
            shot_busy = True
        if sim.done >= 2 and "CHARGE" in actions.values() and all(a in ("CHARGE", "IDLE") for a in actions.values()):
            cam.web("web_03_충전복귀.png")
            cam.web("web_04_작업로그.png", full=True)
            cam.app("app_04_출차완료.png", wait=0.5)
            break
        sim.apply(commands)
    sim.stop()


def scene_collision(cam, kind, slot_a, slot_b, delay, file_before, file_after, log, file_wait=None, file_detour=None):
    title = "같은 칸 충돌" if kind == "SAME" else "마주 보고 통과"
    sim = Sim(f"트러블슈팅: {title}")
    sim.request_exit(slot_a)
    start = sim.t
    shot_wait = False
    detour_at = None
    for _ in range(200):
        if sim.t - start == delay:
            sim.request_exit(slot_b)
        commands = sim.get_commands()
        # 해결 후 장면: 앞 칸이 막혀 멈춘 순간, 돌아간 뒤 두 로봇이 비켜 지나가는 순간
        if file_wait and not shot_wait and any(c["action"] == "WAIT" for c in commands) and sim.t - start >= delay:
            cam.web(file_wait)
            shot_wait = True
            log.append(f"[{title} → 해결] {sim.t - start}틱: " + ", ".join(
                f"{c['robotId']} {sim.positions()[c['robotId']]} {c['action']}" for c in commands) + " (앞 칸에 로봇이 있어 멈춤)")
        if file_detour and detour_at is None and any(c.get("detour") for c in commands):
            detour_at = sim.t
            d = next(c for c in commands if c.get("detour"))
            log.append(f"[{title} → 해결] {sim.t - start}틱: {d['robotId']} 이 ({d['x']}, {d['y']}) 로 비켜서 돌아감")
        if detour_at is not None and sim.t - detour_at == 2:
            cam.web(file_detour)
            log.append(f"[{title} → 해결] 충돌 없이 지나감")
            print(f"  {title}: 충돌 없음 (멈춤 → 우회)")
            sim.stop()
            return
        now, nxt = sim.positions(), sim.predict(commands)
        a, b = sorted(nxt)
        hit = (nxt[a] == nxt[b]) if kind == "SAME" else (nxt[a] == now[b] and nxt[b] == now[a] and now[a] != now[b])
        if hit:
            cam.web(file_before)
            sim.apply(commands)
            sim.get_commands()        # 바뀐 위치를 Spring 에 보고시키기 위해 한 틱 더 보냄 (적용은 안 함)
            cam.web(file_after)
            log.append(f"[{title}] 출차 {slot_a}(0틱) + 출차 {slot_b}({delay}틱) → {sim.t - start}틱 ({sim.clock - TICK:%H:%M:%S})")
            for rid in sorted(now):
                log.append(f"  {rid}: {now[rid]} → {nxt[rid]}  명령 {next(c for c in commands if c['robotId'] == rid)}"
                           f"  {'차 싣고 있음' if sim.robots[rid]['carrying'] else ''}")
            print(f"  {title} 재현: {sim.t - start}틱")
            break
        sim.apply(commands)
    else:
        print(f"  {title}: 재현되지 않음")
        log.append(f"[{title}] 재현 안 됨")
    sim.stop()


def main():
    p = argparse.ArgumentParser(description="관제 웹·입주민 앱 화면 자동 캡처")
    p.add_argument("--app", action="store_true", help="안드로이드 에뮬레이터의 입주민 앱도 캡처")
    args = p.parse_args()

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sys.exit("playwright 가 없습니다. 가상환경에서 먼저 실행: pip install playwright")
    if not check_servers():
        sys.exit("Spring, 엔진, 관제 웹(cd web → npm run dev)을 켜고 다시 실행하세요. 시뮬레이터는 꺼 두세요.")

    OUT.mkdir(parents=True, exist_ok=True)
    log = []
    with sync_playwright() as pw:
        cam = Camera(pw, args.app)
        scene_normal(cam, args.app)
        scene_collision(cam, "SAME", "P3", "P1", 6, "trouble_01_같은칸_직전.png", "trouble_02_같은칸_충돌.png", log,
                        "trouble_05_해결_같은칸_멈춤.png", "trouble_06_해결_같은칸_우회.png")
        scene_collision(cam, "SWAP", "P3", "P1", 7, "trouble_03_마주봄_직전.png", "trouble_04_마주봄_통과.png", log,
                        "trouble_07_해결_마주봄_멈춤.png", "trouble_08_해결_마주봄_우회.png")
        cam.browser.close()

    (OUT / "collision_log.txt").write_text("\n".join(log) + "\n", encoding="utf-8")
    print(f"\n완료: {OUT.relative_to(ROOT)} 폴더를 확인하세요")


if __name__ == "__main__":
    main()
