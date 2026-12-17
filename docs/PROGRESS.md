# 작업 기록

## 2026-12-17 | 3단계: 배정 방식 비교 실험

**한 일**
- 엔진: 배정 방식 3개 (_score) — NEAREST(가까운 로봇), BATTERY(배터리 우선), CONGESTION(혼잡 회피: 거리 + 다른 로봇과 겹치는 칸 × 3)
  - 시뮬레이터에서 `--strategy BATTERY` 처럼 고르면 Spring → 엔진으로 전달됨
- simulator/experiment.py: Spring 없이 엔진만 돌려 1,800번 비교 (방식 3 × 로봇 1·2대 × 상황 3 × 100일), CSV·그래프 저장
- 결과 정리: docs/EXPERIMENT.md

**결과 요약**
- 로봇 2대는 1대보다 요청이 몰릴 때 평균 소요 56%(몰림)·51%(동시) 감소
- 배터리 우선: 평균 소요 약 4% 늘지만 하루 최저 배터리 평소 41% → 52%, 몰림 24% → 31%
- 혼잡 회피: 로봇 2대에서는 고를 기회가 거의 없어 가까운 로봇과 같음 (큰 주차장에서 다시 비교할 대상)
- 1,800번 모두 충돌 0, 전부 완료

**바뀐 파일**
- engine/controller.py, simulator/experiment.py (새로 만듦), simulator/results/, docs/EXPERIMENT.md, docs/images/exp_*.png

## 2026-12-17 | 충돌 방지: 앞 칸 감지·양보·우회, 통로 2차선

**한 일**
- 맵: 통로를 2차선으로 (y=1, y=2 두 줄). 아래 주차면 P4~P6 을 y=3 으로 내림. 크기 5×4 그대로
- 엔진: 로봇이 앞 칸을 보고 움직임 (_move)
  - 앞 칸에 로봇이 있거나 이번 틱에 다른 로봇이 들어가기로 한 칸이면 멈춤 → 비키면 진행
  - 2틱 넘게 막히면 우선순위 낮은 로봇이 다른 로봇·상대 경로를 피해 옆 차선으로 돌아감, 4틱 넘으면 누구든 비켜 남
  - 우선순위: 막다른 칸에서 나가는 로봇 > 차 싣고 있는 로봇 > 빈 로봇 > 복귀 중인 로봇
  - 매 틱 우선순위 순서로 명령을 정함 (먼저 정한 로봇이 칸을 먼저 차지)
- 충전 교대도 같은 양보 규칙으로 처리 (따로 있던 비켜 나기 코드 삭제)
- Spring: 서버를 켤 때 주차면 좌표를 map.json 에 맞춤 (맵 구조를 바꿔도 DB 에 반영)
- 캡처 스크립트: 해결 후 장면(멈춤 → 우회) 촬영 추가

**바뀐 파일**
- config/map.json, engine/controller.py·grid.py, simulator/capture_screens.py
- backend: domain/ParkingSlot, init/DataInitializer
- docs/TROUBLESHOOTING.md, docs/API.md

**문제와 해결**
- 한 대씩만 움직이게 하는 방법은 고효율 목표와 맞지 않아 제외 → 앞 칸 감지 + 2차선 우회로 결정
- 출입구 안 로봇과 앞 칸 로봇이 서로 기다리기만 함 → 막다른 칸에서 나가는 로봇 우선
- 비켜 주는 로봇이 상대가 갈 칸으로 물러남 → 비킬 때 상대 예정 경로를 피함
- 확인: 720가지 상황(출차 2건 조합 390, 입차+출차 130, 혼잡한 하루 200) 충돌 0, 교착 0. 충전 교대·하루 실행 정상

## 2026-12-11 | 충전소 복귀·충전 대기칸·충전 교대

