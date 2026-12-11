package com.roboparking.backend.domain;

import jakarta.persistence.*;
import lombok.AccessLevel;
import lombok.Getter;
import lombok.NoArgsConstructor;

import java.time.Duration;
import java.time.LocalDateTime;

/**
 * 입차·출차·충전 작업 1건. 작업 로그도 겸한다 (완료 시 결과 지표를 채움).
 * 시각 컬럼은 모두 시뮬레이션 속 시각.
 */
@Entity
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
public class Task {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "run_id")
    private SimulationRun run;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    private TaskType type;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    private TaskStatus status;

    /** 충전 작업은 null */
    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "vehicle_id")
    private Vehicle vehicle;

    /** 배정 전에는 null */
    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "robot_id")
    private Robot robot;

    /** 입차: 도착 칸 (엔진이 정함) / 출차: 출발 칸 */
    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "slot_id")
    private ParkingSlot slot;

    private LocalDateTime requestedAt;
    private LocalDateTime startedAt;
    private LocalDateTime completedAt;

    // 결과 지표 (완료 시 채움)
    private Integer moveCells;
    private Integer durationSec;
    private Integer waitCount;
    private Integer batteryAfter;
    private String failReason;

    public Task(SimulationRun run, TaskType type, Vehicle vehicle, ParkingSlot slot, LocalDateTime requestedAt) {
        this.run = run;
        this.type = type;
        this.vehicle = vehicle;
        this.slot = slot;
        this.requestedAt = requestedAt;
        this.status = TaskStatus.WAITING;
    }

    /** 엔진이 고른 로봇 */
    public void assignRobot(Robot robot) {
        this.robot = robot;
    }

    /** 입차 도착 칸 (엔진이 고름) */
    public void assignSlot(ParkingSlot slot) {
        this.slot = slot;
    }

    public void changeStatus(TaskStatus status) {
        this.status = status;
    }

    public void markStarted(LocalDateTime startedAt) {
        this.startedAt = startedAt;
    }

    /** 완료 보고: 결과 지표를 채우고, 소요 시간은 요청~완료로 계산 */
    public void complete(LocalDateTime completedAt, Integer moveCells, Integer waitCount, Integer batteryAfter) {
        this.status = TaskStatus.DONE;
        this.completedAt = completedAt;
        this.moveCells = moveCells;
        this.waitCount = waitCount;
        this.batteryAfter = batteryAfter;
        if (requestedAt != null && completedAt != null) {
            this.durationSec = (int) Duration.between(requestedAt, completedAt).getSeconds();
        }
    }

    public void fail(String reason) {
        this.status = TaskStatus.FAILED;
        this.failReason = reason;
    }

    public boolean isFinished() {
        return status == TaskStatus.DONE || status == TaskStatus.FAILED;
    }
}
