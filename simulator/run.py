"""RoboParking 시뮬레이터 (하루치 실행)

역할: '현실 세계'를 흉내 낸다. 판단은 하지 않는다.
  1. Spring 에 실행 시작 요청 → 주차장이 시작 상태로 초기화된다
  2. 입주민 출퇴근 시각으로 하루 일정(출차·입차 요청)을 만든다
  3. 시계를 1틱(3초)씩 돌리면서
     - 시각이 된 요청을 Spring 에 보낸다 (POST /api/tasks)
     - 로봇 상태를 엔진에 보내고 명령을 받는다 (POST /tick)
     - 명령대로 로봇을 움직이고 배터리를 깎는다
  4. 모든 작업이 끝나면 실행을 종료하고 작업 로그를 출력·저장한다

실행 (RoboParking 폴더에서, 가상환경 켠 상태, Spring·엔진이 켜져 있어야 함):
    python simulator/run.py
    python simulator/run.py --robots 1 --fast      (로봇 1대, 기다리지 않고 최대한 빠르게)
    python simulator/run.py --seed 7               (다른 날 패턴)
    python simulator/run.py --manual               (자동 요청 없이 시계만 돌림: 입주민 앱에서 직접 요청, Ctrl+C 로 종료)
"""
import argparse
import csv
import json
import random
import time
from datetime import datetime, timedelta
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
SPRING_URL = "http://localhost:8080"
ENGINE_URL = "http://localhost:8000"
ACTIVE = ("WAITING", "ASSIGNED", "IN_PROGRESS")


def load_map():
    with open(ROOT / "config" / "map.json", encoding="utf-8") as f:
        return json.load(f)


def parse_args(parking_map):
    p = argparse.ArgumentParser(description="RoboParking 하루 시뮬레이션")
    p.add_argument("--robots", type=int, default=parking_map["robot"]["count"], help="사용할 로봇 대수")
    p.add_argument("--strategy", default=parking_map["simulation"]["assignStrategy"], help="배정 방식")
    p.add_argument("--speed", type=int, default=parking_map["simulation"]["timeScale"], help="배속 (60 = 1분을 1초에)")
    p.add_argument("--fast", action="store_true", help="기다리지 않고 최대한 빠르게 실행")
    p.add_argument("--seed", type=int, default=42, help="출퇴근 시각 흔들림의 난수 시드 (같으면 같은 하루)")
    p.add_argument("--jitter", type=int, default=10, help="출퇴근 시각 흔들림 (±분)")
    p.add_argument("--date", default=datetime.now().strftime("%Y-%m-%d"), help="시뮬레이션 날짜")
    p.add_argument("--manual", action="store_true", help="자동 요청 없이 시계만 돌림 (입주민 앱 요청만 처리, Ctrl+C 로 종료)")
    p.add_argument("--from-time", default="07:00", help="수동 모드 시작 시각 (기본 07:00)")
    return p.parse_args()


# ---------- Spring 호출 ----------

def check_servers():
    """Spring 과 엔진이 켜져 있는지 먼저 확인한다"""
    ok = True
    for name, url, how in (("Spring", f"{SPRING_URL}/api/health", "VS Code 에서 BackendApplication 실행"),
                           ("관제 엔진", f"{ENGINE_URL}/health", "uvicorn engine.main:app --reload --port 8000")):
        try:
            requests.get(url, timeout=3).raise_for_status()
        except requests.exceptions.RequestException:
            print(f"[연결 안 됨] {name} ({url}) → 켜 주세요: {how}")
            ok = False
    return ok


def start_run(args):
    body = {"robotCount": args.robots, "strategy": args.strategy, "timeScale": args.speed}
    res = requests.post(f"{SPRING_URL}/api/simulations", json=body, timeout=5)
    if res.status_code == 409:
        # 이전 실행이 남아 있으면 종료하고 다시 시작
        for run in requests.get(f"{SPRING_URL}/api/simulations", timeout=5).json():
            if run["running"]:
                requests.post(f"{SPRING_URL}/api/simulations/{run['id']}/stop", timeout=5)
                print(f"이전 실행 {run['id']}번을 종료했습니다")
        res = requests.post(f"{SPRING_URL}/api/simulations", json=body, timeout=5)
    res.raise_for_status()
    return res.json()["id"]


def stop_run(run_id):
    requests.post(f"{SPRING_URL}/api/simulations/{run_id}/stop", timeout=5)


