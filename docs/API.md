# RoboParking API 명세 (1단계 초안)

JSON 필드는 세 프로그램 모두 **camelCase**. 좌표는 `x`, `y` 따로. 시각은 시뮬레이션 시각을 ISO 문자열로 (`2026-11-26T07:31:05`). 상태값은 docs/ERD.md의 enum 이름 그대로.

## 전체 흐름

```mermaid
sequenceDiagram
    participant SIM as Python 시뮬레이터
    participant SP as Spring
    participant EN as Python 관제 엔진
    participant APP as Flutter 앱

    SIM->>SP: POST /api/simulations (실행 시작)
    SP->>EN: POST /runs (엔진 초기화)
    loop 시뮬레이션 시간 진행
        SIM->>SP: POST /api/tasks (입주민 입출차 요청)
        SP->>EN: POST /tasks (작업 전달)
        SIM->>EN: POST /tick (로봇 현재 상태)
        EN-->>SIM: 로봇별 명령 (이동·싣기·대기·충전)
        EN->>SP: PUT /api/internal/robots, PATCH /api/internal/tasks/{id}
        SP-->>APP: WebSocket 실시간 상태
    end
    SIM->>SP: POST /api/simulations/{id}/stop
```

- **시뮬레이터 = 현실**: 시계를 돌리고, 입주민 요청을 만들고, 명령대로 로봇을 움직인다 (위치·배터리 계산).
- **엔진 = 두뇌**: 로봇 배정, 칸 예약, 대기·충전 판단. 결과를 Spring에 보고한다.
- **Spring = 기록·창구**: 저장하고, 앱에 보여준다. 판단하지 않는다.
- 1틱 = 로봇 1칸 이동 시간(3초, 시뮬레이션 시각). 60배속이면 실제 0.05초마다 1틱.

## Spring (localhost:8080)

### 앱·시뮬레이터용
| 메서드 | 경로 | 설명 | 호출 |
| --- | --- | --- | --- |
| GET | /api/health | 서버 상태 | 앱 |
| GET | /api/map | 격자 크기, 주차면(상태 포함), 통로, 출입구, 충전소(charger), 충전 대기칸(chargerQueue) | 웹 |
| GET | /api/robots | 로봇 현재 상태 목록 | 앱 |
| GET | /api/vehicles | 차량 목록 (입주민 요청 화면용) | 앱 |
| POST | /api/tasks | 입차·출차 요청 | 시뮬레이터, 앱 |
| GET | /api/tasks?runId=&status=&robotId= | 작업 목록 (작업 로그 화면) | 앱 |
| POST | /api/simulations | 실행 시작 | 시뮬레이터 |
| POST | /api/simulations/{id}/stop | 실행 종료 | 시뮬레이터 |
| GET | /api/simulations | 실행 목록 (최신 먼저, 현재 시뮬레이션 시각 lastSimTime 포함) | 관제 웹 |
| GET | /api/simulations/{id}/stats | 평균 대기·소요 시간, 로봇별 가동률 (3단계) | 앱 |

### 입주민 앱 전용 (/api/residents)
로그인 외에는 헤더 `Authorization: Bearer {token}` 필요. 토큰이 없거나 틀리면 401 `LOGIN_REQUIRED`.

| 메서드 | 경로 | 설명 |
| --- | --- | --- |
| POST | /api/residents/login | 로그인. 아이디 = 호수(101~601), 초기 비밀번호 1234 (BCrypt 저장) |
| GET | /api/residents/me | 내 정보, 내 차 목록(상태, 주차 칸, 최근 작업), 운영 중 여부 |
| POST | /api/residents/me/tasks | 내 차 출차·입차 요청. 요청 시각은 현재 시뮬레이션 시각 |

```json
POST /api/residents/login
요청 { "loginId": "101", "password": "1234" }
응답 { "token": "c0a8...", "residentId": 1, "name": "김민준", "unit": "101동 101호" }
실패 401 { "error": "INVALID_LOGIN", "message": "아이디 또는 비밀번호가 맞지 않습니다" }

GET /api/residents/me
응답 { "name": "김민준", "unit": "101동 101호", "operating": true,
       "vehicles": [ { "id": 1, "plateNumber": "12가3456", "status": "PARKED", "slotId": "P1",
                       "lastTask": { "id": 7, "type": "EXIT", "status": "ASSIGNED", "robotId": "R2", ... } } ] }

POST /api/residents/me/tasks
요청 { "type": "EXIT", "vehicleId": 1 }
응답 201 (작업 응답, POST /api/tasks 와 같음)
실패 403 { "error": "NOT_YOUR_VEHICLE", "message": "본인 차량만 요청할 수 있습니다" }
```

