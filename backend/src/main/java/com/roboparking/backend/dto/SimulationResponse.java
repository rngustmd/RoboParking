package com.roboparking.backend.dto;

import com.roboparking.backend.domain.AssignStrategy;
import com.roboparking.backend.domain.SimulationRun;

import java.time.LocalDateTime;

public record SimulationResponse(Long id, int robotCount, AssignStrategy strategy, int timeScale,
                                 LocalDateTime startedAt, LocalDateTime endedAt, boolean running) {

    public static SimulationResponse from(SimulationRun run) {
        return new SimulationResponse(run.getId(), run.getRobotCount(), run.getStrategy(), run.getTimeScale(),
                run.getStartedAt(), run.getEndedAt(), run.isRunning());
    }
}