**한 일**
- 작업을 마친 로봇이 제자리에 서 있던 문제 → 충전소로 복귀해서 충전하도록 바꿈
- 충전소는 1칸 그대로 두고, 옆 (4,2) 에 충전 대기칸(chargerQueue)을 추가. 로봇 시작 위치도 충전소·대기칸으로
- 엔진 규칙
  - 작업 없는 로봇마다 돌아갈 자리를 정함: 그 자리에 서 있는 로봇 우선 → 충전소가 비면 대기칸 로봇이 올라감 → 나머지는 배터리 낮은 순
  - 충전소에서는 100% 까지 CHARGE (분당 5% = 틱당 0.25%), 대기칸에서는 순서 대기
  - 충전 교대: 충전소 로봇이 100% 이고 대기칸 로봇이 90% 미만이면 자리를 바꿈
  - 충전 중이어도 배터리 30% 이상이면 새 작업에 배정 가능
- Spring 지도 API 에 chargerQueue 추가, 관제 웹에 충전 대기칸·충전 중(초록) 표시

**바뀐 파일**
- config/map.json, engine/controller.py·grid.py·main.py·reporter.py, simulator/run.py
- backend: config/MapConfig, dto/MapResponse, controller/MapController
- web/src/components/ControlMap.jsx, web/src/App.css, docs/API.md

**문제와 해결**
- 충전이 끝난 로봇이 충전소를 계속 차지해서, 배터리가 낮은 로봇은 대기칸에서 충전을 못 함 → 충전 교대 규칙 추가
- 교대할 때 두 로봇이 서로의 칸으로 바로 가려 하면 마주 보고 막힘 → 충전소 로봇이 먼저 통로로 비켜 났다가 대기칸으로 감
- 교대 기준을 100% 로 두면 대기칸으로 가며 배터리가 조금 줄어 둘이 계속 자리를 바꿈 → 기준을 90% 로 여유를 둠
- 배터리가 0.25% 씩 올라 소수가 됨 → 엔진은 소수로 받고, Spring 에는 정수로 보고
- 확인: 엔진 단독 테스트 (출차 6건 + 입차 6건) → 12/12 완료, 로봇 겹침 0번, 교대 정상, 끝나면 둘 다 쉬는 상태로 멈춤

## 2026-12-11 | 역할 분리: React 관제 웹 + Flutter 입주민 앱 (로그인)

**한 일**
- 결정: 관제 화면은 관리자용 웹(React), Flutter 앱은 차량 주인(입주민)이 입출차를 요청하는 앱으로 나눔. 실제 서비스 구조(관제실 큰 화면 / 입주민 폰)와 같게
- Spring: 입주민 로그인 (아이디 = 호수, 비밀번호 BCrypt, spring-security-crypto 만 사용), 로그인 시 토큰 발급 → Authorization: Bearer 토큰
  - POST /api/residents/login, GET /api/residents/me (내 차 상태 + 최근 작업 + 운영 중 여부), POST /api/residents/me/tasks (본인 차량만, 아니면 403)
  - 엔진이 매 틱 보내는 시뮬레이션 시각을 실행에 저장(lastSimTime) → 앱 요청의 요청 시각으로 사용
- 엔진: 로봇 보고에 simTime 포함
- 시뮬레이터: --manual (자동 요청 없이 시계만 돌림, 앱 요청만 처리)
- web/ (React + Vite + axios): 관제 지도(격자·주차면 상태·로봇), 로봇 배터리, 작업 로그 표 + 요약, 상단에 실행 번호·현재 시뮬레이션 시각. 0.5초/2초 폴링
- app/ (Flutter): 로그인 화면, 내 차 화면(주차 칸, 출차·입차 버튼, 진행 상황: 배정 대기 → 로봇 배정 → 완료). 2초 폴링
- 앱에 있던 관제 화면 파일 2개 삭제 (웹으로 옮김)

**바뀐 파일**
- backend: domain/Resident·SimulationRun, config/PasswordConfig, dto/Login*·Me*·MyVehicle*·ResidentTaskRequest·SimulationResponse, service/ResidentService·TaskService·RobotService, controller/ResidentController·InternalController, repository/Resident·Vehicle·TaskRepository, init/DataInitializer, build.gradle
- engine/reporter.py, engine/main.py, simulator/run.py
- web/ 전체 (새로 만듦), app/lib 전체, app/test/widget_test.dart, README.md, CLAUDE.md, docs/API.md

