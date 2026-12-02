package com.roboparking.backend.dto;

import com.roboparking.backend.domain.ParkingSlot;
import com.roboparking.backend.domain.SlotStatus;
import com.roboparking.backend.domain.Vehicle;

public record SlotResponse(String id, int x, int y, SlotStatus status, Long vehicleId, String plateNumber) {

    public static SlotResponse from(ParkingSlot slot) {
        Vehicle vehicle = slot.getVehicle();
        return new SlotResponse(slot.getId(), slot.getPosX(), slot.getPosY(), slot.getStatus(),
                vehicle == null ? null : vehicle.getId(),
                vehicle == null ? null : vehicle.getPlateNumber());
    }
}
