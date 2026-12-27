import { useState } from 'react'

export default function TodoList({ lists, setLists, activeId, setActiveId, openList, closeList, openIds, compact = false }) {
  const [text, setText] = useState('')
  const [listName, setListName] = useState('')
  const active = lists.find((list) => list.id === activeId) || lists[0]
  const todos = active?.todos || []

  function setTodos(update) {
    setLists((all) => all.map((list) =>
      list.id === active.id
        ? { ...list, todos: typeof update === 'function' ? update(list.todos) : update }
        : list
    ))
  }

  function addTask(event) {
    event.preventDefault()
    if (!text.trim()) return
    setTodos((items) => [...items, { id: Date.now(), title: text.trim(), done: false }])
    setText('')
  }

  function createList(event) {
    event.preventDefault()
    if (!listName.trim() || lists.length >= 10) return
    const id = `list-${Date.now()}`
    setLists((all) => [...all, { id, name: listName.trim(), todos: [] }])
    setActiveId(id)
    setListName('')
  }

  function deleteList(id) {
    if (lists.length === 1) return
    closeList(id)
    setLists((all) => {
      const next = all.filter((list) => list.id !== id)
      if (activeId === id) setActiveId(next[0].id)
      return next
    })
  }

  return (
    <>
      {!compact && (
        <>
          <form className="todo-list-create" onSubmit={createList}>
            <input
              value={listName}
              onChange={(event) => setListName(event.target.value)}
              placeholder="New list name"
              aria-label="New list name"
              disabled={lists.length >= 10}
            />
            <button className="btn" disabled={lists.length >= 10}>Create</button>
          </form>
          <p className="muted">{lists.length}/10 lists</p>

          <div className="todo-list-tabs" aria-label="To-do lists">
            {lists.map((list) => {
              const panelId = `todo-${list.id}`
              const isOpen = openIds.includes(panelId)
              return (
                <div key={list.id} className={`todo-list-tab ${list.id === active.id ? 'active' : ''}`}>
                  <button type="button" className="todo-list-select" onClick={() => setActiveId(list.id)}>
                    {list.name}
                  </button>
                  <button
                    type="button"
                    className="todo-window-toggle"
                    onClick={() => isOpen ? closeList(list.id) : openList(list.id)}
                    aria-label={`${isOpen ? 'Close' : 'Open'} ${list.name} window`}
                    data-tooltip={`${isOpen ? 'Close' : 'Open'} window`}
                    data-tooltip-pos="left"
                  >
                    {isOpen ? '−' : '+'}
                  </button>
                  {lists.length > 1 && (
                    <button type="button" className="todo-list-delete" onClick={() => deleteList(list.id)} aria-label={`Delete ${list.name}`} data-tooltip={`Delete ${list.name}`} data-tooltip-pos="left">
                      ✕
                    </button>
                  )}
                </div>
              )
            })}
          </div>
        </>
      )}

      <form className="row" onSubmit={addTask}>
        <input value={text} onChange={(event) => setText(event.target.value)} placeholder={`Add task to ${active.name}`} aria-label="New task" />
        <button className="btn">Add</button>
      </form>
      {todos.length === 0 && <p className="muted">No tasks yet.</p>}
      <ul className="list">
        {todos.map((task) => (
          <li key={task.id}>
            <label className={task.done ? 'done' : ''}>
              <input
                type="checkbox"
                checked={task.done}
                onChange={() => setTodos((items) => items.map((item) => item.id === task.id ? { ...item, done: !item.done } : item))}
              />
              {task.title}
            </label>
            <button className="icon-btn" aria-label={`Delete ${task.title}`} data-tooltip={`Delete ${task.title}`} data-tooltip-pos="left" onClick={() => setTodos((items) => items.filter((item) => item.id !== task.id))}>✕</button>
          </li>
        ))}
      </ul>
    </>
  )
}