**문제와 해결**
- 앱 요청은 실제 시각에 들어오지만 작업 기록은 시뮬레이션 시각이라 소요 시간이 어긋남 → 엔진 보고 때 시뮬레이션 시각을 Spring 에 저장해 앱 요청의 요청 시각으로 사용
- Spring Security 전체를 넣으면 모든 API에 로그인이 걸리므로 암호화 모듈(spring-security-crypto)만 추가
- React 관제 웹은 작업 환경에서 npm install + vite build 로 빌드 확인
- Spring 실행 시 `NoClassDefFoundError: PasswordEncoder`, VS Code ▷ 는 `Build failed` → 원인: 빌드 주체가 둘(Gradle / VS Code 자바 확장)인데, VS Code 가 build.gradle 변경(spring-security-crypto 추가)을 다시 불러오지 못함.
  ① Gradle wrapper 를 신뢰하지 않은 상태라 VS Code 가 Gradle 을 실행하지 못했고 ② VS Code 가 Flutter 의 app/android 까지 Gradle 프로젝트로 잡아서 `Gradle: Build Error`(Android SDK 경로 없음)가 계속 남
  → .vscode/settings.json 에 wrapper 체크섬 신뢰(java.imports.gradle.wrapper.checksums), build.gradle 변경 시 자동 동기화(java.configuration.updateBuildConfiguration: automatic), app·web·venv 를 자바 프로젝트에서 제외(java.import.exclusions) → Java Projects > Clean Workspace 로 다시 불러와 해결
  → 확인: 틀린 비밀번호 401 INVALID_LOGIN, 101/1234 로그인, 토큰 없이 401 LOGIN_REQUIRED, 남의 차 요청 403 NOT_YOUR_VEHICLE

**다음 할 일**
- 실행 확인: Spring 재시작(새 의존성) → 로그인 → 앱에서 출차 요청 → 관제 웹에서 로봇 이동 확인
- 화면 캡처 (관제 웹, 입주민 앱) → 포트폴리오
- 2단계: 칸 예약(충돌 방지), 충전 규칙

## 2026-12-11 | 1단계: 시뮬레이터, 하루치 자동 실행 성공

**한 일**
- simulator/run.py: Spring 에 실행 시작 → 차량 출퇴근 시각 ±10분(시드 고정)으로 하루 일정(출차 6, 입차 6) → 3초 단위로 요청 전송·/tick·로봇 이동·배터리 계산 → 끝나면 종료, 작업 로그 표 출력, simulator/logs/run_번호.csv 저장
- 로봇이 모두 쉬고 남은 작업도 없으면 다음 요청 시각으로 건너뜀 (하루치가 --fast 로 수십 초)
- 남은 작업을 맡을 로봇이 100틱 동안 없으면 멈추고 배터리 상태를 출력 (1단계엔 충전이 없어서)
- 시작 전에 Spring·엔진이 켜져 있는지 확인
- 차량 목록 API 에 입주민 출퇴근 기준 시각(exitTime, entryTime) 추가

**바뀐 파일**
- simulator/run.py, backend/.../dto/VehicleResponse.java, .gitignore (simulator/logs/ 제외)

**결과 (실행 4번, 로봇 2대, 배정 A NEAREST, 시드 42)**
- 12/12건 완료, 평균 소요 46.2초, 평균 대기 0회
- R1: 7건 (아침 출차 5건 연속), 마지막 배터리 28% / R2: 5건, 마지막 배터리 15%

**문제와 해결**
- 첫 실행에서 ConnectionRefusedError (localhost:8000) → 엔진이 꺼져 있었음. 서버마다 터미널을 따로 쓰기 (Spring / 엔진 / 시뮬레이터), 시뮬레이터 시작 전 서버 확인 추가
- 발견: 가장 가까운 로봇 방식은 출차를 마치고 출입구 근처에 있는 로봇에게 다음 작업이 계속 몰림 → 일이 한쪽으로 쏠리고, 충전이 없어 배터리가 기준(30%) 아래로 떨어짐. 2단계 충전 규칙, 3단계 배정 B(배터리 고려)로 개선할 근거
- 요청 간격이 넓어 대기 0회 → 무사고·대기 비교를 하려면 출근 시간대를 좁히거나 차량을 늘린 시나리오가 필요 (3단계)

**다음 할 일**
- 앱: 관제 지도(격자·로봇 위치), 작업 로그 화면 → 1단계 완료

