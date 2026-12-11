"""관제 엔진 → Spring 보고

- 작업 상태가 바뀔 때마다: PATCH /api/internal/tasks/{taskId}
- 매 틱 로봇 상태: PUT /api/internal/robots
Spring 이 꺼져 있어도 엔진은 멈추지 않고 경고만 출력한다.
"""
import os

import requests

SPRING_URL = os.environ.get("SPRING_URL", "http://localhost:8080")
TIMEOUT = 2

# 엔진 명령 → Spring 로봇 상태 (RobotStatus enum)
ACTION_TO_STATUS = {
    "MOVE": "MOVING",
    "LOAD": "LOADING",
    "UNLOAD": "LOADING",
    "CHARGE": "CHARGING",
    "WAIT": "IDLE",
    "IDLE": "IDLE",
}


def report_events(events):
    for event in events:
        body = {k: v for k, v in event.items() if k != "taskId"}
        try:
            res = requests.patch(f"{SPRING_URL}/api/internal/tasks/{event['taskId']}", json=body, timeout=TIMEOUT)
            if res.status_code >= 400:
                print(f"[보고 실패] 작업 {event['taskId']} {res.status_code} {res.text}")
        except requests.exceptions.RequestException as e:
            print(f"[보고 실패] Spring 에 연결할 수 없음: {e}")
            return


def report_robots(robots, commands, sim_time=None):
    """robots: 시뮬레이터가 보낸 상태, commands: 이번 틱 명령, sim_time: 이번 틱 시뮬레이션 시각"""
    action_by_robot = {c["robotId"]: c["action"] for c in commands}
    body = [{
        "id": r["id"], "x": r["x"], "y": r["y"], "battery": int(r["battery"]),
        "status": ACTION_TO_STATUS.get(action_by_robot.get(r["id"], "IDLE"), "IDLE"),
    } for r in robots]
    try:
        params = {"simTime": sim_time} if sim_time else None
        res = requests.put(f"{SPRING_URL}/api/internal/robots", json=body, params=params, timeout=TIMEOUT)
        if res.status_code >= 400:
            print(f"[보고 실패] 로봇 상태 {res.status_code} {res.text}")
    except requests.exceptions.RequestException as e:
        print(f"[보고 실패] Spring 에 연결할 수 없음: {e}")
