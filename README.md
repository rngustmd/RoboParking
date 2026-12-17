![RoboParking](docs/images/cover.png)

# RoboParking

**공동주택 주차 로봇 관제 시스템**: 로봇이 몇 대든 충돌 없이, 빠르게 입출차를 처리합니다.

입주민이 앱으로 출차·입차를 요청하면 관제 엔진이 맡을 로봇을 고르고, 경로를 짜고, 충돌을 피하고, 충전까지 스스로 판단합니다.
물류 창고 AGV 관제의 핵심 문제(작업 배정·동선 충돌·배터리 관리)를 주차 도메인에 적용했습니다.

> 1인 개인 프로젝트 · 기획·설계·개발 · Spring Boot / Python FastAPI / React / Flutter / MySQL

<br>

## 핵심 성과

| | |
|---|---|
| 🛡️ **충돌 0건** | 시뮬레이션 1,800회 + 충돌 재현 조합 720가지에서 충돌·교착 0건 |
| ⚡ **처리 시간 56% 단축** | 요청이 10분 안에 몰릴 때 로봇 2대 운영으로 평균 107초 → 47초 |
| 🔋 **배터리 여유 확보** | 배터리 우선 배정으로 출근 시간대 최저 배터리 24% → 31% (작업 기준 30% 유지) |
| 🔁 **판단과 저장의 분리** | 판단은 관제 엔진만, 웹·앱은 Spring 만 호출 → 배정 방식을 바꿔도 다른 부분은 그대로 |

<br>

## 화면

| 관제 웹: 두 로봇이 동시에 출차 중 | 관제 웹: 작업 후 충전소 복귀·충전 |
|---|---|
| ![](docs/images/web_02_출차중.png) | ![](docs/images/web_03_충전복귀.png) |

- 관제 웹(관리자): 주차장 지도, 로봇 위치·상태·배터리, 작업 로그와 요약 지표 (0.5초마다 갱신)
- 입주민 앱: 로그인(호수), 내 차 상태, 출차·입차 요청, 진행 상황 (배정 대기 → 로봇 배정 → 완료)

<br>

## 시스템 구조

```mermaid
flowchart LR
    App["입주민 앱<br/>Flutter"] -- 입출차 요청 --> Spring
    Web["관제 웹<br/>React"] -- 지도·로봇·로그 조회 --> Spring
    Spring["업무 서버<br/>Spring Boot · JPA · MySQL"] -- 작업 전달 --> Engine
    Engine["관제 엔진<br/>Python FastAPI"] -- 작업 상태·로봇 위치 보고 --> Spring
    Sim["시뮬레이터<br/>Python"] -- 매 틱 로봇 상태 --> Engine
    Engine -- 로봇별 명령 --> Sim
    Sim -- 가상 입주민 요청 --> Spring
```

| 구성 | 역할 |
|---|---|
| 업무 서버 (Spring) | 저장·조회·로그인·창구. 판단은 하지 않음 |
| 관제 엔진 (FastAPI) | **두뇌**: 로봇 배정, 경로(BFS), 충돌 방지, 충전 판단 |
| 시뮬레이터 | **현실 세계**: 시계, 출퇴근 일정(가상 입주민), 로봇 이동·배터리 |
| 관제 웹 / 입주민 앱 | Spring 만 호출 |

- 1틱 = 3초 = 한 칸 이동. 싣기·내리기 각 10초, 빈 이동 1칸 1%, 차 싣고 1칸 2%, 충전 분당 5%
- 맵·로봇·시간 설정은 모두 `config/map.json` 하나에서 관리

<br>

## 핵심 기능

**1. 작업 배정**: 실행할 때 배정 방식 선택
- 가까운 로봇 / 배터리 우선 / 혼잡 회피(거리 + 다른 로봇과 겹치는 칸)
- 입차는 출입구에서 가장 가까운 빈 칸을 골라 미리 예약 (다른 입차가 같은 칸을 잡지 못하게)

**2. 충돌 방지**: 로봇이 앞 칸을 보고 움직임 (물류 AGV·로봇청소기의 장애물 감지 방식)
- 앞 칸에 로봇이 있으면 멈춤 → 비키면 진행 → 2틱(6초) 넘게 막히면 옆 차선으로 우회
- 양보 순서: 막다른 칸에서 나가는 로봇 > 차 싣고 있는 로봇 > 빈 로봇 > 복귀 중인 로봇
- 매 틱 우선순위 순서로 명령을 정해서, 같은 칸 진입·서로 자리 바꿈이 구조적으로 불가능

