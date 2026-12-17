"""주차장 격자와 경로 계산 (BFS)

map.json 의 좌표는 [x, y], 왼쪽 위가 (0, 0).
로봇은 '통로'로만 다니고, 주차면·출입구·충전소·충전 대기칸은 출발점이나 도착점일 때만 들어갈 수 있다.
"""
import json
from pathlib import Path

MAP_PATH = Path(__file__).resolve().parent.parent / "config" / "map.json"


def load_map():
    with open(MAP_PATH, encoding="utf-8") as f:
        return json.load(f)


class Grid:
    def __init__(self, parking_map):
        self.width = parking_map["grid"]["width"]
        self.height = parking_map["grid"]["height"]
        self.aisles = {tuple(p) for p in parking_map["aisles"]}
        self.entrance = tuple(parking_map["entrance"])
        self.charger = tuple(parking_map["charger"])
        # 충전 대기칸 (충전소가 차 있을 때 순서를 기다리는 자리). 없으면 None
        queue = parking_map.get("chargerQueue")
        self.charger_queue = tuple(queue) if queue else None
        # 주차면 id → 좌표, 예: {"P1": (0, 0)}
        self.slots = {s["id"]: tuple(s["pos"]) for s in parking_map["slots"]}

    def _can_enter(self, cell, start, goal, avoid=()):
        """이 칸에 들어갈 수 있는가: 통로이거나, 출발점·도착점이면 가능. avoid 에 든 칸(다른 로봇 자리)은 피함"""
        if cell in avoid:
            return False
        return cell in self.aisles or cell == start or cell == goal

    def _neighbors(self, cell):
        x, y = cell
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < self.width and 0 <= ny < self.height:
                yield (nx, ny)

    def find_path(self, start, goal, avoid=()):
        """
        BFS(너비 우선 탐색)로 start → goal 최단 경로를 찾는다.
        반환: start 다음 칸부터 goal 까지의 칸 목록 (start == goal 이면 빈 목록), 길이 없으면 None
        avoid: 지나가지 않을 칸 (막힌 로봇을 피해 돌아갈 때 다른 로봇이 있는 칸을 넣음)

        원리: 출발 칸에서 한 걸음에 갈 수 있는 칸, 두 걸음에 갈 수 있는 칸... 순서로 넓혀 간다.
        모든 칸의 이동 비용이 같으므로, goal 에 처음 닿은 순간의 경로가 최단 경로다.
        """
        start, goal = tuple(start), tuple(goal)
        if start == goal:
            return []

        came_from = {start: None}   # 각 칸에 어느 칸에서 왔는지 (경로를 되짚을 때 사용)
        queue = [start]
        head = 0                    # queue 에서 다음에 꺼낼 위치 (리스트를 큐처럼 사용)

        while head < len(queue):
            current = queue[head]
            head += 1
            if current == goal:
                break
            for nxt in self._neighbors(current):
                if nxt not in came_from and self._can_enter(nxt, start, goal, avoid):
                    came_from[nxt] = current
                    queue.append(nxt)

        if goal not in came_from:
            return None

        # goal 에서 start 쪽으로 되짚어 올라간 뒤 뒤집는다
        path = []
        cell = goal
        while cell != start:
            path.append(cell)
            cell = came_from[cell]
        path.reverse()
        return path

    def distance(self, start, goal):
        """이동 칸 수. 길이 없으면 None"""
        path = self.find_path(start, goal)
        return None if path is None else len(path)
