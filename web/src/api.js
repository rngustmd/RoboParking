import axios from 'axios'

// Spring 서버 주소
const api = axios.create({ baseURL: 'http://localhost:8080', timeout: 3000 })

export const fetchMap = () => api.get('/api/map').then((res) => res.data)
export const fetchRobots = () => api.get('/api/robots').then((res) => res.data)
export const fetchSimulations = () => api.get('/api/simulations').then((res) => res.data)
export const fetchTasks = (runId) => api.get('/api/tasks', { params: { runId } }).then((res) => res.data)

// "2026-12-11T07:30:54" → "07:30:54"
export const timeOf = (dateTime) => (dateTime ? dateTime.substring(11, 19) : '-')
