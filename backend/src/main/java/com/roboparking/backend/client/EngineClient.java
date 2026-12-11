package com.roboparking.backend.client;

import com.roboparking.backend.domain.SimulationRun;
import com.roboparking.backend.domain.Task;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;

import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * Spring → 관제 엔진(FastAPI) 호출.
 * 엔진이 꺼져 있어도 Spring 요청 자체는 실패시키지 않고 경고 로그만 남긴다 (1단계).
 */
@Slf4j
@Component
public class EngineClient {

    private final RestClient restClient;

    public EngineClient(@Value("${engine.base-url:http://localhost:8000}") String baseUrl) {
        this.restClient = RestClient.create(baseUrl);
    }

    /** 새 실행 시작: 엔진 상태 초기화 */
    public void startRun(SimulationRun run, List<String> occupiedSlots) {
        Map<String, Object> body = new HashMap<>();
        body.put("runId", run.getId());
        body.put("robotCount", run.getRobotCount());
        body.put("strategy", run.getStrategy().name());
        body.put("occupiedSlots", occupiedSlots);
        post("/runs", body);
    }

    /** 새 작업 전달 */
    public void sendTask(Task task) {
        Map<String, Object> body = new HashMap<>();
        body.put("taskId", task.getId());
        body.put("type", task.getType().name());
        body.put("vehicleId", task.getVehicle() == null ? null : task.getVehicle().getId());
        body.put("slotId", task.getSlot() == null ? null : task.getSlot().getId());
        body.put("requestedAt", task.getRequestedAt() == null ? null : task.getRequestedAt().toString());
        post("/tasks", body);
    }

    private void post(String path, Map<String, Object> body) {
        try {
            restClient.post().uri(path)
                    .contentType(MediaType.APPLICATION_JSON)
                    .body(body)
                    .retrieve()
                    .toBodilessEntity();
        } catch (RestClientException e) {
            log.warn("관제 엔진 호출 실패 {} : {} (엔진이 켜져 있는지 확인)", path, e.getMessage());
        }
    }
}
