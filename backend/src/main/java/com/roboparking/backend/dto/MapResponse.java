package com.roboparking.backend.dto;

import java.util.List;

/** GET /api/map 응답: 격자 구조(map.json) + 주차면 현재 상태(DB) */
public record MapResponse(
        int width,
        int height,
        List<SlotResponse> slots,
        List<Position> aisles,
        Position entrance,
        Position charger,
        Position chargerQueue
) {}
