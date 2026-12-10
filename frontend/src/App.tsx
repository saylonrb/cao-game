import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react'
import { apiRequest, type Account, type Room, type RoomSummary } from './api'

const avatars = [
  { id: 'raposa', icon: '🦊', label: 'Raposa' },
  { id: 'gato', icon: '🐱', label: 'Gato' },
  { id: 'sapo', icon: '🐸', label: 'Sapo' },
  { id: 'coruja', icon: '🦉', label: 'Coruja' },
]

function avatarIcon(id: string) {
  return avatars.find((avatar) => avatar.id === id)?.icon ?? '🙂'
}

export function App() {
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [account, setAccount] = useState<Account | null>(null)
  const [rooms, setRooms] = useState<RoomSummary[]>([])
  const [room, setRoom] = useState<Room | null>(null)
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [nickname, setNickname] = useState('')
  const [password, setPassword] = useState('')
  const [code, setCode] = useState('')
  const [displayName, setDisplayName] = useState('')
  const [avatar, setAvatar] = useState('raposa')
  const [spectatorHands, setSpectatorHands] = useState(false)
  const [plusTwoOnFour, setPlusTwoOnFour] = useState(false)
  const [inviteCode] = useState(() => new URLSearchParams(window.location.search).get('room'))
  const joinedInvite = useRef(false)

  const refreshRooms = useCallback(async () => {
    setRooms(await apiRequest<RoomSummary[]>('/rooms/mine'))
  }, [])

  useEffect(() => {
    let active = true
    apiRequest<Account>('/me')
      .then((profile) => {
        if (active) setAccount(profile)
      })
      .catch(() => undefined)
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  useEffect(() => {
    if (account) {
      apiRequest<RoomSummary[]>('/rooms/mine').then(setRooms).catch(() => undefined)
    }
  }, [account])

  const openRoom = (next: Room) => {
    setRoom(next)
    const mine = next.members.find((member) => member.account_id === account?.id)
    if (mine) {
      setDisplayName(mine.display_name)
      setAvatar(mine.avatar)
    }
    setSpectatorHands(next.allow_spectator_hands)
    setPlusTwoOnFour(next.allow_plus_two_on_plus_four)
    window.history.replaceState(null, '', `?room=${next.code}`)
  }

  useEffect(() => {
    if (!account || !inviteCode || joinedInvite.current) return
    joinedInvite.current = true
    apiRequest<Room>(`/rooms/${inviteCode}/members`, 'POST', {
      display_name: account.nickname,
      avatar: 'raposa',
    })
      .then((joined) => {
        setRoom(joined)
        setDisplayName(account.nickname)
        setAvatar('raposa')
        setSpectatorHands(joined.allow_spectator_hands)
        setPlusTwoOnFour(joined.allow_plus_two_on_plus_four)
        void refreshRooms()
      })
      .catch((reason: Error) => setError(reason.message))
  }, [account, inviteCode, refreshRooms])

  const roomCode = room?.code
  useEffect(() => {
    if (!roomCode) return
    const timer = window.setInterval(() => {
      apiRequest<Room>(`/rooms/${roomCode}`)
        .then(setRoom)
        .catch((reason: Error) => {
          setError(reason.message)
          setRoom(null)
          void refreshRooms()
        })
    }, 3000)
    return () => window.clearInterval(timer)
  }, [roomCode, refreshRooms])

  async function run(action: () => Promise<void>) {
    setError('')
    setNotice('')
    setBusy(true)
    try {
      await action()
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Ocorreu uma falha inesperada.')
    } finally {
      setBusy(false)
    }
  }

  function submitAccount(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    void run(async () => {
      const path = mode === 'register' ? '/accounts' : '/sessions'
      const profile = await apiRequest<Account>(path, 'POST', { nickname, password })
      setAccount(profile)
      setDisplayName(profile.nickname)
      setPassword('')
    })
  }

  function submitCreate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    void run(async () => {
      const created = await apiRequest<Room>('/rooms', 'POST', {
        display_name: displayName || account?.nickname,
        avatar,
        allow_spectator_hands: spectatorHands,
        allow_plus_two_on_plus_four: plusTwoOnFour,
      })
      openRoom(created)
      await refreshRooms()
    })
  }

  function submitJoin(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    void run(async () => {
      const joined = await apiRequest<Room>(`/rooms/${code}/members`, 'POST', {
        display_name: displayName || account?.nickname,
        avatar,
      })
      openRoom(joined)
      await refreshRooms()
    })
  }

  function submitMember(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!room) return
    void run(async () => {
      setRoom(
        await apiRequest<Room>(`/rooms/${room.code}/me`, 'PATCH', {
          display_name: displayName,
          avatar,
        }),
      )
      setNotice('Nome e avatar atualizados.')
    })
  }

  function submitSettings(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!room) return
    void run(async () => {
      setRoom(
        await apiRequest<Room>(`/rooms/${room.code}/settings`, 'PATCH', {
          allow_spectator_hands: spectatorHands,
          allow_plus_two_on_plus_four: plusTwoOnFour,
        }),
      )
      setNotice('Opções da sala atualizadas.')
    })
  }

  function leaveRoom() {
    if (!room) return
    void run(async () => {
      await apiRequest<void>(`/rooms/${room.code}/me`, 'DELETE')
      setRoom(null)
      window.history.replaceState(null, '', window.location.pathname)
      await refreshRooms()
    })
  }

  function logout() {
    void run(async () => {
      await apiRequest<void>('/sessions/current', 'DELETE')
      setAccount(null)
      setRoom(null)
      setRooms([])
      window.history.replaceState(null, '', window.location.pathname)
    })
  }

  if (loading) return <main className="page"><p>Carregando Caô!…</p></main>

  return (
    <main className="page">
      <div className="shell">
        <header className="topbar">
          <div>
            <p className="eyebrow">Cartas entre amigos</p>
            <h1>Caô!</h1>
          </div>
          {account && (
            <div className="account-summary">
              <span>{account.nickname} · {account.matches_played} partidas · {account.wins} vitórias</span>
              <button type="button" className="quiet" onClick={logout} disabled={busy}>Sair da conta</button>
            </div>
          )}
        </header>

        {error && <p role="alert" className="message error">{error}</p>}
        {notice && <p role="status" className="message">{notice}</p>}

        {!account ? (
          <section className="panel auth" aria-labelledby="access-title">
            <h2 id="access-title">{mode === 'register' ? 'Criar conta' : 'Entrar'}</h2>
            <p>Entre para criar uma sala privada ou aceitar um convite.</p>
            <div className="tabs" role="group" aria-label="Acesso">
              <button type="button" aria-pressed={mode === 'login'} onClick={() => setMode('login')}>Entrar</button>
              <button type="button" aria-pressed={mode === 'register'} onClick={() => setMode('register')}>Criar conta</button>
            </div>
            <form onSubmit={submitAccount}>
              <label>Apelido<input value={nickname} onChange={(event) => setNickname(event.target.value)} autoComplete="username" required minLength={3} maxLength={24} /></label>
              <label>Senha<input type="password" value={password} onChange={(event) => setPassword(event.target.value)} autoComplete={mode === 'register' ? 'new-password' : 'current-password'} required minLength={mode === 'register' ? 10 : undefined} /></label>
              <button type="submit" disabled={busy}>{mode === 'register' ? 'Criar e entrar' : 'Entrar na conta'}</button>
            </form>
            <p className="hint">A primeira versão não oferece recuperação de senha.</p>
          </section>
        ) : room ? (
          <div className="lobby-grid">
            <section className="panel" aria-labelledby="room-title">
              <div className="section-head">
                <div><p className="eyebrow">Sala privada · {room.phase}</p><h2 id="room-title">Código {room.code}</h2></div>
                <button type="button" className="quiet" onClick={leaveRoom} disabled={busy}>Sair da sala</button>
              </div>
              <label>Link de convite<input readOnly value={`${window.location.origin}/?room=${room.code}`} onFocus={(event) => event.currentTarget.select()} /></label>
              <p className="hint">Compartilhe o código ou link com seus amigos. {room.members.length}/10 pessoas na sala.</p>
              <h3>Participantes</h3>
              <ul className="members">
                {room.members.map((member) => (
                  <li key={member.account_id}>
                    <span className="avatar" aria-hidden="true">{avatarIcon(member.avatar)}</span>
                    <span><strong>{member.display_name}</strong>{member.account_id === room.owner_id && <span className="badge">Responsável</span>}<small>{member.role === 'SPECTATOR' ? 'Espectador' : 'Jogador'} · {member.matches_played} partidas · {member.wins} vitórias</small></span>
                  </li>
                ))}
              </ul>
              <p className="hint">{room.members.filter((member) => member.role === 'PLAYER').length < 2
                ? 'São necessários pelo menos dois jogadores para iniciar.'
                : room.phase === 'LOBBY'
                  ? 'O grupo já tem jogadores suficientes. A partida será habilitada quando a mesa estiver disponível.'
                  : 'A sala já saiu do lobby.'}</p>
            </section>
            <aside className="panel controls" aria-label="Opções do lobby">
              <h2>Seu lugar na mesa</h2>
              <form onSubmit={submitMember}>
                <label>Nome na sala<input value={displayName} onChange={(event) => setDisplayName(event.target.value)} required maxLength={24} /></label>
                <label>Avatar<select value={avatar} onChange={(event) => setAvatar(event.target.value)}>{avatars.map((choice) => <option key={choice.id} value={choice.id}>{choice.icon} {choice.label}</option>)}</select></label>
                <button type="submit" disabled={busy || room.phase !== 'LOBBY'}>Salvar meu lugar</button>
              </form>
              <h2>Opções da sala</h2>
              {account.id === room.owner_id && room.phase === 'LOBBY' ? (
                <form onSubmit={submitSettings}>
                  <label className="check"><input type="checkbox" checked={spectatorHands} onChange={(event) => setSpectatorHands(event.target.checked)} /> Espectadores podem ver uma mão por vez</label>
                  <label className="check"><input type="checkbox" checked={plusTwoOnFour} onChange={(event) => setPlusTwoOnFour(event.target.checked)} /> Permitir +2 sobre +4</label>
                  <button type="submit" disabled={busy}>Salvar opções</button>
                </form>
              ) : (
                <ul className="settings-list"><li>Mãos para espectadores: {room.allow_spectator_hands ? 'sim' : 'não'}</li><li>+2 sobre +4: {room.allow_plus_two_on_plus_four ? 'sim' : 'não'}</li></ul>
              )}
            </aside>
          </div>
        ) : (
          <div className="lobby-grid">
            <section className="panel" aria-labelledby="new-room-title">
              <h2 id="new-room-title">Criar sala</h2>
              <p>Convide até nove amigos para uma sala privada.</p>
              <form onSubmit={submitCreate}>
                <label>Seu nome na sala<input value={displayName} onChange={(event) => setDisplayName(event.target.value)} placeholder={account.nickname} maxLength={24} /></label>
                <label>Avatar<select value={avatar} onChange={(event) => setAvatar(event.target.value)}>{avatars.map((choice) => <option key={choice.id} value={choice.id}>{choice.icon} {choice.label}</option>)}</select></label>
                <label className="check"><input type="checkbox" checked={spectatorHands} onChange={(event) => setSpectatorHands(event.target.checked)} /> Espectadores podem ver uma mão por vez</label>
                <label className="check"><input type="checkbox" checked={plusTwoOnFour} onChange={(event) => setPlusTwoOnFour(event.target.checked)} /> Permitir +2 sobre +4</label>
                <button type="submit" disabled={busy}>Criar sala</button>
              </form>
            </section>
            <section className="panel" aria-labelledby="join-title">
              <h2 id="join-title">Entrar com convite</h2>
              <form onSubmit={submitJoin}>
                <label>Código da sala<input value={code} onChange={(event) => setCode(event.target.value.toUpperCase())} required maxLength={10} autoCapitalize="characters" /></label>
                <button type="submit" disabled={busy}>Entrar na sala</button>
              </form>
              {rooms.length > 0 && <><h3>Suas salas</h3><ul className="room-list">{rooms.map((entry) => <li key={entry.code}><button type="button" className="quiet" onClick={() => void run(async () => openRoom(await apiRequest<Room>(`/rooms/${entry.code}`)))}>{entry.code} · {entry.phase}</button></li>)}</ul></>}
              <p className="hint">A mesa de cartas ainda está em desenvolvimento. Aqui você já pode reunir o grupo.</p>
            </section>
          </div>
        )}
      </div>
    </main>
  )
}
