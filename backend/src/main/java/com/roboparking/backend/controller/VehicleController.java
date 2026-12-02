package com.roboparking.backend.controller;

import com.roboparking.backend.domain.ParkingSlot;
import com.roboparking.backend.dto.VehicleResponse;
import com.roboparking.backend.repository.ParkingSlotRepository;
import com.roboparking.backend.repository.VehicleRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.HashMap;
import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/vehicles")
@RequiredArgsConstructor
public class VehicleController {

    private final VehicleRepository vehicleRepository;
    private final ParkingSlotRepository slotRepository;

    @GetMapping
    @Transactional(readOnly = true)
    public List<VehicleResponse> getVehicles() {
        // 차량 id → 주차된 칸 id
        Map<Long, String> slotByVehicle = new HashMap<>();
        for (ParkingSlot slot : slotRepository.findAll()) {
            if (slot.getVehicle() != null) {
                slotByVehicle.put(slot.getVehicle().getId(), slot.getId());
            }
        }
        return vehicleRepository.findAll().stream()
                .map(vehicle -> VehicleResponse.of(vehicle, slotByVehicle.get(vehicle.getId())))
                .toList();
    }
}
