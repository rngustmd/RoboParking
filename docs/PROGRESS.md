# 작업 기록

## 2026-12-02 | 1단계: 엔티티·초기 데이터·조회 API (실행 확인 전)

**한 일**
- 엔티티 6개 (Resident, Vehicle, ParkingSlot, Robot, SimulationRun, Task)와 상태 enum 6개 작성 (docs/ERD.md 기준)
- Repository 6개
- MapConfigLoader: config/map.json을 읽음 (RoboParking 폴더·backend 폴더 어디서 실행해도 찾음)
- DataInitializer: 서버 시작 시 로봇 2대, 주차면 6칸, 가상 입주민 6명·차량 6대 생성, 차량을 P1~P6에 주차. 이미 있으면 건너뜀
- 조회 API: GET /api/map, GET /api/robots, GET /api/vehicles (응답은 DTO record)

**바뀐 파일**
- backend/.../domain/*, repository/*, config/MapConfig.java, config/MapConfigLoader.java
- backend/.../init/DataInitializer.java, dto/*, controller/MapController·RobotController·VehicleController

**문제와 해결**
- 아직 실행 확인 전 (컴파일 에러가 나면 여기에 기록)
- 입출차 시각은 고정값으로 넣고, 매일의 흔들림(±분)은 시뮬레이터가 붙이기로 함

**다음 할 일**
- 서버 실행 후 /api/map, /api/robots, /api/vehicles 확인
- 입출차 요청 API (POST /api/tasks), 시뮬레이션 시작·종료 API

## 2026-11-26 | 시뮬레이션 수치·ERD·API 명세 확정 (1단계 준비)

**한 일**
- map.json 수치 확정: 1칸 3초, 싣기·내리기 10초, 배터리 1칸당 1%(빈 차)·2%(차 실음), 충전 분당 5%, 최소 배터리 30%, 60배속, 입주민 6세대
- docs/ERD.md 작성: Resident, Vehicle, ParkingSlot, Robot, SimulationRun, Task
- docs/API.md 작성: 시뮬레이터·Spring·엔진·앱 사이 요청 흐름과 필드

**바뀐 파일**
- config/map.json, docs/ERD.md, docs/API.md, CLAUDE.md

**문제와 해결**
- 기획서의 TaskLog 테이블을 Task에 합침 (작업 1건 = 로그 1줄이라 1:1 테이블은 중복)
- 입차 요청 두 건이 같은 칸을 잡지 않도록 ParkingSlot에 RESERVED 상태 추가
- 엔진과 시뮬레이터 통신은 틱 방식으로 결정: 시뮬레이터가 매 틱 로봇 상태를 보내고 엔진이 명령을 돌려줌

**다음 할 일**
- Spring 엔티티·Repository 작성, 서버 시작 시 map.json으로 주차면·로봇 채우기
- 입주민·차량 가상 데이터 생성

## 2026-11-26 | Flutter 앱 생성 및 서버 연결 화면

**한 일**
- `flutter create app`으로 Flutter 프로젝트 생성
- 버튼을 누르면 Spring /api/health를 호출해 결과를 보여주는 확인 화면 작성
- 실행 환경별 서버 주소 분리 (에뮬레이터 10.0.2.2, 웹·윈도우 localhost)
- http 패키지 추가, 안드로이드 인터넷 권한·http 통신 허용

**바뀐 파일**
- app/lib/main.dart, app/lib/api_config.dart, app/test/widget_test.dart
- app/pubspec.yaml, app/android/app/src/main/AndroidManifest.xml

**문제와 해결**
- `flutter create` 중 패키지 받기(Resolving dependencies)가 6분 넘게 멈춤 → Ctrl+C 후 app 폴더에서 `flutter pub get`을 다시 실행해 해결
- Spring·Python 엔진 연결은 check_connection.py로 둘 다 OK 확인

**다음 할 일**
- 에뮬레이터에서 앱 실행 후 서버 연결 확인 버튼 테스트
- 시뮬레이션 수치(map.json) 확정, ERD·API 명세 작성 → 1단계 시작

## 2026-11-26 | 환경 구성 및 프로젝트 뼈대

**한 일**
- 폴더 구조 생성 (backend, engine, simulator, config, docs), GitHub 레포 연결
- Spring Boot 4.1.3 프로젝트 생성 (Web, JPA, MySQL, Lombok, WebSocket, Validation, DevTools)
- Spring /api/health, CORS 설정, application-example.properties 추가
- FastAPI 엔진 /health, 연결 확인 스크립트, map.json 초안(주차면 6칸, 로봇 2대) 추가
- CLAUDE.md 작업 규칙 작성

**바뀐 파일**
- backend/.../controller/HealthController.java, backend/.../config/WebConfig.java
- backend/src/main/resources/application-example.properties
- engine/main.py, simulator/check_connection.py, requirements.txt, config/map.json
- CLAUDE.md, README.md, .gitignore

**문제와 해결**
- 없음

**다음 할 일**
- Spring 실행 후 localhost:8080/api/health 확인
- 가상환경 만들고 엔진 실행, check_connection.py로 연결 확인
- `flutter create app` 후 앱에서 /api/health 호출
