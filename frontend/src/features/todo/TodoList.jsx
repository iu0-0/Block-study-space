import { useState } from 'react'

export default function TodoList({ todos, setTodos }) {
  const [text, setText] = useState('')

  function add(e) {
    e.preventDefault()
    if (!text.trim()) return
    setTodos((t) => [...t, { id: Date.now(), title: text.trim(), done: false }])
    setText('')
  }

  return (
    <>
      <form className="row" onSubmit={add}>
        <input value={text} onChange={(e) => setText(e.target.value)} placeholder="Add a task" aria-label="New task" />
        <button className="btn">Add</button>
      </form>
      {todos.length === 0 && <p className="muted">No tasks yet.</p>}
      <ul className="list">
        {todos.map((t) => (
          <li key={t.id}>
            <label className={t.done ? 'done' : ''}>
              <input type="checkbox" checked={t.done}
                onChange={() => setTodos((all) => all.map((x) => (x.id === t.id ? { ...x, done: !x.done } : x)))} />
              {t.title}
            </label>
            <button className="icon-btn" aria-label={`Delete ${t.title}`} onClick={() => setTodos((all) => all.filter((x) => x.id !== t.id))}>✕</button>
          </li>
        ))}
      </ul>
    </>
  )
}
