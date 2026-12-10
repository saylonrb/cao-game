export type Account = {
  id: string
  nickname: string
  matches_played: number
  wins: number
}

export type RoomMember = {
  account_id: string
  display_name: string
  avatar: string
  role: 'PLAYER' | 'SPECTATOR'
  matches_played: number
  wins: number
}

export type Room = {
  code: string
  phase: 'LOBBY' | 'EM_JOGO' | 'RESULTADO' | 'ENCERRADA'
  owner_id: string
  version: number
  allow_spectator_hands: boolean
  allow_plus_two_on_plus_four: boolean
  can_start: boolean
  members: RoomMember[]
}

export type RoomSummary = { code: string; phase: Room['phase'] }

export async function apiRequest<T>(path: string, method = 'GET', body?: object): Promise<T> {
  const response = await fetch(`/api${path}`, {
    method,
    credentials: 'same-origin',
    headers: body ? { 'Content-Type': 'application/json' } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  })
  if (!response.ok) {
    const problem = await response.json().catch(() => null)
    throw new Error(problem?.message ?? 'Não foi possível concluir a operação.')
  }
  if (response.status === 204) return undefined as T
  return response.json() as Promise<T>
}
