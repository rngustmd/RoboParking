package com.roboparking.backend.repository;

import com.roboparking.backend.domain.SimulationRun;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;

public interface SimulationRunRepository extends JpaRepository<SimulationRun, Long> {

    /** 실행 중인 시뮬레이션 (종료 시각이 없는 것) */
    Optional<SimulationRun> findFirstByEndedAtIsNullOrderByIdDesc();

    List<SimulationRun> findAllByOrderByIdDesc();
}
