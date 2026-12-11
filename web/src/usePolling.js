import { useEffect, useState } from 'react'

/**
 * loader 를 intervalMs 마다 호출해서 결과를 돌려주는 훅.
 * 이전 요청이 아직 안 끝났으면 이번 호출은 건너뛴다.
 */
export default function usePolling(loader, intervalMs) {
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    let running = false
    let alive = true
    const load = async () => {
      if (running) return
      running = true
      try {
        const result = await loader()
        if (alive) {
          setData(result)
          setError(null)
        }
      } catch (e) {
        if (alive) setError('서버(localhost:8080)에 연결할 수 없어요')
      } finally {
        running = false
      }
    }
    load()
    const timer = setInterval(load, intervalMs)
    return () => {
      alive = false
      clearInterval(timer)
    }
  }, [loader, intervalMs])

  return { data, error }
}
