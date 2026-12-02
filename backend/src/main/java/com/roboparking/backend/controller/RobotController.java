package com.roboparking.backend.controller;

import com.roboparking.backend.dto.RobotResponse;
import com.roboparking.backend.repository.RobotRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

@RestController
@RequestMapping("/api/robots")
@RequiredArgsConstructor
public class RobotController {

    private final RobotRepository robotRepository;

    @GetMapping
    public List<RobotResponse> getRobots() {
        return robotRepository.findAllByOrderByIdAsc().stream().map(RobotResponse::from).toList();
    }
}
