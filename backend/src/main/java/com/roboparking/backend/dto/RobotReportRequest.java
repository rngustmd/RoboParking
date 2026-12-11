package com.roboparking.backend.dto;

import com.roboparking.backend.domain.RobotStatus;

/** PUT /api/internal/robots 의 로봇 한 대 (엔진 → Spring, 매 틱) */
public record RobotReportRequest(String id, int x, int y, RobotStatus status, int battery) {}
