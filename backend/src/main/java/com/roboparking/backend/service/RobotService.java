package com.roboparking.backend.service;

import com.roboparking.backend.dto.RobotReportRequest;
import com.roboparking.backend.repository.RobotRepository;
import com.roboparking.backend.repository.SimulationRunRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.List;

@Service
@RequiredArgsConstructor
public class RobotService {

    private final RobotRepository robotRepository;
    private final SimulationRunRepository runRepository;

    /**
     * 엔진이 매 틱 보내는 로봇 상태를 DB에 반영한다. 모르는 로봇 id 는 건너뛴다.
     * simTime 이 있으면 실행 중인 시뮬레이션의 현재 시각으로 기록한다 (앱 요청의 요청 시각에 사용).
     */
    @Transactional
    public void applyReports(List<RobotReportRequest> reports, LocalDateTime simTime) {
        if (simTime != null) {
            runRepository.findFirstByEndedAtIsNullOrderByIdDesc().ifPresent(run -> run.updateSimTime(simTime));
        }
        for (RobotReportRequest r : reports) {
            robotRepository.findById(r.id())
                    .ifPresent(robot -> robot.updateState(r.x(), r.y(), r.status(), r.battery()));
        }
    }
}
