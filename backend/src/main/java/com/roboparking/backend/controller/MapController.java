package com.roboparking.backend.controller;

import com.roboparking.backend.config.MapConfig;
import com.roboparking.backend.config.MapConfigLoader;
import com.roboparking.backend.dto.MapResponse;
import com.roboparking.backend.dto.Position;
import com.roboparking.backend.dto.SlotResponse;
import com.roboparking.backend.repository.ParkingSlotRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/map")
@RequiredArgsConstructor
public class MapController {

    private final MapConfigLoader mapConfigLoader;
    private final ParkingSlotRepository slotRepository;

    @GetMapping
    @Transactional(readOnly = true)
    public MapResponse getMap() {
        MapConfig map = mapConfigLoader.get();
        return new MapResponse(
                map.grid().width(),
                map.grid().height(),
                slotRepository.findAllByOrderByIdAsc().stream().map(SlotResponse::from).toList(),
                map.aisles().stream().map(Position::of).toList(),
                Position.of(map.entrance()),
                Position.of(map.charger()),
                map.chargerQueue() == null ? null : Position.of(map.chargerQueue())
        );
    }
}
