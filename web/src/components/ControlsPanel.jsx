import { useState } from 'react'
import { CATEGORIES, GEOGRAPHIES, GROUPS, NO_DATA_COLOR } from '../config'
import { measuresFor } from '../lib/measures'

// Left panel: geography, measure, choropleth legend, and the place-point layer controls.
export default function ControlsPanel({
  geography, onGeography, measure, onMeasure, legend, noData,
  showPlaces, onShowPlaces, showUnnamed, onShowUnnamed, categories, onCategory, placeCounts,
  loading, error,
}) {
  // Start collapsed on phones, where the open panel covers most of the map.
  const [open, setOpen] = useState(() => !window.matchMedia('(max-width: 700px)').matches)
  const measures = measuresFor(geography)
  const main = measures.filter((m) => !m.group)
  const byCategory = measures.filter((m) => m.group)
  const geo = GEOGRAPHIES.find((g) => g.key === geography)

  return (
    <aside className={`panel controls ${open ? 'is-open' : ''}`} aria-label="Map controls">
      <button type="button" className="controls__toggle" aria-expanded={open} onClick={() => setOpen(!open)}>
        Map options {open ? '▾' : '▸'}
      </button>

      {open && (
        <div className="controls__body">
          <fieldset className="segmented">
            <legend>Show</legend>
            {GEOGRAPHIES.map((g) => (
              <label key={g.key} className={g.key === geography ? 'is-active' : ''}>
                <input
                  type="radio"
                  name="geography"
                  value={g.key}
                  checked={g.key === geography}
                  onChange={() => onGeography(g.key)}
                />
                {g.label}
              </label>
            ))}
          </fieldset>

          <label className="field">
            <span>Color by</span>
            <select value={measure.key} onChange={(e) => onMeasure(e.target.value)}>
              {main.map((m) => (
                <option key={m.key} value={m.key}>{m.label}</option>
              ))}
              <optgroup label="By category">
                {byCategory.map((m) => (
                  <option key={m.key} value={m.key}>{m.label}</option>
                ))}
              </optgroup>
            </select>
          </label>

          <ul className="legend__list" aria-label="Map classes">
            {[...legend].reverse().map((l) => (
              <li key={l.label}>
                <span className="swatch" style={{ background: l.color }} />
                <span className="legend__label">
                  {l.label}
                  <small>{l.detail}</small>
                </span>
                <span className="count">{loading ? '—' : l.count}</span>
              </li>
            ))}
            {noData > 0 && (
              <li>
                <span className="swatch" style={{ background: NO_DATA_COLOR }} />
                <span className="legend__label">No data<small>fewer than 500 residents</small></span>
                <span className="count">{noData}</span>
              </li>
            )}
          </ul>
          <p className="note">{measure.note}</p>
          <p className="note">
            Counts are {geo.singular === 'CTA' ? 'CTAs' : 'tracts'}. Click one for its profile.
          </p>

          <div className="places-controls">
            <label className="check check--strong">
              <input type="checkbox" checked={showPlaces} onChange={(e) => onShowPlaces(e.target.checked)} />
              Show third places
            </label>
            <p className="note">Zoom in to see them: grouped at first, then one dot per place.</p>
            {showPlaces && (
              <>
                {GROUPS.map((g) => (
                  <div key={g.key} className="group">
                    <div className="group__head">
                      <span className="dot" style={{ background: g.color }} />
                      {g.label}
                    </div>
                    {CATEGORIES.filter((c) => c.group === g.key && placeCounts[c.key]).map((c) => (
                      <label key={c.key} className="check" title={c.examples}>
                        <input type="checkbox" checked={categories[c.key]} onChange={() => onCategory(c.key)} />
                        {c.label}
                        <span className="count">{placeCounts[c.key]?.toLocaleString()}</span>
                      </label>
                    ))}
                  </div>
                ))}
                <label className="check">
                  <input type="checkbox" checked={showUnnamed} onChange={(e) => onShowUnnamed(e.target.checked)} />
                  Include unnamed places (not scored)
                </label>
              </>
            )}
          </div>

          {error && (
            <p className="note note--error" role="alert">Couldn&rsquo;t load the map data. Try reloading the page.</p>
          )}
          {loading && <p className="note">Loading data…</p>}
        </div>
      )}
    </aside>
  )
}
