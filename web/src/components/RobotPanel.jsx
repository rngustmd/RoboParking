const STATUS = { MOVING: '이동', LOADING: '싣기·내리기', CHARGING: '충전', IDLE: '대기' }

// 로봇별 위치·상태·배터리
export default function RobotPanel({ robots }) {
  return (
    <div className="robots">
      {robots.map((r) => (
        <div key={r.id} className="robot-row">
          <span className={`robot ${r.status.toLowerCase()}`}>{r.id}</span>
          <span className="robot-info">
            ({r.x}, {r.y}) · {STATUS[r.status] ?? r.status}
          </span>
          <span className="battery">
            <span className={`battery-fill ${r.battery < 30 ? 'low' : ''}`} style={{ width: `${r.battery}%` }} />
          </span>
          <span className="battery-text">{r.battery}%</span>
        </div>
      ))}
    </div>
  )
}
