package com.roboparking.backend.domain;

import jakarta.persistence.*;
import lombok.AccessLevel;
import lombok.Getter;
import lombok.NoArgsConstructor;

/** 주차 로봇 (R1, R2...). 현재 위치·상태·배터리를 저장한다. */
@Entity
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
public class Robot {

    @Id
    private String id;

    private int posX;

    private int posY;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    private RobotStatus status;

    /** 0~100 (%) */
    private int battery;

    public Robot(String id, int posX, int posY, int battery) {
        this.id = id;
        this.posX = posX;
        this.posY = posY;
        this.battery = battery;
        this.status = RobotStatus.IDLE;
    }

    /** 엔진이 보고한 최신 상태로 갱신한다. */
    public void updateState(int posX, int posY, RobotStatus status, int battery) {
        this.posX = posX;
        this.posY = posY;
        this.status = status;
        this.battery = battery;
    }
}
