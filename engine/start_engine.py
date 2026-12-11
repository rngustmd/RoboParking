"""관제 엔진 실행 파일

VS Code 에서 이 파일을 열고 오른쪽 위 ▷(Run Python File) 을 누르면 엔진이 켜진다. (BackendApplication 처럼)
터미널에서 직접 켤 때와 같은 동작: uvicorn engine.main:app --reload --port 8000
끄기: 터미널에서 Ctrl + C
"""
from pathlib import Path

import uvicorn

ROOT = Path(__file__).resolve().parent.parent   # RoboParking 폴더

if __name__ == "__main__":
    uvicorn.run(
        "engine.main:app",
        host="127.0.0.1",
        port=8000,
        reload=True,                                             # 엔진 코드를 고치면 자동 재시작
        app_dir=str(ROOT),                                       # 어디서 실행해도 engine 폴더를 찾게
        reload_dirs=[str(ROOT / "engine"), str(ROOT / "config")],  # 엔진·설정이 바뀔 때만 재시작
    )
