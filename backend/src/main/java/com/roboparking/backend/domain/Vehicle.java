package com.roboparking.backend.domain;

import jakarta.persistence.*;
import lombok.AccessLevel;
import lombok.Getter;
import lombok.NoArgsConstructor;

/** 차량. 입주민 1명이 차량 여러 대를 가질 수 있다 (N:1). */
@Entity
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
public class Vehicle {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false, unique = true)
    private String plateNumber;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "resident_id")
    private Resident resident;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    private VehicleStatus status;

    public Vehicle(String plateNumber, Resident resident, VehicleStatus status) {
        this.plateNumber = plateNumber;
        this.resident = resident;
        this.status = status;
    }

    public void changeStatus(VehicleStatus status) {
        this.status = status;
    }
}
