package com.roboparking.backend.dto;

import java.util.List;

/** 격자 좌표. API 응답에서는 x, y 를 따로 보낸다. */
public record Position(int x, int y) {

    public static Position of(List<Integer> pos) {
        return new Position(pos.get(0), pos.get(1));
    }
}
