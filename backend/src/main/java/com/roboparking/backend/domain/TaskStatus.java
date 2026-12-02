package com.roboparking.backend.domain;

/** 작업 상태 (대기, 배정됨, 진행 중, 완료, 실패) */
public enum TaskStatus {
    WAITING, ASSIGNED, IN_PROGRESS, DONE, FAILED
}
