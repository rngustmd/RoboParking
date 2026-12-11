package com.roboparking.backend.dto;

/** 로그인 성공 응답. 앱은 token 을 저장해 두고 Authorization: Bearer {token} 으로 보낸다. */
public record LoginResponse(String token, Long residentId, String name, String unit) {}
