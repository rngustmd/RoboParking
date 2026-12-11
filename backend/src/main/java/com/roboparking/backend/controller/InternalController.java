package com.roboparking.backend.controller;

import com.roboparking.backend.dto.RobotReportRequest;
import com.roboparking.backend.dto.TaskReportRequest;
import com.roboparking.backend.dto.TaskResponse;
import com.roboparking.backend.service.RobotService;
import com.roboparking.backend.service.TaskService;
import lombok.RequiredArgsConstructor;
import org.springframework.format.annotation.DateTimeFormat;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.time.LocalDateTime;
import java.util.List;

/** 관제 엔진 전용 API. 앱(Flutter)은 호출하지 않는다. */
@RestController
@RequestMapping("/api/internal")
@RequiredArgsConstructor
public class InternalController {

    private final TaskService taskService;
    private final RobotService robotService;

    /** 작업 상태·배정·결과 보고 */
    @PatchMapping("/tasks/{id}")
    public TaskResponse reportTask(@PathVariable("id") Long id, @RequestBody TaskReportRequest report) {
        return taskService.applyReport(id, report);
    }

    /** 로봇 상태 일괄 보고 (매 틱). simTime = 이번 틱의 시뮬레이션 시각 */
    @PutMapping("/robots")
    public ResponseEntity<Void> reportRobots(
            @RequestBody List<RobotReportRequest> reports,
            @RequestParam(name = "simTime", required = false)
            @DateTimeFormat(iso = DateTimeFormat.ISO.DATE_TIME) LocalDateTime simTime) {
        robotService.applyReports(reports, simTime);
        return ResponseEntity.noContent().build();
    }
}
