import { useCallback, useEffect, useRef, useState } from 'react'
import Ambience from './components/Ambience.jsx'
import Panel from './components/Panel.jsx'
import PixelIcon from './components/PixelIcon.jsx'
import Scene from './components/Scene.jsx'
import StreakBar from './components/StreakBar.jsx'
import Chat from './features/chat/Chat.jsx'
import Music from './features/music/Music.jsx'
import Notes from './features/notes/Notes.jsx'
import Pomodoro from './features/pomodoro/Pomodoro.jsx'
import Flashcards from './features/study/Flashcards.jsx'
import Quiz from './features/study/Quiz.jsx'
import TodoList from './features/todo/TodoList.jsx'
import SignIn from './features/auth/SignIn.jsx'
import { changePassword, checkinStreak, getWorkspace, listDocuments, logout, me, recordPomodoro, saveWorkspace, updateProfile } from './lib/api.js'
import { DEMO_DOC, DEMO_NOTES, DEMO_TODOS } from './lib/demo.js'
import { usePomodoro } from './state/usePomodoro.js'

const START_TODOS = [
  { id: 1, title: 'DAA Revision', done: true },
  { id: 2, title: 'Web Viva Prep', done: false },
  { id: 3, title: 'Project Update', done: false },
]
const DEFAULT_LISTS = (todos = START_TODOS) => [{ id: 'default', name: 'My To-Do List', todos }]
const AUTH_MENU = ['Profile', 'Settings', 'About', 'Logout']
const DEMO_MENU = ['Settings', 'About', 'Sign in']

