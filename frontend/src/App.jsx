import { useEffect, useState } from 'react'
import Panel from './components/Panel.jsx'
import PixelIcon from './components/PixelIcon.jsx'
import Scene from './components/Scene.jsx'
import Chat from './features/chat/Chat.jsx'
import Music from './features/music/Music.jsx'
import Notes from './features/notes/Notes.jsx'
import Pomodoro from './features/pomodoro/Pomodoro.jsx'
import Flashcards from './features/study/Flashcards.jsx'
import Quiz from './features/study/Quiz.jsx'
import TodoList from './features/todo/TodoList.jsx'
import SignIn from './features/auth/SignIn.jsx'
import { logout, me, updateProfile } from './lib/api.js'
import { useStored } from './lib/storage.js'
import { usePomodoro } from './state/usePomodoro.js'

const START_TODOS = [
  { id: 1, title: 'DAA Revision', done: true },
  { id: 2, title: 'Web Viva Prep', done: false },
  { id: 3, title: 'Project Update', done: false },
]
const MENU = ['Profile', 'Settings', 'About', 'Logout']

export default function App() {
  const [theme, setTheme] = useStored('theme', 'light')
  const [todoLists, setTodoLists] = useStored('todoLists', [
    { id: 'default', name: 'My To-Do List', todos: START_TODOS },
  ])
  const [activeTodoId, setActiveTodoId] = useStored('activeTodoId', 'default')
  const [notes, setNotes] = useStored('notes', '')
  const [name, setName] = useStored('name', '')
  const [avatar, setAvatar] = useStored('avatar', '')
  const [avatarError, setAvatarError] = useState('')
  const [language, setLanguage] = useStored('language', 'en-IN')
  const [doc, setDoc] = useState(null)
  const [stack, setStack] = useState([]) // open panels, last one on top
  const [menu, setMenu] = useState(false)
  const [page, setPage] = useState(null) // Profile | Settings | About
  const [signedIn, setSignedIn] = useState(false)
  const timer = usePomodoro()

  function applyUser(user) {
    setName(user?.name?.trim() || user?.email?.split('@')[0] || '')
    setAvatar(user?.profile_picture || '')
    setSignedIn(true)
  }

  useEffect(() => {
    me().then(applyUser, () => {})
  }, [])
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
    await logout().catch(() => {})
    try {
      localStorage.removeItem('bss:name')
      localStorage.removeItem('bss:avatar')
    } catch {
      /* storage unavailable */
    }
    window.location.reload()
  }

  async function saveProfile() {
    try {
      await updateProfile(name, avatar)
    } catch {
      // Keep the locally stored profile available even if the server is unreachable.
    }
  }

  function closePage() {
    if (page === 'Profile') saveProfile()
    setPage(null)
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

  if (!signedIn)
    return (
      <main className="app">
        <Scene theme={theme} />
        <SignIn onDone={applyUser} />
      </main>
    )

  return (
    <main className="app">
      <Scene theme={theme} />

      <header className="topbar">
        <div className="brand"><PixelIcon name="logo" size={36} /><span>Block Study Space</span></div>
        <button className="user-btn" onClick={() => setMenu(!menu)} aria-expanded={menu}>
          {avatar
            ? <img className="topbar-avatar" src={avatar} alt="" />
            : <PixelIcon name="user" size={32} />}
          <span>{name}</span> ▾
        </button>
        {menu && (
          <nav className="menu">
            {MENU.map((item) => (
              <button key={item} onClick={() => { setMenu(false); item === 'Logout' ? signOut() : setPage(item) }}>{item}</button>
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

      <Panel title="Study Buddy" x={window.innerWidth - 440} y={90} width={420} {...panel('chat')}>
        <Chat doc={doc} setDoc={setDoc} language={language} setLanguage={setLanguage} actions={actions} />
      </Panel>
      <Panel title="Notes" x={40} y={90} width={400} {...panel('notes')}>
        <Notes notes={notes} setNotes={setNotes} language={language} />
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
        <Pomodoro timer={timer} />
      </Panel>
      <Panel title="Quiz" x={180} y={110} {...panel('quiz')}>
        <Quiz doc={doc} />
      </Panel>
      <Panel title="Flashcards" x={260} y={150} {...panel('cards')}>
        <Flashcards doc={doc} />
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
            {page === 'About' && <p>A study space to read PDFs, take notes and test yourself with Sarvam AI.</p>}
            <button className="btn" onClick={closePage}>Close</button>
          </div>
        </div>
      )}
    </main>
  )
}
