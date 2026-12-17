package com.roboparking.backend.service;

import com.roboparking.backend.domain.Resident;
import com.roboparking.backend.domain.Vehicle;
import com.roboparking.backend.dto.*;
import com.roboparking.backend.exception.ApiException;
import com.roboparking.backend.repository.*;
import lombok.RequiredArgsConstructor;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;

/** 입주민 앱용: 로그인, 내 차 조회, 입출차 요청 */
@Service
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class ResidentService {

    private final ResidentRepository residentRepository;
    private final VehicleRepository vehicleRepository;
    private final ParkingSlotRepository slotRepository;
    private final TaskRepository taskRepository;
    private final SimulationRunRepository runRepository;
    private final PasswordEncoder passwordEncoder;
    private final TaskService taskService;

    /** 아이디(호수)와 비밀번호가 맞으면 새 토큰을 발급한다 */
    @Transactional
    public LoginResponse login(LoginRequest request) {
        Resident resident = residentRepository.findByLoginId(request.loginId())
                .filter(r -> r.getPasswordHash() != null && passwordEncoder.matches(request.password(), r.getPasswordHash()))
                .orElseThrow(() -> ApiException.unauthorized("INVALID_LOGIN", "아이디 또는 비밀번호가 맞지 않습니다"));
        String token = resident.issueToken();
        return new LoginResponse(token, resident.getId(), resident.getName(), resident.getUnit());
    }

    /** Authorization: Bearer {토큰} 헤더로 입주민을 찾는다. 없거나 틀리면 401. */
    public Resident authenticate(String authorization) {
        if (authorization == null || !authorization.startsWith("Bearer ")) {
            throw ApiException.unauthorized("LOGIN_REQUIRED", "로그인이 필요합니다");
        }
        String token = authorization.substring("Bearer ".length()).trim();
        return residentRepository.findByToken(token)
                .orElseThrow(() -> ApiException.unauthorized("LOGIN_REQUIRED", "로그인이 만료됐습니다. 다시 로그인하세요"));
    }

    public MeResponse me(String authorization) {
        Resident resident = authenticate(authorization);
        // 최근 요청은 가장 최근 실행의 작업만 보여 준다 (지난 실행 기록이 남아 헷갈리지 않게)
        Long latestRunId = runRepository.findAllByOrderByIdDesc().stream().findFirst().map(r -> r.getId()).orElse(null);
        List<MyVehicleResponse> vehicles = vehicleRepository.findByResidentOrderByIdAsc(resident).stream()
                .map(v -> new MyVehicleResponse(
                        v.getId(), v.getPlateNumber(), v.getStatus(),
                        slotRepository.findByVehicle(v).map(s -> s.getId()).orElse(null),
                        taskRepository.findFirstByVehicleOrderByIdDesc(v)
                                .filter(t -> t.getRun() != null && t.getRun().getId().equals(latestRunId))
                                .map(TaskResponse::from).orElse(null)))
                .toList();
        boolean operating = runRepository.findFirstByEndedAtIsNullOrderByIdDesc().isPresent();
        return new MeResponse(resident.getName(), resident.getUnit(), vehicles, operating);
    }

    /** 내 차만 요청할 수 있다. 검사·저장·엔진 전달은 관리자 요청과 같은 TaskService 를 쓴다. */
    @Transactional
    public TaskResponse requestTask(String authorization, ResidentTaskRequest request) {
        Resident resident = authenticate(authorization);
        Vehicle vehicle = vehicleRepository.findById(request.vehicleId())
                .orElseThrow(() -> ApiException.notFound("VEHICLE_NOT_FOUND", request.vehicleId() + "번 차량이 없습니다"));
        if (vehicle.getResident() == null || !vehicle.getResident().getId().equals(resident.getId())) {
            throw ApiException.forbidden("NOT_YOUR_VEHICLE", "본인 차량만 요청할 수 있습니다");
        }
        // 요청 시각을 비워 두면 TaskService 가 현재 시뮬레이션 시각을 쓴다
        return taskService.create(new TaskCreateRequest(request.type(), request.vehicleId(), null));
    }
}
