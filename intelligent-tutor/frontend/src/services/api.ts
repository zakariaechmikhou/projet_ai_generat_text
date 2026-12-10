import axios from 'axios'

// URL de l'API FastAPI (surchargeable via frontend/.env : VITE_API_URL=...)
export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL ?? 'http://localhost:8000/api',
  timeout: 15000,
})

export interface HealthResponse {
  status: 'ok' | 'degraded'
  app: string
  services: Record<string, string>
}

export async function getHealth(): Promise<HealthResponse> {
  const { data } = await api.get<HealthResponse>('/health')
  return data
}
