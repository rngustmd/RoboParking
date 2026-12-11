package com.roboparking.backend.dto;

import com.roboparking.backend.domain.TaskType;
import jakarta.validation.constraints.NotNull;

/** POST /api/residents/me/tasks : 입주민이 앱에서 보내는 입차·출차 요청 */
public record ResidentTaskRequest(@NotNull TaskType type, @NotNull Long vehicleId) {}
