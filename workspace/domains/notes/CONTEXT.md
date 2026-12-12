# notes
Persistent store shared across runs. Tools: note_add, note_list, todo_add, todo_done.
Rules:
- note_list shows notes AND to-dos with ids.
- todo_done needs the integer id from note_list.
- Never store secrets or passwords in notes.
