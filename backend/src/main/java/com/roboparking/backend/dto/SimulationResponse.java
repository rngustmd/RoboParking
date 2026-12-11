package com.roboparking.backend.dto;

import com.roboparking.backend.domain.AssignStrategy;
import com.roboparking.backend.domain.SimulationRun;

import java.time.LocalDateTime;

/** lastSimTime: 시뮬레이션 속 현재 시각 (관제 웹 상단에 표시) */
public record SimulationResponse(Long id, int robotCount, AssignStrategy strategy, int timeScale,
                                 LocalDateTime startedAt, LocalDateTime endedAt, boolean running,
                                 LocalDateTime lastSimTime) {

    public static SimulationResponse from(SimulationRun run) {
        return new SimulationResponse(run.getId(), run.getRobotCount(), run.getStrategy(), run.getTimeScale(),
                run.getStartedAt(), run.getEndedAt(), run.isRunning(), run.getLastSimTime());
    }
}