## 2026-12-11 | 1단계: Spring ↔ 관제 엔진 연결

**한 일**
- Spring → 엔진: 시뮬레이션 시작 시 POST /runs (차 있는 칸 목록 포함), 입출차 요청 시 POST /tasks (EngineClient, RestClient 사용)
- 엔진 → Spring: 매 틱 후 작업 상태 변화를 PATCH /api/internal/tasks/{id}, 로봇 위치·상태를 PUT /api/internal/robots 로 보고 (engine/reporter.py)
- 보고 반영 (TaskService.applyReport): 배정 로봇 기록, 입차 도착 칸 예약, 완료 시 출차는 칸 비우고 차량 OUT / 입차는 칸에 주차, 소요 시간 = 완료 - 요청
- 실행 시작마다 주차장 초기화 (WorldResetService): 로봇 시작 위치·배터리 100%, 차량 P1~P6 → 배정 방식·로봇 대수를 같은 조건에서 비교하기 위해
- 실행 종료 시 끝나지 않은 작업은 FAILED (사유: 시뮬레이션 종료)

**바뀐 파일**
- backend/.../client/EngineClient, controller/InternalController, service/WorldResetService·RobotService·SimulationService·TaskService
- backend/.../domain/Task (상태 변경 메서드), dto/TaskReportRequest·RobotReportRequest, repository/TaskRepository·VehicleRepository
- engine/reporter.py, engine/main.py

**문제와 해결**
- 엔진이나 Spring 이 꺼져 있어도 상대가 멈추지 않도록 호출 실패는 경고 로그만 남김 (1단계 기준)
- 실행 초기화 때 칸을 비우고 다시 주차를 한 번에 하면 "차량 1대는 칸 1개" 유니크 제약에 순간적으로 걸릴 수 있어서, 먼저 비우고 DB 반영(flush) 후 다시 주차
- 연결 테스트 (브라우저에서 시뮬레이터 역할을 대신해 /tick 반복): 실행 2 시작 → 출차 요청(12가3456, P1) → 엔진이 R2 배정 → 18틱 만에 완료
  → Spring DB: 작업 DONE, 이동 10칸, 소요 54초, 대기 0회, 완료 배터리 84% / P1 EMPTY / 차량 OUT
- 마지막 틱 명령이 UNLOAD 라서 완료 직후 로봇 상태가 LOADING 으로 남음 → 다음 틱에 IDLE 로 바뀌므로 정상 (시뮬레이터가 계속 틱을 보내면 해결)

**다음 할 일**
- 시뮬레이터: 시계(60배속), 입주민 출퇴근 패턴으로 요청 발생, /tick 호출, 명령대로 로봇 이동·배터리 계산
- 앱: 관제 지도, 작업 로그 화면

## 2026-12-11 | 1단계: 관제 엔진 (경로 계산, 배정 A, 틱)

**한 일**
- engine/grid.py: 격자와 BFS 최단 경로. 로봇은 통로로만 다니고, 주차면·출입구·충전소는 출발·도착일 때만 들어감
- engine/controller.py: 작업 대기열, 배정 A(대기 작업 순서대로 가장 가까운 빈 로봇), 틱마다 로봇 명령 결정
  - 출차: 차 있는 칸으로 이동 → 싣기 4틱 → 출입구로 이동 → 내리기 4틱 → 완료
  - 입차: 출입구로 이동 → 싣기 → 출입구에서 가장 가까운 빈 칸(예약) → 내리기 → 완료
- engine/main.py: POST /runs, POST /tasks, POST /tick, GET /state(디버깅), GET /health

**바뀐 파일**
- engine/grid.py, engine/controller.py, engine/main.py, docs/API.md

**문제와 해결**
- 판단 로직은 FastAPI 와 분리(controller.py)해서, 서버 없이 가짜 시뮬레이터로 먼저 검증: 출차 2건 + 입차 1건이 23틱에 완료
- 검증 중 확인한 충돌: 14틱에 R1이 출입구에서 싣는 중인데 R2가 같은 칸으로 들어감 → 1단계에는 칸 예약이 없어서 생기는 문제. 2단계(무사고)에서 칸 예약으로 해결할 대상으로 기록
- /docs 에서 /runs → /tasks → /tick → /state 확인: 작업 1이 R2에 배정 (P1까지 R2 4칸, R1 5칸)