def request_task(task_type, vehicle_id, sim_time):
    body = {"type": task_type, "vehicleId": vehicle_id, "requestedAt": sim_time.isoformat()}
    res = requests.post(f"{SPRING_URL}/api/tasks", json=body, timeout=5)
    if res.status_code >= 400:
        print(f"  [요청 거절] {task_type} 차량 {vehicle_id}: {res.json().get('error')}")


def active_task_count(run_id):
    tasks = requests.get(f"{SPRING_URL}/api/tasks", params={"runId": run_id}, timeout=5).json()
    return sum(1 for t in tasks if t["status"] in ACTIVE)


# ---------- 하루 일정 ----------

def build_schedule(vehicles, day, jitter, seed):
    """차량마다 출근 출차 1번, 퇴근 입차 1번. 기준 시각에 ±jitter 분을 무작위로 더한다."""
    rng = random.Random(seed)
    events = []
    for v in vehicles:
        if v["status"] == "PARKED" and v["exitTime"]:
            t = datetime.combine(day, datetime.strptime(v["exitTime"], "%H:%M:%S").time())
            events.append((t + timedelta(minutes=rng.randint(-jitter, jitter)), "EXIT", v))
        if v["entryTime"]:
            t = datetime.combine(day, datetime.strptime(v["entryTime"], "%H:%M:%S").time())
            events.append((t + timedelta(minutes=rng.randint(-jitter, jitter)), "ENTRY", v))
    events.sort(key=lambda e: e[0])
    return events


# ---------- 메인 루프 ----------

def main():
    parking_map = load_map()
    args = parse_args(parking_map)
    robot_conf = parking_map["robot"]
    tick = timedelta(seconds=robot_conf["moveSecondsPerCell"])
    real_sleep = 0 if args.fast else robot_conf["moveSecondsPerCell"] / args.speed

    if not check_servers():
        return

    run_id = start_run(args)
    print(f"실행 {run_id}번 시작 (로봇 {args.robots}대, {args.strategy}, {'최대 속도' if args.fast else str(args.speed) + '배속'})")

    vehicles = requests.get(f"{SPRING_URL}/api/vehicles", timeout=5).json()
    day = datetime.strptime(args.date, "%Y-%m-%d").date()
    if args.manual:
        # 수동 모드: 자동 요청 없음. 시계만 돌리며 입주민 앱에서 온 요청을 처리한다.
        schedule = []
        start_time = datetime.combine(day, datetime.strptime(args.from_time, "%H:%M").time())
        if args.fast:
            print("수동 모드에서는 --fast 를 쓰지 않습니다 (사람이 앱에서 누를 시간이 필요)")
            real_sleep = robot_conf["moveSecondsPerCell"] / args.speed
        print(f"수동 모드: {start_time:%H:%M} 부터 시계를 돌립니다. 입주민 앱에서 요청해 보세요. 끝내려면 Ctrl+C")
    else:
        schedule = build_schedule(vehicles, day, args.jitter, args.seed)
        start_time = schedule[0][0]
        print(f"오늘 요청 {len(schedule)}건: 첫 요청 {schedule[0][0]:%H:%M:%S}, 마지막 요청 {schedule[-1][0]:%H:%M:%S}")

    # 사용할 로봇 (id 순서대로 앞에서부터 robots 대)
    robots = {}
    for r in sorted(requests.get(f"{SPRING_URL}/api/robots", timeout=5).json(), key=lambda r: r["id"])[:args.robots]:
        robots[r["id"]] = {"id": r["id"], "x": r["x"], "y": r["y"], "battery": r["battery"], "carrying": False}

    clock = start_time - tick
    next_event = 0
    stuck_ticks = 0          # 남은 작업이 있는데 로봇이 모두 쉬고 있는 틱 수
    STUCK_LIMIT = 100        # 100틱(5분) 동안 아무도 일을 못 맡으면 멈춤
    try:
        while True:
            clock += tick

            # 1) 시각이 된 요청 보내기
            while next_event < len(schedule) and schedule[next_event][0] <= clock:
                _, task_type, v = schedule[next_event]
                print(f"{clock:%H:%M:%S} 요청 {'출차' if task_type == 'EXIT' else '입차'} {v['plateNumber']} ({v['residentName']})")
                request_task(task_type, v["id"], clock)
                next_event += 1

            # 2) 엔진에 로봇 상태를 보내고 명령 받기
            res = requests.post(f"{ENGINE_URL}/tick",
                                json={"simTime": clock.isoformat(), "robots": list(robots.values())}, timeout=5)
            res.raise_for_status()
            body = res.json()

            # 3) 명령대로 로봇 움직이기
            all_idle = True
            for cmd in body["commands"]:
                robot = robots.get(cmd["robotId"])
                if robot is None:
                    continue
                action = cmd["action"]
                if action != "IDLE":
                    all_idle = False
                if action == "MOVE":
                    robot["x"], robot["y"] = cmd["x"], cmd["y"]
                    cost = robot_conf["batteryPerCellLoaded"] if robot["carrying"] else robot_conf["batteryPerCellEmpty"]
                    robot["battery"] = max(0, robot["battery"] - cost)
                elif action == "LOAD":
                    robot["carrying"] = True
                elif action == "UNLOAD":
                    robot["carrying"] = False
                elif action == "CHARGE":
                    gain = robot_conf["chargePercentPerMinute"] * tick.total_seconds() / 60
                    robot["battery"] = min(100, robot["battery"] + gain)

            for event in body.get("events", []):
                if event["status"] in ("ASSIGNED", "DONE"):
                    print(f"{clock:%H:%M:%S}   작업 {event['taskId']} {event['status']}"
                          + (f" → {event.get('robotId')}" if event["status"] == "ASSIGNED" else
                             f" (이동 {event.get('moveCells')}칸, 대기 {event.get('waitCount')}회)"))

            # 4) 로봇이 모두 쉬는 중이면: 끝났는지 확인하거나, 다음 요청 시각으로 건너뛰기
            if all_idle and args.manual:
                pass                                     # 수동 모드: 쉬는 중에도 시계를 계속 돌림
            elif all_idle:
                remaining = active_task_count(run_id)
                if remaining == 0:
                    stuck_ticks = 0
                    if next_event >= len(schedule):
                        break                            # 오늘 요청을 모두 처리함
                    next_time = schedule[next_event][0]
                    if next_time - clock > tick:
                        clock = next_time - tick         # 조용한 시간은 건너뜀
                        continue
                else:
                    stuck_ticks += 1
                    if stuck_ticks >= STUCK_LIMIT:
                        low = [f"{r['id']} {r['battery']:.0f}%" for r in robots.values()]
                        print(f"{clock:%H:%M:%S} 남은 작업 {remaining}건을 맡을 로봇이 없어 멈춥니다. 로봇 배터리: {', '.join(low)}")
                        print("  (로봇이 충전소·대기칸에 가지 못하고 막혀 있는지 확인)")
                        break
            else:
                stuck_ticks = 0

            if real_sleep:
                time.sleep(real_sleep)
    except KeyboardInterrupt:
        print("\n중단됨")
    finally:
        stop_run(run_id)

    print_summary(run_id)


