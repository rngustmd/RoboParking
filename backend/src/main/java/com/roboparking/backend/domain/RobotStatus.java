package com.roboparking.backend.domain;

/** 로봇 상태 (대기, 이동, 차 싣기·내리기, 충전) */
public enum RobotStatus {
    IDLE, MOVING, LOADING, CHARGING
}
