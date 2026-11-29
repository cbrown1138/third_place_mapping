import { useEffect, useMemo } from 'react'
import { CATEGORIES, GROUPS, MEASURES, PERCENTILE_BANDS } from '../config'
import { displayValue, rankOf, tractLabel } from '../lib/measures'

const groupColor = Object.fromEntries(GROUPS.map((g) => [g.key, g.color]))
const perK = MEASURES.find((m) => m.key === 'per_1k_percentile')
const count = MEASURES.find((m) => m.key === 'local_percentile')

const band = (p) => (p == null ? null : PERCENTILE_BANDS[p < 0.25 ? 0 : p < 0.5 ? 1 : p < 0.75 ? 2 : 3].label)
const pct = (p) => (p == null ? '—' : `${Math.round(p * 100)}th percentile`)
const money = (v) => (v == null ? '—' : `$${Math.round(v).toLocaleString()}`)
const num = (v, d = 0) => (v == null ? '—' : v.toLocaleString(undefined, { maximumFractionDigits: d }))

// Right panel with the selected CTA's or tract's numbers.
export default function ProfilePanel({ feature, features, geography, onClose, onZoom, onOpenCta }) {
  const p = feature.properties
  const isCta = geography === 'ctas'

  useEffect(() => {
    const onKey = (e) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  const ranks = useMemo(
    () => ({ perK: rankOf(features, p, perK), count: rankOf(features, p, count) }),
    [features, p],
  )
  const cats = CATEGORIES.filter((c) => p[`${c.key}_count`] > 0)
  const maxCat = Math.max(1, ...cats.map((c) => p[`${c.key}_count`]))
  const unit = isCta ? 'CTAs' : 'tracts'
  const perKValue = displayValue(p, perK)
  // CTAs are judged per resident (their sizes vary); tracts by count, as in the TPI.
  const desert = isCta ? p.per_1k_percentile != null && p.per_1k_percentile < 0.25 : p.desert
  const change = p.tpi_total_places == null ? null : p.total_places - p.tpi_total_places

  return (
    <aside className="panel profile" aria-labelledby="profile-title">
      <div className="profile__head">
        <div>
          <p className="profile__kind">{isCta ? `Community Tabulation Area ${p.cta_code}` : `Census tract ${p.geoid}`}</p>
          <h2 id="profile-title">{isCta ? p.cta_name : tractLabel(p.geoid)}</h2>
          {!isCta && (
            <button type="button" className="link" onClick={() => onOpenCta(p.cta_code)}>
              In {p.cta_name} →
            </button>
          )}
        </div>
        <button type="button" onClick={onClose} aria-label="Close profile">✕</button>
      </div>

      {desert && (
        <p className="badge" role="note">
          <span aria-hidden="true">▼</span> Third place desert: bottom quarter of Harris County {unit}{' '}
          {isCta ? 'by places per resident' : 'by number of places'}
        </p>
      )}

      <div className="stats">
        <div className="stat">
          <span className="stat__value">{num(p.total_places)}</span>
          <span className="stat__label">third places</span>
          <span className="stat__detail">
            {ranks.count ? `Rank ${ranks.count.rank} of ${ranks.count.of} ${unit}` : ''}
            <br />
            {pct(p.local_percentile)} · {band(p.local_percentile)}
          </span>
        </div>
        <div className="stat">
          <span className="stat__value">{perKValue == null ? '—' : perKValue.toFixed(1)}</span>
          <span className="stat__label">per 1,000 residents</span>
          <span className="stat__detail">
            {ranks.perK ? `Rank ${ranks.perK.rank} of ${ranks.perK.of} ${unit}` : 'Fewer than 500 residents'}
            <br />
            {p.per_1k_percentile == null ? '' : `${pct(p.per_1k_percentile)} · ${band(p.per_1k_percentile)}`}
          </span>
        </div>
      </div>

      <h3>What kind of places</h3>
      {cats.length ? (
        <ul className="bars">
          {cats.map((c) => {
            const n = p[`${c.key}_count`]
            return (
              <li key={c.key}>
                <span className="bars__label">{c.label}</span>
                <span className="bars__track">
                  <span
                    className="bars__fill"
                    style={{ width: `${(n / maxCat) * 100}%`, background: groupColor[c.group] }}
                  />
                </span>
                <span className="bars__value">{n}</span>
              </li>
            )
          })}
        </ul>
      ) : (
        <p className="note">No named third places in OpenStreetMap.</p>
      )}
      {p.places_unnamed > 0 && (
        <p className="note">
          Plus {p.places_unnamed} {p.places_unnamed === 1 ? 'place' : 'places'} with no name in OpenStreetMap, not
          counted.
        </p>
      )}

      <h3>Who lives here</h3>
      <dl className="facts">
        <dt>Residents</dt><dd>{num(p.total_population)}</dd>
        <dt>Median household income</dt>
        <dd>{money(p.median_income)}{isCta && p.median_income != null ? ' (estimate)' : ''}</dd>
        <dt>Bachelor&rsquo;s degree or higher</dt><dd>{p.pct_bachelors == null ? '—' : `${num(p.pct_bachelors, 1)}%`}</dd>
        <dt>Under 18</dt><dd>{p.pct_under_18 == null ? '—' : `${num(p.pct_under_18, 1)}%`}</dd>
        <dt>Land area</dt><dd>{num(p.land_sqmi, 1)} sq mi</dd>
        {isCta && (<><dt>Census tracts</dt><dd>{p.n_tracts}</dd></>)}
        {!isCta && (<><dt>Urban/rural class</dt><dd>{p.urban_rural_class}</dd></>)}
      </dl>

      <h3>Compared with the Third Place Index</h3>
      <dl className="facts">
        <dt>TPI 1.1 count (Nov 2024 data)</dt><dd>{num(p.tpi_total_places)}</dd>
        <dt>This map (Nov 2026 data)</dt>
        <dd>{num(p.total_places)}{change ? ` (${change > 0 ? '+' : ''}${change})` : ''}</dd>
        {!isCta && (<><dt>National TPI score</dt><dd>{pct(p.tpi_percentile)}</dd></>)}
      </dl>

      <div className="profile__actions">
        <button type="button" onClick={onZoom}>Zoom to {isCta ? 'CTA' : 'tract'}</button>
        {isCta && p.profile_url && (
          <a href={p.profile_url} target="_blank" rel="noreferrer">Kinder neighborhood profile ↗</a>
        )}
      </div>
    </aside>
  )
}