# ---------- 결과 ----------

def print_summary(run_id):
    tasks = requests.get(f"{SPRING_URL}/api/tasks", params={"runId": run_id}, timeout=5).json()
    tasks.sort(key=lambda t: t["id"])
    print(f"\n===== 실행 {run_id}번 작업 로그 =====")
    print(f"{'완료 시각':<10}{'로봇':<6}{'작업':<6}{'차량':<10}{'이동':>5}{'소요(초)':>9}{'배터리':>7}{'대기':>5}  결과")
    rows = []
    for t in tasks:
        done_time = t["completedAt"][11:19] if t["completedAt"] else "-"
        kind = "출차" if t["type"] == "EXIT" else "입차"
        print(f"{done_time:<10}{t['robotId'] or '-':<6}{kind:<6}{t['plateNumber'] or '-':<10}"
              f"{t['moveCells'] if t['moveCells'] is not None else '-':>5}"
              f"{t['durationSec'] if t['durationSec'] is not None else '-':>9}"
              f"{str(t['batteryAfter']) + '%' if t['batteryAfter'] is not None else '-':>7}"
              f"{t['waitCount'] if t['waitCount'] is not None else '-':>5}  {t['status']}")
        rows.append(t)

    done = [t for t in tasks if t["status"] == "DONE"]
    if done:
        avg_duration = sum(t["durationSec"] for t in done) / len(done)
        avg_wait = sum(t["waitCount"] for t in done) / len(done)
        print(f"\n완료 {len(done)}/{len(tasks)}건, 평균 소요 {avg_duration:.1f}초, 평균 대기 {avg_wait:.2f}회")

    log_dir = Path(__file__).resolve().parent / "logs"
    log_dir.mkdir(exist_ok=True)
    path = log_dir / f"run_{run_id}.csv"
    if rows:
        with open(path, "w", newline="", encoding="utf-8-sig") as f:   # utf-8-sig: 엑셀에서 한글이 안 깨지게
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        print(f"작업 로그 저장: {path}")


if __name__ == "__main__":
    main()
