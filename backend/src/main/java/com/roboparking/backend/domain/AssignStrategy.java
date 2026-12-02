package com.roboparking.backend.domain;

/** 작업 배정 방식 (가장 가까운 로봇, 배터리 고려, 혼잡 고려) */
public enum AssignStrategy {
    NEAREST, BATTERY, CONGESTION
}