### 엔진 전용 (/api/internal)
| 메서드 | 경로 | 설명 |
| --- | --- | --- |
| PATCH | /api/internal/tasks/{id} | 작업 상태·배정 로봇·결과 지표 갱신 |
| PUT | /api/internal/robots?simTime= | 로봇 상태 일괄 갱신 (매 틱). simTime 은 실행 중인 시뮬레이션의 현재 시각으로 저장 |
| ~~PATCH~~ | ~~/api/internal/slots/{id}~~ | 만들지 않음: 주차면 상태는 작업 보고(ASSIGNED·DONE)를 반영할 때 Spring 이 함께 바꿈 |

### WebSocket: ws://localhost:8080/ws
서버가 앱으로만 보낸다. `type`으로 구분.
```json
{ "type": "ROBOTS", "simTime": "2026-11-26T07:31:05",
  "robots": [ { "id": "R1", "x": 3, "y": 1, "status": "MOVING", "battery": 64 } ] }
{ "type": "TASK", "task": { "id": 12, "status": "DONE", "robotId": "R1" } }
{ "type": "SLOT", "slot": { "id": "P2", "status": "EMPTY", "vehicleId": null } }
```

## 관제 엔진 (localhost:8000)

| 메서드 | 경로 | 설명 | 호출 |
| --- | --- | --- | --- |
| GET | /health | 엔진 상태 | 누구나 |
| POST | /runs | 새 실행으로 초기화 (대기열·예약 비움) | Spring |
| GET | /state | 디버깅용: 엔진이 기억하는 로봇·작업·주차면 상태 | 누구나 |
| POST | /tasks | 새 작업 접수 | Spring |
| POST | /tick | 로봇 상태를 받고 이번 틱 명령을 돌려줌 | 시뮬레이터 |

### POST /runs (Spring → 엔진)
```json
요청 { "runId": 1, "robotCount": 2, "strategy": "NEAREST", "occupiedSlots": ["P1", "P2", "P3", "P4", "P5", "P6"] }
응답 { "runId": 1, "reset": true }
```
- occupiedSlots: 실행 시작 시 차가 있는 칸. 엔진은 이걸로 입차 도착 칸(빈 칸)을 고른다.

## 주요 요청·응답 예시

### POST /api/simulations (시뮬레이터 → Spring)
```json
요청 { "robotCount": 2, "strategy": "NEAREST", "timeScale": 60 }   (strategy, timeScale 생략 시 map.json 값)
응답 201 { "id": 3, "robotCount": 2, "strategy": "NEAREST", "timeScale": 60, "startedAt": "2026-11-26T13:20:00" }
```

### POST /api/tasks (시뮬레이터·앱 → Spring)
```json
요청 { "type": "EXIT", "vehicleId": 4, "requestedAt": "2026-11-26T07:31:05" }
응답 201 { "id": 12, "runId": 3, "type": "EXIT", "status": "WAITING", "vehicleId": 4, "slotId": "P2" }
실패 409 { "error": "VEHICLE_NOT_PARKED", "message": "4번 차량은 주차 중이 아닙니다" }
```
- 출차는 Spring이 차량이 있는 칸을 `slotId`로 채운다. 입차 도착 칸은 엔진이 정한다 (빈 칸 고르기도 판단이므로).

### POST /tasks (Spring → 엔진)
```json
요청 { "taskId": 12, "type": "EXIT", "vehicleId": 4, "slotId": "P2", "requestedAt": "2026-11-26T07:31:05" }
응답 202 { "accepted": true }
```

