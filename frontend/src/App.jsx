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
import { isDemo, logout, me } from './lib/api.js'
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
  const [todos, setTodos] = useStored('todos', START_TODOS)
  const [notes, setNotes] = useStored('notes', '')
  const [name, setName] = useStored('name', 'Ichchha')
  const [language, setLanguage] = useStored('language', 'en-IN')
  const [doc, setDoc] = useState(null)
  const [stack, setStack] = useState([]) // open panels, last one on top
  const [menu, setMenu] = useState(false)
  const [page, setPage] = useState(null) // Profile | Settings | About
  const [signedIn, setSignedIn] = useState(isDemo)
  const timer = usePomodoro()

  useEffect(() => {
    if (!isDemo) me().then(() => setSignedIn(true), () => {}) // already signed in?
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
    if (!isDemo) return window.location.reload() // clears the previous user's chat and PDF
    setSignedIn(false)
    setStack([])
  }

  const open = (id) => setStack((s) => [...s.filter((x) => x !== id), id])
  const close = (id) => setStack((s) => s.filter((x) => x !== id))
  const toggle = (id) => (stack.includes(id) ? close(id) : open(id))
  const panel = (id) => ({ open: stack.includes(id), z: 20 + stack.indexOf(id), onClose: () => close(id), onFocus: () => stack.at(-1) !== id && open(id) })

  const actions = {
    open,
    addTodo: (title) => setTodos((t) => [...t, { id: Date.now(), title, done: false }]),
    addNote: (text) => setNotes((n) => (n ? n + '\n' : '') + text),
    startTimer: () => { timer.start(); open('timer') },
  }

  const dockButton = (id, label, icon) => (
    <button className={`dock-btn ${stack.includes(id) ? 'on' : ''}`} onClick={() => toggle(id)} aria-label={label} title={label}>
      <PixelIcon name={icon} size={40} />
    </button>
  )

  if (!signedIn)
    return (
      <main className="app">
        <Scene theme={theme} />
        <SignIn name={name} setName={setName} onDone={() => setSignedIn(true)} />
      </main>
    )

  return (
    <main className="app">
      <Scene theme={theme} />

      <header className="topbar">
        <div className="brand"><PixelIcon name="logo" size={36} /><span>Block Study Space</span></div>
        <button className="user-btn" onClick={() => setMenu(!menu)} aria-expanded={menu}>
          <PixelIcon name="user" size={32} /><span>{name}</span> ▾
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
        <div className="todo-card">
          <h2>To-Do List</h2>
          {todos.slice(0, 3).map((t) => (
            <label key={t.id} className={t.done ? 'done' : ''}>
              <input type="checkbox" checked={t.done} onChange={() => setTodos((all) => all.map((x) => (x.id === t.id ? { ...x, done: !x.done } : x)))} />
              {t.title}
            </label>
          ))}
          <button className="link" onClick={() => open('todo')}>View all →</button>
        </div>
        {dockButton('todo', 'To-do list', 'todo')}
        {dockButton('timer', 'Pomodoro timer', 'timer')}
        {timer.running && <button className="mini-clock" onClick={() => open('timer')}>{timer.time}</button>}
      </aside>

      <div className="dock left">
        <button className={`switch ${theme}`} onClick={() => setTheme(theme === 'light' ? 'dark' : 'light')}
          role="switch" aria-checked={theme === 'dark'} aria-label="Dark theme">
          <span><PixelIcon name="sun" size={26} /></span>
          <span><PixelIcon name="moon" size={24} /></span>
        </button>
        {dockButton('notes', 'Notes', 'notes')}
        {dockButton('quiz', 'Quiz', 'quiz')}
        {dockButton('cards', 'Flashcards', 'cards')}
      </div>
      <div className="dock right">{dockButton('chat', 'Study chatbot', 'chat')}</div>

      <Panel title="Study Buddy" x={window.innerWidth - 440} y={90} width={420} {...panel('chat')}>
        <Chat doc={doc} setDoc={setDoc} language={language} setLanguage={setLanguage} actions={actions} />
      </Panel>
      <Panel title="Notes" x={40} y={90} width={400} {...panel('notes')}>
        <Notes notes={notes} setNotes={setNotes} language={language} />
      </Panel>
      <Panel title="To-Do List" x={window.innerWidth - 500} y={120} {...panel('todo')}>
        <TodoList todos={todos} setTodos={setTodos} />
      </Panel>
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
        <div className="overlay" onClick={() => setPage(null)}>
          <div className="modal" role="dialog" aria-label={page} onClick={(e) => e.stopPropagation()}>
            <h2>{page}</h2>
            {page === 'Profile' && <label>Display name<input value={name} onChange={(e) => setName(e.target.value)} /></label>}
            {page === 'Settings' && (
              <label>Theme
                <select value={theme} onChange={(e) => setTheme(e.target.value)}>
                  <option value="light">Light</option>
                  <option value="dark">Dark</option>
                </select>
              </label>
            )}
            {page === 'About' && <p>A study space to read PDFs, take notes and test yourself. {isDemo && 'This build uses sample replies; no AI is connected yet.'}</p>}
            <button className="btn" onClick={() => setPage(null)}>Close</button>
          </div>
        </div>
      )}
    </main>
  )
}
