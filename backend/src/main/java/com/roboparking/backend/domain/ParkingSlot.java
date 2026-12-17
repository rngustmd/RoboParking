package com.roboparking.backend.domain;

import jakarta.persistence.*;
import lombok.AccessLevel;
import lombok.Getter;
import lombok.NoArgsConstructor;

/** 주차면 (P1~P6). 한 칸에는 차량 1대만 주차된다 (1:1). */
@Entity
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
public class ParkingSlot {

    @Id
    private String id;

    private int posX;

    private int posY;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    private SlotStatus status;

    @OneToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "vehicle_id", unique = true)
    private Vehicle vehicle;

    public ParkingSlot(String id, int posX, int posY) {
        this.id = id;
        this.posX = posX;
        this.posY = posY;
        this.status = SlotStatus.EMPTY;
    }

    /** 칸 위치를 바꾼다 (map.json 의 맵 구조가 바뀌었을 때). */
    public void moveTo(int posX, int posY) {
        this.posX = posX;
        this.posY = posY;
    }

    /** 차량을 이 칸에 주차한다. */
    public void park(Vehicle vehicle) {
        this.vehicle = vehicle;
        this.status = SlotStatus.OCCUPIED;
    }

    /** 칸을 비운다 (출차). */
    public void clear() {
        this.vehicle = null;
        this.status = SlotStatus.EMPTY;
    }

    /** 입차 예약: 다른 입차 작업이 같은 칸을 잡지 못하게 한다. */
    public void reserve() {
        this.status = SlotStatus.RESERVED;
    }
}
