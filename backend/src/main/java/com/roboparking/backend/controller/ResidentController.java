package com.roboparking.backend.controller;

import com.roboparking.backend.dto.*;
import com.roboparking.backend.service.ResidentService;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

/** 입주민 앱(Flutter) 전용 API. 로그인 외에는 Authorization: Bearer {토큰} 헤더가 필요하다. */
@RestController
@RequestMapping("/api/residents")
@RequiredArgsConstructor
public class ResidentController {

    private final ResidentService residentService;

    @PostMapping("/login")
    public LoginResponse login(@Valid @RequestBody LoginRequest request) {
        return residentService.login(request);
    }

    @GetMapping("/me")
    public MeResponse me(@RequestHeader(name = "Authorization", required = false) String authorization) {
        return residentService.me(authorization);
    }

    @PostMapping("/me/tasks")
    public ResponseEntity<TaskResponse> requestTask(
            @RequestHeader(name = "Authorization", required = false) String authorization,
            @Valid @RequestBody ResidentTaskRequest request) {
        return ResponseEntity.status(HttpStatus.CREATED).body(residentService.requestTask(authorization, request));
    }
}
