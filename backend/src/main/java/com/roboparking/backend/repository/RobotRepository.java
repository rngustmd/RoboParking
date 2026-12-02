package com.roboparking.backend.repository;

import com.roboparking.backend.domain.Robot;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface RobotRepository extends JpaRepository<Robot, String> {

    List<Robot> findAllByOrderByIdAsc();
}