export default function App() {
  const [mode, setMode] = useState('none') // 'none' | 'demo' | 'auth'
  const [theme, setTheme] = useState('light')
  const [todoLists, setTodoLists] = useState(() => DEFAULT_LISTS())
  const [activeTodoId, setActiveTodoId] = useState('default')
  const [notes, setNotes] = useState('')
  const [name, setName] = useState('')
  const [avatar, setAvatar] = useState('')
  const [avatarError, setAvatarError] = useState('')
  const [currentPw, setCurrentPw] = useState('')
  const [newPw, setNewPw] = useState('')
  const [confirmPw, setConfirmPw] = useState('')
  const [pwBusy, setPwBusy] = useState(false)
  const [pwError, setPwError] = useState('')
  const [pwNotice, setPwNotice] = useState('')
  const [language, setLanguage] = useState('en-IN')
  const [focusMinutes, setFocusMinutes] = useState(0)
  const [streak, setStreak] = useState({ streakCount: 0, bestStreak: 0, activeToday: false, days: [] })
  const [doc, setDoc] = useState(null)
  const [stack, setStack] = useState([]) // open panels, last one on top
  const [menu, setMenu] = useState(false)
  const [page, setPage] = useState(null) // Profile | Settings | About
  const [saveState, setSaveState] = useState('loading') // 'loading' | 'saving' | 'saved' | 'error'

  const workspaceReadyRef = useRef(false)
  const skipNextSaveRef = useRef(false)
  const dirtyRef = useRef(false)
  const saveTimerRef = useRef(null)
  const modeRef = useRef(mode)
  const latestWorkspaceRef = useRef({ notes, todoLists, activeTodoId, theme, language })

  useEffect(() => {
    modeRef.current = mode
  }, [mode])

  useEffect(() => {
    latestWorkspaceRef.current = { notes, todoLists, activeTodoId, theme, language }
  }, [notes, todoLists, activeTodoId, theme, language])

  const isDemo = mode === 'demo'
  const isAuth = mode === 'auth'

  const handlePomodoroComplete = useCallback((minutes) => {
    if (modeRef.current !== 'auth') return
    setFocusMinutes((total) => total + minutes)
    recordPomodoro(minutes).catch(() => {})
  }, [])

  const timer = usePomodoro(handlePomodoroComplete)

  const flushWorkspace = useCallback(async ({ keepalive = false } = {}) => {
    clearTimeout(saveTimerRef.current)
    if (modeRef.current !== 'auth' || !workspaceReadyRef.current || !dirtyRef.current) return
    dirtyRef.current = false
    setSaveState('saving')
    try {
      await saveWorkspace(latestWorkspaceRef.current, { keepalive })
      setSaveState('saved')
    } catch {
      dirtyRef.current = true
      setSaveState('error')
    }
  }, [])

  const applyUser = useCallback(async (user) => {
    clearTimeout(saveTimerRef.current)
    workspaceReadyRef.current = false
    dirtyRef.current = false
    setSaveState('loading')
    setName(user?.name?.trim() || user?.email?.split('@')[0] || '')
    setAvatar(user?.profile_picture || '')
    setStack([])
    setMenu(false)
    setPage(null)
    setDoc(null)
    setMode('auth')

    try {
      const ws = await getWorkspace()
      skipNextSaveRef.current = true
      if (ws.initialized) {
        setNotes(ws.notes || '')
        const lists = ws.todoLists?.length ? ws.todoLists : DEFAULT_LISTS()
        setTodoLists(lists)
        setActiveTodoId(lists.some((item) => item.id === ws.activeTodoId) ? ws.activeTodoId : lists[0].id)
        setTheme(ws.theme === 'dark' ? 'dark' : 'light')
        setLanguage(ws.language || 'en-IN')
      } else {
        setNotes('')
        setTodoLists(DEFAULT_LISTS())
        setActiveTodoId('default')
        setTheme('light')
        setLanguage('en-IN')
      }
      setFocusMinutes(ws.focusMinutes || 0)
      setStreak({
        streakCount: ws.streakCount || 0,
        bestStreak: ws.bestStreak || 0,
        activeToday: Boolean(ws.activeToday),
        days: ws.days || [],
      })
      workspaceReadyRef.current = true
      setSaveState('saved')
      checkinStreak().then((updated) => {
        if (updated) setStreak(updated)
      }, () => {})
    } catch {
      setSaveState('error')
    }

    listDocuments().then((docs) => {
      const latestReady = docs.find((item) => item.status === 'ready')
      if (latestReady) setDoc(latestReady)
    }, () => {})
  }, [])

  function enterDemo() {
    clearTimeout(saveTimerRef.current)
    workspaceReadyRef.current = false
    dirtyRef.current = false
    setMode('demo')
    setName('Guest')
    setAvatar('')
    setNotes(DEMO_NOTES)
    setTodoLists(DEFAULT_LISTS(DEMO_TODOS))
    setActiveTodoId('default')
    setTheme('dark')
    setLanguage('en-IN')
    setFocusMinutes(0)
    setStreak({ streakCount: 0, bestStreak: 0, activeToday: false, days: [] })
    setDoc(DEMO_DOC)
    setStack([])
    setMenu(false)
    setPage(null)
  }

  function exitDemo() {
    setMode('none')
    setName('')
    setAvatar('')
    setNotes('')
    setTodoLists(DEFAULT_LISTS())
    setActiveTodoId('default')
    setFocusMinutes(0)
    setStreak({ streakCount: 0, bestStreak: 0, activeToday: false, days: [] })
    setDoc(null)
    setStack([])
    setMenu(false)
    setPage(null)
  }

  useEffect(() => {
    me().then((user) => {
      if (modeRef.current === 'none') applyUser(user)
    }, () => {})
  }, [applyUser])

  useEffect(() => {
    if (!isAuth || !workspaceReadyRef.current) return
    if (skipNextSaveRef.current) {
      skipNextSaveRef.current = false
      return
    }
    dirtyRef.current = true
    setSaveState('saving')
    clearTimeout(saveTimerRef.current)
    saveTimerRef.current = setTimeout(() => {
      flushWorkspace()
    }, 700)
    return () => clearTimeout(saveTimerRef.current)
  }, [isAuth, notes, todoLists, activeTodoId, theme, language, flushWorkspace])

  useEffect(() => {
    const onHide = () => {
      if (document.visibilityState === 'hidden') flushWorkspace({ keepalive: true })
    }
    document.addEventListener('visibilitychange', onHide)
    return () => document.removeEventListener('visibilitychange', onHide)
  }, [flushWorkspace])

  useEffect(() => { document.documentElement.dataset.theme = theme }, [theme])
  useEffect(() => { document.title = timer.running ? `${timer.time} · Block Study Space` : 'Block Study Space' }, [timer.running, timer.time])
  useEffect(() => {
    const esc = (e) => {
      if (e.key !== 'Escape') return
      setMenu(false)
      setPage(null)
      setStack((s) => s.slice(0, -1))
    }
    window.addEventListener('keydown', esc)
    return () => window.removeEventListener('keydown', esc)
  }, [])

  async function signOut() {
    await flushWorkspace({ keepalive: true }).catch(() => {})
    await logout().catch(() => {})
    try {
      localStorage.removeItem('bss:name')
      localStorage.removeItem('bss:avatar')
      localStorage.removeItem('bss:notes')
      localStorage.removeItem('bss:todoLists')
      localStorage.removeItem('bss:activeTodoId')
    } catch {
      /* storage unavailable */
    }
    window.location.reload()
  }

  async function saveProfile() {
    if (!isAuth) return
    try {
      await updateProfile(name, avatar)
    } catch {
      // Keep the current profile in state if the server is temporarily unreachable.
    }
  }

  function closePage() {
    if (page === 'Profile') saveProfile()
    setCurrentPw('')
    setNewPw('')
    setConfirmPw('')
    setPwError('')
    setPwNotice('')
    setPage(null)
  }

  async function submitPasswordChange(e) {
    e.preventDefault()
    setPwError('')
    setPwNotice('')
    if (newPw !== confirmPw) {
      setPwError('New passwords do not match.')
      return
    }
    setPwBusy(true)
    try {
      const res = await changePassword(currentPw, newPw)
      setCurrentPw('')
      setNewPw('')
      setConfirmPw('')
      setPwNotice(res.message || 'Password updated.')
    } catch (err) {
      setPwError(err.message)
    } finally {
      setPwBusy(false)
    }
  }

  function updateAvatar(event) {
    const file = event.target.files?.[0]
    if (!file) return

    setAvatarError('')
    if (!file.type.startsWith('image/')) {
      setAvatarError('Please choose an image file.')
      event.target.value = ''
      return
    }
    if (file.size > 5 * 1024 * 1024) {
      setAvatarError('Please choose an image smaller than 5 MB.')
      event.target.value = ''
      return
    }

    const reader = new FileReader()
    reader.onload = () => {
      const image = new Image()
      image.onload = () => {
        const size = 256
        const canvas = document.createElement('canvas')
        canvas.width = size
        canvas.height = size
        const context = canvas.getContext('2d')
        const scale = Math.max(size / image.width, size / image.height)
        const width = image.width * scale
        const height = image.height * scale
        context.drawImage(image, (size - width) / 2, (size - height) / 2, width, height)
        setAvatar(canvas.toDataURL('image/jpeg', 0.85))
      }
      image.onerror = () => setAvatarError('This image could not be opened.')
      image.src = reader.result
    }
    reader.onerror = () => setAvatarError('This image could not be read.')
    reader.readAsDataURL(file)
  }

  const open = (id) => setStack((s) => {
    if (id.startsWith('todo-')) {
      const openTodoIds = s.filter((item) => item.startsWith('todo-') && item !== id)
      const next = openTodoIds.length >= 3 ? s.filter((item) => item !== openTodoIds[0]) : s
      return [...next.filter((item) => item !== id), id]
    }
    return [...s.filter((item) => item !== id), id]
  })
  const close = (id) => setStack((s) => s.filter((x) => x !== id))
  const toggle = (id) => (stack.includes(id) ? close(id) : open(id))
  const panel = (id) => ({ open: stack.includes(id), z: 20 + stack.indexOf(id), onClose: () => close(id), onFocus: () => stack.at(-1) !== id && open(id) })
  const openTodoList = (id) => { setActiveTodoId(id); open(`todo-${id}`) }
  const closeTodoList = (id) => close(`todo-${id}`)
  const activeTodo = todoLists.find((list) => list.id === activeTodoId) || todoLists[0]

  const actions = {
    open,
    addTodo: (title) => setTodoLists((all) => all.map((list) =>
      list.id === activeTodo.id
        ? { ...list, todos: [...list.todos, { id: Date.now(), title, done: false }] }
        : list
    )),
    addNote: (text) => setNotes((n) => (n ? n + '\n' : '') + text),
    startTimer: () => { timer.start(); open('timer') },
  }

  const dockButton = (id, label, icon, tooltipPos) => (
    <button
      className={`dock-btn ${stack.includes(id) ? 'on' : ''}`}
      onClick={() => toggle(id)}
      aria-label={label}
      data-tooltip={label}
      data-tooltip-pos={tooltipPos}
    >
      <PixelIcon name={icon} size={40} />
    </button>
  )

  if (mode === 'none')
    return (
      <main className="app">
        <Scene theme={theme} />
        <Ambience />
        <SignIn onDone={applyUser} onDemo={enterDemo} />
      </main>
    )

  const menuItems = isDemo ? DEMO_MENU : AUTH_MENU

  return (
    <main className="app">
      <Scene theme={theme} />
      <Ambience />

      <header className="topbar">
        <div className="brand"><PixelIcon name="logo" size={36} /><span>Block Study Space</span></div>
        <div className="topbar-actions">
          {isDemo && (
            <button
              type="button"
              className="demo-badge"
              onClick={exitDemo}
              data-tooltip="Exit demo and sign in to save"
              data-tooltip-pos="bottom"
            >
              Demo Space · Not saved
            </button>
          )}
          <button className="user-btn" onClick={() => setMenu(!menu)} aria-expanded={menu}>
            {avatar
              ? <img className="topbar-avatar" src={avatar} alt="" />
              : <PixelIcon name="user" size={32} />}
            <span>{name}</span> ▾
          </button>
        </div>
        {menu && (
          <nav className="menu">
            {menuItems.map((item) => (
              <button
                key={item}
                onClick={() => {
                  setMenu(false)
                  if (item === 'Logout') signOut()
                  else if (item === 'Sign in') exitDemo()
                  else setPage(item)
                }}
              >
                {item}
              </button>
            ))}
          </nav>
        )}
      </header>

      <Music />

      <div className="hero">
        <span className="spark" aria-hidden="true">✦</span>
        <h1>Study Space</h1>
        <p>Focus <b>•</b> Plan <b>•</b> Notes <b>•</b> Learn</p>
      </div>

      <aside className="widgets">
        {dockButton('todo-manager', 'To-do lists', 'todo', 'left')}
        {dockButton('timer', 'Pomodoro timer', 'timer', 'left')}
        {timer.running && <button className="mini-clock" onClick={() => open('timer')} data-tooltip="Open Pomodoro timer" data-tooltip-pos="left">{timer.time}</button>}
      </aside>

      <div className="dock left">
        <button className={`switch ${theme}`} onClick={() => setTheme(theme === 'light' ? 'dark' : 'light')}
          role="switch" aria-checked={theme === 'dark'} aria-label="Dark theme"
          data-tooltip={theme === 'light' ? 'Switch to dark theme' : 'Switch to light theme'} data-tooltip-pos="top-start">
          <span><PixelIcon name="sun" size={26} /></span>
          <span><PixelIcon name="moon" size={24} /></span>
        </button>
        {dockButton('notes', 'Notes', 'notes')}
        {dockButton('quiz', 'Quiz', 'quiz')}
        {dockButton('cards', 'Flashcards', 'cards')}
      </div>
      <div className="dock right">{dockButton('chat', 'Study chatbot', 'chat', 'top-end')}</div>
      <StreakBar streak={streak} demo={isDemo} />

      <Panel title="Study Buddy" x={window.innerWidth - 440} y={90} width={420} {...panel('chat')}>
        <Chat doc={doc} setDoc={setDoc} language={language} setLanguage={setLanguage} actions={actions} demo={isDemo} open={stack.includes('chat')} />
      </Panel>
      <Panel title="Notes" x={40} y={90} width={400} {...panel('notes')}>
        <Notes notes={notes} setNotes={setNotes} language={language} demo={isDemo} saveState={saveState} />
      </Panel>
      <Panel title="To-Do Lists" x={window.innerWidth - 500} y={120} width={390} {...panel('todo-manager')}>
        <TodoList
          lists={todoLists}
          setLists={setTodoLists}
          activeId={activeTodoId}
          setActiveId={setActiveTodoId}
          openList={openTodoList}
          closeList={closeTodoList}
          openIds={stack}
        />
      </Panel>
      {todoLists.map((list, index) => (
        <Panel
          key={list.id}
          title={list.name}
          x={Math.max(20, window.innerWidth - 390 - (index % 3) * 420)}
          y={100 + (index % 3) * 40}
          width={360}
          {...panel(`todo-${list.id}`)}
        >
          <TodoList
            lists={todoLists}
            setLists={setTodoLists}
            activeId={list.id}
            setActiveId={setActiveTodoId}
            openList={openTodoList}
            closeList={closeTodoList}
            openIds={stack}
            compact
          />
        </Panel>
      ))}
      <Panel title="Pomodoro" x={Math.max(24, window.innerWidth - 780)} y={300} width={300} {...panel('timer')}>
        <Pomodoro timer={timer} focusMinutes={focusMinutes} demo={isDemo} />
      </Panel>
      <Panel title="Quiz" x={180} y={110} {...panel('quiz')}>
        <Quiz doc={doc} demo={isDemo} />
      </Panel>
      <Panel title="Flashcards" x={260} y={150} {...panel('cards')}>
        <Flashcards doc={doc} demo={isDemo} />
      </Panel>

      {page && (
        <div className="overlay" onClick={closePage}>
          <div className="modal" role="dialog" aria-label={page} onClick={(e) => e.stopPropagation()}>
            <h2>{page}</h2>
            {page === 'Profile' && (
              <>
                <div className="profile-picture">
                  <div className="profile-preview">
                    {avatar
                      ? <img src={avatar} alt={`${name}'s profile`} />
                      : <PixelIcon name="user" size={96} />}
                  </div>
                  <div className="profile-picture-actions">
                    <label className="btn file">
                      Choose picture
                      <input type="file" accept="image/*" onChange={updateAvatar} />
                    </label>
                    {avatar && (
                      <button className="btn ghost" type="button" onClick={() => { setAvatar(''); setAvatarError('') }}>
                        Remove
                      </button>
                    )}
                  </div>
                </div>
                {avatarError && <p className="error" role="alert">{avatarError}</p>}
                <label>Display name<input value={name} onChange={(e) => setName(e.target.value)} /></label>
                <form className="pw-section" onSubmit={submitPasswordChange}>
                  <h3>Change password</h3>
                  <label>
                    Current password
                    <input
                      type="password"
                      autoComplete="current-password"
                      value={currentPw}
                      onChange={(e) => setCurrentPw(e.target.value)}
                      required
                    />
                  </label>
                  <label>
                    New password
                    <input
                      type="password"
                      autoComplete="new-password"
                      minLength={8}
                      value={newPw}
                      onChange={(e) => setNewPw(e.target.value)}
                      required
                      placeholder="At least 8 characters"
                    />
                  </label>
                  <label>
                    Confirm new password
                    <input
                      type="password"
                      autoComplete="new-password"
                      minLength={8}
                      value={confirmPw}
                      onChange={(e) => setConfirmPw(e.target.value)}
                      required
                    />
                  </label>
                  {pwError && <p className="error" role="alert">{pwError}</p>}
                  {pwNotice && <p className="success-msg" role="status">{pwNotice}</p>}
                  <button className="btn ghost" type="submit" disabled={pwBusy}>
                    {pwBusy ? 'Updating...' : 'Update password'}
                  </button>
                </form>
              </>
            )}
            {page === 'Settings' && (
              <label>Theme
                <select value={theme} onChange={(e) => setTheme(e.target.value)}>
                  <option value="light">Light</option>
                  <option value="dark">Dark</option>
                </select>
              </label>
            )}
            {page === 'About' && (
              <p>
                {isDemo
                  ? 'You are exploring Demo Space. Activity is not saved until you sign in or create an account.'
                  : 'A study space to read PDFs, take notes and test yourself with Sarvam AI. Your notes, tasks, chat history, and focus minutes are backed up to your account.'}
              </p>
            )}
            <button className="btn" onClick={closePage}>Close</button>
          </div>
        </div>
      )}
    </main>
  )
}
