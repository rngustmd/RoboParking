package com.roboparking.backend.repository;

import com.roboparking.backend.domain.Resident;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;

public interface ResidentRepository extends JpaRepository<Resident, Long> {

    Optional<Resident> findByLoginId(String loginId);

    Optional<Resident> findByToken(String token);

    List<Resident> findAllByOrderByIdAsc();
}
