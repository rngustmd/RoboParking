package com.roboparking.backend.init;

import com.roboparking.backend.config.MapConfig;
import com.roboparking.backend.config.MapConfigLoader;
import com.roboparking.backend.domain.*;
import com.roboparking.backend.repository.ParkingSlotRepository;
import com.roboparking.backend.repository.ResidentRepository;
import com.roboparking.backend.repository.RobotRepository;
import com.roboparking.backend.repository.VehicleRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

import java.time.Duration;
import java.time.LocalTime;
import java.util.List;

/**
 * 서버가 켜질 때 기본 데이터를 채운다.
 * 이미 데이터가 있으면 건너뛰므로 서버를 여러 번 켜도 중복으로 들어가지 않는다.
 * 순서: 로봇 → 주차면 → 입주민·차량 (차량을 빈 칸에 주차) → 입주민 로그인 정보
 * 입주민 앱 로그인: 아이디 = 호수 (101, 201, ... 601), 비밀번호 = 1234
 */
@Slf4j
@Component
@RequiredArgsConstructor
public class DataInitializer implements ApplicationRunner {

    // 가상 데이터 (실존 인물·차량과 무관)
    private static final List<String> NAMES = List.of("김민준", "이서연", "박도윤", "최지우", "정하준", "강수아");
    private static final List<String> PLATES = List.of("12가3456", "34나5678", "56다7890", "78라1234", "90마5678", "23바9012");

    private final MapConfigLoader mapConfigLoader;
    private final RobotRepository robotRepository;
    private final ParkingSlotRepository slotRepository;
    private final ResidentRepository residentRepository;
    private final VehicleRepository vehicleRepository;
    private final PasswordEncoder passwordEncoder;

    /** 가상 입주민 공통 초기 비밀번호 (개발용) */
    private static final String DEFAULT_PASSWORD = "1234";

    @Override
    @Transactional
    public void run(ApplicationArguments args) {
        MapConfig map = mapConfigLoader.get();
        initRobots(map);
        initSlots(map);
        initResidentsAndVehicles(map);
        initLogins();
    }

    /** 로그인 정보가 없는 입주민에게 아이디(호수)와 초기 비밀번호를 준다. 이미 있으면 건너뜀. */
    private void initLogins() {
        List<Resident> residents = residentRepository.findAllByOrderByIdAsc();
        int created = 0;
        for (int i = 0; i < residents.size(); i++) {
            Resident resident = residents.get(i);
            if (resident.getLoginId() == null) {
                resident.setLogin((i + 1) + "01", passwordEncoder.encode(DEFAULT_PASSWORD));
                created++;
            }
        }
        if (created > 0) {
            log.info("입주민 로그인 정보 {}명 생성 (아이디 = 호수, 비밀번호 = {})", created, DEFAULT_PASSWORD);
        }
    }

    private void initRobots(MapConfig map) {
        if (robotRepository.count() > 0) {
            return;
        }
        MapConfig.RobotDef def = map.robot();
        for (int i = 0; i < def.count(); i++) {
            // 시작 위치가 대수보다 적으면 충전소에서 시작
            List<Integer> pos = i < def.startPositions().size() ? def.startPositions().get(i) : map.charger();
            robotRepository.save(new Robot("R" + (i + 1), pos.get(0), pos.get(1), 100));
        }
        log.info("로봇 {}대 생성", def.count());
    }

    private void initSlots(MapConfig map) {
        if (slotRepository.count() > 0) {
            // 이미 있으면 좌표만 map.json 에 맞춘다 (맵 구조를 바꿨을 때 DB 에도 반영)
            List<ParkingSlot> slots = slotRepository.findAllByOrderByIdAsc();
            for (MapConfig.SlotDef def : map.slots()) {
                slots.stream().filter(s -> s.getId().equals(def.id())).findFirst()
                        .ifPresent(s -> s.moveTo(def.pos().get(0), def.pos().get(1)));
            }
            slotRepository.saveAll(slots);
            return;
        }
        for (MapConfig.SlotDef def : map.slots()) {
            slotRepository.save(new ParkingSlot(def.id(), def.pos().get(0), def.pos().get(1)));
        }
        log.info("주차면 {}칸 생성", map.slots().size());
    }

    private void initResidentsAndVehicles(MapConfig map) {
        if (residentRepository.count() > 0) {
            return;
        }
        MapConfig.ResidentsDef def = map.residents();
        int households = def.households();
        List<ParkingSlot> emptySlots = slotRepository.findAllByOrderByIdAsc().stream()
                .filter(slot -> slot.getStatus() == SlotStatus.EMPTY)
                .toList();

        int vehicleIndex = 0;
        for (int i = 0; i < households; i++) {
            String name = NAMES.get(i % NAMES.size()) + (i >= NAMES.size() ? (i / NAMES.size() + 1) : "");
            String unit = "101동 " + (i + 1) + "01호";
            // 출퇴근 시각은 정해 둔 시간대 안에서 고르게 나눈다 (매일의 흔들림은 시뮬레이터가 붙임)
            LocalTime exitTime = spread(def.morningExit(), i, households);
            LocalTime entryTime = spread(def.eveningEntry(), i, households);
            Resident resident = residentRepository.save(new Resident(name, unit, exitTime, entryTime));

            for (int v = 0; v < def.vehiclesPerHousehold(); v++) {
                String plate = vehicleIndex < PLATES.size() ? PLATES.get(vehicleIndex) : String.format("99하%04d", vehicleIndex);
                // 하루 시작(자정)에는 모두 주차 중. 빈 칸이 모자라면 외출 상태로 둔다.
                boolean hasSlot = vehicleIndex < emptySlots.size();
                Vehicle vehicle = vehicleRepository.save(
                        new Vehicle(plate, resident, hasSlot ? VehicleStatus.PARKED : VehicleStatus.OUT));
                if (hasSlot) {
                    emptySlots.get(vehicleIndex).park(vehicle);
                }
                vehicleIndex++;
            }
        }
        log.info("입주민 {}명, 차량 {}대 생성", households, vehicleIndex);
    }

    /** from~to 구간을 total 개로 고르게 나눈 index 번째 시각 */
    private LocalTime spread(MapConfig.TimeRange range, int index, int total) {
        LocalTime from = LocalTime.parse(range.from());
        LocalTime to = LocalTime.parse(range.to());
        if (total <= 1) {
            return from;
        }
        long minutes = Duration.between(from, to).toMinutes();
        return from.plusMinutes(minutes * index / (total - 1));
    }
}
