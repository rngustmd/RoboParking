package com.roboparking.backend.service;

import com.roboparking.backend.dto.RobotReportRequest;
import com.roboparking.backend.repository.RobotRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;

@Service
@RequiredArgsConstructor
public class RobotService {

    private final RobotRepository robotRepository;

    /** 엔진이 매 틱 보내는 로봇 상태를 DB에 반영한다. 모르는 로봇 id 는 건너뛴다. */
    @Transactional
    public void applyReports(List<RobotReportRequest> reports) {
        for (RobotReportRequest r : reports) {
            robotRepository.findById(r.id())
                    .ifPresent(robot -> robot.updateState(r.x(), r.y(), r.status(), r.battery()));
        }
    }
}
