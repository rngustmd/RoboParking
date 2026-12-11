package com.roboparking.backend.service;

import com.roboparking.backend.config.MapConfig;
import com.roboparking.backend.config.MapConfigLoader;
import com.roboparking.backend.domain.*;
import com.roboparking.backend.repository.ParkingSlotRepository;
import com.roboparking.backend.repository.RobotRepository;
import com.roboparking.backend.repository.VehicleRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;

/**
 * 실행을 시작할 때마다 주차장을 같은 시작 상태로 되돌린다.
 * (배정 방식·로봇 대수를 공정하게 비교하려면 매번 같은 조건에서 출발해야 하므로)
 * - 로봇: map.json 시작 위치, 배터리 100%, 대기
 * - 차량: id 순서대로 P1, P2... 에 주차
 */
@Service
@RequiredArgsConstructor
public class WorldResetService {

    private final MapConfigLoader mapConfigLoader;
    private final RobotRepository robotRepository;
    private final ParkingSlotRepository slotRepository;
    private final VehicleRepository vehicleRepository;

    /** 초기화 후 차가 있는 칸 id 목록을 돌려준다 (엔진에 전달용) */
    @Transactional
    public List<String> reset() {
        MapConfig map = mapConfigLoader.get();

        List<Robot> robots = robotRepository.findAllByOrderByIdAsc();
        List<List<Integer>> starts = map.robot().startPositions();
        for (int i = 0; i < robots.size(); i++) {
            List<Integer> pos = i < starts.size() ? starts.get(i) : map.charger();
            robots.get(i).updateState(pos.get(0), pos.get(1), RobotStatus.IDLE, 100);
        }

        // 먼저 모든 칸을 비우고 DB에 반영한 뒤 다시 주차한다
        // (한 번에 바꾸면 "차량 1대는 칸 1개" 유니크 제약에 순간적으로 걸릴 수 있음)
        List<ParkingSlot> slots = slotRepository.findAllByOrderByIdAsc();
        slots.forEach(ParkingSlot::clear);
        slotRepository.saveAllAndFlush(slots);

        List<Vehicle> vehicles = vehicleRepository.findAllByOrderByIdAsc();
        for (int i = 0; i < vehicles.size(); i++) {
            Vehicle vehicle = vehicles.get(i);
            if (i < slots.size()) {
                slots.get(i).park(vehicle);
                vehicle.changeStatus(VehicleStatus.PARKED);
            } else {
                vehicle.changeStatus(VehicleStatus.OUT);
            }
        }
        return slots.stream().filter(s -> s.getStatus() == SlotStatus.OCCUPIED).map(ParkingSlot::getId).toList();
    }
}
