import { timeOf } from '../api'

const TYPE = { EXIT: '출차', ENTRY: '입차' }

// 최신 실행의 작업 목록 (최근 작업이 위) + 요약
export default function TaskLog({ run, tasks }) {
  if (!run) return <p>아직 실행 기록이 없어요. 시뮬레이터를 실행해 보세요.</p>

  const done = tasks.filter((t) => t.status === 'DONE')
  const avg = (key) => (done.length ? done.reduce((sum, t) => sum + (t[key] ?? 0), 0) / done.length : 0)

  return (
    <>
      <div className="summary">
        <div>
          <b>{done.length}</b>/{tasks.length}
          <small>완료</small>
        </div>
        <div>
          <b>{avg('durationSec').toFixed(1)}</b>초<small>평균 소요</small>
        </div>
        <div>
          <b>{avg('waitCount').toFixed(2)}</b>회<small>평균 대기</small>
        </div>
        <div>
          <b>{avg('moveCells').toFixed(1)}</b>칸<small>평균 이동</small>
        </div>
      </div>

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>요청</th>
              <th>완료</th>
              <th>로봇</th>
              <th>작업</th>
              <th>차량</th>
              <th>칸</th>
              <th>이동</th>
              <th>소요(초)</th>
              <th>배터리</th>
              <th>대기</th>
              <th>상태</th>
            </tr>
          </thead>
          <tbody>
            {tasks.map((t) => (
              <tr key={t.id}>
                <td>{timeOf(t.requestedAt)}</td>
                <td>{timeOf(t.completedAt)}</td>
                <td>{t.robotId ?? '-'}</td>
                <td>{TYPE[t.type] ?? t.type}</td>
                <td>{t.plateNumber ?? '-'}</td>
                <td>{t.slotId ?? '-'}</td>
                <td>{t.moveCells ?? '-'}</td>
                <td>{t.durationSec ?? '-'}</td>
                <td>{t.batteryAfter != null ? `${t.batteryAfter}%` : '-'}</td>
                <td>{t.waitCount ?? '-'}</td>
                <td>
                  <span className={`status ${t.status.toLowerCase()}`}>{t.status}</span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  )
}
