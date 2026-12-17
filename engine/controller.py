"""관제 엔진의 판단 로직

- 작업 접수: 입차(ENTRY)·출차(EXIT) 작업을 대기열에 넣는다
- 배정: 대기 작업마다 맡길 로봇을 고른다 (실행할 때 방식을 정함, _assign)
    NEAREST    가까운 로봇: 작업 출발 칸까지 거리가 가장 짧은 로봇
    BATTERY    배터리 우선: 배터리가 가장 많은 로봇 (같으면 가까운 로봇). 한 로봇만 닳는 것을 막음
    CONGESTION 혼잡 회피: 거리 + 가는 길이 다른 로봇의 자리·예정 경로와 겹치는 칸 수 × CONGESTION_WEIGHT
- 틱 처리: 시뮬레이터가 보낸 로봇 상태를 보고, 로봇별 이번 틱 명령을 돌려준다

작업 한 건의 단계 (phase)
  출차: TO_PICKUP(차가 있는 칸으로) → LOADING → TO_DROP(출입구로) → UNLOADING → DONE
  입차: TO_PICKUP(출입구로)         → LOADING → TO_DROP(빈 칸으로)  → UNLOADING → DONE

작업이 없는 로봇: 충전소로 복귀 (_plan_homes, _go_home)
  - 충전소(1칸)를 맡은 로봇은 충전소로 가서 100% 까지 충전
  - 충전소가 차 있으면 옆 대기칸으로 가서 순서를 기다림
  - 충전소가 비면 대기칸 로봇이 충전소로 들어감
  - 충전소 로봇이 100% 가 되고 대기칸 로봇이 SWAP_BELOW 미만이면 자리를 바꿈 (충전 교대)
  - 충전 중이어도 배터리가 기준(minBatteryForTask) 이상이면 새 작업에 배정될 수 있음

충돌 방지 (_move): 로봇이 앞 칸을 보고 움직인다 (로봇청소기·물류 AGV 의 장애물 감지와 같은 방식)
  - 앞 칸에 다른 로봇이 있거나, 이번 틱에 다른 로봇이 들어가기로 한 칸이면 멈춤 (대기 횟수 +1)
  - 상대가 비키면 그대로 진행
  - DETOUR_AFTER 틱 넘게 막혀 있으면 다른 로봇이 있는 칸을 피해서 경로를 다시 짜고 돌아감 (통로 2차선)
  - 양보 규칙: 우선순위가 낮은 로봇이 먼저 돌아감
    (막다른 칸에서 나가는 로봇 > 차 싣고 있는 로봇 > 빈 로봇 > 복귀 중인 로봇, 같으면 먼저 요청된 작업)
    우선순위가 높은 로봇도 STUCK_AFTER 틱 넘게 막히면 비켜 남 (교착 방지)
  - 매 틱 우선순위 순서로 명령을 정하므로, 두 로봇이 같은 칸에 들어가거나 서로 자리를 바꾸는 일이 없다
"""
import math

from grid import Grid

# 충전 교대 기준: 충전소 로봇이 100% 이고 대기칸 로봇이 이 값보다 낮으면 자리를 바꿈
# (100 으로 두면 이동하며 조금 줄어든 배터리 때문에 둘이 계속 자리를 바꾸므로 여유를 둠)
SWAP_BELOW = 90

