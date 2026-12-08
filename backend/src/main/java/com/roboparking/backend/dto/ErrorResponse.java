package com.roboparking.backend.dto;

/** 공통 에러 응답 */
public record ErrorResponse(String error, String message) {}
