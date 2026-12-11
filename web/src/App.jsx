import { fetchMap, fetchRobots, fetchSimulations, fetchTasks, timeOf } from './api'
import usePolling from './usePolling'
import ControlMap from './components/ControlMap'
import RobotPanel from './components/RobotPanel'
import TaskLog from './components/TaskLog'

// 화면 밖에 두어야 매번 새로 만들어지지 않는다 (usePolling 이 다시 시작되지 않게)
const loadLive = () =>
  Promise.all([fetchMap(), fetchRobots()]).then(([map, robots]) => ({ map, robots }))

const loadLog = async () => {
  const runs = await fetchSimulations()
  const run = runs.length > 0 ? runs[0] : null // 최신 실행
  const tasks = run ? await fetchTasks(run.id) : []
  return { run, tasks }
}

export default function App() {
  const live = usePolling(loadLive, 500) // 지도·로봇: 0.5초마다
  const log = usePolling(loadLog, 2000) // 실행·작업 로그: 2초마다

  const run = log.data?.run
  const error = live.error || log.error

  return (
    <div className="page">
      <header className="header">
        <h1>RoboParking 관제</h1>
        <div className="run-status">
          {run ? (
            <>
              <span className={run.running ? 'badge on' : 'badge off'}>{run.running ? '운영 중' : '종료'}</span>
              <span>실행 {run.id}번</span>
              <span>로봇 {run.robotCount}대</span>
              <span>배정 {run.strategy}</span>
              <span className="sim-time">시각 {timeOf(run.lastSimTime)}</span>
            </>
          ) : (
            <span>실행 기록 없음</span>
          )}
        </div>
      </header>

      {error && <div className="error">{error}</div>}

      <main className="layout">
        <section className="panel">
          <h2>관제 지도</h2>
          {live.data ? <ControlMap map={live.data.map} robots={live.data.robots} /> : <p>불러오는 중...</p>}
          {live.data && <RobotPanel robots={live.data.robots} />}
        </section>

        <section className="panel">
          <h2>작업 로그</h2>
          {log.data ? <TaskLog run={run} tasks={log.data.tasks} /> : <p>불러오는 중...</p>}
        </section>
      </main>
    </div>
  )
}