### POST /tick (시뮬레이터 → 엔진)
```json
요청 { "simTime": "2026-11-26T07:31:08",
       "robots": [ { "id": "R1", "x": 3, "y": 1, "battery": 64, "carrying": false },
                   { "id": "R2", "x": 4, "y": 1, "battery": 21, "carrying": false } ] }
응답 { "commands": [ { "robotId": "R1", "action": "MOVE", "x": 2, "y": 1 },
                     { "robotId": "R2", "action": "CHARGE" } ] }
```
- 응답에는 commands 와 함께 events(이번 틱에 바뀐 작업 상태: ASSIGNED, IN_PROGRESS, DONE + 결과 지표)가 들어 있다. Spring 보고 연결 전까지 확인용.
- `action`: `MOVE`(다음 한 칸), `LOAD`, `UNLOAD`, `WAIT`, `CHARGE`, `IDLE`
- 싣기·내리기는 각 10초 = 4틱 동안 LOAD / UNLOAD 를 보낸다 (1틱 3초 기준, 올림)
- 다음 칸에 다른 로봇이 있거나 이번 틱에 다른 로봇이 들어가기로 한 칸이면 엔진은 `WAIT`을 주고 해당 작업의 대기 횟수를 1 올린다.
  2틱 넘게 막히면 우선순위가 낮은 로봇은 옆 차선으로 돌아간다 (이때 MOVE 명령에 `"detour": true` 가 붙음, 시뮬레이터는 무시해도 됨).
- `battery`는 충전하면 틱마다 0.25%씩 올라 소수가 될 수 있다. Spring 보고 때는 정수로 내림.
- 작업이 없는 로봇은 충전소로 돌아간다: 충전소 로봇은 100%까지 `CHARGE`, 충전소가 차 있으면 충전 대기칸으로 가서 `IDLE`.
  충전소 로봇이 100%이고 대기칸 로봇이 90% 미만이면 자리를 바꾼다 (충전 교대). 충전 중이어도 배터리 30% 이상이면 새 작업에 배정될 수 있다.

### PATCH /api/internal/tasks/{id} (엔진 → Spring)
```json
{ "status": "DONE", "robotId": "R1", "slotId": "P2",
  "startedAt": "2026-11-26T07:31:08", "completedAt": "2026-11-26T07:31:20",
  "moveCells": 2, "durationSec": 15, "waitCount": 0, "batteryAfter": 64 }
```
- 보낸 필드만 바꾼다. 배정 시점에는 `status: ASSIGNED`, `robotId`만 보낸다.

## 에러 응답 공통 형식
```json
{ "error": "에러코드_대문자", "message": "사람이 읽는 설명" }
```
| 상태 코드 | 쓰는 경우 |
| --- | --- |
| 400 | 필드 누락·형식 오류 |
| 404 | 없는 차량·작업·실행 |
| 409 | 상태가 맞지 않음 (주차 안 된 차 출차, 실행 중이 아닌데 요청 등) |

| error 코드 | 상태 | 언제 |
| --- | --- | --- |
| INVALID_REQUEST | 400 | 필수 값 누락, 범위 오류 (@Valid) |
| INVALID_JSON | 400 | JSON 형식 오류, 없는 enum 값 |
| INVALID_TASK_TYPE | 400 | API로 CHARGE 작업 요청 |
| TOO_MANY_ROBOTS | 400 | robotCount가 로봇 수보다 많음 |
| VEHICLE_NOT_FOUND | 404 | 없는 차량 |
| SIMULATION_NOT_FOUND | 404 | 없는 실행 |
| INVALID_LOGIN | 401 | 아이디·비밀번호 불일치 |
| LOGIN_REQUIRED | 401 | 토큰 없음·만료 |
| NOT_YOUR_VEHICLE | 403 | 다른 세대 차량 요청 |
| NO_RUNNING_SIMULATION | 409 | 실행 중인 시뮬레이션 없이 작업 요청 |
| SIMULATION_ALREADY_RUNNING | 409 | 이미 실행 중인데 시작 |
| SIMULATION_ALREADY_ENDED | 409 | 이미 끝난 실행을 종료 |
| TASK_ALREADY_EXISTS | 409 | 같은 실행에서 같은 차량의 작업이 아직 진행 중 |
| VEHICLE_NOT_PARKED | 409 | 주차 중이 아닌 차를 출차 |
| VEHICLE_NOT_OUT | 409 | 외출 중이 아닌 차를 입차 |

## 1단계에서 미루는 것
- 시뮬레이션 제어 화면(앱에서 시작·정지): 1단계는 시뮬레이터 명령어로 시작
- /api/simulations/{id}/stats: 3단계
- 인증·로그인: 하지 않음
