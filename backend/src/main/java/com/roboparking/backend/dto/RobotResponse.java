package com.roboparking.backend.dto;

import com.roboparking.backend.domain.Robot;
import com.roboparking.backend.domain.RobotStatus;

public record RobotResponse(String id, int x, int y, RobotStatus status, int battery) {

    public static RobotResponse from(Robot robot) {
        return new RobotResponse(robot.getId(), robot.getPosX(), robot.getPosY(), robot.getStatus(), robot.getBattery());
    }
}
