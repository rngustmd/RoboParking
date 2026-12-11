package com.roboparking.backend.config;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;

import java.util.List;

/** config/map.json 구조. 좌표는 [x, y] 리스트. */
@JsonIgnoreProperties(ignoreUnknown = true)
public record MapConfig(
        Grid grid,
        List<SlotDef> slots,
        List<List<Integer>> aisles,
        List<Integer> entrance,
        List<Integer> charger,
        List<Integer> chargerQueue,
        RobotDef robot,
        ResidentsDef residents,
        SimulationDef simulation
) {
    @JsonIgnoreProperties(ignoreUnknown = true)
    public record Grid(int width, int height) {}

    @JsonIgnoreProperties(ignoreUnknown = true)
    public record SlotDef(String id, List<Integer> pos) {}

    @JsonIgnoreProperties(ignoreUnknown = true)
    public record RobotDef(
            int count,
            List<List<Integer>> startPositions,
            int moveSecondsPerCell,
            int loadSeconds,
            int unloadSeconds,
            int batteryPerCellEmpty,
            int batteryPerCellLoaded,
            int chargePercentPerMinute,
            int minBatteryForTask
    ) {}

    @JsonIgnoreProperties(ignoreUnknown = true)
    public record ResidentsDef(int households, int vehiclesPerHousehold, TimeRange morningExit, TimeRange eveningEntry) {}

    @JsonIgnoreProperties(ignoreUnknown = true)
    public record TimeRange(String from, String to) {}

    @JsonIgnoreProperties(ignoreUnknown = true)
    public record SimulationDef(int timeScale, String assignStrategy) {}
}
