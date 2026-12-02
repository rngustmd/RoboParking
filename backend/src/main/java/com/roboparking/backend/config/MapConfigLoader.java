package com.roboparking.backend.config;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;
import tools.jackson.databind.ObjectMapper;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;

/**
 * config/map.json 을 읽어 MapConfig 로 만든다.
 * 실행 위치(RoboParking 폴더 또는 backend 폴더)에 따라 경로가 달라서 후보를 차례로 찾는다.
 * 경로를 직접 정하려면 application.properties 에 roboparking.map-path=... 를 넣는다.
 */
@Component
public class MapConfigLoader {

    private final ObjectMapper objectMapper;
    private final String configuredPath;
    private MapConfig cached;

    public MapConfigLoader(ObjectMapper objectMapper,
                           @Value("${roboparking.map-path:}") String configuredPath) {
        this.objectMapper = objectMapper;
        this.configuredPath = configuredPath;
    }

    public synchronized MapConfig get() {
        if (cached == null) {
            Path path = findMapFile();
            cached = objectMapper.readValue(path.toFile(), MapConfig.class);
        }
        return cached;
    }

    private Path findMapFile() {
        List<String> candidates = new ArrayList<>();
        if (!configuredPath.isBlank()) {
            candidates.add(configuredPath);
        }
        candidates.add("config/map.json");
        candidates.add("../config/map.json");

        for (String candidate : candidates) {
            Path path = Path.of(candidate).toAbsolutePath().normalize();
            if (Files.exists(path)) {
                return path;
            }
        }
        throw new IllegalStateException("map.json 을 찾을 수 없습니다. 찾아본 경로: " + candidates
                + " (현재 실행 위치: " + Path.of("").toAbsolutePath() + ")");
    }
}
