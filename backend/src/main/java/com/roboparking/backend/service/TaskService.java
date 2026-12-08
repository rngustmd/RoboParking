package com.roboparking.backend.service;

import com.roboparking.backend.domain.*;
import com.roboparking.backend.dto.TaskCreateRequest;
import com.roboparking.backend.dto.TaskResponse;
import com.roboparking.backend.exception.ApiException;
import com.roboparking.backend.repository.ParkingSlotRepository;
import com.roboparking.backend.repository.TaskRepository;
import com.roboparking.backend.repository.VehicleRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.List;

@Service
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class TaskService {

    /** 아직 끝나지 않은 작업 상태 */
    private static final List<TaskStatus> ACTIVE = List.of(TaskStatus.WAITING, TaskStatus.ASSIGNED, TaskStatus.IN_PROGRESS);

    private final TaskRepository taskRepository;
    private final VehicleRepository vehicleRepository;
    private final ParkingSlotRepository slotRepository;
    private final SimulationService simulationService;

    /**
     * 입차·출차 요청을 받아 WAITING 상태로 저장한다.
     * 검사 순서: 실행 중인지 → 차량이 있는지 → 종류가 맞는지 → 중복 요청인지 → 차량 상태가 맞는지
     * (로봇 배정·입차 칸 선택은 관제 엔진이 한다. 엔진 연결은 다음 단계)
     */
    @Transactional
    public TaskResponse create(TaskCreateRequest request) {
        SimulationRun run = simulationService.getRunning();

        Vehicle vehicle = vehicleRepository.findById(request.vehicleId())
                .orElseThrow(() -> ApiException.notFound("VEHICLE_NOT_FOUND", request.vehicleId() + "번 차량이 없습니다"));

        if (request.type() == TaskType.CHARGE) {
            throw ApiException.badRequest("INVALID_TASK_TYPE", "충전 작업은 관제 엔진만 만들 수 있습니다");
        }

        if (taskRepository.existsByRunAndVehicleAndStatusIn(run, vehicle, ACTIVE)) {
            throw ApiException.conflict("TASK_ALREADY_EXISTS",
                    vehicle.getPlateNumber() + " 차량은 이미 처리 중인 작업이 있습니다");
        }

        ParkingSlot slot = null;
        if (request.type() == TaskType.EXIT) {
            if (vehicle.getStatus() != VehicleStatus.PARKED) {
                throw ApiException.conflict("VEHICLE_NOT_PARKED", vehicle.getPlateNumber() + " 차량은 주차 중이 아닙니다");
            }
            // 출차는 차가 있는 칸이 출발 칸
            slot = slotRepository.findByVehicle(vehicle)
                    .orElseThrow(() -> ApiException.conflict("SLOT_NOT_FOUND",
                            vehicle.getPlateNumber() + " 차량이 주차된 칸을 찾을 수 없습니다"));
        } else if (vehicle.getStatus() != VehicleStatus.OUT) {
            // 입차는 외출 중인 차만. 도착 칸은 엔진이 정하므로 slot 은 비워 둔다.
            throw ApiException.conflict("VEHICLE_NOT_OUT",
                    vehicle.getPlateNumber() + " 차량은 외출 중이 아니라 입차할 수 없습니다 (현재 " + vehicle.getStatus() + ")");
        }

        LocalDateTime requestedAt = request.requestedAt() != null ? request.requestedAt() : LocalDateTime.now();
        Task task = taskRepository.save(new Task(run, request.type(), vehicle, slot, requestedAt));
        return TaskResponse.from(task);
    }

    /** 작업 목록. runId 를 비우면 전체. status, robotId 로 거를 수 있다. */
    public List<TaskResponse> findAll(Long runId, TaskStatus status, String robotId) {
        List<Task> tasks = runId != null ? taskRepository.findByRunIdOrderByIdDesc(runId) : taskRepository.findAllByOrderByIdDesc();
        return tasks.stream()
                .filter(t -> status == null || t.getStatus() == status)
                .filter(t -> robotId == null || (t.getRobot() != null && robotId.equals(t.getRobot().getId())))
                .map(TaskResponse::from)
                .toList();
    }
}
