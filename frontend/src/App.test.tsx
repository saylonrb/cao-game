import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { App } from './App'
import type { Account, Room } from './api'

const account: Account = {
  id: '11111111-1111-1111-1111-111111111111',
  nickname: 'Criador',
  matches_played: 3,
  wins: 1,
}

const room: Room = {
  code: 'ABCDEFGHJK',
  phase: 'LOBBY',
  owner_id: account.id,
  version: 0,
  allow_spectator_hands: false,
  allow_plus_two_on_plus_four: false,
  can_start: false,
  members: [
    {
      account_id: account.id,
      display_name: 'Criador',
      avatar: 'raposa',
      role: 'PLAYER',
      matches_played: 3,
      wins: 1,
    },
  ],
}

function json(body: object, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  window.history.replaceState(null, '', '/')
})

describe('contas e lobby', () => {
  it('entra na conta e mostra os totais persistidos', async () => {
    const fetchMock = vi.fn(async (path: string) => {
      if (path === '/api/me') return json({ code: 'SESSAO_INVALIDA' }, 401)
      if (path === '/api/sessions') return json(account)
      if (path === '/api/rooms/mine') return json([])
      throw new Error(`Rota inesperada: ${path}`)
    })
    vi.stubGlobal('fetch', fetchMock)
    render(<App />)

    fireEvent.change(await screen.findByLabelText('Apelido'), { target: { value: 'Criador' } })
    fireEvent.change(screen.getByLabelText('Senha'), { target: { value: 'senha-longa-de-teste' } })
    fireEvent.click(screen.getByRole('button', { name: 'Entrar na conta' }))

    expect(await screen.findByRole('heading', { name: 'Criar sala' })).toBeTruthy()
    expect(screen.getByText(/3 partidas · 1 vitórias/)).toBeTruthy()
    expect(fetchMock).toHaveBeenCalledWith('/api/sessions', expect.objectContaining({ method: 'POST' }))
  })

  it('cria sala e mostra convite, participantes e opções', async () => {
    const fetchMock = vi.fn(async (path: string, options?: RequestInit) => {
      if (path === '/api/me') return json(account)
      if (path === '/api/rooms/mine') return json([{ code: room.code, phase: room.phase }])
      if (path === '/api/rooms' && options?.method === 'POST') return json(room, 201)
      throw new Error(`Rota inesperada: ${path}`)
    })
    vi.stubGlobal('fetch', fetchMock)
    render(<App />)

    fireEvent.click(await screen.findByRole('button', { name: 'Criar sala' }))
    expect(await screen.findByRole('heading', { name: `Código ${room.code}` })).toBeTruthy()
    expect(screen.getByText('1/10 pessoas na sala.', { exact: false })).toBeTruthy()
    expect((screen.getByLabelText('Link de convite') as HTMLInputElement).value).toContain(
      `?room=${room.code}`,
    )
    expect(screen.getByText('Responsável')).toBeTruthy()
  })

  it('entra automaticamente por link e mostra erro quando a sala está cheia', async () => {
    window.history.replaceState(null, '', '/?room=ABCDEFGHJK')
    const fetchMock = vi.fn(async (path: string) => {
      if (path === '/api/me') return json(account)
      if (path === '/api/rooms/mine') return json([])
      if (path === `/api/rooms/${room.code}/members`)
        return json({ code: 'SALA_CHEIA', message: 'A sala está cheia (10 pessoas).' }, 409)
      throw new Error(`Rota inesperada: ${path}`)
    })
    vi.stubGlobal('fetch', fetchMock)
    render(<App />)

    expect(await screen.findByRole('alert')).toHaveProperty('textContent', 'A sala está cheia (10 pessoas).')
    await waitFor(() =>
      expect(fetchMock).toHaveBeenCalledWith(
        `/api/rooms/${room.code}/members`,
        expect.objectContaining({ method: 'POST' }),
      ),
    )
  })

  it('mostra a elegibilidade do grupo também para o convidado', async () => {
    const guest = { ...account, id: '22222222-2222-2222-2222-222222222222', nickname: 'Convidado' }
    const twoPlayers: Room = {
      ...room,
      members: [
        ...room.members,
        { account_id: guest.id, display_name: 'Convidado', avatar: 'gato', role: 'PLAYER', matches_played: 0, wins: 0 },
      ],
    }
    window.history.replaceState(null, '', `/?room=${room.code}`)
    vi.stubGlobal('fetch', vi.fn(async (path: string) => {
      if (path === '/api/me') return json(guest)
      if (path === '/api/rooms/mine') return json([])
      if (path === `/api/rooms/${room.code}/members`) return json(twoPlayers)
      throw new Error(`Rota inesperada: ${path}`)
    }))
    render(<App />)

    expect(await screen.findByText(/O grupo já tem jogadores suficientes/)).toBeTruthy()
  })
})