DETOUR_AFTER = 2   # 이만큼(틱) 막혀 있으면 우선순위 낮은 로봇이 돌아감 (2틱 = 6초)
STUCK_AFTER = 4    # 이만큼 막혀 있으면 우선순위가 높아도 비켜 남 (서로 기다리기만 하는 교착 방지)
DETOUR_TICKS = 3
CONGESTION_WEIGHT = 3  # 혼잡 회피: 다른 로봇과 겹치는 칸 하나를 몇 칸 더 먼 것으로 칠지   # 돌아가기 시작하면 이만큼 동안 다른 로봇이 있는 칸을 피해서 경로를 짬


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
        self.home = {}             # robot_id → "CHARGER" | "QUEUE" (작업 없는 로봇이 돌아갈 자리)
        self.motion = {}           # robot_id → {"blocked": 막힌 틱 수, "detour": 우회 남은 틱 수}
        self.claimed = {}          # 이번 틱에 로봇이 들어가기로 한 칸 → robot_id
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

    def _score(self, rid, task):
        """배정 점수 (작을수록 먼저 맡김). 갈 수 없으면 None"""
        here = self._here(rid)
        pickup, drop = self._pickup_cell(task), self._drop_cell(task)
        to_pickup = self.grid.find_path(here, pickup)
        if to_pickup is None:
            return None
        dist = len(to_pickup)
        if self.strategy == "BATTERY":
            return (-self.robots[rid]["battery"], dist)
        if self.strategy == "CONGESTION":
            # 이 로봇이 지나갈 칸 (출발 칸까지 + 싣고 내릴 칸까지)
            route = set(to_pickup) | set(self.grid.find_path(pickup, drop) or [])
            # 다른 로봇이 서 있거나 지나갈 예정인 칸
            busy = set()
            for other in self.robots:
                if other != rid:
                    busy.add(self._here(other))
                    if other in self.robot_task:
                        busy |= self._planned_path(other)
            overlap = len(route & busy)
            return (dist + CONGESTION_WEIGHT * overlap, dist)
        return (dist,)                       # NEAREST

    def _assign(self, sim_time):
        """
        대기 작업을 들어온 순서대로 보면서, 놀고 있는 로봇 중 점수(_score)가 가장 좋은 로봇에게 맡긴다.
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

            best_robot, best_score = None, None
            for rid in self._idle_robots():
                score = self._score(rid, task)
                if score is not None and (best_score is None or score < best_score):
                    best_robot, best_score = rid, score

            if best_robot is None:           # 쉬는 로봇이 없으면 대기
                still_waiting.append(task_id)
                continue

            task.robot_id = best_robot
            task.status = "ASSIGNED"
            task.phase = "TO_PICKUP"
            task.started_at = sim_time
            self.robot_task[best_robot] = task_id
            self.home.pop(best_robot, None)  # 작업을 맡으면 충전소·대기칸 자리를 내놓음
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
        self._plan_homes()

        # 우선순위가 높은 로봇부터 명령을 정한다 (먼저 정한 로봇이 칸을 먼저 차지)
        self.claimed = {}
        by_robot = {}
        for rid in sorted(self.robots, key=self._priority):
            task_id = self.robot_task.get(rid)
            if task_id is None:
                by_robot[rid] = self._go_home(rid)
            else:
                by_robot[rid] = self._step(rid, self.tasks[task_id], sim_time)
        return [by_robot[rid] for rid in sorted(self.robots)]

    # ---------- 충돌 방지 ----------

    def _priority(self, rid):
        """
        작을수록 먼저.
          1) 막다른 칸(주차면·출입구·충전소 등 통로가 아닌 칸)에서 나가는 로봇이 먼저 (엘리베이터: 내리는 사람 먼저)
             막다른 칸은 나갈 길이 한쪽뿐이라, 앞을 막은 로봇이 비켜 주지 않으면 서로 영원히 기다리게 됨
          2) 차 싣고 있는 로봇 → 빈 로봇(작업 중) → 복귀 중인 로봇
          3) 같으면 먼저 요청된 작업
        """
        dead_end = 0 if self._here(rid) not in self.grid.aisles else 1
        task_id = self.robot_task.get(rid)
        if task_id is None:
            return (dead_end, 2, 0, rid)
        return (dead_end, 0 if self.robots[rid]["carrying"] else 1, task_id, rid)

    def _here(self, rid):
        return (self.robots[rid]["x"], self.robots[rid]["y"])

    def _others(self, rid):
        """다른 로봇이 지금 서 있는 칸 + 이번 틱에 들어가기로 한 칸"""
        cells = {self._here(other) for other in self.robots if other != rid}
        return cells | set(self.claimed)

    def _who_at(self, cell, rid):
        for other in self.robots:
            if other != rid and self._here(other) == cell:
                return other
        return self.claimed.get(cell)

    def _move(self, rid, target, task=None):
        """
        target 쪽으로 한 칸 움직이는 명령. 앞 칸이 막혀 있으면 멈추거나 돌아간다.
        반환: MOVE 또는 WAIT 명령
        """
        here = self._here(rid)
        state = self.motion.setdefault(rid, {"blocked": 0, "detour": 0})
        others = self._others(rid)

        path = None
        if state["detour"] > 0:                  # 우회 중: 다른 로봇이 있는 칸을 피한 경로
            path = self.grid.find_path(here, target, avoid=others - {target})
        if not path:
            path = self.grid.find_path(here, target)
        if not path:
            if task:
                task.wait_count += 1
            return {"robotId": rid, "action": "WAIT"}

        nxt = path[0]
        if nxt not in others:                    # 앞 칸이 비어 있음 → 진행
            return self._go(rid, nxt, state, task, detour=False)

        # 앞 칸에 로봇이 있음 → 멈춤
        state["blocked"] += 1
        if task:
            task.wait_count += 1
        blocker = self._who_at(nxt, rid)
        lower = blocker is not None and self._priority(blocker) < self._priority(rid)
        if (lower and state["blocked"] >= DETOUR_AFTER) or state["blocked"] >= STUCK_AFTER:
            # 돌아가기: 다른 로봇 자리와, 앞을 막은 로봇이 갈 길까지 피해서 경로를 다시 짬
            their_path = self._planned_path(blocker) if blocker else set()
            step = None
            for avoid in (others | their_path, others):
                alt = self.grid.find_path(here, target, avoid=avoid - {target})
                if alt and alt[0] not in others:
                    step = alt[0]
                    break
            if step is None:
                # 돌아갈 길이 없으면 옆 통로 칸으로 비켜 남 (상대가 갈 길이 아닌 칸 먼저)
                free = [c for c in self.grid._neighbors(here) if c in self.grid.aisles and c not in others]
                free.sort(key=lambda c: c in their_path)
                step = free[0] if free else None
            if step is not None:
                return self._go(rid, step, state, task, detour=True)
        return {"robotId": rid, "action": "WAIT"}

    def _target_of(self, rid):
        """로봇이 지금 가려는 칸 (작업 중이면 싣거나 내릴 칸, 아니면 충전소·대기칸)"""
        task_id = self.robot_task.get(rid)
        if task_id is not None:
            task = self.tasks[task_id]
            if task.phase == "TO_PICKUP":
                return self._pickup_cell(task)
            if task.phase == "TO_DROP":
                return self._drop_cell(task)
            return None
        spot = self.home.get(rid)
        if spot == "CHARGER":
            return self.grid.charger
        if spot == "QUEUE":
            return self.grid.charger_queue
        return None

    def _planned_path(self, rid):
        """다른 로봇이 앞으로 지나갈 칸들 (비켜 줄 때 그 길을 막지 않으려고 사용)"""
        target = self._target_of(rid)
        if target is None:
            return set()
        return set(self.grid.find_path(self._here(rid), target) or [])

    def _go(self, rid, cell, state, task, detour):
        self.claimed[cell] = rid
        state["blocked"] = 0
        state["detour"] = DETOUR_TICKS if detour else max(0, state["detour"] - 1)
        if task:
            task.move_cells += 1
        cmd = {"robotId": rid, "action": "MOVE", "x": cell[0], "y": cell[1]}
        if detour:
            cmd["detour"] = True              # 막혀서 돌아가는 이동 (확인용 표시)
        return cmd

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

            return self._move(rid, target, task)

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

    # ---------- 충전소 복귀 ----------

    def _home_owner(self, spot):
        return next((rid for rid, s in self.home.items() if s == spot), None)

    def _plan_homes(self):
        """
        작업 없는 로봇마다 돌아갈 자리를 정한다: 충전소(CHARGER) 1칸, 대기칸(QUEUE) 1칸
          1) 이미 그 자리에 서 있는 로봇이 우선
          2) 충전소가 비면 대기칸에서 기다리던 로봇이 올라감
          3) 나머지는 배터리가 낮은 로봇부터 충전소 → 대기칸 순서로 받음 (둘 다 차면 제자리 대기)
          4) 충전 교대: 충전소 로봇이 다 찼고 대기칸 로봇이 SWAP_BELOW 미만이면 자리를 바꿈
        """
        free = [rid for rid in sorted(self.robots) if rid not in self.robot_task]
        for rid in list(self.home):
            if rid not in free:
                del self.home[rid]

        spots = {"CHARGER": self.grid.charger, "QUEUE": self.grid.charger_queue}
        for rid in free:
            if rid in self.home:
                continue
            here = (self.robots[rid]["x"], self.robots[rid]["y"])
            for spot, cell in spots.items():
                if cell == here and self._home_owner(spot) is None:
                    self.home[rid] = spot

        if self._home_owner("CHARGER") is None and self._home_owner("QUEUE") is not None:
            self.home[self._home_owner("QUEUE")] = "CHARGER"

        for rid in sorted((r for r in free if r not in self.home), key=lambda r: (self.robots[r]["battery"], r)):
            if self._home_owner("CHARGER") is None:
                self.home[rid] = "CHARGER"
            elif self.grid.charger_queue and self._home_owner("QUEUE") is None:
                self.home[rid] = "QUEUE"

        charging, queued = self._home_owner("CHARGER"), self._home_owner("QUEUE")
        if charging and queued:
            c, q = self.robots[charging], self.robots[queued]
            if ((c["x"], c["y"]) == self.grid.charger and (q["x"], q["y"]) == self.grid.charger_queue
                    and c["battery"] >= 100 and q["battery"] < SWAP_BELOW):
                self.home[charging], self.home[queued] = "QUEUE", "CHARGER"

    def _go_home(self, rid):
        """작업 없는 로봇의 이번 틱 행동: 자기 자리로 이동 → 충전소면 충전"""
        spot = self.home.get(rid)
        if spot is None:
            return {"robotId": rid, "action": "IDLE"}
        robot = self.robots[rid]
        here = (robot["x"], robot["y"])
        target = self.grid.charger if spot == "CHARGER" else self.grid.charger_queue

        if here == target:
            if spot == "CHARGER" and robot["battery"] < 100:
                return {"robotId": rid, "action": "CHARGE"}
            return {"robotId": rid, "action": "IDLE"}

        if self.grid.find_path(here, target) is None:
            return {"robotId": rid, "action": "IDLE"}
        # 충전 교대처럼 서로의 칸으로 가야 할 때도 _move 의 양보 규칙으로 한쪽이 통로로 비켜 난다
        return self._move(rid, target)

    def _finish(self, rid, task, sim_time):
        task.phase = "DONE"
        task.status = "DONE"
        task.completed_at = sim_time
        task.battery_after = int(self.robots[rid]["battery"])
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
            "home": dict(self.home),
        }
