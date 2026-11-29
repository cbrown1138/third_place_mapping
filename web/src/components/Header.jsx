import { useId, useMemo, useState } from 'react'

// Title bar with CTA search, Reset view and About.
export default function Header({ ctas, onSearch, onAbout, onReset }) {
  const listId = useId()
  const [query, setQuery] = useState('')
  const byName = useMemo(
    () => new Map(ctas.map((f) => [f.properties.cta_name.toLowerCase(), f.properties.id])),
    [ctas],
  )
  const names = useMemo(() => ctas.map((f) => f.properties.cta_name).sort(), [ctas])

  const submit = (value) => {
    const id = byName.get(value.trim().toLowerCase())
    if (id) {
      onSearch(id)
      setQuery('')
    }
  }

  return (
    <header className="header">
      <div className="header__title">
        <h1>Third Places in Harris County</h1>
        <p>Community gathering places beyond home and work, by neighborhood and Census tract</p>
      </div>
      <div className="header__actions">
        <form
          className="search"
          role="search"
          onSubmit={(e) => {
            e.preventDefault()
            submit(query)
          }}
        >
          <label className="visually-hidden" htmlFor={`${listId}-input`}>Find a neighborhood</label>
          <input
            id={`${listId}-input`}
            type="search"
            list={listId}
            placeholder="Find a neighborhood"
            value={query}
            onChange={(e) => {
              setQuery(e.target.value)
              // Picking a suggestion from the list goes straight there. Typing doesn't, because some
              // names start other names ("Spring" and "Spring Branch East"); Enter submits those.
              const picked = ['insertReplacementText', undefined].includes(e.nativeEvent.inputType)
              if (picked && byName.has(e.target.value.toLowerCase())) submit(e.target.value)
            }}
          />
          <datalist id={listId}>
            {names.map((n) => (
              <option key={n} value={n} />
            ))}
          </datalist>
        </form>
        <button type="button" onClick={onReset}>Reset view</button>
        <button type="button" onClick={onAbout}>About</button>
      </div>
    </header>
  )
}
