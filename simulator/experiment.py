"""배정 방식 비교 실험 (3단계)

Spring 없이 관제 엔진(engine/controller.py)만 불러와서, 시뮬레이터와 같은 방식으로 하루를 여러 번 돌린다.
엔진 코드는 실제 운영과 똑같고, 시뮬레이터 역할(로봇 이동·배터리·충전)만 이 파일이 한다.

비교
  배정 방식 3개: NEAREST(가까운 로봇) / BATTERY(배터리 우선) / CONGESTION(혼잡 회피)
  로봇 1대 / 2대
  상황 3개: 평소(출퇴근 1시간에 고르게) / 몰림(10분 안에) / 동시(1분 안에)
  하루 --days 번 (같은 날 번호면 모든 방식이 같은 요청 시각·같은 시작 배터리로 비교됨)

결과
  simulator/results/experiment_days.csv     하루 단위 기록
  simulator/results/experiment_summary.csv  조건별 평균
  docs/images/exp_01_배정방식_소요시간.png
  docs/images/exp_02_로봇대수.png
  docs/images/exp_03_배터리.png

실행 (RoboParking 폴더, 가상환경):
    python simulator/experiment.py
    python simulator/experiment.py --days 30    (빠르게)
"""
import argparse
import csv
import json
import random
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "engine"))
from controller import ControlEngine  # noqa: E402

STRATEGIES = ["NEAREST", "BATTERY", "CONGESTION"]
STRATEGY_NAME = {"NEAREST": "가까운 로봇", "BATTERY": "배터리 우선", "CONGESTION": "혼잡 회피"}
SCENARIOS = {"평소": 60, "몰림": 10, "동시": 1}      # 출근 출차·퇴근 입차가 몰리는 시간 폭 (분)
TICK_SEC = 3


def load_map():
    with open(ROOT / "config" / "map.json", encoding="utf-8") as f:
        return json.load(f)


def to_tick(hhmm):
    t = datetime.strptime(hhmm, "%H:%M")
    return (t.hour * 3600 + t.minute * 60) // TICK_SEC


def build_requests(parking_map, window_min, rnd):
    """차 6대: 아침에 출차 1번, 저녁에 입차 1번. 시작 시각부터 window_min 분 안에 무작위로"""
    slots = [s["id"] for s in parking_map["slots"]]
    morning = to_tick(parking_map["residents"]["morningExit"]["from"])
    evening = to_tick(parking_map["residents"]["eveningEntry"]["from"])
    span = window_min * 60 // TICK_SEC
    reqs = []
    for i, slot in enumerate(slots):
        reqs.append((morning + rnd.randint(0, span), "EXIT", i + 1, slot))
        reqs.append((evening + rnd.randint(0, span), "ENTRY", i + 1, None))
    reqs.sort(key=lambda r: r[0])
    return reqs


def run_day(parking_map, strategy, robot_count, reqs, start_battery):
    rc = parking_map["robot"]
    charge = rc["chargePercentPerMinute"] * TICK_SEC / 60
    engine = ControlEngine(parking_map)
    engine.reset(1, robot_count, strategy, [s["id"] for s in parking_map["slots"]])
    robots = {}
    for i in range(robot_count):
        x, y = rc["startPositions"][i]
        robots[f"R{i + 1}"] = {"id": f"R{i + 1}", "x": x, "y": y, "battery": start_battery[i], "carrying": False}

    min_battery = min(start_battery[:robot_count])
    collisions = 0
    t = reqs[0][0]
    nxt = 0
    for _ in range(200000):
        while nxt < len(reqs) and reqs[nxt][0] <= t:
            rt, typ, vid, slot = reqs[nxt]
            engine.add_task(nxt + 1, typ, vid, slot, rt)
            nxt += 1
        before = {rid: (r["x"], r["y"]) for rid, r in robots.items()}
        commands = engine.tick(t, list(robots.values()))
        engine.take_events()
        all_idle = True
        for c in commands:
            r = robots[c["robotId"]]
            a = c["action"]
            if a != "IDLE":
                all_idle = False
            if a == "MOVE":
                r["battery"] = max(0, r["battery"] - (rc["batteryPerCellLoaded"] if r["carrying"] else rc["batteryPerCellEmpty"]))
                r["x"], r["y"] = c["x"], c["y"]
            elif a == "LOAD":
                r["carrying"] = True
            elif a == "UNLOAD":
                r["carrying"] = False
            elif a == "CHARGE":
                r["battery"] = min(100, r["battery"] + charge)
            min_battery = min(min_battery, r["battery"])
        # 충돌 검사 (같은 칸 / 서로 자리 바꿈)
        after = {rid: (r["x"], r["y"]) for rid, r in robots.items()}
        ids = sorted(robots)
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                a, b = ids[i], ids[j]
                if after[a] == after[b] or (after[a] == before[b] and after[b] == before[a] and before[a] != before[b]):
                    collisions += 1
        t += 1
        done = len(engine.tasks) == len(reqs) and all(x.status == "DONE" for x in engine.tasks.values())
        if all_idle and done:
            break
        if all_idle and not engine.waiting and not engine.robot_task and nxt < len(reqs):
            t = max(t, reqs[nxt][0])           # 조용한 시간은 건너뜀
    tasks = list(engine.tasks.values())
    finished = [x for x in tasks if x.status == "DONE"]
    per_robot = [sum(1 for x in finished if x.robot_id == rid) for rid in robots]
    durations = [(x.completed_at - x.requested_at) * TICK_SEC for x in finished]
    return {
        "done": len(finished), "total": len(tasks), "collisions": collisions,
        "avg_duration": sum(durations) / len(durations) if durations else None,
        "max_duration": max(durations) if durations else None,
        "avg_assign_wait": sum((x.started_at - x.requested_at) * TICK_SEC for x in finished) / len(finished),
        "avg_wait_count": sum(x.wait_count for x in finished) / len(finished),
        "avg_move_cells": sum(x.move_cells for x in finished) / len(finished),
        "min_battery": round(min_battery, 1),
        "task_gap": max(per_robot) - min(per_robot),
    }


