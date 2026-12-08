package com.roboparking.backend.controller;

import com.roboparking.backend.domain.TaskStatus;
import com.roboparking.backend.dto.TaskCreateRequest;
import com.roboparking.backend.dto.TaskResponse;
import com.roboparking.backend.service.TaskService;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/api/tasks")
@RequiredArgsConstructor
public class TaskController {

    private final TaskService taskService;

    @PostMapping
    public ResponseEntity<TaskResponse> create(@Valid @RequestBody TaskCreateRequest request) {
        return ResponseEntity.status(HttpStatus.CREATED).body(taskService.create(request));
    }

    @GetMapping
    public List<TaskResponse> findAll(@RequestParam(name = "runId", required = false) Long runId,
                                      @RequestParam(name = "status", required = false) TaskStatus status,
                                      @RequestParam(name = "robotId", required = false) String robotId) {
        return taskService.findAll(runId, status, robotId);
    }
}
