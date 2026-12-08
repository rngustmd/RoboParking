package com.roboparking.backend.dto;

import com.roboparking.backend.domain.*;

import java.time.LocalDateTime;

public record TaskResponse(
        Long id, Long runId, TaskType type, TaskStatus status,
        Long vehicleId, String plateNumber, String robotId, String slotId,
        LocalDateTime requestedAt, LocalDateTime startedAt, LocalDateTime completedAt,
        Integer moveCells, Integer durationSec, Integer waitCount, Integer batteryAfter, String failReason
) {
    public static TaskResponse from(Task task) {
        Vehicle vehicle = task.getVehicle();
        Robot robot = task.getRobot();
        ParkingSlot slot = task.getSlot();
        return new TaskResponse(
                task.getId(), task.getRun().getId(), task.getType(), task.getStatus(),
                vehicle == null ? null : vehicle.getId(),
                vehicle == null ? null : vehicle.getPlateNumber(),
                robot == null ? null : robot.getId(),
                slot == null ? null : slot.getId(),
                task.getRequestedAt(), task.getStartedAt(), task.getCompletedAt(),
                task.getMoveCells(), task.getDurationSec(), task.getWaitCount(), task.getBatteryAfter(),
                task.getFailReason());
    }
}