**다음 할 일**
- Spring ↔ 엔진 연결: Spring이 실행 시작 시 /runs, 작업 접수 시 /tasks 호출 / 엔진이 events를 /api/internal/** 로 보고
- 시뮬레이터: 시계, 입주민 요청, /tick 호출, 명령대로 로봇 이동·배터리 계산

## 2026-12-08 | 1단계: 시뮬레이션 시작·종료, 입출차 요청 API

**한 일**
- POST /api/simulations (시작), POST /api/simulations/{id}/stop (종료), GET /api/simulations (목록)
- POST /api/tasks (입차·출차 요청, WAITING으로 저장), GET /api/tasks (목록, runId·status·robotId로 거르기)
- 공통 에러 응답: ApiException + GlobalExceptionHandler → { "error", "message" }, 400·404·409
- Service 계층 추가: SimulationService, TaskService (규칙 검사는 전부 서비스에서)

**입출차 요청 검사 규칙**
- 실행 중인 시뮬레이션이 없으면 409 NO_RUNNING_SIMULATION
- 없는 차량 404 VEHICLE_NOT_FOUND
- 같은 실행에서 이 차량의 작업이 아직 안 끝났으면 409 TASK_ALREADY_EXISTS (중복 요청 방지)
- 출차는 주차 중인 차만 (409 VEHICLE_NOT_PARKED), 출발 칸은 차가 있는 칸으로 자동 지정
- 입차는 외출 중인 차만 (409 VEHICLE_NOT_OUT), 도착 칸은 엔진이 정하도록 비워 둠
- 시뮬레이션은 동시에 1개만 (409 SIMULATION_ALREADY_RUNNING)

**바뀐 파일**
- backend/.../exception/*, service/*, controller/SimulationController·TaskController
- backend/.../dto/ErrorResponse·SimulationStartRequest·SimulationResponse·TaskCreateRequest·TaskResponse
- backend/.../repository/SimulationRunRepository·TaskRepository·ParkingSlotRepository, CLAUDE.md

**문제와 해결**
- GET /api/tasks에서 500 에러: `Name for argument of type [java.lang.Long] not specified ... '-parameters' flag` → VS Code 자바 컴파일러가 매개변수 이름을 남기지 않아 @RequestParam이 runId를 못 찾음. @RequestParam(name = "runId"), @PathVariable("id")처럼 이름을 직접 적어 해결, CLAUDE.md 규칙에 추가
- 탈렌드에서 JSON을 주소 뒤에 붙여 보냄 → JSON은 BODY 칸에, 헤더 Content-Type: application/json
- stop 요청 400: 주소에 {id}를 그대로 넣음 → 숫자만 (/api/simulations/1/stop)
- 탈렌드로 14개 요청 테스트 (성공 + 일부러 실패시키는 요청) 모두 기대 결과대로 나옴

**다음 할 일**
- 관제 엔진: /runs, /tasks, /tick, 배정 A(가장 가까운 로봇), 경로 계산
- Spring → 엔진 작업 전달, 엔진 → Spring 보고 API (/api/internal/**)

## 2026-12-02 | 1단계: 엔티티·초기 데이터·조회 API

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
- 첫 실행 때 map.json 읽기에서 실패: `Cannot map null into type int ... batteryPerCellEmpty` → VS Code에 열려 있던 map.json 탭이 확정 전 초안으로 다시 저장되어 있었음. 확정 버전으로 되돌려 해결 (PROGRESS.md도 같은 이유로 두 번 되돌아갔음: 외부에서 바뀐 파일이 열린 탭에 있으면 저장하지 말고 닫기)
- `.\gradlew bootRun`이 80% EXECUTING에서 멈춘 것처럼 보이는 건 정상 (서버가 계속 실행 중이라는 뜻)
- 실행 확인: /api/robots (R1·R2), /api/map (P1~P6 모두 OCCUPIED), /api/vehicles (6대 PARKED, slotId P1~P6) 정상
- 입출차 시각은 고정값으로 넣고, 매일의 흔들림(±분)은 시뮬레이터가 붙이기로 함

**다음 할 일**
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
