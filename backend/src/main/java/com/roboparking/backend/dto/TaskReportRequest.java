package com.roboparking.backend.dto;

import com.roboparking.backend.domain.TaskStatus;

import java.time.LocalDateTime;

/** PATCH /api/internal/tasks/{id} (엔진 → Spring). 보낸 필드만 반영한다. */
public record TaskReportRequest(
        TaskStatus status,
        String robotId,
        String slotId,
        LocalDateTime startedAt,
        LocalDateTime completedAt,
        Integer moveCells,
        Integer waitCount,
        Integer batteryAfter,
        String failReason
) {}