**3. 충전 관리**
- 작업을 마치면 충전소로 복귀해 충전, 충전소가 차 있으면 옆 대기칸에서 순서 대기
- 충전 교대: 충전소 로봇이 100%이고 대기칸 로봇이 90% 미만이면 자리를 바꿈
- 배터리 30% 미만인 로봇은 작업을 맡지 않음

<br>

## 트러블슈팅: 로봇끼리 충돌

경로를 로봇마다 따로 계산해서, 두 로봇이 **같은 칸에 들어가거나** 마주 오다 **서로를 뚫고 지나가는** 문제가 출차 2건 조합의 대부분에서 재현됐습니다.

| 해결 전: 같은 칸에 두 로봇 | 해결 후: R2 가 멈췄다가 아래 차선으로 비켜 줌 |
|---|---|
| ![](docs/images/trouble_02_같은칸_충돌.png) | ![](docs/images/trouble_06_해결_같은칸_우회.png) |

1. 한 대씩만 움직이게 하기 → 충돌은 사라지지만 로봇이 2대여도 1대처럼 일해서 **고효율 목표와 맞지 않아 제외**
2. 앞 칸 감지 → 통로가 1칸이면 마주 본 두 로봇이 서로 기다리기만 함(교착) → **통로를 2차선으로 넓혀 우회 공간 확보**
3. 테스트 중 출입구(막다른 칸) 교착 발견 → 엘리베이터처럼 **나가는 로봇 먼저**
4. 비켜 주는 로봇이 상대가 갈 칸으로 물러남 → **상대의 예정 경로를 피해 비킴**

→ 출차·입차 조합 720가지와 혼잡한 하루 200번에서 충돌 0, 교착 0. 자세한 과정: [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md)

<br>

## 실험: 배정 방식 비교

배정 방식 3개 × 로봇 1·2대 × 상황 3개(평소 / 10분 안에 몰림 / 1분 안에 동시) × 하루 100번 = **1,800회**

![](docs/images/exp_02_로봇대수.png)

- **로봇 대수가 가장 큰 차이**: 요청이 몰릴 때 로봇 2대가 1대보다 평균 소요 56% 감소, 최대 소요 363초 → 72초
- **배터리 우선은 속도와 배터리를 맞바꿈**: 평균 소요 약 4% 증가, 최저 배터리 평소 41% → 52%
- **혼잡 회피는 이 규모에서 가까운 로봇과 같음**: 로봇 2대에서는 작업이 들어올 때 고를 수 있는 로봇이 거의 없음

자세한 결과와 해석: [docs/EXPERIMENT.md](docs/EXPERIMENT.md)

<br>

## 폴더 구조

```
RoboParking
├── backend/     Spring Boot 업무 서버 (domain, repository, service, controller, dto)
├── engine/      관제 엔진 (controller.py 판단, grid.py 경로, reporter.py Spring 보고)
├── simulator/   run.py 하루 시뮬레이션, experiment.py 비교 실험, capture_screens.py 화면 캡처
├── web/         React 관제 웹
├── app/         Flutter 입주민 앱
├── config/      map.json (맵·로봇·시간 설정)
└── docs/        API, ERD, 작업 기록, 트러블슈팅, 실험 결과
```

<br>

## 실행 방법

준비 (처음 한 번)
- MySQL 8: `backend/src/main/resources/application-example.properties` 를 `application.properties` 로 복사해 비밀번호 입력
- 파이썬: `python -m venv venv` → `venv\Scripts\activate` → `pip install -r requirements.txt`
- 관제 웹: `cd web` → `npm install`

실행 (각각 다른 터미널, RoboParking 폴더에서)
```powershell
cd backend; .\gradlew bootRun              # 1. Spring (localhost:8080)
python engine/start_engine.py              # 2. 관제 엔진 (localhost:8000)
cd web; npm run dev                        # 3. 관제 웹 (localhost:5173)
python simulator/run.py --speed 10         # 4. 하루 자동 실행 (60 = 1분을 1초에)
```

| 하고 싶은 것 | 명령 |
|---|---|
| 입주민 앱으로 직접 요청 | `python simulator/run.py --manual` 후 `cd app` → `flutter run` (아이디 `101`~`601`, 비밀번호 `1234`) |
| 배정 방식 바꾸기 | `python simulator/run.py --strategy BATTERY` (NEAREST / BATTERY / CONGESTION) |
| 비교 실험 (Spring 없이, 약 40초) | `python simulator/experiment.py` |
| 화면 자동 캡처 | `python simulator/capture_screens.py` (`--app` 은 에뮬레이터 앱까지) |

<br>

## 문서
- [API 명세](docs/API.md) · [ERD](docs/ERD.md) · [작업 기록](docs/PROGRESS.md) · [트러블슈팅](docs/TROUBLESHOOTING.md) · [실험 결과](docs/EXPERIMENT.md)
