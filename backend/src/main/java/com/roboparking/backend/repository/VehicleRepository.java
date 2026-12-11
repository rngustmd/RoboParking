package com.roboparking.backend.repository;

import com.roboparking.backend.domain.Resident;
import com.roboparking.backend.domain.Vehicle;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface VehicleRepository extends JpaRepository<Vehicle, Long> {

    List<Vehicle> findAllByOrderByIdAsc();

    List<Vehicle> findByResidentOrderByIdAsc(Resident resident);
}
