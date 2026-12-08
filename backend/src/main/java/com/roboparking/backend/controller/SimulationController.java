package com.roboparking.backend.controller;

import com.roboparking.backend.dto.SimulationResponse;
import com.roboparking.backend.dto.SimulationStartRequest;
import com.roboparking.backend.service.SimulationService;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/api/simulations")
@RequiredArgsConstructor
public class SimulationController {

    private final SimulationService simulationService;

    @PostMapping
    public ResponseEntity<SimulationResponse> start(@Valid @RequestBody SimulationStartRequest request) {
        return ResponseEntity.status(HttpStatus.CREATED).body(simulationService.start(request));
    }

    @PostMapping("/{id}/stop")
    public SimulationResponse stop(@PathVariable("id") Long id) {
        return simulationService.stop(id);
    }

    @GetMapping
    public List<SimulationResponse> findAll() {
        return simulationService.findAll();
    }
}
