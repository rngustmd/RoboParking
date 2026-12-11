package com.roboparking.backend.domain;

import jakarta.persistence.*;
import lombok.AccessLevel;
import lombok.Getter;
import lombok.NoArgsConstructor;

import java.time.LocalDateTime;

/** 시뮬레이션 실행 1회. 로봇 대수·배정 방식별 결과를 비교하는 단위. 시각은 실제 시각. */
@Entity
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
public class SimulationRun {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    private int robotCount;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    private AssignStrategy strategy;

    private int timeScale;

    private LocalDateTime startedAt;

    private LocalDateTime endedAt;

    /** 엔진이 마지막으로 보고한 시뮬레이션 속 시각. 앱에서 보낸 요청의 요청 시각으로 쓴다. */
    private LocalDateTime lastSimTime;

    public SimulationRun(int robotCount, AssignStrategy strategy, int timeScale) {
        this.robotCount = robotCount;
        this.strategy = strategy;
        this.timeScale = timeScale;
        this.startedAt = LocalDateTime.now();
    }

    public void end() {
        this.endedAt = LocalDateTime.now();
    }

    public void updateSimTime(LocalDateTime simTime) {
        this.lastSimTime = simTime;
    }

    public boolean isRunning() {
        return endedAt == null;
    }
}
