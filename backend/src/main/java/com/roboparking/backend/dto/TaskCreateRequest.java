package com.roboparking.backend.dto;

import com.roboparking.backend.domain.TaskType;
import jakarta.validation.constraints.NotNull;

import java.time.LocalDateTime;

/** POST /api/tasks 요청. requestedAt 은 시뮬레이션 시각 (비우면 현재 시각). */
public record TaskCreateRequest(
        @NotNull TaskType type,
        @NotNull Long vehicleId,
        LocalDateTime requestedAt
) {}
