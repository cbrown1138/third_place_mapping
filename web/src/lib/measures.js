import { CLASS_COLORS, MEASURES, PERCENTILE_BANDS } from '../config'

const MIN_POP = 500

export const measureByKey = (key) => MEASURES.find((m) => m.key === key) ?? MEASURES[0]

export const measuresFor = (geography) =>
  MEASURES.filter((m) => !m.geographies || m.geographies.includes(geography))

// The number shown for a unit (count or rate), or null when it has none.
export function displayValue(props, measure) {
  if (measure.kind === 'rate') {
    if (!props.total_population || props.total_population < MIN_POP) return null
    return (props[measure.count] / props.total_population) * 1000
  }
  const v = props[measure.value]
  return v == null ? null : v
}

// The value the map colors by: the percentile itself, or the rate.
export function colorValue(props, measure) {
  if (measure.kind === 'rate') return displayValue(props, measure)
  const v = props[measure.key]
  return v == null ? null : v
}

const quantile = (sorted, q) => {
  if (!sorted.length) return 0
  const i = (sorted.length - 1) * q
  const lo = Math.floor(i)
  const hi = Math.ceil(i)
  return sorted[lo] + (sorted[hi] - sorted[lo]) * (i - lo)
}

const fmt = (v) => (v >= 10 ? v.toFixed(0) : v >= 1 ? v.toFixed(1) : v.toFixed(2))

// Classes for one measure over one set of features: a function from properties to a class
// index (-1 for no data) and legend entries with labels and counts.
export function classify(features, measure) {
  let classOf
  let labels
  if (measure.kind === 'percentile') {
    classOf = (p) => {
      const v = colorValue(p, measure)
      if (v == null) return -1
      return v < 0.25 ? 0 : v < 0.5 ? 1 : v < 0.75 ? 2 : 3
    }
    labels = PERCENTILE_BANDS.map((b) => ({ label: b.label, detail: `${b.short} percentile` }))
  } else {
    const nonzero = features
      .map((f) => colorValue(f.properties, measure))
      .filter((v) => v != null && v > 0)
      .sort((a, b) => a - b)
    const t1 = quantile(nonzero, 1 / 3)
    const t2 = quantile(nonzero, 2 / 3)
    classOf = (p) => {
      const v = colorValue(p, measure)
      if (v == null) return -1
      if (v === 0) return 0
      return v <= t1 ? 1 : v <= t2 ? 2 : 3
    }
    const max = nonzero[nonzero.length - 1] ?? 0
    labels = [
      { label: 'None', detail: '0' },
      { label: 'Low', detail: `up to ${fmt(t1)}` },
      { label: 'Middle', detail: `${fmt(t1)}–${fmt(t2)}` },
      { label: 'High', detail: `${fmt(t2)}–${fmt(max)}` },
    ]
  }
  const counts = [0, 0, 0, 0]
  let noData = 0
  for (const f of features) {
    const c = classOf(f.properties)
    if (c < 0) noData += 1
    else counts[c] += 1
  }
  const legend = labels.map((l, i) => ({ ...l, color: CLASS_COLORS[i], count: counts[i] }))
  return { classOf, legend, noData }
}

// Rank of a unit (1 = most) among units with a value for this measure.
export function rankOf(features, props, measure) {
  const v = displayValue(props, measure)
  if (v == null) return null
  const values = features.map((f) => displayValue(f.properties, measure)).filter((x) => x != null)
  const higher = values.filter((x) => x > v).length
  return { rank: higher + 1, of: values.length }
}

// Bounding box [[w, s], [e, n]] of a GeoJSON polygon or multipolygon feature.
export function featureBounds(feature) {
  let w = Infinity, s = Infinity, e = -Infinity, n = -Infinity
  const visit = (c) => {
    if (typeof c[0] === 'number') {
      w = Math.min(w, c[0]); e = Math.max(e, c[0]); s = Math.min(s, c[1]); n = Math.max(n, c[1])
    } else c.forEach(visit)
  }
  visit(feature.geometry.coordinates)
  return [[w, s], [e, n]]
}

export const tractLabel = (geoid) => {
  const n = Number(geoid.slice(5)) / 100
  return `Tract ${Number.isInteger(n) ? n : n.toFixed(2)}`
}

export const unitName = (props, geography) =>
  geography === 'ctas' ? props.cta_name : `${tractLabel(props.geoid)} (${props.cta_name})`
