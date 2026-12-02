package com.roboparking.backend.dto;

import com.roboparking.backend.domain.Resident;
import com.roboparking.backend.domain.Vehicle;
import com.roboparking.backend.domain.VehicleStatus;

/** slotId: 주차 중인 칸 (주차 중이 아니면 null) */
public record VehicleResponse(Long id, String plateNumber, String residentName, String unit,
                              VehicleStatus status, String slotId) {

    public static VehicleResponse of(Vehicle vehicle, String slotId) {
        Resident resident = vehicle.getResident();
        return new VehicleResponse(vehicle.getId(), vehicle.getPlateNumber(),
                resident == null ? null : resident.getName(),
                resident == null ? null : resident.getUnit(),
                vehicle.getStatus(), slotId);
    }
}
