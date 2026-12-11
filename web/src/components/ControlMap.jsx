// 격자 위에 주차면·통로·출입구·충전소와 로봇 위치를 그린다
const SLOT_LABEL = { OCCUPIED: null, RESERVED: '입차 예약', EMPTY: '빈칸' }

export default function ControlMap({ map, robots }) {
  const cells = []
  for (let y = 0; y < map.height; y++) {
    for (let x = 0; x < map.width; x++) {
      cells.push(<Cell key={`${x}-${y}`} x={x} y={y} map={map} robots={robots} />)
    }
  }
  return (
    <>
      <Legend />
      <div className="grid" style={{ gridTemplateColumns: `repeat(${map.width}, 1fr)` }}>
        {cells}
      </div>
    </>
  )
}

function Cell({ x, y, map, robots }) {
  const same = (p) => p.x === x && p.y === y
  const slot = map.slots.find(same)
  const isAisle = map.aisles.some(same)
  const isEntrance = same(map.entrance)
  const isCharger = same(map.charger)
  const isQueue = map.chargerQueue != null && same(map.chargerQueue)
  const robotsHere = robots.filter(same)

  let kind = 'wall'
  let label = ''
  let sub = ''
  if (slot) {
    kind = `slot ${slot.status.toLowerCase()}`
    label = slot.id
    sub = slot.status === 'OCCUPIED' ? slot.plateNumber : SLOT_LABEL[slot.status]
  } else if (isEntrance) {
    kind = 'entrance'
    label = '출입구'
  } else if (isCharger) {
    kind = 'charger'
    label = '충전소'
  } else if (isQueue) {
    kind = 'charger-queue'
    label = '충전 대기'
  } else if (isAisle) {
    kind = 'aisle'
  }

  return (
    <div className={`cell ${kind}`}>
      <span className="cell-label">{label}</span>
      {sub && <span className="cell-sub">{sub}</span>}
      <div className="cell-robots">
        {robotsHere.map((r) => (
          <span key={r.id} className={`robot ${r.status.toLowerCase()}`} title={`${r.id} ${r.battery}%`}>
            {r.id}
          </span>
        ))}
      </div>
    </div>
  )
}

function Legend() {
  const items = [
    ['slot occupied', '주차 중'],
    ['slot empty', '빈칸'],
    ['slot reserved', '입차 예약'],
    ['entrance', '출입구'],
    ['charger', '충전소'],
    ['robot-dot moving', '로봇 이동'],
    ['robot-dot loading', '싣기·내리기'],
    ['robot-dot charging', '충전 중'],
    ['robot-dot idle', '로봇 대기'],
  ]
  return (
    <div className="legend">
      {items.map(([cls, text]) => (
        <span key={text}>
          <i className={`swatch ${cls}`} />
          {text}
        </span>
      ))}
    </div>
  )
}
