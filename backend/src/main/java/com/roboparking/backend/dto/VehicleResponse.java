package com.roboparking.backend.dto;

import com.roboparking.backend.domain.Resident;
import com.roboparking.backend.domain.Vehicle;
import com.roboparking.backend.domain.VehicleStatus;

import java.time.LocalTime;

/**
 * slotId: 주차 중인 칸 (주차 중이 아니면 null)
 * exitTime, entryTime: 차 주인의 출근 출차·퇴근 입차 기준 시각 (시뮬레이터가 요청 일정을 만들 때 사용)
 */
public record VehicleResponse(Long id, String plateNumber, String residentName, String unit,
                              VehicleStatus status, String slotId, LocalTime exitTime, LocalTime entryTime) {

    public static VehicleResponse of(Vehicle vehicle, String slotId) {
        Resident resident = vehicle.getResident();
        return new VehicleResponse(vehicle.getId(), vehicle.getPlateNumber(),
                resident == null ? null : resident.getName(),
                resident == null ? null : resident.getUnit(),
                vehicle.getStatus(), slotId,
                resident == null ? null : resident.getExitTime(),
                resident == null ? null : resident.getEntryTime());
    }
}
