// Small task automation. In the real app the backend does this with LLM tool calls;
// this local version handles a few fixed phrases so the screens can be tried now.
export function runCommand(input, actions) {
  const text = input.trim()
  let m
  if ((m = text.match(/^add (?:a )?(?:task|to-?do)[: ]+(.+)/i))) {
    actions.addTodo(m[1])
    return `Added "${m[1]}" to your to-do list.`
  }
  if (/^start (?:a |the )?(timer|pomodoro)/i.test(text)) {
    actions.startTimer()
    return 'Focus timer started.'
  }
  if ((m = text.match(/^(?:save )?note[: ]+(.+)/i))) {
    actions.addNote(m[1])
    return 'Saved to your notes.'
  }
  if (/^(make|create|start) (a )?quiz/i.test(text)) {
    actions.open('quiz')
    return 'Opened the quiz panel.'
  }
  if (/^(make|create) (some )?flash ?cards/i.test(text)) {
    actions.open('cards')
    return 'Opened the flashcard panel.'
  }
  return null
}
