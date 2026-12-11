"""관제 엔진의 판단 로직 (1단계)

- 작업 접수: 입차(ENTRY)·출차(EXIT) 작업을 대기열에 넣는다
- 배정 A (NEAREST): 대기 작업마다 가장 가까운 빈 로봇을 고른다
- 틱 처리: 시뮬레이터가 보낸 로봇 상태를 보고, 로봇별 이번 틱 명령을 돌려준다

작업 한 건의 단계 (phase)
  출차: TO_PICKUP(차가 있는 칸으로) → LOADING → TO_DROP(출입구로) → UNLOADING → DONE
  입차: TO_PICKUP(출입구로)         → LOADING → TO_DROP(빈 칸으로)  → UNLOADING → DONE

2단계에서 추가할 것: 칸 예약(충돌 방지), 교착 해소, 충전
"""
import math

from grid import Grid


class EngineTask:
    def __init__(self, task_id, task_type, vehicle_id, slot_id, requested_at):
        self.task_id = task_id
        self.type = task_type            # "ENTRY" | "EXIT"
        self.vehicle_id = vehicle_id
        self.slot_id = slot_id           # 출차: 출발 칸 / 입차: 엔진이 고른 도착 칸
        self.requested_at = requested_at
        self.status = "WAITING"          # WAITING → ASSIGNED → IN_PROGRESS → DONE
        self.robot_id = None
        self.phase = None
        self.remaining_ticks = 0         # 싣기·내리기에 남은 틱 수
        self.started_at = None
        self.completed_at = None
        self.move_cells = 0
        self.wait_count = 0
        self.battery_after = None

    def to_dict(self):
        return {
            "taskId": self.task_id, "type": self.type, "status": self.status,
            "vehicleId": self.vehicle_id, "slotId": self.slot_id, "robotId": self.robot_id,
            "phase": self.phase, "requestedAt": self.requested_at, "startedAt": self.started_at,
            "completedAt": self.completed_at, "moveCells": self.move_cells,
            "waitCount": self.wait_count, "batteryAfter": self.battery_after,
        }


