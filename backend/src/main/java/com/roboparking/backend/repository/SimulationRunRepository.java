package com.roboparking.backend.repository;

import com.roboparking.backend.domain.SimulationRun;
import org.springframework.data.jpa.repository.JpaRepository;

public interface SimulationRunRepository extends JpaRepository<SimulationRun, Long> {
}
