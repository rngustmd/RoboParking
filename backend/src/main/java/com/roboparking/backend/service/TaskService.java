package com.roboparking.backend.service;

import com.roboparking.backend.client.EngineClient;
import com.roboparking.backend.domain.*;
import com.roboparking.backend.dto.TaskCreateRequest;
import com.roboparking.backend.dto.TaskReportRequest;
import com.roboparking.backend.dto.TaskResponse;
import com.roboparking.backend.exception.ApiException;
import com.roboparking.backend.repository.ParkingSlotRepository;
import com.roboparking.backend.repository.RobotRepository;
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
    private final RobotRepository robotRepository;
    private final EngineClient engineClient;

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

        // 요청 시각: 보낸 값 → 없으면 현재 시뮬레이션 시각(엔진이 보고한 값) → 그것도 없으면 지금
        LocalDateTime requestedAt = request.requestedAt() != null ? request.requestedAt()
                : (run.getLastSimTime() != null ? run.getLastSimTime() : LocalDateTime.now());
        Task task = taskRepository.save(new Task(run, request.type(), vehicle, slot, requestedAt));
        engineClient.sendTask(task);   // 배정은 엔진이 한다
        return TaskResponse.from(task);
    }

    /**
     * 엔진이 보낸 작업 상태 보고를 반영한다 (PATCH /api/internal/tasks/{id}).
     * - ASSIGNED: 배정 로봇 기록, 입차면 도착 칸 예약
     * - DONE: 결과 지표 기록, 출차면 칸 비우고 차량 외출 / 입차면 칸에 주차
     */
    @Transactional
    public TaskResponse applyReport(Long id, TaskReportRequest report) {
        Task task = taskRepository.findById(id)
                .orElseThrow(() -> ApiException.notFound("TASK_NOT_FOUND", id + "번 작업이 없습니다"));
        if (task.isFinished()) {
            return TaskResponse.from(task);   // 이미 끝난 작업(실행 종료로 실패 처리 등)은 무시
        }

        if (report.robotId() != null) {
            Robot robot = robotRepository.findById(report.robotId())
                    .orElseThrow(() -> ApiException.notFound("ROBOT_NOT_FOUND", report.robotId() + " 로봇이 없습니다"));
            task.assignRobot(robot);
        }
        if (report.slotId() != null && task.getSlot() == null) {
            ParkingSlot slot = slotRepository.findById(report.slotId())
                    .orElseThrow(() -> ApiException.notFound("SLOT_NOT_FOUND", report.slotId() + " 칸이 없습니다"));
            task.assignSlot(slot);
            if (task.getType() == TaskType.ENTRY) {
                slot.reserve();
            }
        }
        if (report.startedAt() != null) {
            task.markStarted(report.startedAt());
        }

        if (report.status() == TaskStatus.DONE) {
            task.complete(report.completedAt(), report.moveCells(), report.waitCount(), report.batteryAfter());
            Vehicle vehicle = task.getVehicle();
            ParkingSlot slot = task.getSlot();
            if (task.getType() == TaskType.EXIT && slot != null) {
                slot.clear();
                vehicle.changeStatus(VehicleStatus.OUT);
            } else if (task.getType() == TaskType.ENTRY && slot != null) {
                slot.park(vehicle);
                vehicle.changeStatus(VehicleStatus.PARKED);
            }
        } else if (report.status() == TaskStatus.FAILED) {
            task.fail(report.failReason());
        } else if (report.status() != null) {
            task.changeStatus(report.status());
        }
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
