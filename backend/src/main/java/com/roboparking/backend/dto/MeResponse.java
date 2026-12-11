package com.roboparking.backend.dto;

import java.util.List;

/** GET /api/residents/me : 내 정보, 내 차 목록, 시뮬레이션(주차 로봇 운영) 중인지 */
public record MeResponse(String name, String unit, List<MyVehicleResponse> vehicles, boolean operating) {}
