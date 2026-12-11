"""RoboParking 관제 엔진 (FastAPI)

실행 (RoboParking 폴더에서, 가상환경 켠 상태):
    uvicorn engine.main:app --reload --port 8000
확인: http://localhost:8000/health , API 테스트 화면: http://localhost:8000/docs

판단 로직은 controller.py, 경로 계산은 grid.py 에 있다. 이 파일은 요청을 받아 넘기기만 한다.
"""
import sys
from pathlib import Path

# engine 폴더 안의 grid.py, controller.py 를 불러올 수 있게 경로 추가
sys.path.insert(0, str(Path(__file__).resolve().parent))

from typing import List, Optional

from fastapi import FastAPI
from pydantic import BaseModel

from controller import ControlEngine
from grid import load_map

app = FastAPI(title="RoboParking Engine")
parking_map = load_map()
engine = ControlEngine(parking_map)


# ---------- 요청 형식 (docs/API.md 와 같은 필드 이름) ----------

class RunRequest(BaseModel):
    runId: int
    robotCount: int
    strategy: str = "NEAREST"
    occupiedSlots: List[str] = []     # 실행 시작 시 차가 있는 칸 (예: ["P1", "P2"])


class TaskRequest(BaseModel):
    taskId: int
    type: str                          # "ENTRY" | "EXIT"
    vehicleId: Optional[int] = None
    slotId: Optional[str] = None       # 출차는 출발 칸, 입차는 비움 (엔진이 정함)
    requestedAt: Optional[str] = None


class RobotState(BaseModel):
    id: str
    x: int
    y: int
    battery: int
    carrying: bool = False


class TickRequest(BaseModel):
    simTime: str
    robots: List[RobotState]


# ---------- API ----------

@app.get("/health")
def health():
    return {
        "status": "RoboParking engine OK",
        "slots": len(parking_map["slots"]),
        "robots": parking_map["robot"]["count"],
    }


@app.post("/runs")
def start_run(req: RunRequest):
    """새 실행으로 초기화 (대기열·로봇 정보·주차면 상태를 비움)"""
    engine.reset(req.runId, req.robotCount, req.strategy, req.occupiedSlots)
    return {"runId": req.runId, "reset": True}


@app.post("/tasks", status_code=202)
def add_task(req: TaskRequest):
    """작업 접수. 배정은 다음 /tick 에서 한다."""
    engine.add_task(req.taskId, req.type, req.vehicleId, req.slotId, req.requestedAt)
    return {"accepted": True}


@app.post("/tick")
def tick(req: TickRequest):
    """로봇 현재 상태를 받고, 로봇별 이번 틱 명령을 돌려준다"""
    robots = [r.model_dump() for r in req.robots]
    commands = engine.tick(req.simTime, robots)
    # Spring 보고는 다음 단계에서 연결 (지금은 응답에 함께 실어 확인용으로 보여줌)
    events = engine.take_events()
    return {"commands": commands, "events": events}


@app.get("/state")
def state():
    """디버깅용: 엔진이 기억하는 로봇·작업·주차면 상태"""
    return engine.snapshot()
