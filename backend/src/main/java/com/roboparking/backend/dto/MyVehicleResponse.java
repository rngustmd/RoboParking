package com.roboparking.backend.dto;

import com.roboparking.backend.domain.VehicleStatus;

/** 입주민 앱의 내 차 한 대: 현재 상태 + 가장 최근 작업 (진행 상황 표시용) */
public record MyVehicleResponse(Long id, String plateNumber, VehicleStatus status, String slotId, TaskResponse lastTask) {}
