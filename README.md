# RoboParking

공동주택 주차 로봇 관제 및 운영 시뮬레이션 시스템

로봇 대수와 상관없이 무사고·고효율로 입출차를 처리하는 관제 소프트웨어입니다. 물류창고 AMR 관제의 핵심 문제(작업 배정, 동선 충돌, 배터리 관리)를 주차 도메인에 적용해 검증합니다.

## 구성
| 구성 | 기술 | 역할 |
| --- | --- | --- |
| 관제 웹 | React | 관리자: 관제 지도, 로봇 상태, 작업 로그 |
| 입주민 앱 | Flutter | 로그인, 내 차 상태, 출차·입차 요청 |
| 업무 서버 | Spring Boot + JPA + MySQL | 저장, 조회, 로그인, 창구 |
| 관제 엔진 | Python FastAPI | 로봇 배정, 경로(BFS), 판단 |
| 시뮬레이터 | Python | 시계, 가상 입주민 요청, 로봇 이동 |

## 실행 방법
1. **Spring**: `backend/src/main/resources/application-example.properties`를 `application.properties`로 복사해 비밀번호 입력 → VS Code에서 `BackendApplication` 실행
2. **파이썬 준비** (처음 한 번): `python -m venv venv` → `venv\Scripts\activate` → `pip install -r requirements.txt`
3. **관제 엔진**: `engine/start_engine.py` 실행 (VS Code ▷ ⌄ → Run Python File in Dedicated Terminal)
4. **관제 웹**: `cd web` → (처음 한 번) `npm install` → `npm run dev` → http://localhost:5173
5. **입주민 앱**: `cd app` → `flutter run -d chrome` → 아이디 `101`~`601`, 비밀번호 `1234`
6. **시뮬레이터**
   - 하루 자동 실행: `python simulator/run.py --speed 10`
   - 앱으로 직접 요청: `python simulator/run.py --manual --speed 10` (Ctrl+C 로 종료)

(개발 진행 중)
