import { useEffect } from 'react'

const link = (href, text) => (
  <a href={href} target="_blank" rel="noreferrer">{text}</a>
)

export default function AboutPanel({ meta, onClose }) {
  useEffect(() => {
    const onKey = (e) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  const n = (v) => (v == null ? '—' : v.toLocaleString())
  const pulled = meta?.osm_pull
    ? new Date(`${meta.osm_pull}T12:00:00`).toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric' })
    : '—'

  return (
    <div className="about-backdrop" onClick={onClose}>
      <section
        className="panel about"
        role="dialog"
        aria-modal="true"
        aria-labelledby="about-title"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="about__head">
          <h2 id="about-title">About this map</h2>
          <button type="button" onClick={onClose} aria-label="Close">✕</button>
        </div>
        <p>
          <b>Third places</b> are the informal gathering places beyond home (the first place) and work (the second):
          cafes, barbershops, parks, libraries, places of worship, gyms. The idea comes from sociologist Ray
          Oldenburg&rsquo;s <i>The Great Good Place</i> (1989). This map counts them across Harris County, Texas, using
          the definitions and sources of the national{' '}
          {link('https://thirdplaceindex.org/methodology/', 'Third Place Index')} (TPI).
        </p>

        <h3>What is counted</h3>
        <p>
          {n(meta?.places_scored)} named places from OpenStreetMap, pulled {pulled}, in the TPI&rsquo;s ten
          categories: food and beverage, personal services, traditional retail, civic and educational, public spaces,
          cultural and arts, commercial retail, fitness and wellness, entertainment and gaming, and work and creation.
          Places without a name ({n(meta ? meta.places_total - meta.places_named : null)}, mostly parks,
          sports grounds and gardens) can be shown on the map but aren&rsquo;t counted, matching the TPI. Every place is equal: a park
          counts the same as a coffee shop.
        </p>

        <h3>Areas</h3>
        <ul className="about__list">
          <li>
            <b>Neighborhoods</b> are the Kinder Institute for Urban Research&rsquo;s {n(meta?.ctas)} Community
            Tabulation Areas (CTAs), built from whole Census tracts to approximate neighborhoods. Their sizes vary a lot
            (1 to 33 tracts), so the map compares them by places per 1,000 residents.
          </li>
          <li>
            <b>Census tracts</b> ({n(meta?.tracts)}, 2020 boundaries) hold similar populations, so the map compares them
            by number of places, as the TPI does.
          </li>
        </ul>

        <h3>Scores</h3>
        <p>
          A score is a percentile: the share of Harris County CTAs or tracts with fewer third places (or fewer per
          resident). It uses the TPI&rsquo;s formula and four bands. A <b>third place desert</b> is in the bottom
          quarter. The &ldquo;National Third Place Index&rdquo; option shows the published TPI 1.1 score, which ranks
          each tract against U.S. tracts of the same urban/rural class using November 2024 data.
        </p>

        <h3>Data sources</h3>
        <ul className="about__list">
          <li>Places: {link('https://www.openstreetmap.org/copyright', '© OpenStreetMap contributors')}, via the Overpass API (ODbL).</li>
          <li>
            Neighborhoods: Kinder Institute for Urban Research, Community Tabulation Areas 2020 (
            {link('https://doi.org/10.25612/837.6EP1WPN43RED', 'DOI')}). Profiles on{' '}
            {link('https://www.datahouston.org', 'DataHouston.org')}.
          </li>
          <li>Tracts and land area: U.S. Census Bureau, TIGER/Line 2020.</li>
          <li>Demographics: U.S. Census Bureau, American Community Survey 2018–2022 5-year estimates.</li>
          <li>
            Method and national scores: O&rsquo;Neil, Evan (2025), National Third Place Index, v1.1 (corrected October
            2026).
          </li>
          <li>Basemap: OpenFreeMap, © OpenMapTiles, © OpenStreetMap contributors.</li>
        </ul>

        <h3>Limitations</h3>
        <ul className="about__list">
          <li>
            OpenStreetMap is mapped by volunteers, and some areas are mapped in more detail than others. An area may look
            emptier than it is.
          </li>
          <li>The map counts places that exist, not their quality, cost, hours, welcome or how easy they are to reach.</li>
          <li>
            Places serving workers and travelers raise some rates: the IAH CTA includes 85 places inside the airport, and
            Downtown and the Medical Center are job centers.
          </li>
          <li>Residents near an edge may be well served by places just across it.</li>
          <li>CTA median income is an estimate: the population-weighted average of its tracts&rsquo; medians.</li>
        </ul>
        <p className="note">
          Code and data: {link('https://github.com/cbrown1138/urban-third-place-mapping', 'github.com/cbrown1138/urban-third-place-mapping')}
        </p>
      </section>
    </div>
  )
}
