package com.roboparking.backend.repository;

import com.roboparking.backend.domain.SimulationRun;
import com.roboparking.backend.domain.Task;
import com.roboparking.backend.domain.TaskStatus;
import com.roboparking.backend.domain.Vehicle;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.Collection;
import java.util.List;
import java.util.Optional;

public interface TaskRepository extends JpaRepository<Task, Long> {

    /** 같은 실행에서 이 차량에 아직 끝나지 않은 작업이 있는지 (중복 요청 방지) */
    boolean existsByRunAndVehicleAndStatusIn(SimulationRun run, Vehicle vehicle, Collection<TaskStatus> statuses);

    /** 실행 종료 시 끝나지 않은 작업 찾기 */
    List<Task> findByRunAndStatusIn(SimulationRun run, Collection<TaskStatus> statuses);

    List<Task> findByRunIdOrderByIdDesc(Long runId);

    List<Task> findAllByOrderByIdDesc();

    /** 이 차량의 가장 최근 작업 (입주민 앱에서 진행 상황 표시용) */
    Optional<Task> findFirstByVehicleOrderByIdDesc(Vehicle vehicle);
}
