import { Editor } from '@tiptap/core'
import Image from '@tiptap/extension-image'
import { TaskItem, TaskList } from '@tiptap/extension-list'
import { TableKit } from '@tiptap/extension-table'
import { Markdown } from '@tiptap/markdown'
import StarterKit from '@tiptap/starter-kit'
import DOMPurify from 'dompurify'
import { marked } from 'marked'

export function render(text) {
  return DOMPurify.sanitize(marked.parse(text, { gfm: true }), {
    FORBID_TAGS: ['form', 'style'],
    FORBID_ATTR: ['style'],
  })
}

export function mount(element, initial, onUpdate) {
  let changed = false
  const editor = new Editor({
    element,
    extensions: [
      StarterKit.configure({ link: { openOnClick: false } }),
      Markdown,
      Image,
      TableKit,
      TaskList,
      TaskItem.configure({ nested: true }),
    ],
    content: render(initial),
    editorProps: {
      attributes: {
        'aria-label': 'Note',
        'aria-multiline': 'true',
        role: 'textbox',
        class: 'markdown note-input',
      },
      handlePaste(view, event) {
        const data = event.clipboardData
        if (!data || data.getData('text/html')) return false
        const text = data.getData('text/plain')
        const html = render(text)
        if (html.trim() === '<p>' + text + '</p>' || !text.trim()) return false
        event.preventDefault()
        return editor.commands.insertContent(html)
      },
    },
    onUpdate: () => {
      changed = true
      onUpdate()
    },
  })
  return {
    value: () => changed ? (editor.isEmpty ? '' : editor.getMarkdown()) : initial,
    focus: () => editor.commands.focus('end'),
    setReadOnly: (value) => editor.setEditable(!value, false),
    destroy: () => editor.destroy(),
  }
}
