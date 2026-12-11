package com.roboparking.backend.service;

import com.roboparking.backend.client.EngineClient;
import com.roboparking.backend.config.MapConfig;
import com.roboparking.backend.config.MapConfigLoader;
import com.roboparking.backend.domain.AssignStrategy;
import com.roboparking.backend.domain.SimulationRun;
import com.roboparking.backend.domain.Task;
import com.roboparking.backend.domain.TaskStatus;
import com.roboparking.backend.dto.SimulationResponse;
import com.roboparking.backend.dto.SimulationStartRequest;
import com.roboparking.backend.exception.ApiException;
import com.roboparking.backend.repository.RobotRepository;
import com.roboparking.backend.repository.SimulationRunRepository;
import com.roboparking.backend.repository.TaskRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;

@Service
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class SimulationService {

    private final SimulationRunRepository runRepository;
    private final RobotRepository robotRepository;
    private final MapConfigLoader mapConfigLoader;
    private final WorldResetService worldResetService;
    private final TaskRepository taskRepository;
    private final EngineClient engineClient;

    /** 실행 시작. 동시에 하나만 실행할 수 있다. */
    @Transactional
    public SimulationResponse start(SimulationStartRequest request) {
        runRepository.findFirstByEndedAtIsNullOrderByIdDesc().ifPresent(running -> {
            throw ApiException.conflict("SIMULATION_ALREADY_RUNNING",
                    running.getId() + "번 실행이 아직 진행 중입니다. 먼저 종료하세요");
        });

        long robotsAvailable = robotRepository.count();
        if (request.robotCount() > robotsAvailable) {
            throw ApiException.badRequest("TOO_MANY_ROBOTS",
                    "로봇은 최대 " + robotsAvailable + "대까지 쓸 수 있습니다 (map.json 의 robot.count)");
        }

        MapConfig.SimulationDef defaults = mapConfigLoader.get().simulation();
        AssignStrategy strategy = request.strategy() != null
                ? request.strategy() : AssignStrategy.valueOf(defaults.assignStrategy());
        int timeScale = request.timeScale() != null ? request.timeScale() : defaults.timeScale();

        // 주차장을 시작 상태로 되돌리고, 엔진도 같은 상태로 초기화
        List<String> occupiedSlots = worldResetService.reset();
        SimulationRun run = runRepository.save(new SimulationRun(request.robotCount(), strategy, timeScale));
        engineClient.startRun(run, occupiedSlots);
        return SimulationResponse.from(run);
    }

    /** 실행 종료 */
    @Transactional
    public SimulationResponse stop(Long id) {
        SimulationRun run = runRepository.findById(id)
                .orElseThrow(() -> ApiException.notFound("SIMULATION_NOT_FOUND", id + "번 실행이 없습니다"));
        if (!run.isRunning()) {
            throw ApiException.conflict("SIMULATION_ALREADY_ENDED", id + "번 실행은 이미 종료됐습니다");
        }
        run.end();
        // 끝나지 않은 작업은 실패 처리 (다음 실행에 남지 않게)
        List<Task> unfinished = taskRepository.findByRunAndStatusIn(run,
                List.of(TaskStatus.WAITING, TaskStatus.ASSIGNED, TaskStatus.IN_PROGRESS));
        unfinished.forEach(task -> task.fail("시뮬레이션 종료"));
        return SimulationResponse.from(run);
    }

    public List<SimulationResponse> findAll() {
        return runRepository.findAllByOrderByIdDesc().stream().map(SimulationResponse::from).toList();
    }

    /** 실행 중인 시뮬레이션. 없으면 409. */
    public SimulationRun getRunning() {
        return runRepository.findFirstByEndedAtIsNullOrderByIdDesc()
                .orElseThrow(() -> ApiException.conflict("NO_RUNNING_SIMULATION",
                        "실행 중인 시뮬레이션이 없습니다. POST /api/simulations 로 먼저 시작하세요"));
    }
}
