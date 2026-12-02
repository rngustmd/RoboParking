package com.roboparking.backend.domain;

import jakarta.persistence.*;
import lombok.AccessLevel;
import lombok.Getter;
import lombok.NoArgsConstructor;

import java.time.LocalTime;

/** 가상 입주민. 출근 출차 시각과 퇴근 입차 시각을 하나씩 가진다. */
@Entity
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
public class Resident {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false)
    private String name;

    /** 동·호수 (예: 101동 1001호) */
    @Column(nullable = false)
    private String unit;

    private LocalTime exitTime;

    private LocalTime entryTime;

    public Resident(String name, String unit, LocalTime exitTime, LocalTime entryTime) {
        this.name = name;
        this.unit = unit;
        this.exitTime = exitTime;
        this.entryTime = entryTime;
    }
}
