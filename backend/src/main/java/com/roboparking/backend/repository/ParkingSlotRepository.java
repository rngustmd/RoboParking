package com.roboparking.backend.repository;

import com.roboparking.backend.domain.ParkingSlot;
import com.roboparking.backend.domain.Vehicle;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;

public interface ParkingSlotRepository extends JpaRepository<ParkingSlot, String> {

    List<ParkingSlot> findAllByOrderByIdAsc();

    /** 차량이 주차된 칸 */
    Optional<ParkingSlot> findByVehicle(Vehicle vehicle);
}
