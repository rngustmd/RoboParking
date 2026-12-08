package com.roboparking.backend.dto;

import com.roboparking.backend.domain.AssignStrategy;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotNull;

/** POST /api/simulations 요청. strategy, timeScale 은 비우면 map.json 값을 쓴다. */
public record SimulationStartRequest(
        @NotNull @Min(1) Integer robotCount,
        AssignStrategy strategy,
        @Min(1) @Max(600) Integer timeScale
) {}