class ControlEngine:
    def __init__(self, parking_map):
        self.grid = Grid(parking_map)
        robot_conf = parking_map["robot"]
        tick_seconds = robot_conf["moveSecondsPerCell"]        # 1틱 = 1칸 이동 시간
        self.tick_seconds = tick_seconds
        self.load_ticks = math.ceil(robot_conf["loadSeconds"] / tick_seconds)
        self.unload_ticks = math.ceil(robot_conf["unloadSeconds"] / tick_seconds)
        self.min_battery = robot_conf["minBatteryForTask"]
        self.reset(run_id=None, robot_count=robot_conf["count"], strategy="NEAREST", occupied_slots=[])

    # ---------- 초기화·접수 ----------

    def reset(self, run_id, robot_count, strategy, occupied_slots):
        """새 실행 시작: 대기열·로봇 정보·주차면 상태를 비운다"""
        self.run_id = run_id
        self.robot_count = robot_count
        self.strategy = strategy
        self.tasks = {}            # task_id → EngineTask
        self.waiting = []          # 아직 배정 안 된 task_id (들어온 순서)
        self.robots = {}           # robot_id → {"x","y","battery","carrying"} (시뮬레이터가 보낸 최신 상태)
        self.robot_task = {}       # robot_id → 맡은 task_id
        self.occupied = set(occupied_slots)   # 차가 있는 칸
        self.reserved = set()                 # 입차 도착 칸으로 잡아 둔 칸
        self.events = []           # Spring 에 보고할 변경 내용 (작업 상태 변화)

    def add_task(self, task_id, task_type, vehicle_id, slot_id, requested_at):
        if task_id in self.tasks:
            return self.tasks[task_id]
        task = EngineTask(task_id, task_type, vehicle_id, slot_id, requested_at)
        self.tasks[task_id] = task
        self.waiting.append(task_id)
        return task

    # ---------- 배정 ----------

    def _pickup_cell(self, task):
        if task.type == "EXIT":
            return self.grid.slots[task.slot_id]
        return self.grid.entrance

    def _drop_cell(self, task):
        if task.type == "EXIT":
            return self.grid.entrance
        return self.grid.slots[task.slot_id]

    def _choose_entry_slot(self):
        """입차 도착 칸: 비어 있고 예약 안 된 칸 중 출입구에서 가장 가까운 칸"""
        best_id, best_dist = None, None
        for slot_id, cell in sorted(self.grid.slots.items()):
            if slot_id in self.occupied or slot_id in self.reserved:
                continue
            dist = self.grid.distance(self.grid.entrance, cell)
            if dist is not None and (best_dist is None or dist < best_dist):
                best_id, best_dist = slot_id, dist
        return best_id

    def _idle_robots(self):
        return [rid for rid in sorted(self.robots)
                if rid not in self.robot_task and self.robots[rid]["battery"] >= self.min_battery]

    def _assign(self, sim_time):
        """
        배정 A (NEAREST): 대기 작업을 들어온 순서대로 보면서,
        놀고 있는 로봇 중 작업 출발 칸까지 BFS 거리가 가장 짧은 로봇에게 맡긴다.
        """
        still_waiting = []
        for task_id in self.waiting:
            task = self.tasks[task_id]

            if task.type == "ENTRY" and task.slot_id is None:
                slot_id = self._choose_entry_slot()
                if slot_id is None:          # 빈 칸이 없으면 다음 틱에 다시 시도
                    still_waiting.append(task_id)
                    continue
                task.slot_id = slot_id
                self.reserved.add(slot_id)

            pickup = self._pickup_cell(task)
            best_robot, best_dist = None, None
            for rid in self._idle_robots():
                robot = self.robots[rid]
                dist = self.grid.distance((robot["x"], robot["y"]), pickup)
                if dist is not None and (best_dist is None or dist < best_dist):
                    best_robot, best_dist = rid, dist

            if best_robot is None:           # 쉬는 로봇이 없으면 대기
                still_waiting.append(task_id)
                continue

            task.robot_id = best_robot
            task.status = "ASSIGNED"
            task.phase = "TO_PICKUP"
            task.started_at = sim_time
            self.robot_task[best_robot] = task_id
            self.events.append({"taskId": task_id, "status": "ASSIGNED", "robotId": best_robot,
                                "slotId": task.slot_id, "startedAt": sim_time})
        self.waiting = still_waiting

    # ---------- 틱 ----------

    def tick(self, sim_time, robots):
        """
        robots: [{"id","x","y","battery","carrying"}] 시뮬레이터가 보낸 현재 상태
        반환: [{"robotId","action","x"?,"y"?}] 이번 틱 명령
        """
        for r in robots:
            self.robots[r["id"]] = {"x": r["x"], "y": r["y"], "battery": r["battery"],
                                    "carrying": r.get("carrying", False)}

        self._assign(sim_time)

        commands = []
        for rid in sorted(self.robots):
            task_id = self.robot_task.get(rid)
            if task_id is None:
                commands.append({"robotId": rid, "action": "IDLE"})
            else:
                commands.append(self._step(rid, self.tasks[task_id], sim_time))
        return commands

    def _step(self, rid, task, sim_time):
        """로봇 한 대의 이번 틱 행동을 정한다"""
        robot = self.robots[rid]
        here = (robot["x"], robot["y"])

        if task.phase in ("TO_PICKUP", "TO_DROP"):
            target = self._pickup_cell(task) if task.phase == "TO_PICKUP" else self._drop_cell(task)
            if here == target:
                # 도착: 싣기 또는 내리기 시작
                if task.phase == "TO_PICKUP":
                    task.phase, task.remaining_ticks = "LOADING", self.load_ticks
                else:
                    task.phase, task.remaining_ticks = "UNLOADING", self.unload_ticks
                return self._step(rid, task, sim_time)

            if task.status == "ASSIGNED":
                task.status = "IN_PROGRESS"
                self.events.append({"taskId": task.task_id, "status": "IN_PROGRESS"})

            path = self.grid.find_path(here, target)
            if not path:
                task.wait_count += 1
                return {"robotId": rid, "action": "WAIT"}
            task.move_cells += 1
            nx, ny = path[0]
            return {"robotId": rid, "action": "MOVE", "x": nx, "y": ny}

        if task.phase == "LOADING":
            task.remaining_ticks -= 1
            if task.remaining_ticks <= 0:
                task.phase = "TO_DROP"
                if task.type == "EXIT":      # 차를 싣고 떠나면 칸이 빈다
                    self.occupied.discard(task.slot_id)
            return {"robotId": rid, "action": "LOAD"}

        if task.phase == "UNLOADING":
            task.remaining_ticks -= 1
            if task.remaining_ticks <= 0:
                self._finish(rid, task, sim_time)
            return {"robotId": rid, "action": "UNLOAD"}

        return {"robotId": rid, "action": "IDLE"}

    def _finish(self, rid, task, sim_time):
        task.phase = "DONE"
        task.status = "DONE"
        task.completed_at = sim_time
        task.battery_after = self.robots[rid]["battery"]
        if task.type == "ENTRY":
            self.reserved.discard(task.slot_id)
            self.occupied.add(task.slot_id)
        del self.robot_task[rid]
        self.events.append({"taskId": task.task_id, "status": "DONE", "robotId": rid, "slotId": task.slot_id,
                            "completedAt": sim_time, "moveCells": task.move_cells,
                            "waitCount": task.wait_count, "batteryAfter": task.battery_after})

    # ---------- 조회 ----------

    def take_events(self):
        """쌓인 보고 내용을 꺼내고 비운다 (Spring 보고용)"""
        events, self.events = self.events, []
        return events

    def snapshot(self):
        return {
            "runId": self.run_id, "strategy": self.strategy,
            "robots": [{"id": rid, **state, "taskId": self.robot_task.get(rid)} for rid, state in sorted(self.robots.items())],
            "waiting": list(self.waiting),
            "tasks": [t.to_dict() for t in self.tasks.values()],
            "occupiedSlots": sorted(self.occupied), "reservedSlots": sorted(self.reserved),
        }
