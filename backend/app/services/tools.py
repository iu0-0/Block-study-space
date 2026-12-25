"""Small task automation. The model may only ask for these five actions; the browser carries them out."""


def _tool(name, description, field=None):
    properties = {field: {"type": "string"}} if field else {}
    return {"type": "function", "function": {"name": name, "description": description,
            "parameters": {"type": "object", "properties": properties, "required": list(properties)}}}


TOOLS = [
    _tool("add_todo", "Add a task to the student's to-do list", "title"),
    _tool("start_timer", "Start a 25 minute focus timer"),
    _tool("save_note", "Save text to the student's notes", "text"),
    _tool("make_quiz", "Open the quiz panel"),
    _tool("make_flashcards", "Open the flashcard panel"),
]
FIELDS = {"add_todo": "title", "save_note": "text", "start_timer": None, "make_quiz": None, "make_flashcards": None}
DONE = {"add_todo": "Added to your to-do list: {}", "start_timer": "Focus timer started.", "save_note": "Saved to your notes.",
        "make_quiz": "Opened the quiz panel.", "make_flashcards": "Opened the flashcard panel."}


def to_actions(calls) -> tuple[list[dict], str]:
    actions, messages = [], []
    for name, args in calls[:3]:
        if name not in FIELDS:
            continue
        value = str(args.get(FIELDS[name], "")).strip()[:2000] if FIELDS[name] else ""
        if FIELDS[name] and not value:
            continue
        actions.append({"name": name, "value": value})
        messages.append(DONE[name].format(value))
    return actions, "\n".join(messages)