def main():
    p = argparse.ArgumentParser(description="배정 방식 비교 실험")
    p.add_argument("--days", type=int, default=100, help="조건마다 돌릴 날 수")
    args = p.parse_args()

    parking_map = load_map()
    rows = []
    for scenario, window in SCENARIOS.items():
        for day in range(args.days):
            rnd = random.Random(f"{scenario}-{day}")
            reqs = build_requests(parking_map, window, rnd)
            start_battery = [rnd.randint(40, 100) for _ in range(2)]   # 전날 쓰고 남은 배터리
            for robots in (1, 2):
                for strategy in STRATEGIES:
                    r = run_day(parking_map, strategy, robots, reqs, start_battery)
                    rows.append({"scenario": scenario, "robots": robots, "strategy": strategy, "day": day, **r})
        print(f"{scenario} 상황 {args.days}일 완료")

    out = ROOT / "simulator" / "results"
    out.mkdir(exist_ok=True)
    with open(out / "experiment_days.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    # 조건별 평균
    metrics = ["avg_duration", "max_duration", "avg_assign_wait", "avg_wait_count", "avg_move_cells", "min_battery", "task_gap"]
    summary = []
    for scenario in SCENARIOS:
        for robots in (1, 2):
            for strategy in STRATEGIES:
                g = [r for r in rows if r["scenario"] == scenario and r["robots"] == robots and r["strategy"] == strategy]
                item = {"scenario": scenario, "robots": robots, "strategy": strategy, "days": len(g),
                        "done_rate": sum(r["done"] for r in g) / sum(r["total"] for r in g),
                        "collisions": sum(r["collisions"] for r in g)}
                for m in metrics:
                    item[m] = round(sum(r[m] for r in g) / len(g), 2)
                summary.append(item)
    with open(out / "experiment_summary.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0].keys()))
        w.writeheader()
        w.writerows(summary)

    print(f"\n{'상황':<4}{'로봇':>4}  {'배정 방식':<10}{'평균 소요':>8}{'최대 소요':>8}{'배정 대기':>8}{'멈춤':>6}{'최저 배터리':>8}{'작업 차이':>6}{'충돌':>5}")
    for s in summary:
        print(f"{s['scenario']:<4}{s['robots']:>4}  {STRATEGY_NAME[s['strategy']]:<10}{s['avg_duration']:>8.1f}{s['max_duration']:>8.1f}"
              f"{s['avg_assign_wait']:>8.1f}{s['avg_wait_count']:>6.2f}{s['min_battery']:>8.1f}{s['task_gap']:>6.2f}{s['collisions']:>5}")
    draw_charts(summary)
    print(f"\n저장: {out.relative_to(ROOT)} , docs/images/exp_*.png")


# ---------- 그래프 ----------

COLORS = {"NEAREST": "#257de0", "BATTERY": "#f47230", "CONGESTION": "#00b894"}
TEXT, TEXT2, GRID = "#191919", "#666666", "#e5e5e5"


def setup_font():
    import matplotlib
    from matplotlib import font_manager
    names = {f.name for f in font_manager.fontManager.ttflist}
    for name in ("Malgun Gothic", "Noto Sans CJK KR", "Noto Sans CJK JP", "AppleGothic", "NanumGothic"):
        if name in names:
            matplotlib.rcParams["font.family"] = name
            break
    matplotlib.rcParams["axes.unicode_minus"] = False


def style(ax, title, ylabel):
    ax.set_title(title, loc="left", fontsize=15, fontweight="bold", color=TEXT, pad=14)
    ax.set_ylabel(ylabel, color=TEXT2, fontsize=11)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color("#bdbdbd")
    ax.tick_params(colors=TEXT2, labelsize=11, length=0)
    ax.yaxis.grid(True, color=GRID, linewidth=1)
    ax.set_axisbelow(True)


def grouped_bars(ax, groups, series, values, colors, labels, fmt):
    """groups: x 축 묶음, series: 묶음 안 막대, values[(group, series)]"""
    n = len(series)
    width = 0.8 / n
    for j, sname in enumerate(series):
        xs = [i + (j - (n - 1) / 2) * width for i in range(len(groups))]
        ys = [values[(g, sname)] for g in groups]
        bars = ax.bar(xs, ys, width=width - 0.03, color=colors[j], label=labels[j], edgecolor="white", linewidth=2)
        for b, v in zip(bars, ys):
            ax.text(b.get_x() + b.get_width() / 2, b.get_height(), fmt(v), ha="center", va="bottom",
                    fontsize=10, color=TEXT, fontweight="bold")
    ax.set_xticks(range(len(groups)))
    ax.set_xticklabels(groups)
    ax.legend(frameon=False, fontsize=11, loc="upper left", ncol=n, labelcolor=TEXT)
    ax.margins(y=0.18)


def draw_charts(summary):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib 이 없어 그래프는 건너뜁니다 (pip install matplotlib)")
        return
    setup_font()
    img = ROOT / "docs" / "images"
    img.mkdir(parents=True, exist_ok=True)
    get = {(s["scenario"], s["robots"], s["strategy"]): s for s in summary}
    scen = list(SCENARIOS)
    scen_label = [f"{k}\n({v}분 안에 요청)" for k, v in SCENARIOS.items()]
    labels = [STRATEGY_NAME[s] for s in STRATEGIES]
    colors = [COLORS[s] for s in STRATEGIES]

    # 1) 로봇 2대: 배정 방식별 평균 소요 시간
    fig, ax = plt.subplots(figsize=(10, 5.6), dpi=150)
    vals = {(lab, st): get[(sc, 2, st)]["avg_duration"] for sc, lab in zip(scen, scen_label) for st in STRATEGIES}
    grouped_bars(ax, scen_label, STRATEGIES, vals, colors, labels, lambda v: f"{v:.0f}초")
    style(ax, "배정 방식별 평균 소요 시간 (로봇 2대, 요청부터 완료까지)", "초")
    fig.tight_layout()
    fig.savefig(img / "exp_01_배정방식_소요시간.png", facecolor="white")
    plt.close(fig)

    # 2) 로봇 대수별 평균 소요 시간 (가까운 로봇 방식)
    fig, ax = plt.subplots(figsize=(10, 5.6), dpi=150)
    vals = {(lab, r): get[(sc, r, "NEAREST")]["avg_duration"] for sc, lab in zip(scen, scen_label) for r in (1, 2)}
    grouped_bars(ax, scen_label, [1, 2], vals, ["#9fc5f0", "#257de0"], ["로봇 1대", "로봇 2대"], lambda v: f"{v:.0f}초")
    style(ax, "로봇 대수에 따른 평균 소요 시간 (가까운 로봇 배정)", "초")
    fig.tight_layout()
    fig.savefig(img / "exp_02_로봇대수.png", facecolor="white")
    plt.close(fig)

    # 3) 배정 방식별 하루 중 최저 배터리 (로봇 2대)
    fig, ax = plt.subplots(figsize=(10, 5.6), dpi=150)
    vals = {(lab, st): get[(sc, 2, st)]["min_battery"] for sc, lab in zip(scen, scen_label) for st in STRATEGIES}
    grouped_bars(ax, scen_label, STRATEGIES, vals, colors, labels, lambda v: f"{v:.0f}%")
    style(ax, "배정 방식별 하루 중 가장 낮아진 배터리 (로봇 2대, 높을수록 여유)", "%")
    fig.tight_layout()
    fig.savefig(img / "exp_03_배터리.png", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
