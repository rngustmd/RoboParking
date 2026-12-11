package com.roboparking.backend.domain;

import jakarta.persistence.*;
import lombok.AccessLevel;
import lombok.Getter;
import lombok.NoArgsConstructor;

import java.time.LocalTime;
import java.util.UUID;

/** 가상 입주민. 출근 출차 시각과 퇴근 입차 시각을 하나씩 가진다. 앱 로그인은 loginId(호수) + 비밀번호. */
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

    /** 앱 로그인 아이디 (호수, 예: "101") */
    @Column(unique = true)
    private String loginId;

    /** BCrypt 로 암호화한 비밀번호 (원문은 저장하지 않음) */
    private String passwordHash;

    /** 로그인하면 새로 발급하는 토큰. 앱은 요청마다 Authorization: Bearer 토큰 으로 보낸다. */
    @Column(unique = true)
    private String token;

    public Resident(String name, String unit, LocalTime exitTime, LocalTime entryTime) {
        this.name = name;
        this.unit = unit;
        this.exitTime = exitTime;
        this.entryTime = entryTime;
    }

    public void setLogin(String loginId, String passwordHash) {
        this.loginId = loginId;
        this.passwordHash = passwordHash;
    }

    /** 로그인 성공 시 토큰을 새로 만든다 (이전 토큰은 더 이상 쓸 수 없음) */
    public String issueToken() {
        this.token = UUID.randomUUID().toString();
        return this.token;
    }
}
