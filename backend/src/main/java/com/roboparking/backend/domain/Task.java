package com.roboparking.backend.domain;

import jakarta.persistence.*;
import lombok.AccessLevel;
import lombok.Getter;
import lombok.NoArgsConstructor;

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
}
